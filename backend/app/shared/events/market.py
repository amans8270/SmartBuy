"""Market data events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class TickReceivedPayload(BaseModel):
    """Payload for TickReceived."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    price: float
    volume: int
    timestamp_ns: int


class CandleClosedPayload(BaseModel):
    """Payload for CandleClosed."""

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
    """Payload for OptionChainUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    expiry: str
    strike_count: int
    underlying_price: float
    snapshot_timestamp: str


class VWAPUpdatedPayload(BaseModel):
    """Payload for VWAPUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    vwap: float
    cumulative_volume: float
    cumulative_turnover: float
    period: str


class MarketOpenedPayload(BaseModel):
    """Payload for MarketOpened."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    market: str
    session_date: str
    open_timestamp: str


class MarketClosedPayload(BaseModel):
    """Payload for MarketClosed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    market: str
    session_date: str
    close_timestamp: str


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
