"""Standardized API envelope responses."""

from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Details of a failed API request."""
    code: str
    message: str


class APIResponse(BaseModel):
    """Unified response model containing standard envelopes."""
    success: bool
    data: Optional[Any] = None
    error: Optional[ErrorResponse] = None
    request_id: str = Field(default_factory=lambda: str(uuid4()))
