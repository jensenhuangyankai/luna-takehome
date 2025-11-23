from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl


class VideoPayload(BaseModel):
    title: str
    description: str | None = None
    video_url: HttpUrl | str
    thumbnail_url: HttpUrl | str | None = None
    duration_seconds: int | None = Field(None, ge=0)
    source: str = Field(default="upload", description="youtube|upload|tiktok")


class VideoResource(VideoPayload):
    id: UUID
    created_by: UUID | None = None
    post_id: UUID | None = None
    created_at: datetime | None = None
    display_order: int | None = None

