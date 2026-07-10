"""AI Position department events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


class ExitRecommendedPayload(BaseModel):
    """Payload for ExitRecommended."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    action: str
    reasoning: str
    confidence: float
    pnl_at_evaluation: float
    elapsed_minutes: float


_SOURCE_MODULE = "ai_position"


class ExitRecommended(DomainEvent):
    """Emitted when the AI overlay recommends an exit action."""

    position_id: UUID
    action: str
    reasoning: str
    confidence: float
    pnl_at_evaluation: float
    elapsed_minutes: float

    event_name: str = Field(default="ExitRecommended")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ExitRecommendedPayload(
            **{k: values[k] for k in ExitRecommendedPayload.model_fields if k in values},
        ).model_dump()
        return values
