"""Market data domain entities."""

from datetime import UTC, date, datetime, time
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.modules.market_data.domain.enums import MarketStatus, TradingSessionType


class Tick(BaseModel):
    """Normalized live market tick."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    symbol: str = Field(min_length=1, max_length=32)
    price: float = Field(gt=0)
    volume: int = Field(ge=0)
    timestamp: datetime
    oi: int | None = Field(default=None, ge=0)
    bid: float | None = Field(default=None, gt=0)
    ask: float | None = Field(default=None, gt=0)

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        """Normalize symbols to uppercase."""

        return value.upper()

    @field_validator("timestamp")
    @classmethod
    def ensure_utc_timestamp(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps and store as UTC."""

        return _to_utc(value, "timestamp")


class Candle(BaseModel):
    """OHLCV candle."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    symbol: str = Field(min_length=1, max_length=32)
    timeframe: str = Field(min_length=1, max_length=8)
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: int = Field(ge=0)
    timestamp: datetime
    oi: int | None = Field(default=None, ge=0)

    @field_validator("symbol", "timeframe")
    @classmethod
    def normalize_symbol_timeframe(cls, value: str) -> str:
        """Normalize compact market identifiers."""

        return value.upper()

    @field_validator("timestamp")
    @classmethod
    def ensure_utc_timestamp(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps and store as UTC."""

        return _to_utc(value, "timestamp")

    @model_validator(mode="after")
    def validate_ohlc(self) -> Self:
        """Ensure OHLC values are internally consistent."""

        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("Candle high/low must contain open and close")
        return self


class OptionData(BaseModel):
    """Option strike data."""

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


class OptionChainData(BaseModel):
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
    metadata: dict[str, str | float | int | bool] = Field(default_factory=dict)

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        """Normalize symbol."""

        return value.upper()

    @field_validator("snapshot_timestamp")
    @classmethod
    def ensure_utc_timestamp(cls, value: datetime) -> datetime:
        """Require timezone-aware timestamps and store as UTC."""

        return _to_utc(value, "snapshot_timestamp")


class TradingSession(BaseModel):
    """Trading session window."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    session_type: TradingSessionType
    start_time: time
    end_time: time


class MarketSessionData(BaseModel):
    """Stored market session state."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    session_date: date
    status: MarketStatus
    open_time: datetime | None = None
    close_time: datetime | None = None

    @field_validator("open_time", "close_time")
    @classmethod
    def ensure_optional_utc(cls, value: datetime | None) -> datetime | None:
        """Require timezone-aware datetimes when present."""

        return _to_utc(value, "session time") if value is not None else None


def _to_utc(value: datetime, field_name: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value.astimezone(UTC)
