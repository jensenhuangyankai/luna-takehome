from __future__ import annotations

from typing import Any
from uuid import UUID

from supabase import Client
from postgrest.exceptions import APIError

from ..models.interest import InterestRequest, InterestResponse
from ..models.feed import FeedItem, FeedMedia, FeedResponse
from ..models.place import PlaceSummary
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class InterestService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def upsert_interest(self, payload: InterestRequest) -> InterestResponse:
        try:
            row = payload.model_dump(mode="json")
            if row.get("source") not in {"post", "search", "direct"}:
                row["source"] = "post"
            
            # First try to update existing record
            existing = (
                self.client.table("interests")
                .select("*")
                .eq("user_id", str(payload.user_id))
                .eq("place_id", str(payload.place_id))
                .execute()
            )
            
            if existing.data:
                # Update existing record
                (
                    self.client.table("interests")
                    .update(row)
                    .eq("user_id", str(payload.user_id))
                    .eq("place_id", str(payload.place_id))
                    .execute()
                )
                message = "Interest updated."
            else:
                # Insert new record
                (
                    self.client.table("interests")
                    .insert(row)
                    .execute()
                )
                message = "Interest recorded."
        except APIError as api_exc:  # pragma: no cover
            logger.error("Failed to upsert interest: %s", api_exc.json)
            # If it's a duplicate key error, treat it as success
            if api_exc.code == "23505":
                message = "Interest already recorded."
            else:
                raise ServiceError("Unable to record interest.") from api_exc
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to upsert interest: %s", exc)
            raise ServiceError("Unable to record interest.") from exc
        return InterestResponse(
            user_id=payload.user_id,
            place_id=payload.place_id,
            interest_level=payload.interest_level,
            source=payload.source,
            message=message,
        )

    def remove_interest(self, user_id: UUID, place_id: UUID) -> None:
        try:
            (
                self.client.table("interests")
                .delete()
                .eq("user_id", str(user_id))
                .eq("place_id", str(place_id))
                .execute()
            )
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to remove interest: %s", exc)
            raise ServiceError("Unable to remove interest.") from exc

    def get_user_interests(self, user_id: UUID, limit: int = 50) -> FeedResponse:
        """Fetch all places the user has expressed interest in."""
        try:
            # First get the place IDs the user is interested in
            interests_result = (
                self.client.table("interests")
                .select("place_id, created_at")
                .eq("user_id", str(user_id))
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            
            if not interests_result.data:
                return FeedResponse(items=[], next_cursor=None)
            
            place_ids = [row["place_id"] for row in interests_result.data]
            
            # Fetch places
            places_result = (
                self.client.table("places")
                .select("id, name, category, city, country, hero_image_url")
                .in_("id", place_ids)
                .execute()
            )
            
            # Create a map of place_id -> place data
            places_map = {place["id"]: place for place in places_result.data}
            
            # Fetch posts for those places
            posts_result = (
                self.client.table("posts")
                .select("id, place_id, media_type, media_path, caption, like_count, view_count, created_at")
                .in_("place_id", place_ids)
                .order("created_at", desc=True)
                .execute()
            )
            
            # Group posts by place_id and take the first (most recent) post for each place
            seen_places = set()
            unique_posts = []
            for row in posts_result.data:
                place_id = row["place_id"]
                if place_id not in seen_places and place_id in places_map:
                    seen_places.add(place_id)
                    # Attach place data to the post
                    row["places"] = places_map[place_id]
                    unique_posts.append(row)
            
            items = [self._to_feed_item_from_post(row) for row in unique_posts]
            return FeedResponse(items=items, next_cursor=None)
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch user interests: %s", exc)
            raise ServiceError("Unable to fetch saved places.") from exc

    def _to_feed_item_from_post(self, row: dict[str, Any]) -> FeedItem:
        """Convert a post row with place data to a FeedItem."""
        place = row.get("places", {})
        
        return FeedItem(
            id=row["id"],
            place=PlaceSummary(**place),
            media=FeedMedia(
                media_type=row["media_type"],
                url=row["media_path"],
                caption=row.get("caption")
            ),
            like_count=row.get("like_count", 0),
            view_count=row.get("view_count", 0),
            created_at=row["created_at"],
            is_interested=True,  # User has expressed interest (from interests table)
            is_bookmarked=False,  # We don't know bookmark status in this context
        )

