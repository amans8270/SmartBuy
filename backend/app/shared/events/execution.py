"""Order execution events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class OrderSubmittedPayload(BaseModel):
    """Payload for OrderSubmitted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    order_id: UUID
    symbol: str
    direction: str
    order_type: str
    quantity: int
    price: float | None
    broker_order_id: str | None = None


class OrderAcceptedPayload(BaseModel):
    """Payload for OrderAccepted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    order_id: UUID
    symbol: str
    broker_order_id: str
    accepted_at: str


class OrderRejectedPayload(BaseModel):
    """Payload for OrderRejected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    order_id: UUID
    symbol: str
    rejection_reason: str
    broker_error_code: str | None = None


class OrderFilledPayload(BaseModel):
    """Payload for OrderFilled."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    order_id: UUID
    symbol: str
    filled_quantity: int
    filled_price: float
    fill_timestamp: str
    broker_order_id: str | None = None


class OrderCancelledPayload(BaseModel):
    """Payload for OrderCancelled."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    order_id: UUID
    symbol: str
    cancel_reason: str
    cancelled_quantity: int


class ExecutionCompletedPayload(BaseModel):
    """Payload for ExecutionCompleted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    order_id: UUID
    direction: str
    filled_quantity: int
    filled_price: float
    status: str


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "execution"


class OrderSubmitted(DomainEvent):
    """Emitted when an order is submitted to the broker."""

    order_id: UUID
    symbol: str
    direction: str
    order_type: str
    quantity: int
    price: float | None
    broker_order_id: str | None = None

    event_name: str = Field(default="OrderSubmitted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OrderSubmittedPayload(
            **{k: values[k] for k in OrderSubmittedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OrderAccepted(DomainEvent):
    """Emitted when the broker accepts an order."""

    order_id: UUID
    symbol: str
    broker_order_id: str
    accepted_at: str

    event_name: str = Field(default="OrderAccepted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OrderAcceptedPayload(
            **{k: values[k] for k in OrderAcceptedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OrderRejected(DomainEvent):
    """Emitted when the broker rejects an order."""

    order_id: UUID
    symbol: str
    rejection_reason: str
    broker_error_code: str | None = None

    event_name: str = Field(default="OrderRejected")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OrderRejectedPayload(
            **{k: values[k] for k in OrderRejectedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OrderFilled(DomainEvent):
    """Emitted when an order is fully or partially filled."""

    order_id: UUID
    symbol: str
    filled_quantity: int
    filled_price: float
    fill_timestamp: str
    broker_order_id: str | None = None

    event_name: str = Field(default="OrderFilled")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OrderFilledPayload(
            **{k: values[k] for k in OrderFilledPayload.model_fields if k in values},
        ).model_dump()
        return values


class OrderCancelled(DomainEvent):
    """Emitted when an order is cancelled."""

    order_id: UUID
    symbol: str
    cancel_reason: str
    cancelled_quantity: int

    event_name: str = Field(default="OrderCancelled")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OrderCancelledPayload(
            **{k: values[k] for k in OrderCancelledPayload.model_fields if k in values},
        ).model_dump()
        return values


class ExecutionCompleted(DomainEvent):
    """Emitted when the full order lifecycle completes."""

    symbol: str
    order_id: UUID
    direction: str
    filled_quantity: int
    filled_price: float
    status: str

    event_name: str = Field(default="ExecutionCompleted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ExecutionCompletedPayload(
            **{k: values[k] for k in ExecutionCompletedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ExecutionRequestedPayload(BaseModel):
    """Payload for ExecutionRequested."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    direction: str
    quantity: int
    entry_price: float
    stop_loss: float


class ExecutionFailedPayload(BaseModel):
    """Payload for ExecutionFailed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    reason: str


class ExecutionRequested(DomainEvent):
    """Emitted when execution is requested after user + constitution approval."""

    symbol: str
    direction: str
    quantity: int
    entry_price: float
    stop_loss: float

    event_name: str = Field(default="ExecutionRequested")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ExecutionRequestedPayload(
            **{k: values[k] for k in ExecutionRequestedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ExecutionFailed(DomainEvent):
    """Emitted when order execution fails."""

    symbol: str
    reason: str

    event_name: str = Field(default="ExecutionFailed")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ExecutionFailedPayload(
            **{k: values[k] for k in ExecutionFailedPayload.model_fields if k in values},
        ).model_dump()
        return values
