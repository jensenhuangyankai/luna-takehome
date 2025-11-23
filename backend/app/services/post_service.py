from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from supabase import Client

from ..models.post import PostCreateRequest, PostCreateResponse
from ..models.video import VideoResource
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class PostService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def create_post(self, payload: PostCreateRequest) -> PostCreateResponse:
        created_at = datetime.now(tz=timezone.utc)
        video_meta = payload.video
        try:
            post_row = {
                "place_id": str(payload.place_id),
                "created_by": str(payload.user_id),
                "media_type": payload.media_type,
                "media_path": str(video_meta.video_url),
                "caption": payload.caption,
            }
            post_result = self.client.table("posts").insert(post_row).execute()
            post_id = UUID(post_result.data[0]["id"])

            video_row = {
                "title": video_meta.title,
                "description": video_meta.description,
                "video_url": str(video_meta.video_url),
                "thumbnail_url": video_meta.thumbnail_url,
                "duration_seconds": video_meta.duration_seconds,
                "created_by": str(payload.user_id),
                "source": video_meta.source,
                "post_id": str(post_id),
            }
            video_result = self.client.table("videos").insert(video_row).execute()
            video_payload = video_result.data[0]
            video_id = UUID(video_payload["id"])

            self.client.table("place_videos").upsert(
                {
                    "place_id": str(payload.place_id),
                    "video_id": str(video_id),
                    "display_order": payload.display_order or 0,
                }
            ).execute()

            video_resource = VideoResource(
                id=video_id,
                title=video_payload.get("title"),
                description=video_payload.get("description"),
                video_url=video_payload.get("video_url"),
                thumbnail_url=video_payload.get("thumbnail_url"),
                duration_seconds=video_payload.get("duration_seconds"),
                source=video_payload.get("source"),
                created_by=UUID(video_payload["created_by"])
                if video_payload.get("created_by")
                else None,
                post_id=post_id,
                created_at=created_at,
                display_order=payload.display_order or 0,
            )
            return PostCreateResponse(post_id=post_id, video=video_resource)
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to create post: %s", exc)
            raise ServiceError("Unable to create post.") from exc

