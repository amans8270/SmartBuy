"""Immutable domain models for Market Data Engine."""

from datetime import UTC, date, datetime, time
from typing import Any, Self
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator, AliasChoices, computed_field
from backend.app.modules.market_data.domain.enums import MarketStatus, TradingSessionType


def _to_utc(value: datetime, field_name: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value.astimezone(UTC)


class Instrument(BaseModel):
    """Financial instrument metadata contract definition."""
    
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    token: str = Field(min_length=1, max_length=64)
    symbol: str = Field(min_length=1, max_length=32)
    expiry: date | None = None
    strike: float | None = None
    option_type: str | None = None  # e.g., "CE", "PE", "XX"
    lot_size: int = Field(gt=0)
    exchange: str = Field(min_length=1, max_length=16)  # e.g., "NSE", "BSE"
    segment: str = Field(min_length=1, max_length=16)   # e.g., "EQUITY", "DERIVATIVES"

    @field_validator("symbol", "option_type", "exchange", "segment")
    @classmethod
    def normalize_fields(cls, value: str | None) -> str | None:
        if value is not None:
            return value.upper()
        return value


class Tick(BaseModel):
    """Normalized live market tick data packet."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    instrument: str = Field(min_length=1, max_length=32)  # maps to symbol
    exchange: str = Field(default="NSE", min_length=1, max_length=16)
    timestamp: datetime
    ltp: float = Field(gt=0)  # Last Traded Price (maps to price)
    bid: float | None = Field(default=None, gt=0)
    ask: float | None = Field(default=None, gt=0)
    bid_quantity: int | None = Field(default=None, ge=0)
    ask_quantity: int | None = Field(default=None, ge=0)
    volume: int = Field(ge=0)
    oi: int | None = Field(default=None, ge=0)
    atp: float | None = Field(default=None, ge=0)  # Average Trading Price
    symbol: str | None = None
    price: float | None = None

    @model_validator(mode="before")
    @classmethod
    def populate_aliases(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "symbol" in data and "instrument" not in data:
                data["instrument"] = data["symbol"]
            if "instrument" in data and "symbol" not in data:
                data["symbol"] = data["instrument"]
            if "price" in data and "ltp" not in data:
                data["ltp"] = data["price"]
            if "ltp" in data and "price" not in data:
                data["price"] = data["ltp"]
        return data

    @field_validator("instrument", "exchange")
    @classmethod
    def normalize_identifiers(cls, value: str) -> str:
        return value.upper()

    @field_validator("timestamp")
    @classmethod
    def ensure_utc_timestamp(cls, value: datetime) -> datetime:
        return _to_utc(value, "timestamp")


class Candle(BaseModel):
    """OHLCV Candle aggregate data."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    instrument: str = Field(min_length=1, max_length=32)  # maps to symbol
    timeframe: str = Field(min_length=1, max_length=8)
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: int = Field(ge=0)
    oi: int | None = Field(default=None, ge=0)
    timestamp: datetime
    symbol: str | None = None

    @model_validator(mode="before")
    @classmethod
    def populate_symbol_and_instrument(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "symbol" in data and "instrument" not in data:
                data["instrument"] = data["symbol"]
            if "instrument" in data and "symbol" not in data:
                data["symbol"] = data["instrument"]
        return data

    @field_validator("instrument", "timeframe")
    @classmethod
    def normalize_identifiers(cls, value: str) -> str:
        return value.upper()

    @field_validator("timestamp")
    @classmethod
    def ensure_utc_timestamp(cls, value: datetime) -> datetime:
        return _to_utc(value, "timestamp")

    @model_validator(mode="after")
    def validate_ohlc(self) -> Self:
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("Candle high/low must contain open and close")
        return self


class OptionData(BaseModel):
    """Option strike details."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    strike: float = Field(gt=0)
    ce_price: float | None = Field(default=None, ge=0)
    pe_price: float | None = Field(default=None, ge=0)
    ce_oi: int = Field(default=0, ge=0)
    pe_oi: int = Field(default=0, ge=0)
    ce_volume: int = Field(default=0, ge=0)
    pe_volume: int = Field(default=0, ge=0)
    iv: float | None = Field(default=None, ge=0)
    delta: float | None = None
    gamma: float | None = None
    theta: float | None = None
    vega: float | None = None
    moneyness: str | None = None


class OptionChain(BaseModel):
    """Processed option-chain snapshot."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    symbol: str = Field(min_length=1, max_length=32)
    expiry: date
    strike_prices: list[float]
    calls: list[OptionData]
    puts: list[OptionData]
    snapshot_timestamp: datetime
    underlying_price: float = Field(gt=0)
    pcr: float | None = Field(default=None, ge=0)
    atm_strike: float | None = Field(default=None, gt=0)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        return value.upper()

    @field_validator("snapshot_timestamp")
    @classmethod
    def ensure_utc_timestamp(cls, value: datetime) -> datetime:
        return _to_utc(value, "snapshot_timestamp")


class TradingWindow(BaseModel):
    """Configured session window parameters."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    session_type: TradingSessionType
    start_time: time
    end_time: time


class MarketStatusInfo(BaseModel):
    """Full description of current market status state."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    session_date: date
    status: MarketStatus
    open_time: datetime | None = None
    close_time: datetime | None = None


class MarketSnapshot(BaseModel):
    """Unified, immutable snapshot of the market state."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(min_length=1, max_length=32)
    current_price: float = Field(gt=0)
    current_candle: Candle | None = None
    previous_candle: Candle | None = None
    option_chain: OptionChain | None = None
    market_status: MarketStatus
    timestamp: datetime
    trading_window: TradingSessionType | None = None
    replay_flag: bool = False

    @field_validator("timestamp")
    @classmethod
    def ensure_utc_timestamp(cls, value: datetime) -> datetime:
        return _to_utc(value, "timestamp")


# Aliases for compatibility
OptionChainData = OptionChain
MarketSessionData = MarketStatusInfo
OptionData = OptionData  # self-alias for safety
TradingSession = TradingWindow
