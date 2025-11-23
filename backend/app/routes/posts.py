from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ..models.post import PostCreateRequest, PostCreateResponse
from ..services.post_service import PostService

router = APIRouter(prefix="/posts")


def get_post_service() -> PostService:
    return PostService()


@router.post(
    "",
    response_model=PostCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new post with associated video",
)
async def create_post(
    payload: PostCreateRequest,
    service: PostService = Depends(get_post_service),
) -> PostCreateResponse:
    return service.create_post(payload)

