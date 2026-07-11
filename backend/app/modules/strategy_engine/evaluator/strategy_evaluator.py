"""Strategy Evaluator."""

from datetime import datetime, timezone
from typing import Dict, List, Tuple
import structlog

from backend.app.modules.strategy_engine.domain.entities import Strategy, StrategyEvaluationResult
from backend.app.modules.strategy_engine.domain.enums import TradingSession
from backend.app.modules.strategy_engine.evaluator.prerequisite_engine import PrerequisiteEngine
from backend.app.modules.strategy_engine.services.condition_evaluator import ConditionEvaluator

logger = structlog.get_logger(__name__)


class StrategyEvaluator:
    """Evaluates strategy eligibility by combining prerequisite checks and technical rule execution."""

    def __init__(self) -> None:
        self._prerequisite_engine = PrerequisiteEngine()
        self._condition_evaluator = ConditionEvaluator()

    def evaluate(
        self,
        strategy: Strategy,
        symbol: str,
        timeframe: str,
        current_regime: str,
        trend_strength: str,
        trend_strength_score: float,
        volatility_level: str,
        liquidity_grade: str,
        liquidity_score: float,
        option_flow_bias: str,
        current_session: TradingSession,
        is_expiry_day: bool,
        market_quality_score: float,
        regime_confidence: float,
        market_data: Dict[str, float],
    ) -> StrategyEvaluationResult:
        """Run complete strategy evaluation including prerequisites and indicator rule matches."""
        # 1. Prerequisite Checks
        eligible, reasons = self._prerequisite_engine.evaluate(
            strategy=strategy,
            symbol=symbol,
            timeframe=timeframe,
            current_regime=current_regime,
            trend_strength=trend_strength,
            trend_strength_score=trend_strength_score,
            volatility_level=volatility_level,
            liquidity_grade=liquidity_grade,
            liquidity_score=liquidity_score,
            option_flow_bias=option_flow_bias,
            current_session=current_session,
            is_expiry_day=is_expiry_day,
            market_quality_score=market_quality_score,
            regime_confidence=regime_confidence,
        )

        # 2. Rule evaluation (if prerequisites pass and conditions exist)
        score = 0.0
        if eligible:
            if strategy.entry_conditions:
                rules_pass = self._condition_evaluator.evaluate_group(
                    strategy.entry_conditions, market_data, current_regime
                )
                if rules_pass:
                    reasons.append("Technical entry conditions satisfied")
                    score = 100.0
                else:
                    eligible = False
                    reasons.append("Technical entry conditions not met")
            else:
                reasons.append("No technical conditions defined (eligible by default)")
                score = 80.0  # Base score if eligible without custom entry rules

        return StrategyEvaluationResult(
            strategy_id=strategy.strategy_id,
            strategy_name=strategy.name,
            eligible=eligible,
            score=score,
            priority=strategy.priority,
            reasons=reasons,
            timestamp=datetime.now(timezone.utc),
        )
