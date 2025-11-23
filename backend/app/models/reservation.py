from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TimeWindow(BaseModel):
    start: datetime | None = None
    end: datetime | None = None


class ReservationRequest(BaseModel):
    user_id: UUID
    place_id: UUID
    attendees: list[UUID] = []
    provider: str | None = None
    time_window: TimeWindow = Field(default_factory=TimeWindow)


class ReservationProposal(BaseModel):
    scheduled_time: datetime
    provider: str
    confirmation_code: str
    attendees: list[UUID]


class ReservationSuggestion(BaseModel):
    place_id: UUID
    proposals: list[ReservationProposal]
    message: str

