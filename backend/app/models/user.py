from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel


class UserProfile(BaseModel):
    id: UUID
    username: str
    display_name: str
    avatar_url: str | None = None
    bio: str | None = None
    home_city: str | None = None


class FriendSummary(BaseModel):
    id: UUID
    display_name: str
    avatar_url: str | None = None
    mutual_interest_count: int | None = None

