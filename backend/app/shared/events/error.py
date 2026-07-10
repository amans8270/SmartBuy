"""Error / dead-letter queue events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class EventProcessingFailedPayload(BaseModel):
    """Payload for EventProcessingFailed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    original_event_name: str
    original_event_id: str
    processing_module: str
    failure_reason: str
    error_type: str | None = None
    retry_count: int = 0


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "error"


class EventProcessingFailed(DomainEvent):
    """Emitted when an event cannot be processed and is sent to the DLQ."""

    original_event_name: str
    original_event_id: str
    processing_module: str
    failure_reason: str
    error_type: str | None = None
    retry_count: int = 0

    event_name: str = Field(default="EventProcessingFailed")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = EventProcessingFailedPayload(
            **{k: values[k] for k in EventProcessingFailedPayload.model_fields if k in values},
        ).model_dump()
        return values
