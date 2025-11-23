"""
Application-wide exceptions.
"""
from __future__ import annotations

from fastapi import HTTPException, status


class ServiceError(HTTPException):
    """
    Generic error raised from service layer.
    """

    def __init__(
        self,
        detail: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=detail, headers=headers)

