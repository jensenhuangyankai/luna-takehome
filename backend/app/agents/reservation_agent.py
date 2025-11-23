"""
LLM-adjacent reservation agent that produces mock bookings.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable
from uuid import UUID, uuid4

from ..models.reservation import (
    ReservationProposal,
    ReservationRequest,
    ReservationSuggestion,
)
from ..utils.logging import get_logger

logger = get_logger(__name__)


class ReservationAgent:
    """
    Simplified agent that simulates an AI orchestration layer.
    """

    def __init__(self, timezone_fallback: timezone = timezone.utc) -> None:
        self._tz = timezone_fallback

    def propose(self, request: ReservationRequest) -> ReservationSuggestion:
        """
        Generate one or more reservation proposals based on intent.
        """
        proposed_slots = self._generate_time_slots(request)
        logger.info(
            "Generated %s proposals for user=%s place=%s",
            len(proposed_slots),
            request.user_id,
            request.place_id,
        )
        return ReservationSuggestion(
            place_id=request.place_id,
            proposals=list(proposed_slots),
            message=(
                "These times balance your availability with recent friend activity."
            ),
        )

    def _generate_time_slots(
        self, request: ReservationRequest
    ) -> Iterable[ReservationProposal]:
        base_start = request.time_window.start or datetime.now(tz=self._tz)
        if base_start < datetime.now(tz=self._tz):
            base_start = datetime.now(tz=self._tz) + timedelta(hours=2)

        for offset_hours in (0, 2, 26):
            yield ReservationProposal(
                scheduled_time=base_start + timedelta(hours=offset_hours),
                provider=request.provider or "mock-agent",
                confirmation_code=f"RSV-{uuid4().hex[:8].upper()}",
                attendees=request.attendees,
            )

