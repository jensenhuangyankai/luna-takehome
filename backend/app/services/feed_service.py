from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

import numpy as np
from supabase import Client

from ..models.feed import FeedItem, FeedMedia, FeedResponse
from ..models.place import PlaceSummary
from ..models.user import FriendSummary
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client
from .rec_engine.embeddings import embed_text
from .rec_engine.scorer import Scorer

logger = get_logger(__name__)


class FeedService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()
        self.scorer = Scorer()

    def get_feed(
        self,
        user_id: UUID,
        limit: int = 10,
        cursor: str | None = None,
    ) -> FeedResponse:
        try:
            # Build user interest profile
            user_profile = self._build_user_profile(user_id)

            # Get user coordinates for proximity scoring
            user_coords = self._get_user_coords(user_id)

            fetch_batch_size = max(limit * 5, 50)
            results = self._fetch_posts(cursor=cursor, batch_size=fetch_batch_size)
            
            # Get user's interests and bookmarks for the feed items
            place_ids = [row.get("place_id") for row in results.data if row.get("place_id")]
            interested_place_ids = set()
            bookmarked_place_ids = set()
            
            if place_ids:
                # Fetch user interests
                interests_result = (
                    self.client.table("interests")
                    .select("place_id")
                    .eq("user_id", str(user_id))
                    .in_("place_id", place_ids)
                    .execute()
                )
                interested_place_ids = {row["place_id"] for row in interests_result.data}
                
                # Fetch user bookmarks
                bookmarks_result = (
                    self.client.table("bookmarks")
                    .select("place_id")
                    .eq("user_id", str(user_id))
                    .in_("place_id", place_ids)
                    .execute()
                )
                bookmarked_place_ids = {row["place_id"] for row in bookmarks_result.data}
            
            posts = results.data

            if not user_profile:
                logger.info("No user profile for %s, returning chronological feed", user_id)
                posts = sorted(posts, key=lambda row: row.get("created_at", ""), reverse=True)
            else:
                posts = self._rank_posts(posts, user_profile, user_id, user_coords)

            unique_posts = self._deduplicate_by_place(posts)
            page_rows = unique_posts[:limit]

            items = [
                self._to_feed_item(row, interested_place_ids, bookmarked_place_ids)
                for row in page_rows
            ]
            next_cursor = items[-1].created_at.isoformat() if items else None
            return FeedResponse(items=items, next_cursor=next_cursor)
            
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch feed: %s", exc)
            raise ServiceError("Unable to fetch feed right now.") from exc

    def _build_user_profile(self, user_id: UUID) -> dict[str, Any] | None:
        """
        Build user interest profile from bookmarks and interests.
        Returns embedding and metadata about user preferences.
        """
        try:
            # Get user's bookmarked place IDs
            bookmarks = (
                self.client.table("bookmarks")
                .select("place_id")
                .eq("user_id", str(user_id))
                .limit(50)
                .execute()
                .data
            )
            
            # Get user's interest place IDs
            interests = (
                self.client.table("interests")
                .select("place_id, interest_level")
                .eq("user_id", str(user_id))
                .order("interest_level", desc=True)
                .limit(50)
                .execute()
                .data
            )
            
            if not bookmarks and not interests:
                return None
            
            # Collect all unique place IDs
            place_ids = set()
            for bookmark in bookmarks:
                if bookmark.get("place_id"):
                    place_ids.add(bookmark["place_id"])
            for interest in interests:
                if interest.get("place_id"):
                    place_ids.add(interest["place_id"])
            
            if not place_ids:
                return None
            
            # Fetch place details for all place IDs
            places = (
                self.client.table("places")
                .select("id, name, category, description")
                .in_("id", list(place_ids))
                .execute()
                .data
            )
            
            if not places:
                return None
            
            # Build text profile from place data
            categories = set()
            descriptions = []
            
            for place in places:
                if place.get("category"):
                    categories.add(place["category"])
                if place.get("description"):
                    descriptions.append(place["description"])
                elif place.get("name"):
                    descriptions.append(place["name"])
            
            # Create profile text
            profile_text = " ".join(list(categories)[:5] + descriptions[:10])
            
            if not profile_text.strip():
                return None
            
            # Generate embedding for user profile
            user_embedding = embed_text(profile_text)
            
            return {
                "embedding": user_embedding,
                "categories": list(categories),
                "bookmark_count": len(bookmarks),
                "interest_count": len(interests),
            }
            
        except Exception as exc:
            logger.warning(f"Failed to build user profile for {user_id}: {exc}")
            return None

    def _get_user_coords(self, user_id: UUID) -> tuple[float, float] | None:
        """Get user's coordinates for proximity scoring."""
        try:
            profile = (
                self.client.table("profiles")
                .select("latitude, longitude")
                .eq("id", str(user_id))
                .single()
                .execute()
                .data
            )
            lat = profile.get("latitude")
            lon = profile.get("longitude")
            return (lat, lon) if lat and lon else None
        except Exception:
            logger.debug(f"No coordinates for user {user_id}")
            return None

    def _rank_posts(
        self,
        posts: list[dict[str, Any]],
        user_profile: dict[str, Any],
        user_id: UUID,
        user_coords: tuple[float, float] | None,
    ) -> list[dict[str, Any]]:
        """
        Rank posts by personalization score using vector similarity,
        social signals, and proximity.
        """
        user_embedding = np.array(user_profile["embedding"])
        scored_posts = []
        
        for post in posts:
            place = post.get("places", {})
            
            # Vector similarity score
            place_embedding = place.get("embedding")
            if place_embedding:
                vector_score = self._cosine_similarity(user_embedding, place_embedding)
            else:
                # Fallback: generate embedding from place text
                place_text = f"{place.get('category', '')} {place.get('description', '')} {place.get('name', '')}"
                place_embedding = embed_text(place_text)
                vector_score = self._cosine_similarity(user_embedding, place_embedding)
            
            # Social signal score
            social_score = self._get_social_signal(user_id, place.get("id"))
            
            # Get place coordinates
            place_coords = None
            if place.get("latitude") and place.get("longitude"):
                place_coords = (place["latitude"], place["longitude"])
            
            # Blend scores using the recommendation engine's scorer
            final_score = self.scorer.blend(
                vector_score=vector_score,
                social_score=social_score,
                user_coords=user_coords,
                place_coords=place_coords,
            )
            
            scored_posts.append({
                "post": post,
                "score": final_score,
            })
        
        # Sort by score descending
        scored_posts.sort(key=lambda x: x["score"], reverse=True)
        
        logger.info(f"Ranked {len(scored_posts)} posts for user {user_id}, top score: {scored_posts[0]['score'] if scored_posts else 'N/A'}")
        
        return [item["post"] for item in scored_posts]

    def _cosine_similarity(
        self,
        vector1: np.ndarray,
        vector2: list[float] | np.ndarray,
    ) -> float:
        """Calculate cosine similarity between two vectors."""
        if isinstance(vector2, list):
            vector2 = np.array(vector2)
        
        denom = np.linalg.norm(vector1) * np.linalg.norm(vector2)
        if denom == 0:
            return 0.0
        
        return float(np.dot(vector1, vector2) / denom)

    def _get_social_signal(self, user_id: UUID, place_id: UUID | None) -> float:
        """
        Calculate social signal based on friends' interactions with this place.
        Higher score if friends have bookmarked/liked this place.
        """
        if not place_id:
            return 0.0
        
        try:
            # Get count of friends who are interested in this place
            interests = (
                self.client.table("interests")
                .select("user_id")
                .eq("place_id", str(place_id))
                .limit(10)
                .execute()
                .data
            )
            
            # Normalize: max of 10 friends = score of 1.0
            return min(len(interests) / 10.0, 1.0)
            
        except Exception:
            logger.debug(f"Failed to get social signal for place {place_id}")
            return 0.0

    def _to_feed_item(
        self, 
        row: dict[str, Any], 
        interested_place_ids: set[str], 
        bookmarked_place_ids: set[str]
    ) -> FeedItem:
        place = row.get("places", {})
        place_id = row.get("place_id")
        
        return FeedItem(
            id=row["id"],
            place=PlaceSummary(**place),
            media=FeedMedia(media_type=row["media_type"], url=row["media_path"], caption=row.get("caption")),
            like_count=row.get("like_count", 0),
            view_count=row.get("view_count", 0),
            created_at=row["created_at"],
            is_interested=place_id in interested_place_ids,
            is_bookmarked=place_id in bookmarked_place_ids,
        )

    def _fetch_posts(self, cursor: str | None, batch_size: int):
        query = (
            self.client.table("posts")
            .select(
                "id, media_type, media_path, caption, like_count, view_count, created_at, place_id,"
                "places(id, name, category, city, country, hero_image_url, latitude, longitude, description, embedding)"
            )
            .order("created_at", desc=True)
        )

        normalized_cursor = self._normalize_cursor(cursor) if cursor else None
        if normalized_cursor:
            query = query.lt("created_at", normalized_cursor)

        return query.limit(batch_size).execute()

    def _normalize_cursor(self, cursor: str) -> str | None:
        try:
            normalized = cursor.replace("Z", "+00:00") if cursor.endswith("Z") else cursor
            datetime.fromisoformat(normalized)
            return cursor
        except ValueError:
            logger.warning("Ignoring invalid cursor: %s", cursor)
            return None

    def _deduplicate_by_place(self, posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[str] = set()
        unique_posts: list[dict[str, Any]] = []

        for post in posts:
            place_id = post.get("place_id")
            if place_id:
                if place_id in seen:
                    continue
                seen.add(place_id)
            unique_posts.append(post)

        return unique_posts
