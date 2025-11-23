from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, Response, status
from uuid import UUID

from ..models.interest import InterestRequest, InterestResponse
from ..models.feed import FeedResponse
from ..services.interest_service import InterestService

router = APIRouter(prefix="/interests")


def get_interest_service() -> InterestService:
    return InterestService()


@router.get("/user/{user_id}", response_model=FeedResponse, summary="Get user's interested places")
async def get_user_interests(
    user_id: UUID = Path(..., description="User ID"),
    limit: int = Query(50, ge=1, le=100, description="Max number of results"),
    service: InterestService = Depends(get_interest_service),
) -> FeedResponse:
    return service.get_user_interests(user_id=user_id, limit=limit)


@router.post("", response_model=InterestResponse, status_code=status.HTTP_201_CREATED)
async def upsert_interest(
    payload: InterestRequest,
    service: InterestService = Depends(get_interest_service),
) -> InterestResponse:
    return service.upsert_interest(payload)


@router.delete(
    "/{place_id}",
    response_class=Response,
    summary="Remove an interest",
)
async def remove_interest(
    place_id: UUID = Path(...),
    user_id: UUID = Query(...),
    service: InterestService = Depends(get_interest_service),
) -> Response:
    service.remove_interest(user_id=user_id, place_id=place_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

