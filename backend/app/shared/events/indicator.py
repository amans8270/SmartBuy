"""Technical indicator events (SB-EVT-001)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.shared.events.domain_event import DomainEvent


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class EMAUpdatedPayload(BaseModel):
    """Payload for EMAUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    period: int
    ema_value: float
    timestamp: str


class RSIUpdatedPayload(BaseModel):
    """Payload for RSIUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    period: int
    rsi_value: float
    timestamp: str


class MACDUpdatedPayload(BaseModel):
    """Payload for MACDUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    macd_line: float
    signal_line: float
    histogram: float
    timestamp: str


class ATRUpdatedPayload(BaseModel):
    """Payload for ATRUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    period: int
    atr_value: float
    timestamp: str


class SuperTrendUpdatedPayload(BaseModel):
    """Payload for SuperTrendUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    period: int
    multiplier: float
    trend_direction: str
    super_trend_value: float
    timestamp: str


class IndicatorsCalculatedPayload(BaseModel):
    """Payload for IndicatorsCalculated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    indicators: list[str]
    timestamp: str
    indicator_set: dict[str, float] = Field(default_factory=dict)
    regime: str = ""
    previous_indicators: dict[str, float] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Event classes
# ---------------------------------------------------------------------------

_SOURCE_MODULE = "indicator"


class EMAUpdated(DomainEvent):
    """Emitted when an EMA value is updated."""

    symbol: str
    period: int
    ema_value: float
    timestamp: str

    event_name: str = Field(default="EMAUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = EMAUpdatedPayload(
            **{k: values[k] for k in EMAUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class RSIUpdated(DomainEvent):
    """Emitted when an RSI value is updated."""

    symbol: str
    period: int
    rsi_value: float
    timestamp: str

    event_name: str = Field(default="RSIUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = RSIUpdatedPayload(
            **{k: values[k] for k in RSIUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class MACDUpdated(DomainEvent):
    """Emitted when MACD components are updated."""

    symbol: str
    macd_line: float
    signal_line: float
    histogram: float
    timestamp: str

    event_name: str = Field(default="MACDUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = MACDUpdatedPayload(
            **{k: values[k] for k in MACDUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class ATRUpdated(DomainEvent):
    """Emitted when an ATR value is updated."""

    symbol: str
    period: int
    atr_value: float
    timestamp: str

    event_name: str = Field(default="ATRUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = ATRUpdatedPayload(
            **{k: values[k] for k in ATRUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class SuperTrendUpdated(DomainEvent):
    """Emitted when a SuperTrend signal is updated."""

    symbol: str
    period: int
    multiplier: float
    trend_direction: str
    super_trend_value: float
    timestamp: str

    event_name: str = Field(default="SuperTrendUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = SuperTrendUpdatedPayload(
            **{k: values[k] for k in SuperTrendUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class IndicatorsCalculated(DomainEvent):
    """Emitted when a batch of indicators has been calculated for a symbol."""

    symbol: str
    indicators: list[str]
    timestamp: str
    indicator_set: dict[str, float] = Field(default_factory=dict)
    regime: str = ""
    previous_indicators: dict[str, float] = Field(default_factory=dict)

    event_name: str = Field(default="IndicatorsCalculated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = IndicatorsCalculatedPayload(
            **{k: values[k] for k in IndicatorsCalculatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class GreeksCalculatedPayload(BaseModel):
    """Payload for GreeksCalculated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    greeks: list[dict[str, Any]]
    timestamp: str


class GreeksCalculated(DomainEvent):
    """Emitted when options Greeks are calculated."""

    symbol: str
    greeks: list[dict[str, Any]]
    timestamp: str

    event_name: str = Field(default="GreeksCalculated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = GreeksCalculatedPayload(
            **{k: values[k] for k in GreeksCalculatedPayload.model_fields if k in values},
        ).model_dump()
        return values


class MarketQualityUpdatedPayload(BaseModel):
    """Payload for MarketQualityUpdated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    trend_strength: float
    momentum_strength: float
    volatility_score: float
    liquidity_score: float
    participation_score: float
    market_quality_score: float
    timestamp: str


class MarketQualityUpdated(DomainEvent):
    """Emitted when Market Quality metrics are updated."""

    symbol: str
    timeframe: str
    trend_strength: float
    momentum_strength: float
    volatility_score: float
    liquidity_score: float
    participation_score: float
    market_quality_score: float
    timestamp: str

    event_name: str = Field(default="MarketQualityUpdated")
    source_module: str = Field(default=_SOURCE_MODULE)

    @model_validator(mode="before")
    @classmethod
    def _build_payload(cls, values: dict[str, Any]) -> dict[str, Any]:
        values["payload"] = MarketQualityUpdatedPayload(
            **{k: values[k] for k in MarketQualityUpdatedPayload.model_fields if k in values},
        ).model_dump()
        return values

