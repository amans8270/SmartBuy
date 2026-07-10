"""Domain event envelope."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class DomainEvent(BaseModel):
    """Immutable event envelope for event-driven module communication."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: UUID = Field(default_factory=uuid4)
    event_type: str = Field(min_length=1, max_length=128)
    aggregate_id: str = Field(min_length=1, max_length=128)
    aggregate_type: str = Field(min_length=1, max_length=128)
    version: int = Field(default=1, ge=1)
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = Field(default=None, max_length=128)
    causation_id: UUID | None = None

    @property
    def routing_key(self) -> str:
        """Return the RabbitMQ topic routing key."""

        aggregate = self.aggregate_type.replace("_", ".").lower()
        event = self.event_type.replace("_", ".").lower()
        return f"{aggregate}.{event}"
