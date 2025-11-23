from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class BookmarkRequest(BaseModel):
    user_id: UUID
    place_id: UUID


class BookmarkResponse(BaseModel):
    user_id: UUID
    place_id: UUID
    created_at: datetime
    message: str = "Bookmark saved."

