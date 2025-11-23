from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from .user import FriendSummary


class PlaceSummary(BaseModel):
    id: UUID
    name: str
    category: str | None = None
    city: str | None = None
    country: str | None = None
    hero_image_url: str | None = None


class PlaceDetail(PlaceSummary):
    description: str | None = None
    address: str | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    interested_friends: list[FriendSummary] = []

