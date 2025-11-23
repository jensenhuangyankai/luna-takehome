from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from supabase import Client

from ..models.invitation import InvitationRequest, InvitationResponse
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class InvitationService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def create(self, payload: InvitationRequest) -> InvitationResponse:
        created_at = datetime.now(tz=timezone.utc)
        try:
            row = {
                "id": str(uuid4()),
                "place_id": str(payload.place_id),
                "host_id": str(payload.host_id),
                "invitee_ids": [str(i) for i in payload.invitee_ids],
                "message": payload.message,
                "proposed_time": payload.proposed_time.isoformat()
                if payload.proposed_time
                else None,
                "status": "pending",
                "created_at": created_at.isoformat(),
            }
            self.client.table("event_invitations").insert(row).execute()
            invitation_id = UUID(row["id"])
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to create invitation: %s", exc)
            raise ServiceError("Unable to send invitations right now.") from exc
        return InvitationResponse(
            invitation_id=invitation_id,
            status="pending",
            created_at=created_at,
        )

