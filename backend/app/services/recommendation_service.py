from __future__ import annotations

from datetime import datetime, timezone

from supabase import Client

from ..models.recommendation import (
    RecommendationRequest,
    RecommendationResponse,
)
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client
from .rec_engine.recommender import RecommendationEngine

logger = get_logger(__name__)


class RecommendationService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()
        self.engine = RecommendationEngine(self.client)

    def recommend_places(self, payload: RecommendationRequest) -> RecommendationResponse:
        try:
            recs = self.engine.recommend_places(payload)
        except Exception as exc:  # pragma: no cover
            logger.exception("Place recommendations failed: %s", exc)
            raise ServiceError("Unable to generate place recommendations.") from exc
        return RecommendationResponse(
            generated_at=datetime.now(tz=timezone.utc),
            places=recs,
            people=[],
        )

    def recommend_people(self, payload: RecommendationRequest) -> RecommendationResponse:
        try:
            recs = self.engine.recommend_people(payload)
        except Exception as exc:  # pragma: no cover
            logger.exception("People recommendations failed: %s", exc)
            raise ServiceError("Unable to generate people recommendations.") from exc
        return RecommendationResponse(
            generated_at=datetime.now(tz=timezone.utc),
            places=[],
            people=recs,
        )

