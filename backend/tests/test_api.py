from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.feed import FeedItem, FeedMedia, FeedResponse
from app.models.place import PlaceSummary
from app.models.post import PostCreateResponse
from app.models.recommendation import (
    PeopleRecommendation,
    PlaceRecommendation,
    RecommendationRequest,
    RecommendationResponse,
)
from app.models.reservation import (
    ReservationProposal,
    ReservationRequest,
    ReservationSuggestion,
    TimeWindow,
)
from app.models.user import FriendSummary
from app.models.video import VideoResource
from app.routes.agent import get_reservation_service
from app.routes.feed import get_feed_service
from app.routes.places import get_video_service
from app.routes.posts import get_post_service
from app.routes.recommendations import get_recommendation_service
from app.services.reservation_service import ReservationService

client = TestClient(app)

USER_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
FRIEND_ID = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
PLACE_ID = UUID("11111111-1111-1111-1111-111111111111")
VIDEO_ID = UUID("55555555-5555-5555-5555-555555555555")


class FakeFeedService:
    def get_feed(self, user_id: UUID, limit: int, cursor: str | None) -> FeedResponse:
        item = FeedItem(
            id=uuid4(),
            place=PlaceSummary(
                id=PLACE_ID,
                name="Louvre Museum",
                category="museum",
                city="Paris",
                country="France",
                hero_image_url="https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=1200&q=80",
            ),
            media=FeedMedia(
                media_type="video",
                url="https://www.youtube.com/shorts/zjuzaqgYCpM",
                caption="Midnight private tour.",
            ),
            like_count=42,
            view_count=800,
            created_at=datetime.now(tz=timezone.utc),
        )
        return FeedResponse(items=[item], next_cursor=None)


class FakeRecommendationService:
    def recommend_places(self, payload: RecommendationRequest) -> RecommendationResponse:
        rec = PlaceRecommendation(
            place=PlaceSummary(
                id=PLACE_ID,
                name="Louvre Museum",
                category="museum",
                city="Paris",
                country="France",
                hero_image_url=None,
            ),
            score=0.92,
            rationale="Friends loved this spot.",
        )
        return RecommendationResponse(
            generated_at=datetime.now(tz=timezone.utc),
            places=[rec],
            people=[],
        )

    def recommend_people(self, payload: RecommendationRequest) -> RecommendationResponse:
        people = PeopleRecommendation(
            friend=FriendSummary(
                id=FRIEND_ID,
                display_name="Sol",
                avatar_url=None,
                mutual_interest_count=3,
            ),
            score=0.88,
            shared_interests=["art walks", "late-night galleries"],
        )
        return RecommendationResponse(
            generated_at=datetime.now(tz=timezone.utc),
            places=[],
            people=[people],
        )


class FakePostService:
    def create_post(self, payload) -> PostCreateResponse:  # type: ignore[override]
        video = VideoResource(
            id=VIDEO_ID,
            title=payload.video.title,
            description=payload.video.description,
            video_url=str(payload.video.video_url),
            thumbnail_url=payload.video.thumbnail_url,
            duration_seconds=payload.video.duration_seconds,
            source=payload.video.source,
            created_by=payload.user_id,
            post_id=uuid4(),
            created_at=datetime.now(tz=timezone.utc),
            display_order=payload.display_order,
        )
        return PostCreateResponse(post_id=uuid4(), video=video)


class FakeVideoService:
    def list_for_place(self, place_id: UUID) -> list[VideoResource]:
        return [
            VideoResource(
                id=VIDEO_ID,
                title="Paris at Night",
                description="Quick walkthrough of the Louvre courtyard.",
                video_url="https://www.youtube.com/shorts/zjuzaqgYCpM",
                thumbnail_url="https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=600&q=80",
                duration_seconds=42,
                source="youtube",
                created_by=USER_ID,
                post_id=uuid4(),
                created_at=datetime.now(tz=timezone.utc),
                display_order=0,
            )
        ]


class FakeReservationService(ReservationService):
    def __init__(self) -> None:
        self.saved: list[ReservationProposal] = []

    def persist(self, suggestion: ReservationSuggestion, user_id: UUID) -> list[ReservationProposal]:
        self.saved.extend(suggestion.proposals)
        return suggestion.proposals


@pytest.fixture(autouse=True)
def override_dependencies():
    app.dependency_overrides[get_feed_service] = lambda: FakeFeedService()
    app.dependency_overrides[get_recommendation_service] = lambda: FakeRecommendationService()
    app.dependency_overrides[get_post_service] = lambda: FakePostService()
    app.dependency_overrides[get_video_service] = lambda: FakeVideoService()
    app.dependency_overrides[get_reservation_service] = lambda: FakeReservationService()
    yield
    app.dependency_overrides.clear()


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_feed_endpoint_returns_items() -> None:
    response = client.get(
        "/api/feed",
        params={"user_id": str(USER_ID), "limit": 2},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "items" in payload and len(payload["items"]) == 1


def test_recommend_places_endpoint() -> None:
    response = client.post(
        "/api/recommend/places",
        json={
            "user_id": str(USER_ID),
            "limit": 2,
            "city": "Paris",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["places"]


def test_agent_reservation_endpoint() -> None:
    request = ReservationRequest(
        user_id=USER_ID,
        place_id=PLACE_ID,
        attendees=[FRIEND_ID],
        time_window=TimeWindow(),
    )
    response = client.post(
        "/api/agent/reservation",
        json=request.dict(),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["proposals"]


def test_create_post_endpoint() -> None:
    response = client.post(
        "/api/posts",
        json={
            "user_id": str(USER_ID),
            "place_id": str(PLACE_ID),
            "caption": "New hidden gem drop",
            "video": {
                "title": "Hidden Courtyard Jazz",
                "description": "Live set in the Louvre hall",
                "video_url": "https://www.youtube.com/shorts/3fumBcKC6RE",
                "thumbnail_url": "https://images.unsplash.com/photo-1489515217757-5fd1be406fef?auto=format&fit=crop&w=600&q=80",
                "duration_seconds": 55,
                "source": "youtube",
            },
            "display_order": 1,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["video"]["video_url"].endswith("3fumBcKC6RE")


def test_get_place_videos_endpoint() -> None:
    response = client.get(f"/api/places/{PLACE_ID}/videos")
    assert response.status_code == 200
    videos = response.json()
    assert isinstance(videos, list)
    assert videos[0]["video_url"]

