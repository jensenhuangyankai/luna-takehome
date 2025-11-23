from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from supabase import Client

from ..models.reservation import ReservationProposal, ReservationSuggestion
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class ReservationService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def persist(
        self,
        suggestion: ReservationSuggestion,
        user_id: UUID,
    ) -> list[ReservationProposal]:
        saved: list[ReservationProposal] = []
        for proposal in suggestion.proposals:
            row = {
                "place_id": str(suggestion.place_id),
                "created_by": str(user_id),
                "scheduled_time": proposal.scheduled_time.isoformat(),
                "status": "proposed",
                "provider": proposal.provider,
                "provider_reference": proposal.confirmation_code,
                "created_at": datetime.now(tz=timezone.utc).isoformat(),
            }
            try:
                self.client.table("reservations").insert(row).execute()
            except Exception as exc:  # pragma: no cover
                logger.exception("Failed to persist reservation: %s", exc)
                raise ServiceError("Unable to save reservation suggestions.") from exc
            saved.append(proposal)
        return saved

