from __future__ import annotations

from fastapi import APIRouter, Depends

from ..models.recommendation import (
    RecommendationRequest,
    RecommendationResponse,
)
from ..services.recommendation_service import RecommendationService

router = APIRouter(prefix="/recommend")


def get_recommendation_service() -> RecommendationService:
    return RecommendationService()


@router.post(
    "/places",
    response_model=RecommendationResponse,
    summary="Place recommendations",
)
async def recommend_places(
    payload: RecommendationRequest,
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendationResponse:
    return service.recommend_places(payload)


@router.post(
    "/people",
    response_model=RecommendationResponse,
    summary="People recommendations",
)
async def recommend_people(
    payload: RecommendationRequest,
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendationResponse:
    return service.recommend_people(payload)

