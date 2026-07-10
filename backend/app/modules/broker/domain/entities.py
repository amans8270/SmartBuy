"""Broker domain entities."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class OrderType(StrEnum):
    """Broker order types."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    SL = "SL"


class OrderSide(StrEnum):
    """Order direction."""
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(StrEnum):
    """Order lifecycle states."""
    PENDING = "PENDING"
    OPEN = "OPEN"
    FILLED = "FILLED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class BrokerOrder(BaseModel):
    """Represents a single order submitted to the broker."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    order_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    symbol: str
    direction: OrderSide
    order_type: OrderType
    quantity: int
    price: Optional[float] = None
    trigger_price: Optional[float] = None
    broker_order_id: Optional[str] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_price: Optional[float] = None
    filled_quantity: int = 0
    tag: str = "SmartBuy"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class OrderResponse(BaseModel):
    """Response from the broker for an order submission."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    broker_order_id: str
    status: OrderStatus
    message: str


class FundsResponse(BaseModel):
    """Response model for account funds query."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    available_cash: float
    used_margin: float
    total_balance: float
