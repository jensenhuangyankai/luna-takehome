from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class InterestRequest(BaseModel):
    user_id: UUID
    place_id: UUID
    interest_level: int = Field(1, ge=1, le=5)
    source: str = Field(default="post")


class InterestResponse(BaseModel):
    user_id: UUID
    place_id: UUID
    interest_level: int
    source: str
    message: str

