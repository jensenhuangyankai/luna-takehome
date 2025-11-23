from __future__ import annotations

from fastapi import APIRouter, Depends, Path
from uuid import UUID

from ..models.place import PlaceDetail
from ..models.video import VideoResource
from ..services.place_service import PlaceService
from ..services.video_service import VideoService

router = APIRouter(prefix="/places")


def get_place_service() -> PlaceService:
    return PlaceService()


def get_video_service() -> VideoService:
    return VideoService()


@router.get("/{place_id}", response_model=PlaceDetail, summary="Place detail")
async def fetch_place(
    place_id: UUID = Path(..., description="Place identifier"),
    service: PlaceService = Depends(get_place_service),
) -> PlaceDetail:
    return service.get_place(place_id)


@router.get(
    "/{place_id}/videos",
    response_model=list[VideoResource],
    summary="Short-form videos for a place",
)
async def list_place_videos(
    place_id: UUID = Path(..., description="Place identifier"),
    video_service: VideoService = Depends(get_video_service),
) -> list[VideoResource]:
    return video_service.list_for_place(place_id)

