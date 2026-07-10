"""Market regime domain events."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


class RegimeChangedPayload(BaseModel):
    """Payload for RegimeChanged."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    old_regime: str
    new_regime: str
    timestamp: str


class RegimeChanged(DomainEvent):
    """Emitted when the detected market regime changes for a symbol/timeframe."""

    symbol: str
    timeframe: str
    old_regime: str
    new_regime: str
    timestamp: str

    event_name: str = Field(default="RegimeChanged")
    source_module: str = Field(default="market_regime")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RegimeChangedPayload(
            **{
                k: values[k]
                for k in RegimeChangedPayload.model_fields
                if k in values
            },
        ).model_dump()
        return values
