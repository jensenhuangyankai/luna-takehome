from __future__ import annotations

from typing import Any
from uuid import UUID

from supabase import Client
from postgrest.exceptions import APIError

from ..models.bookmark import BookmarkRequest, BookmarkResponse
from ..models.feed import FeedItem, FeedMedia, FeedResponse
from ..models.place import PlaceSummary
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class BookmarkService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def add_bookmark(self, payload: BookmarkRequest) -> BookmarkResponse:
        """Add a bookmark for a user."""
        try:
            row = payload.model_dump(mode="json")
            
            # Check if bookmark already exists
            existing = (
                self.client.table("bookmarks")
                .select("*")
                .eq("user_id", str(payload.user_id))
                .eq("place_id", str(payload.place_id))
                .execute()
            )
            
            if existing.data:
                # Already bookmarked
                return BookmarkResponse(
                    user_id=payload.user_id,
                    place_id=payload.place_id,
                    created_at=existing.data[0]["created_at"],
                    message="Already bookmarked."
                )
            
            # Insert new bookmark
            result = (
                self.client.table("bookmarks")
                .insert(row)
                .execute()
            )
            
            return BookmarkResponse(
                user_id=payload.user_id,
                place_id=payload.place_id,
                created_at=result.data[0]["created_at"],
                message="Bookmark saved."
            )
        except APIError as api_exc:  # pragma: no cover
            logger.error("Failed to add bookmark: %s", api_exc.json)
            if api_exc.code == "23505":
                # Duplicate key - treat as success
                return BookmarkResponse(
                    user_id=payload.user_id,
                    place_id=payload.place_id,
                    created_at="",
                    message="Already bookmarked."
                )
            raise ServiceError("Unable to save bookmark.") from api_exc
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to add bookmark: %s", exc)
            raise ServiceError("Unable to save bookmark.") from exc

    def remove_bookmark(self, user_id: UUID, place_id: UUID) -> None:
        """Remove a bookmark."""
        try:
            (
                self.client.table("bookmarks")
                .delete()
                .eq("user_id", str(user_id))
                .eq("place_id", str(place_id))
                .execute()
            )
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to remove bookmark: %s", exc)
            raise ServiceError("Unable to remove bookmark.") from exc

    def get_user_bookmarks(self, user_id: UUID, limit: int = 50) -> FeedResponse:
        """Fetch all places the user has bookmarked."""
        try:
            # First get the place IDs the user has bookmarked
            bookmarks_result = (
                self.client.table("bookmarks")
                .select("place_id, created_at")
                .eq("user_id", str(user_id))
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            
            if not bookmarks_result.data:
                return FeedResponse(items=[], next_cursor=None)
            
            place_ids = [row["place_id"] for row in bookmarks_result.data]
            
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
            logger.exception("Failed to fetch user bookmarks: %s", exc)
            raise ServiceError("Unable to fetch bookmarked places.") from exc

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
            is_interested=False,  # We don't know interest status in this context
            is_bookmarked=True,  # User has bookmarked (from bookmarks table)
        )

