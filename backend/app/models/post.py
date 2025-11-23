from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from .video import VideoPayload, VideoResource


class PostCreateRequest(BaseModel):
    user_id: UUID
    place_id: UUID
    caption: str | None = None
    media_type: str = Field(default="video", pattern="^(image|video)$")
    video: VideoPayload
    display_order: int | None = 0


class PostCreateResponse(BaseModel):
    post_id: UUID
    video: VideoResource
    message: str = "Post created."

