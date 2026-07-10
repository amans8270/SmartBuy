"""Standard API response models."""

from typing import Any, TypeVar

from pydantic import BaseModel, Field

DataT = TypeVar("DataT")


class ApiResponse[DataT](BaseModel):
    """Standard success response envelope."""

    success: bool = True
    data: DataT
    request_id: str | None = None
    correlation_id: str | None = None


class ErrorResponse(BaseModel):
    """Standard error response envelope."""

    success: bool = False
    code: str
    message: str
    request_id: str | None = None
    correlation_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
