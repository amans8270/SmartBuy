"""Market data events (SB-EVT-001)."""

from __future__ import annotations
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, model_validator
from backend.app.shared.events.domain_event import DomainEvent

# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------

class TickReceivedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    price: float
    volume: int
    timestamp_ns: int


class TickProcessedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    price: float
    volume: int
    timestamp_ns: int


class TickStoredPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    price: float
    volume: int
    timestamp_ns: int
    tick_id: str


class CandleStartedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    open: float
    candle_timestamp: str


class CandleUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    candle_timestamp: str


class CandleClosedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    candle_timestamp: str


class OptionChainUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    expiry: str
    strike_count: int
    underlying_price: float
    snapshot_timestamp: str


class VWAPUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    vwap: float
    cumulative_volume: float
    cumulative_turnover: float
    period: str


class SnapshotCreatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    current_price: float
    snapshot_timestamp: str
    replay_flag: bool


class ReplayStartedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    start_timestamp: str


class ReplayFinishedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: str
    end_timestamp: str


class MarketOpenedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    market: str
    session_date: str
    open_timestamp: str


class MarketClosedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    market: str
    session_date: str
    close_timestamp: str


class TradingWindowStartedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    market: str
    session_date: str
    start_timestamp: str
    window_type: str


class TradingWindowEndedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    market: str
    session_date: str
    end_timestamp: str
    window_type: str


# Broker layer inbound events
class OptionChainReceivedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    expiry: str
    underlying_price: float
    snapshot_timestamp: str
    calls: list[dict[str, Any]]
    puts: list[dict[str, Any]]


class HistoricalDataReceivedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    symbol: str
    timeframe: str
    candles: list[dict[str, Any]]


class MarketStatusUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    status: str
    session_date: str


class InstrumentUpdatedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    token: str
    symbol: str
    expiry: str | None = None
    strike: float | None = None
    option_type: str | None = None
    lot_size: int
    exchange: str
    segment: str


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "market"


class TickReceived(DomainEvent):
    """Emitted when a live market tick is received."""
    symbol: str
    price: float
    volume: int
    timestamp_ns: int

    event_name: str = Field(default="TickReceived")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TickReceivedPayload(
            **{k: values[k] for k in TickReceivedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TickProcessed(DomainEvent):
    """Emitted when a tick has been normalized and validated."""
    symbol: str
    price: float
    volume: int
    timestamp_ns: int

    event_name: str = Field(default="TickProcessed")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TickProcessedPayload(
            **{k: values[k] for k in TickProcessedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TickStored(DomainEvent):
    """Emitted when a tick is saved to DB storage."""
    symbol: str
    price: float
    volume: int
    timestamp_ns: int
    tick_id: str

    event_name: str = Field(default="TickStored")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TickStoredPayload(
            **{k: values[k] for k in TickStoredPayload.model_fields if k in values},
        ).model_dump()
        return values


class CandleStarted(DomainEvent):
    """Emitted when a new timeframe candle begins forming."""
    symbol: str
    timeframe: str
    open: float
    candle_timestamp: str

    event_name: str = Field(default="CandleStarted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = CandleStartedPayload(
            **{k: values[k] for k in CandleStartedPayload.model_fields if k in values},
        ).model_dump()
        return values


class CandleUpdated(DomainEvent):
    """Emitted when a timeframe candle is updated by a tick."""
    symbol: str
    timeframe: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    candle_timestamp: str

    event_name: str = Field(default="CandleUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = CandleUpdatedPayload(
            **{k: values[k] for k in CandleUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class CandleClosed(DomainEvent):
    """Emitted when a timeframe candle closes."""
    symbol: str
    timeframe: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    candle_timestamp: str

    event_name: str = Field(default="CandleClosed")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = CandleClosedPayload(
            **{k: values[k] for k in CandleClosedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OptionChainUpdated(DomainEvent):
    """Emitted when a fresh option-chain snapshot arrives."""
    symbol: str
    expiry: str
    strike_count: int
    underlying_price: float
    snapshot_timestamp: str

    event_name: str = Field(default="OptionChainUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OptionChainUpdatedPayload(
            **{k: values[k] for k in OptionChainUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class VWAPUpdated(DomainEvent):
    """Emitted when a new VWAP value is computed."""
    symbol: str
    vwap: float
    cumulative_volume: float
    cumulative_turnover: float
    period: str

    event_name: str = Field(default="VWAPUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = VWAPUpdatedPayload(
            **{k: values[k] for k in VWAPUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class SnapshotCreated(DomainEvent):
    """Emitted when a unified market snapshot is compiled."""
    symbol: str
    current_price: float
    snapshot_timestamp: str
    replay_flag: bool

    event_name: str = Field(default="SnapshotCreated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = SnapshotCreatedPayload(
            **{k: values[k] for k in SnapshotCreatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ReplayStarted(DomainEvent):
    """Emitted when a historical replay starts."""
    session_id: str
    start_timestamp: str

    event_name: str = Field(default="ReplayStarted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ReplayStartedPayload(
            **{k: values[k] for k in ReplayStartedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ReplayFinished(DomainEvent):
    """Emitted when a historical replay completes."""
    session_id: str
    end_timestamp: str

    event_name: str = Field(default="ReplayFinished")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ReplayFinishedPayload(
            **{k: values[k] for k in ReplayFinishedPayload.model_fields if k in values},
        ).model_dump()
        return values


class MarketOpened(DomainEvent):
    """Emitted when a market session opens."""
    market: str
    session_date: str
    open_timestamp: str

    event_name: str = Field(default="MarketOpened")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = MarketOpenedPayload(
            **{k: values[k] for k in MarketOpenedPayload.model_fields if k in values},
        ).model_dump()
        return values


class MarketClosed(DomainEvent):
    """Emitted when a market session closes."""
    market: str
    session_date: str
    close_timestamp: str

    event_name: str = Field(default="MarketClosed")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = MarketClosedPayload(
            **{k: values[k] for k in MarketClosedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TradingWindowStarted(DomainEvent):
    """Emitted when a configured trading session window begins."""
    market: str
    session_date: str
    start_timestamp: str
    window_type: str

    event_name: str = Field(default="TradingWindowStarted")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TradingWindowStartedPayload(
            **{k: values[k] for k in TradingWindowStartedPayload.model_fields if k in values},
        ).model_dump()
        return values


class TradingWindowEnded(DomainEvent):
    """Emitted when a configured trading session window closes."""
    market: str
    session_date: str
    end_timestamp: str
    window_type: str

    event_name: str = Field(default="TradingWindowEnded")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = TradingWindowEndedPayload(
            **{k: values[k] for k in TradingWindowEndedPayload.model_fields if k in values},
        ).model_dump()
        return values


class OptionChainReceived(DomainEvent):
    """Emitted by broker when a raw option chain update is fetched."""
    symbol: str
    expiry: str
    underlying_price: float
    snapshot_timestamp: str
    calls: list[dict[str, Any]]
    puts: list[dict[str, Any]]

    event_name: str = Field(default="OptionChainReceived")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = OptionChainReceivedPayload(
            **{k: values[k] for k in OptionChainReceivedPayload.model_fields if k in values},
        ).model_dump()
        return values


class HistoricalDataReceived(DomainEvent):
    """Emitted by broker when historical candle data is loaded."""
    symbol: str
    timeframe: str
    candles: list[dict[str, Any]]

    event_name: str = Field(default="HistoricalDataReceived")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = HistoricalDataReceivedPayload(
            **{k: values[k] for k in HistoricalDataReceivedPayload.model_fields if k in values},
        ).model_dump()
        return values


class MarketStatusUpdated(DomainEvent):
    """Emitted when the broker syncs a new market status session date."""
    status: str
    session_date: str

    event_name: str = Field(default="MarketStatusUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = MarketStatusUpdatedPayload(
            **{k: values[k] for k in MarketStatusUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class InstrumentUpdated(DomainEvent):
    """Emitted when broker syncs an instrument definition."""
    token: str
    symbol: str
    expiry: str | None = None
    strike: float | None = None
    option_type: str | None = None
    lot_size: int
    exchange: str
    segment: str

    event_name: str = Field(default="InstrumentUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = InstrumentUpdatedPayload(
            **{k: values[k] for k in InstrumentUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values
