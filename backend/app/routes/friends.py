"""Routes for friends functionality."""
from uuid import UUID
from fastapi import APIRouter, Query
from typing import List

from app.models.user import FriendSummary
from app.services.friend_service import FriendService

router = APIRouter(prefix="/friends", tags=["friends"])


@router.get("", response_model=List[FriendSummary])
async def get_friends(
    user_id: UUID = Query(..., description="User ID"),
    limit: int = Query(50, description="Maximum number of friends to return")
) -> List[FriendSummary]:
    """Get all friends for a user."""
    service = FriendService()
    return await service.get_user_friends(user_id, limit)

