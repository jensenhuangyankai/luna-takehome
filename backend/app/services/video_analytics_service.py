from __future__ import annotations

from uuid import UUID
from typing import Optional

from supabase import Client
from postgrest.exceptions import APIError

from ..models.video_analytics import (
    VideoAnalyticsRequest,
    VideoAnalyticsResponse,
    VideoAnalyticsRecord,
)
from ..models.interest import InterestRequest
from ..utils.errors import ServiceError
from ..utils.logging import get_logger
from ..utils.supabase_client import get_supabase_client

logger = get_logger(__name__)


class VideoAnalyticsService:
    def __init__(self, client: Client | None = None) -> None:
        self.client = client or get_supabase_client()

    def record_analytics(
        self, payload: VideoAnalyticsRequest, auto_update_interest: bool = True
    ) -> VideoAnalyticsResponse:
        """
        Record video analytics and optionally update user interest based on watch behavior.
        
        Args:
            payload: The analytics data to record
            auto_update_interest: Whether to automatically update interest based on watch percentage
        
        Returns:
            VideoAnalyticsResponse with the recorded data and implicit interest level
        """
        try:
            # Calculate watch percentage
            if payload.video_duration_seconds and payload.video_duration_seconds > 0:
                watch_percentage = min(
                    100.0,
                    (payload.watch_duration_seconds / payload.video_duration_seconds)
                    * 100.0,
                )
            else:
                # Estimate based on typical short-form video length (60s)
                estimated_duration = 60.0
                watch_percentage = min(
                    100.0,
                    (payload.watch_duration_seconds / estimated_duration) * 100.0,
                )

            # Insert analytics record
            # NOTE: Some deployments may have integer columns for duration fields.
            # To be compatible with both INTEGER and NUMERIC/DECIMAL, we store
            # whole seconds as integers. Fractional seconds aren't critical for
            # our engagement logic.
            row = {
                "user_id": str(payload.user_id),
                "place_id": str(payload.place_id),
                "post_id": str(payload.post_id) if payload.post_id else None,
                "watch_duration_seconds": int(payload.watch_duration_seconds),
                "video_duration_seconds": int(payload.video_duration_seconds)
                if payload.video_duration_seconds is not None
                else None,
                "completed": payload.completed,
            }

            result = self.client.table("video_analytics").insert(row).execute()

            if not result.data:
                raise ServiceError("Failed to record video analytics")

            record_data = result.data[0]
            
            # Create analytics record to calculate implicit interest
            analytics_record = VideoAnalyticsRecord(
                id=record_data["id"],
                user_id=record_data["user_id"],
                place_id=record_data["place_id"],
                post_id=record_data.get("post_id"),
                watch_duration_seconds=record_data["watch_duration_seconds"],
                video_duration_seconds=record_data.get("video_duration_seconds"),
                watch_percentage=record_data.get("watch_percentage", watch_percentage),
                completed=record_data["completed"],
                created_at=record_data["created_at"],
            )

            message = "Video analytics recorded."

            # Auto-update interest if watch time indicates engagement
            if auto_update_interest and watch_percentage >= 25:
                try:
                    implicit_level = analytics_record.implicit_interest_level
                    self._update_implicit_interest(
                        user_id=payload.user_id,
                        place_id=payload.place_id,
                        interest_level=implicit_level,
                    )
                    message = (
                        f"Video analytics recorded. "
                        f"Implicit interest level {implicit_level} applied based on "
                        f"{watch_percentage:.1f}% watch time."
                    )
                except Exception as e:
                    logger.warning(
                        f"Failed to update implicit interest: {e}. "
                        "Analytics recorded successfully."
                    )

            return VideoAnalyticsResponse(
                id=analytics_record.id,
                user_id=analytics_record.user_id,
                place_id=analytics_record.place_id,
                post_id=analytics_record.post_id,
                watch_duration_seconds=analytics_record.watch_duration_seconds,
                video_duration_seconds=analytics_record.video_duration_seconds,
                watch_percentage=analytics_record.watch_percentage,
                completed=analytics_record.completed,
                created_at=analytics_record.created_at,
                message=message,
            )

        except APIError as api_exc:  # pragma: no cover
            logger.error("Failed to record video analytics: %s", api_exc.json)
            raise ServiceError("Unable to record video analytics.") from api_exc
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to record video analytics: %s", exc)
            raise ServiceError("Unable to record video analytics.") from exc

    def _update_implicit_interest(
        self, user_id: UUID, place_id: UUID, interest_level: int
    ) -> None:
        """
        Update or create an interest record with implicit interest level.
        Only updates if the new level is higher than existing or no record exists.
        """
        try:
            # Check existing interest
            existing = (
                self.client.table("interests")
                .select("interest_level, source")
                .eq("user_id", str(user_id))
                .eq("place_id", str(place_id))
                .execute()
            )

            if existing.data:
                existing_level = existing.data[0].get("interest_level", 0)
                existing_source = existing.data[0].get("source", "")
                
                # Don't override explicit interests (feed, search, direct)
                # Only update if implicit and new level is higher
                if existing_source in {"feed", "search", "direct"}:
                    logger.info(
                        f"Skipping implicit interest update. "
                        f"Explicit interest already exists with level {existing_level}"
                    )
                    return
                
                # Update if new level is higher
                if interest_level > existing_level:
                    self.client.table("interests").update(
                        {
                            "interest_level": interest_level,
                            "source": "video_engagement",
                        }
                    ).eq("user_id", str(user_id)).eq(
                        "place_id", str(place_id)
                    ).execute()
                    logger.info(
                        f"Updated implicit interest from {existing_level} to {interest_level}"
                    )
            else:
                # Create new implicit interest
                self.client.table("interests").insert(
                    {
                        "user_id": str(user_id),
                        "place_id": str(place_id),
                        "interest_level": interest_level,
                        "source": "video_engagement",
                    }
                ).execute()
                logger.info(f"Created implicit interest with level {interest_level}")

        except Exception as exc:
            logger.warning(f"Failed to update implicit interest: {exc}")
            # Don't raise - analytics recording should succeed even if interest update fails

    def get_user_analytics(
        self, user_id: UUID, limit: int = 50
    ) -> list[VideoAnalyticsRecord]:
        """Fetch recent video analytics for a user"""
        try:
            result = (
                self.client.table("video_analytics")
                .select("*")
                .eq("user_id", str(user_id))
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )

            return [
                VideoAnalyticsRecord(
                    id=row["id"],
                    user_id=row["user_id"],
                    place_id=row["place_id"],
                    post_id=row.get("post_id"),
                    watch_duration_seconds=row["watch_duration_seconds"],
                    video_duration_seconds=row.get("video_duration_seconds"),
                    watch_percentage=row.get("watch_percentage", 0),
                    completed=row["completed"],
                    created_at=row["created_at"],
                )
                for row in result.data
            ]

        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to fetch user analytics: %s", exc)
            raise ServiceError("Unable to fetch video analytics.") from exc

