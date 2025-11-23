from __future__ import annotations

from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class VideoAnalyticsRequest(BaseModel):
    user_id: UUID
    place_id: UUID
    post_id: Optional[UUID] = None
    watch_duration_seconds: float = Field(ge=0)
    video_duration_seconds: Optional[float] = Field(None, ge=0)
    completed: bool = False


class VideoAnalyticsResponse(BaseModel):
    id: UUID
    user_id: UUID
    place_id: UUID
    post_id: Optional[UUID]
    watch_duration_seconds: float
    video_duration_seconds: Optional[float]
    watch_percentage: float
    completed: bool
    created_at: datetime
    message: str


class VideoAnalyticsRecord(BaseModel):
    """Internal model for database records"""
    id: UUID
    user_id: UUID
    place_id: UUID
    post_id: Optional[UUID]
    watch_duration_seconds: float
    video_duration_seconds: Optional[float]
    watch_percentage: float
    completed: bool
    created_at: datetime
    
    @property
    def implicit_interest_level(self) -> int:
        """Calculate implicit interest level based on watch percentage"""
        if self.watch_percentage >= 75:
            return 4  # High engagement
        elif self.watch_percentage >= 50:
            return 3  # Medium-high engagement
        elif self.watch_percentage >= 25:
            return 2  # Medium engagement
        else:
            return 1  # Low engagement

