"""Strategy Engine domain entities."""

from datetime import datetime
from uuid import UUID, uuid4
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.strategy_engine.domain.enums import StrategyStatus, TradingSession
from backend.app.modules.strategy_engine.domain.conditions import ConditionType


class Strategy(BaseModel):
    """Trading strategy definition containing rule conditions, thresholds, and execution priority."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    strategy_id: UUID = Field(default_factory=uuid4)
    name: str
    version: str = "1.0.0"
    description: str
    supported_instruments: List[str] = Field(default_factory=list)  # e.g., ["NIFTY", "BANKNIFTY"]
    supported_timeframes: List[str] = Field(default_factory=list)   # e.g., ["1M", "5M"]
    supported_market_regimes: List[str] = Field(default_factory=list)
    entry_conditions: List[ConditionType] = Field(default_factory=list)
    exit_conditions: List[ConditionType] = Field(default_factory=list)
    
    # Thresholds
    min_market_quality: float = 0.0
    min_confidence: float = 0.0
    min_liquidity: float = 0.0
    min_trend_strength: float = 0.0
    
    # Session limitations
    allowed_sessions: List[TradingSession] = Field(default_factory=list)
    
    risk_profile: str = "MEDIUM"
    priority: int = 10
    status: StrategyStatus = StrategyStatus.ENABLED
    enabled: bool = True
    configuration_version: int = 1



class StrategyEvaluationResult(BaseModel):
    """Immutable evaluation output indicating if a strategy is eligible and its match quality score."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    strategy_id: UUID
    strategy_name: str
    eligible: bool
    score: float = Field(ge=0.0, le=100.0)
    priority: int
    reasons: List[str] = Field(default_factory=list)
    timestamp: datetime


class StrategyRanking(BaseModel):
    """Ranked strategy representation."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    strategy: str  # Strategy name
    strategy_id: UUID
    score: float
    priority: int


class TradeOpportunity(BaseModel):
    """Candidate opportunity produced by the scanning layer (Trade Opportunity Engine)."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    opportunity_id: UUID = Field(default_factory=uuid4)
    strategy_id: UUID
    strategy_name: str
    symbol: str
    timeframe: str
    opportunity_type: str  # e.g., "VWAP Bounce Buy"
    entry_price: float
    stop_loss: float
    target: float
    confidence: float
    timestamp: datetime
