from __future__ import annotations

from fastapi import APIRouter, Depends

from ..agents.reservation_agent import ReservationAgent
from ..models.reservation import ReservationRequest, ReservationSuggestion
from ..services.reservation_service import ReservationService

router = APIRouter(prefix="/agent")


def get_agent() -> ReservationAgent:
    return ReservationAgent()


def get_reservation_service() -> ReservationService:
    return ReservationService()


@router.post(
    "/reservation",
    response_model=ReservationSuggestion,
    summary="AI-generated reservation suggestions",
)
async def generate_reservation(
    payload: ReservationRequest,
    agent: ReservationAgent = Depends(get_agent),
    service: ReservationService = Depends(get_reservation_service),
) -> ReservationSuggestion:
    suggestion = agent.propose(payload)
    service.persist(suggestion, user_id=payload.user_id)
    return suggestion

