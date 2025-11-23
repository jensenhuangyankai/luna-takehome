from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .place import PlaceSummary
from .user import FriendSummary


class RecommendationContext(BaseModel):
    user_id: UUID
    city: str | None = None
    query: str | None = None


class PlaceRecommendation(BaseModel):
    place: PlaceSummary
    score: float = Field(ge=0.0, le=1.0)
    rationale: str | None = None


class PeopleRecommendation(BaseModel):
    friend: FriendSummary
    score: float = Field(ge=0.0, le=1.0)
    shared_interests: list[str] = []


class RecommendationRequest(BaseModel):
    user_id: UUID
    limit: int = Field(5, ge=1, le=20)
    city: str | None = None
    query: str | None = None


class RecommendationResponse(BaseModel):
    generated_at: datetime
    places: list[PlaceRecommendation] = []
    people: list[PeopleRecommendation] = []

