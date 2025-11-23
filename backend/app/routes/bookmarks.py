from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, Response, status
from uuid import UUID

from ..models.bookmark import BookmarkRequest, BookmarkResponse
from ..models.feed import FeedResponse
from ..services.bookmark_service import BookmarkService

router = APIRouter(prefix="/bookmarks")


def get_bookmark_service() -> BookmarkService:
    return BookmarkService()


@router.get("/user/{user_id}", response_model=FeedResponse, summary="Get user's bookmarked places")
async def get_user_bookmarks(
    user_id: UUID = Path(..., description="User ID"),
    limit: int = Query(50, ge=1, le=100, description="Max number of results"),
    service: BookmarkService = Depends(get_bookmark_service),
) -> FeedResponse:
    return service.get_user_bookmarks(user_id=user_id, limit=limit)


@router.post("", response_model=BookmarkResponse, status_code=status.HTTP_201_CREATED)
async def add_bookmark(
    payload: BookmarkRequest,
    service: BookmarkService = Depends(get_bookmark_service),
) -> BookmarkResponse:
    return service.add_bookmark(payload)


@router.delete(
    "/{place_id}",
    response_class=Response,
    summary="Remove a bookmark",
)
async def remove_bookmark(
    place_id: UUID = Path(...),
    user_id: UUID = Query(...),
    service: BookmarkService = Depends(get_bookmark_service),
) -> Response:
    service.remove_bookmark(user_id=user_id, place_id=place_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

