from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from ..models.video_analytics import VideoAnalyticsRequest, VideoAnalyticsResponse
from ..services.video_analytics_service import VideoAnalyticsService
from ..utils.errors import ServiceError
from ..utils.logging import get_logger

router = APIRouter(prefix="/analytics", tags=["analytics"])
logger = get_logger(__name__)


@router.post("/video", response_model=VideoAnalyticsResponse)
def record_video_analytics(
    payload: VideoAnalyticsRequest,
    auto_update_interest: bool = Query(
        True,
        description="Automatically update interest level based on watch percentage",
    ),
) -> VideoAnalyticsResponse:
    """
    Record video watch analytics and optionally update implicit interest.
    
    - **user_id**: ID of the user watching the video
    - **place_id**: ID of the place associated with the video
    - **post_id**: Optional ID of the specific post/video
    - **watch_duration_seconds**: How long the user watched (in seconds)
    - **video_duration_seconds**: Total video duration (optional, estimated if not provided)
    - **completed**: Whether the user completed the video
    - **auto_update_interest**: Whether to automatically create/update interest based on watch behavior
    
    Watch percentage is calculated automatically and used to determine implicit interest level:
    - 75%+: Interest level 4 (high engagement)
    - 50-75%: Interest level 3 (medium-high engagement)
    - 25-50%: Interest level 2 (medium engagement)
    - <25%: Interest level 1 (low engagement, not recorded)
    
    Implicit interests won't override explicit interests (from manual heart taps).
    """
    try:
        service = VideoAnalyticsService()
        return service.record_analytics(
            payload, auto_update_interest=auto_update_interest
        )
    except ServiceError as e:
        logger.error(f"Service error recording analytics: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Unexpected error recording analytics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/video/user/{user_id}")
def get_user_video_analytics(
    user_id: UUID,
    limit: int = Query(50, ge=1, le=100, description="Maximum number of records"),
):
    """
    Get video analytics history for a user.
    
    Returns recent watch behavior including watch duration, percentage, and engagement levels.
    """
    try:
        service = VideoAnalyticsService()
        records = service.get_user_analytics(user_id, limit=limit)
        return {"user_id": user_id, "analytics": records, "count": len(records)}
    except ServiceError as e:
        logger.error(f"Service error fetching analytics: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Unexpected error fetching analytics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

