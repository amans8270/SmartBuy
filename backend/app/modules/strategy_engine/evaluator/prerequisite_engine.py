"""Prerequisite Engine for checking baseline strategy requirements."""

from typing import List, Tuple
from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.domain.enums import StrategyStatus, TradingSession
from backend.app.modules.strategy_engine.filters.session_filter import SessionFilter
from backend.app.modules.strategy_engine.filters.market_filter import MarketFilter
from backend.app.modules.strategy_engine.filters.confidence_filter import ConfidenceFilter
from backend.app.modules.strategy_engine.domain.exceptions import EligibilityException


class PrerequisiteEngine:
    """Orchestrates session, market, and confidence threshold validations to determine baseline eligibility."""

    def __init__(self) -> None:
        self._session_filter = SessionFilter()
        self._market_filter = MarketFilter()
        self._confidence_filter = ConfidenceFilter()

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
    ) -> Tuple[bool, List[str]]:
        """Run all prerequisite checks. Returns (eligible, reasons_list)."""
        reasons = []

        # 1. Strategy operational state check
        if strategy.status != StrategyStatus.ENABLED:
            return False, [f"Strategy is not enabled (status: {strategy.status})"]

        # 2. Supported Instruments check
        if strategy.supported_instruments and symbol.upper() not in [inst.upper() for inst in strategy.supported_instruments]:
            return False, [f"Instrument {symbol} not supported by strategy (supported: {strategy.supported_instruments})"]

        # 3. Supported Timeframes check
        if strategy.supported_timeframes and timeframe.upper() not in [tf.upper() for tf in strategy.supported_timeframes]:
            return False, [f"Timeframe {timeframe} not supported by strategy (supported: {strategy.supported_timeframes})"]

        # 4. Session Filter check
        session_ok, session_msg = self._session_filter.is_eligible(strategy, current_session, is_expiry_day)
        if not session_ok:
            return False, [session_msg]
        reasons.append(session_msg)

        # 5. Market Filter check
        market_ok, market_msg = self._market_filter.is_eligible(
            strategy, current_regime, trend_strength, volatility_level, liquidity_grade, option_flow_bias
        )
        if not market_ok:
            return False, [market_msg]
        reasons.append(market_msg)

        # 6. Confidence Filter check
        conf_ok, conf_msg = self._confidence_filter.is_eligible(
            strategy, market_quality_score, regime_confidence, liquidity_score, trend_strength_score
        )
        if not conf_ok:
            return False, [conf_msg]
        reasons.append(conf_msg)

        return True, reasons
