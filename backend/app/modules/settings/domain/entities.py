"""Settings domain entities."""

from datetime import UTC, datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class SettingsAudit(BaseModel):
    """An append-only audit log entry for system settings changes."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    audit_id: UUID = Field(default_factory=uuid4)
    category: str
    key: str
    old_value: Optional[dict[str, Any]] = None
    new_value: dict[str, Any]
    changed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
