"""Domain entities for the Market Regime Engine."""

from datetime import datetime
from typing import Any, Dict, List
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.market_data.domain.entities import Candle, OptionChain
from backend.app.modules.indicator_engine.schemas.entities import IndicatorSet, GreeksData, MarketQuality
from backend.app.modules.market_regime.domain.enums import (
    MarketRegime,
    TrendStrength,
    VolatilityLevel,
    LiquidityGrade,
    OptionFlowBias,
    TradingSession,
    MarketQualityGrade,
    RiskGrade,
    MarketStructure,
)


class TrendSignals(BaseModel):
    """Signals computed by the Trend Classifier."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    ema_aligned: bool
    adx_value: float
    vwap_position: str  # "ABOVE" | "BELOW" | "CROSSING"
    supertrend_direction: int  # 1 or -1
    trend_strength: TrendStrength


class VolatilitySignals(BaseModel):
    """Signals computed by the Volatility Classifier."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    atr_value: float
    atr_ratio: float  # atr / atr_avg
    historical_volatility: float
    bollinger_width: float
    keltner_width: float
    level: VolatilityLevel


class LiquiditySignals(BaseModel):
    """Signals computed by the Liquidity Classifier."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    bid_ask_spread: float
    depth_ratio: float
    execution_score: float
    slippage: float
    volume_participation: float
    grade: LiquidityGrade


class StructureSignals(BaseModel):
    """Signals computed by the Structure Classifier."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    high_low_pattern: str  # "HH_HL" | "LH_LL" | "NEUTRAL"
    bos_detected: bool
    choch_detected: bool
    compression_state: bool
    market_structure: MarketStructure


class OptionFlowSignals(BaseModel):
    """Signals computed by the Option Flow Classifier."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    pcr: float
    oi_change: float
    call_writing_ratio: float
    put_writing_ratio: float
    flow_bias: OptionFlowBias


class SessionInfo(BaseModel):
    """Trading session context information."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    session_type: TradingSession
    is_expiry_day: bool
    timestamp: datetime


class MarketQualityScore(BaseModel):
    """Composite market quality evaluation."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    score: float  # 0 to 100
    grade: MarketQualityGrade
    liquidity_contribution: float
    trend_contribution: float
    volatility_contribution: float
    participation_contribution: float
    options_contribution: float


class RegimeContext(BaseModel):
    """Unified context for all classifiers to evaluate regime."""
    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    timestamp: datetime
    candles: List[Candle]
    indicator_set: IndicatorSet
    option_chain: OptionChain | None = None
    greeks: List[GreeksData] = Field(default_factory=list)
    market_quality: MarketQuality | None = None


class ClassifierResult(BaseModel):
    """Vote or result returned by an individual classifier."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    predicted_regime: MarketRegime | None
    confidence: float  # 0 to 100
    signals: Dict[str, Any]


class MarketRegimeResult(BaseModel):
    """Consolidated, immutable output of the Market Regime Engine."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    regime: MarketRegime
    confidence: float = Field(ge=0.0, le=100.0)
    quality: MarketQualityGrade
    risk: RiskGrade
    recommended_strategies: List[str]
    avoid: List[str]
    timestamp: datetime
    symbol: str
    timeframe: str
    
    # Detailed sub-signals for diagnostics/replay
    trend_strength: TrendStrength
    volatility_level: VolatilityLevel
    liquidity_grade: LiquidityGrade
    market_structure: MarketStructure
    option_flow_bias: OptionFlowBias
    session_type: TradingSession
    market_quality_score: float
