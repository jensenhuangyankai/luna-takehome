from __future__ import annotations

from datetime import datetime
from uuid import UUID

from supabase import Client

from ...models.place import PlaceSummary
from ...models.recommendation import (
    PeopleRecommendation,
    PlaceRecommendation,
    RecommendationRequest,
)
from ...models.user import FriendSummary
from ...utils.errors import ServiceError
from ...utils.logging import get_logger
from .embeddings import embed_text
from .scorer import Scorer
from .vector_search import VectorSearch

logger = get_logger(__name__)


class RecommendationEngine:
    def __init__(self, client: Client) -> None:
        self.client = client
        self.vector_search = VectorSearch(client)
        self.scorer = Scorer()

    def recommend_places(self, payload: RecommendationRequest) -> list[PlaceRecommendation]:
        query = payload.query or f"Places in {payload.city or 'your network'}"
        embedding = embed_text(query)
        matches = self._fetch_places_by_embedding(embedding, payload.limit)
        recs: list[PlaceRecommendation] = []
        for row in matches:
            summary_data = {
                "id": row["id"],
                "name": row.get("name"),
                "category": row.get("category"),
                "city": row.get("city"),
                "country": row.get("country"),
                "hero_image_url": row.get("hero_image_url"),
            }
            vector_score = row.get("vector_score", 0.75)
            social_score = self._social_signal(payload.user_id, row["id"])
            coords = (row.get("latitude"), row.get("longitude"))
            score = self.scorer.blend(
                vector_score,
                social_score,
                user_coords=self._user_coords(payload.user_id),
                place_coords=coords if None not in coords else None,
            )
            recs.append(
                PlaceRecommendation(
                    place=PlaceSummary(**summary_data),
                    score=score,
                    rationale="Similar vibe to spots you saved recently.",
                )
            )
        return recs

    def recommend_people(self, payload: RecommendationRequest) -> list[PeopleRecommendation]:
        friends = self._fetch_friend_candidates(payload.user_id)
        suggestions: list[PeopleRecommendation] = []
        for friend in friends[: payload.limit]:
            shared_interests = ["live music", "modern art"][:2]
            score = self.scorer.blend(
                vector_score=0.8,
                social_score=0.9,
                user_coords=None,
                place_coords=None,
            )
            suggestions.append(
                PeopleRecommendation(
                    friend=friend,
                    score=score,
                    shared_interests=shared_interests,
                )
            )
        return suggestions

    def _fetch_places_by_embedding(
        self, embedding: list[float], limit: int
    ) -> list[dict]:
        try:
            return self.vector_search.places_by_embedding(embedding, limit)
        except Exception as exc:  # pragma: no cover
            logger.exception("Vector search failed: %s", exc)
            raise ServiceError("Vector search unavailable.") from exc

    def _social_signal(self, user_id: UUID, place_id: UUID) -> float:
        try:
            interests = (
                self.client.table("interests")
                .select("user_id")
                .eq("place_id", str(place_id))
                .limit(10)
                .execute()
                .data
            )
            return min(len(interests) / 10, 1.0)
        except Exception:
            logger.warning("Social signal lookup failed for place %s", place_id)
            return 0.0

    def _user_coords(self, user_id: UUID) -> tuple[float, float] | None:
        try:
            profile = (
                self.client.table("profiles")
                .select("latitude, longitude")
                .eq("id", str(user_id))
                .single()
                .execute()
                .data
            )
            lat = profile.get("latitude")
            lon = profile.get("longitude")
            return (lat, lon) if lat and lon else None
        except Exception:
            logger.warning("User coordinate lookup failed for %s", user_id)
            return None

    def _fetch_friend_candidates(self, user_id: UUID) -> list[FriendSummary]:
        try:
            rows = (
                self.client.table("friendships")
                .select("friend_id, profiles!friend_id(*)")
                .eq("user_id", str(user_id))
                .eq("status", "accepted")
                .limit(10)
                .execute()
                .data
            )
            friends: list[FriendSummary] = []
            for row in rows:
                profile = row["profiles"]
                friends.append(
                    FriendSummary(
                        id=UUID(profile["id"]),
                        display_name=profile["display_name"],
                        avatar_url=profile.get("avatar_url"),
                        mutual_interest_count=profile.get("mutual_interest_count", 1),
                    )
                )
            return friends
        except Exception as exc:  # pragma: no cover
            logger.warning("Friend lookup failed: %s", exc)
            return []

