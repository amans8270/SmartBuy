"""Strategy signal events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


class SignalDetectedPayload(BaseModel):
    """Payload for SignalDetected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    signal_type: str
    ltp: float
    timestamp: str


class SignalDetected(DomainEvent):
    """Emitted when a strategy engine detects a valid trade setup candidate."""

    symbol: str
    timeframe: str
    signal_type: str
    ltp: float
    timestamp: str

    event_name: str = Field(default="SignalDetected")
    source_module: str = Field(default="strategy")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = SignalDetectedPayload(
            **{k: values[k] for k in SignalDetectedPayload.model_fields if k in values},
        ).model_dump()
        return values
