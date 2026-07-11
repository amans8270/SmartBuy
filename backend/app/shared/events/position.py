"""Position management events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class PositionOpenedPayload(BaseModel):
    """Payload for PositionOpened."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    symbol: str
    direction: str
    quantity: int
    entry_price: float
    stop_loss: float | None
    target_price: float | None


class StopLossMovedPayload(BaseModel):
    """Payload for StopLossMoved."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    symbol: str
    old_stop_loss: float
    new_stop_loss: float
    reason: str


class ExitTriggeredPayload(BaseModel):
    """Payload for ExitTriggered."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    symbol: str
    trigger_type: str
    exit_price: float
    reason: str


class PositionClosedPayload(BaseModel):
    """Payload for PositionClosed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    symbol: str
    direction: str
    exit_price: float
    entry_price: float
    quantity: int
    pnl: float
    pnl_pct: float


class PositionUpdatedPayload(BaseModel):
    """Payload for PositionUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    symbol: str
    updated_fields: dict[str, Any]


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "position"


class PositionOpened(DomainEvent):
    """Emitted when a new position is opened."""

    position_id: UUID
    symbol: str
    direction: str
    quantity: int
    entry_price: float
    stop_loss: float | None
    target_price: float | None

    event_name: str = Field(default="PositionOpened")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PositionOpenedPayload(
            **{k: values[k] for k in PositionOpenedPayload.model_fields if k in values},
        ).model_dump()
        return values


class StopLossMoved(DomainEvent):
    """Emitted when a stop-loss level is moved."""

    position_id: UUID
    symbol: str
    old_stop_loss: float
    new_stop_loss: float
    reason: str

    event_name: str = Field(default="StopLossMoved")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = StopLossMovedPayload(
            **{k: values[k] for k in StopLossMovedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ExitTriggered(DomainEvent):
    """Emitted when an exit condition is triggered for a position."""

    position_id: UUID
    symbol: str
    trigger_type: str
    exit_price: float
    reason: str

    event_name: str = Field(default="ExitTriggered")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ExitTriggeredPayload(
            **{k: values[k] for k in ExitTriggeredPayload.model_fields if k in values},
        ).model_dump()
        return values


class PositionClosed(DomainEvent):
    """Emitted when a position is fully closed."""

    position_id: UUID
    symbol: str
    direction: str
    exit_price: float
    entry_price: float
    quantity: int
    pnl: float
    pnl_pct: float

    event_name: str = Field(default="PositionClosed")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PositionClosedPayload(
            **{k: values[k] for k in PositionClosedPayload.model_fields if k in values},
        ).model_dump()
        return values


class PositionUpdated(DomainEvent):
    """Emitted when a position's fields are updated."""

    position_id: UUID
    symbol: str
    updated_fields: dict[str, Any]

    event_name: str = Field(default="PositionUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PositionUpdatedPayload(
            **{k: values[k] for k in PositionUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class PnLUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    position_id: UUID
    unrealized_pnl: float
    realized_pnl: float
    pnl_percent: float
    r_multiple: float


class PnLUpdated(DomainEvent):
    position_id: UUID
    unrealized_pnl: float
    realized_pnl: float
    pnl_percent: float
    r_multiple: float

    event_name: str = Field(default="PnLUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = PnLUpdatedPayload(
            **{k: values[k] for k in PnLUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TrailingActivatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    position_id: UUID
    atr: float
    volatility: float
    initial_sl: float
    new_sl: float


class TrailingActivated(DomainEvent):
    position_id: UUID
    atr: float
    volatility: float
    initial_sl: float
    new_sl: float

    event_name: str = Field(default="TrailingActivated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TrailingActivatedPayload(
            **{k: values[k] for k in TrailingActivatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ScaleInRequestedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    position_id: UUID
    added_qty: int
    execution_request_id: UUID
    price: float


class ScaleInRequested(DomainEvent):
    position_id: UUID
    added_qty: int
    execution_request_id: UUID
    price: float

    event_name: str = Field(default="ScaleInRequested")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ScaleInRequestedPayload(
            **{k: values[k] for k in ScaleInRequestedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ExitRecommendedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    position_id: UUID
    exit_trigger: str
    reason: str


class ExitRecommended(DomainEvent):
    position_id: UUID
    exit_trigger: str
    reason: str

    event_name: str = Field(default="ExitRecommended")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ExitRecommendedPayload(
            **{k: values[k] for k in ExitRecommendedPayload.model_fields if k in values},
        ).model_dump()
        return values


class BrokerPositionUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    quantity: int
    average_price: float


class BrokerPositionUpdated(DomainEvent):
    symbol: str
    quantity: int
    average_price: float

    event_name: str = Field(default="BrokerPositionUpdated")
    source_module: str = Field(default="broker")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = BrokerPositionUpdatedPayload(
            **{k: values[k] for k in BrokerPositionUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class BrokerOrderUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    broker_order_id: str
    status: str
    filled_quantity: int
    price: float


class BrokerOrderUpdated(DomainEvent):
    broker_order_id: str
    status: str
    filled_quantity: int
    price: float

    event_name: str = Field(default="BrokerOrderUpdated")
    source_module: str = Field(default="broker")

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = BrokerOrderUpdatedPayload(
            **{k: values[k] for k in BrokerOrderUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values
