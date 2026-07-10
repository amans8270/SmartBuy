"""Notification domain entities."""

from datetime import UTC, datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.notification.domain.enums import NotificationPriority, NotificationType


class Notification(BaseModel):
    """Represents a human-readable alert message queued and broadcasted to the user."""
    model_config = ConfigDict(extra="forbid")

    notification_id: UUID = Field(default_factory=uuid4)
    type: NotificationType
    title: str
    message: str
    priority: NotificationPriority
    data: Optional[dict[str, Any]] = None
    is_read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
