from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from uuid import UUID

from ..models.feed import FeedResponse
from ..services.feed_service import FeedService

router = APIRouter()


def get_feed_service() -> FeedService:
    return FeedService()


@router.get("/feed", response_model=FeedResponse, summary="Get feed items")
async def list_feed(
    user_id: UUID = Query(..., description="Current user ID"),
    limit: int = Query(10, ge=1, le=20),
    cursor: str | None = Query(None, description="Opaque pagination cursor"),
    service: FeedService = Depends(get_feed_service),
) -> FeedResponse:
    return service.get_feed(user_id=user_id, limit=limit, cursor=cursor)

