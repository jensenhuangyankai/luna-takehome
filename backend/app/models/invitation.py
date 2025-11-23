from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class InvitationRequest(BaseModel):
    host_id: UUID
    invitee_ids: list[UUID]
    place_id: UUID
    message: str | None = None
    proposed_time: datetime | None = None


class InvitationResponse(BaseModel):
    invitation_id: UUID
    status: str
    created_at: datetime

