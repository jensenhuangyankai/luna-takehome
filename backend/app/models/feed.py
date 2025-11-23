from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, HttpUrl

from .place import PlaceSummary
from .user import FriendSummary


class FeedMedia(BaseModel):
    media_type: str
    url: HttpUrl | str
    caption: str | None = None


class FeedItem(BaseModel):
    id: UUID
    place: PlaceSummary
    media: FeedMedia
    like_count: int
    view_count: int
    created_at: datetime
    is_interested: bool = False
    is_bookmarked: bool = False
    interested_friends: list[FriendSummary] = []


class FeedResponse(BaseModel):
    items: list[FeedItem]
    next_cursor: str | None = None

