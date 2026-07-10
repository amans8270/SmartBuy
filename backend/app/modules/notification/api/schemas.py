"""Notification API schemas."""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class UnreadCountResponse(BaseModel):
    """Response payload containing unread count badge value."""
    count: int
