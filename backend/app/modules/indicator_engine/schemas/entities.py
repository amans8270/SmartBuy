"""Domain models and schemas for the Indicator Engine."""

from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class IndicatorValue(BaseModel):
    """Immutable model representing a single calculated indicator value."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1)
    value: float
    timestamp: datetime
    symbol: str = Field(min_length=1)
    timeframe: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TrendIndicators(BaseModel):
    """Immutable model representing trend indicators calculated for a bar."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    ema_9: float | None = None
    ema_20: float | None = None
    ema_50: float | None = None
    ema_100: float | None = None
    ema_200: float | None = None
    sma_20: float | None = None
    sma_50: float | None = None
    vwap: float | None = None
    anchored_vwap: float | None = None
    supertrend: float | None = None
    supertrend_direction: int | None = None  # 1 for bullish, -1 for bearish
    ichimoku_tenkan: float | None = None
    ichimoku_kijun: float | None = None
    ichimoku_senkou_a: float | None = None
    ichimoku_senkou_b: float | None = None
    ichimoku_chikou: float | None = None


class MomentumIndicators(BaseModel):
    """Immutable model representing momentum indicators calculated for a bar."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rsi: float | None = None
    macd_line: float | None = None
    macd_signal: float | None = None
    macd_histogram: float | None = None
    roc: float | None = None
    cci: float | None = None
    stoch_rsi: float | None = None
    momentum_oscillator: float | None = None


class VolumeIndicators(BaseModel):
    """Immutable model representing volume indicators calculated for a bar."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    obv: float | None = None
    relative_volume: float | None = None
    volume_ma: float | None = None
    volume_delta: float | None = None
    accumulation_distribution: float | None = None
    money_flow_index: float | None = None


class VolatilityIndicators(BaseModel):
    """Immutable model representing volatility indicators calculated for a bar."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    atr: float | None = None
    bollinger_upper: float | None = None
    bollinger_middle: float | None = None
    bollinger_lower: float | None = None
    keltner_upper: float | None = None
    keltner_middle: float | None = None
    keltner_lower: float | None = None
    historical_volatility: float | None = None
    realized_volatility: float | None = None
    true_range: float | None = None


class OptionIndicators(BaseModel):
    """Immutable model representing option indicators at a point in time."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    expiry: date
    timestamp: datetime
    pcr: float | None = None
    oi_change: float | None = None
    max_pain: float | None = None
    call_writing: float | None = None
    put_writing: float | None = None
    iv_rank: float | None = None
    iv_percentile: float | None = None
    oi_build_up: str | None = None  # "LONG_BUILDUP", "SHORT_BUILDUP", "LONG_UNWINDING", "SHORT_COVERING"


class GreeksData(BaseModel):
    """Immutable model representing option Greeks calculated for a specific option contract."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    strike_price: float
    option_type: str  # "CALL" or "PUT"
    timestamp: datetime
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float


class LiquidityIndicators(BaseModel):
    """Immutable model representing market liquidity metrics calculated for a bar."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    bid_ask_spread: float | None = None
    depth_ratio: float | None = None
    liquidity_score: float | None = None  # 0 to 100
    slippage_estimate: float | None = None
    execution_quality_score: float | None = None  # 0 to 100


class MarketQuality(BaseModel):
    """Immutable model representing overall market quality scores scaled from 0 to 100."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    timestamp: datetime
    trend_strength: float = Field(ge=0.0, le=100.0)
    momentum_strength: float = Field(ge=0.0, le=100.0)
    volatility_score: float = Field(ge=0.0, le=100.0)
    liquidity_score: float = Field(ge=0.0, le=100.0)
    participation_score: float = Field(ge=0.0, le=100.0)
    market_quality_score: float = Field(ge=0.0, le=100.0)


class IndicatorSet(BaseModel):
    """A collection of all calculated indicators at a specific point in time."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    timeframe: str
    timestamp: datetime
    trend: TrendIndicators
    momentum: MomentumIndicators
    volume: VolumeIndicators
    volatility: VolatilityIndicators
    liquidity: LiquidityIndicators
    market_quality: MarketQuality | None = None
    indicators: dict[str, IndicatorValue] = Field(default_factory=dict)
