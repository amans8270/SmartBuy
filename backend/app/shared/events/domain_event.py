"""Domain event envelope for event-driven module communication (SB-EVT-001)."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class DomainEvent(BaseModel):
    """Immutable event envelope.

    All events in the system inherit from this class. Concrete event
    subclasses define typed payload fields and sensible defaults for
    ``event_name`` and ``source_module``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: UUID = Field(default_factory=uuid4)
    event_name: str = Field(min_length=1, max_length=256)
    event_version: str = Field(default="1.0", min_length=1, max_length=32)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    correlation_id: UUID
    causation_id: UUID | None = None
    source_module: str = Field(min_length=1, max_length=128)
    source_service: str | None = Field(default=None, max_length=128)
    aggregate_id: UUID | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def routing_key(self) -> str:
        """Return the RabbitMQ topic routing key."""
        module = self.source_module.replace("_", ".").lower()
        name = self.event_name.replace("_", ".").lower()
        return f"{module}.{name}"

    def to_event_store_dict(self) -> dict[str, Any]:
        """Return a dict suitable for persisting to the ``event_store`` table."""
        return self.model_dump(mode="json")
