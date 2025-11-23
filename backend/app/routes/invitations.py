from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ..models.invitation import InvitationRequest, InvitationResponse
from ..services.invitation_service import InvitationService

router = APIRouter(prefix="/invites")


def get_invitation_service() -> InvitationService:
    return InvitationService()


@router.post(
    "",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Send invites",
)
async def create_invitation(
    payload: InvitationRequest,
    service: InvitationService = Depends(get_invitation_service),
) -> InvitationResponse:
    return service.create(payload)

