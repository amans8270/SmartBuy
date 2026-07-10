"""Broker integration layer domain entities."""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal, Optional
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


class BrokerAccount(BaseModel):
    """Represents a broker account configuration."""
    model_config = ConfigDict(frozen=True)

    client_id: str
    name: str
    email: str


class BrokerOrder(BaseModel):
    """Represents a single order submitted to the broker."""
    model_config = ConfigDict(frozen=True)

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
    model_config = ConfigDict(frozen=True)

    broker_order_id: str
    status: OrderStatus
    message: str


class FundsResponse(BaseModel):
    """Response from the broker detailing account cash balances."""
    model_config = ConfigDict(frozen=True)

    available_cash: float
    used_margin: float
    total_balance: float


class BrokerTrade(BaseModel):
    """Represents an execution trade entry."""
    model_config = ConfigDict(frozen=True)

    trade_id: str
    order_id: UUID
    broker_order_id: str
    symbol: str
    direction: OrderSide
    quantity: int
    price: float
    timestamp: datetime


class BrokerFunds(BaseModel):
    """Represents detailed account funds and margin state."""
    model_config = ConfigDict(frozen=True)

    available_cash: float
    margin: float
    used_margin: float
    available_margin: float
    buying_power: float


class BrokerPosition(BaseModel):
    """Represents an active net option or equity position."""
    model_config = ConfigDict(frozen=True)

    position_key: str  # symbol:option_type
    symbol: str
    option_type: str  # CE, PE, NONE
    quantity: int
    entry_price: float
    current_price: float
    pnl: float
    realized_pnl: float
    unrealized_pnl: float


class BrokerHolding(BaseModel):
    """Represents an asset holding in the portfolio."""
    model_config = ConfigDict(frozen=True)

    holding_id: str
    symbol: str
    average_price: float
    quantity: int
    current_value: float


class BrokerProfile(BaseModel):
    """Represents the broker profile information for the authenticated client."""
    model_config = ConfigDict(frozen=True)

    client_id: str
    exchange_permissions: list[str]
    segments: list[str]
    broker_name: str = "Upstox"
    user_id: str


class BrokerToken(BaseModel):
    """Represents client authentication tokens."""
    model_config = ConfigDict(frozen=True)

    client_id: str
    access_token: str
    refresh_token: Optional[str] = None
    expires_at: datetime


class MarketQuote(BaseModel):
    """Represents real-time price snapshot quotes."""
    model_config = ConfigDict(frozen=True)

    symbol: str
    last_price: float
    volume: int
    open: float
    high: float
    low: float
    close: float
    timestamp: datetime


class OptionContract(BaseModel):
    """Represents a specific strike option contract."""
    model_config = ConfigDict(frozen=True)

    symbol: str
    strike_price: float
    option_type: str  # CE, PE
    bid_price: float
    ask_price: float
    ltp: float


class OptionChain(BaseModel):
    """Represents the full option chain for a given underlying ticker."""
    model_config = ConfigDict(frozen=True)

    underlying_symbol: str
    underlying_price: float
    contracts: list[OptionContract]


class HistoricalCandle(BaseModel):
    """Represents a single bar candle for charting or regime checking."""
    model_config = ConfigDict(frozen=True)

    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
