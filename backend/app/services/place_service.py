from __future__ import annotations

from uuid import UUID

from supabase import Client

from ..models.place import PlaceDetail
from ..models.user import FriendSummary
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class PlaceService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def get_place(self, place_id: UUID) -> PlaceDetail:
        try:
            result = (
                self.client.table("places")
                .select("*")
                .eq("id", str(place_id))
                .single()
                .execute()
            )
            friends = self._fetch_interested_friends(place_id)
            return PlaceDetail(**result.data, interested_friends=friends)
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch place %s: %s", place_id, exc)
            raise ServiceError("Unable to load place details.") from exc

    def _fetch_interested_friends(self, place_id: UUID) -> list[FriendSummary]:
        interests = (
            self.client.table("interests")
            .select("user_id")
            .eq("place_id", str(place_id))
            .limit(8)
            .execute()
        )
        user_ids = [row["user_id"] for row in interests.data]
        if not user_ids:
            return []

        profiles = (
            self.client.table("profiles")
            .select("id, display_name, avatar_url")
            .in_("id", user_ids)
            .execute()
        )

        friends: list[FriendSummary] = []
        for profile in profiles.data:
            friends.append(
                FriendSummary(
                    id=UUID(profile["id"]),
                    display_name=profile["display_name"],
                    avatar_url=profile.get("avatar_url"),
                    mutual_interest_count=None,
                )
            )
        return friends

