from __future__ import annotations

from uuid import UUID

from supabase import Client

from ..models.video import VideoResource
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class VideoService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def list_for_place(self, place_id: UUID) -> list[VideoResource]:
        try:
            response = (
                self.client.table("place_videos")
                .select("display_order, videos(*)")
                .eq("place_id", str(place_id))
                .order("display_order")
                .execute()
            )
            videos: list[VideoResource] = []
            for row in response.data:
                video = row["videos"]
                videos.append(
                    VideoResource(
                        id=UUID(video["id"]),
                        title=video.get("title"),
                        description=video.get("description"),
                        video_url=video.get("video_url"),
                        thumbnail_url=video.get("thumbnail_url"),
                        duration_seconds=video.get("duration_seconds"),
                        source=video.get("source", "upload"),
                        created_by=UUID(video["created_by"])
                        if video.get("created_by")
                        else None,
                        post_id=UUID(video["post_id"]) if video.get("post_id") else None,
                        created_at=video.get("created_at"),
                        display_order=row.get("display_order"),
                    )
                )
            return videos
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch videos for place %s: %s", place_id, exc)
            raise ServiceError("Unable to load videos for this place.") from exc

