"""Consensus Engine for Market Regime Engine."""

from typing import Dict
from backend.app.modules.market_regime.domain.enums import MarketRegime, VolatilityLevel
from backend.app.modules.market_regime.domain.entities import ClassifierResult, SessionInfo
from backend.app.modules.market_regime.domain.exceptions import ConsensusException


class ConsensusEngine:
    """Merges all classifier outputs and resolves the final single active market regime."""

    def resolve(
        self,
        trend: ClassifierResult,
        volatility: ClassifierResult,
        structure: ClassifierResult,
        session_info: SessionInfo,
        session_regime: MarketRegime | None,
    ) -> MarketRegime:
        """Resolve the primary regime using priority rules: session > volatility > structure > trend."""
        try:
            # 1. Session-level overrides (highest priority: EXPIRY_DAY, LUNCH_SESSION, CLOSING_SESSION)
            if session_regime in [MarketRegime.EXPIRY_DAY, MarketRegime.LUNCH_SESSION, MarketRegime.CLOSING_SESSION]:
                return session_regime

            # 2. Extreme Volatility Overrides
            vol_level = volatility.signals.get("level", VolatilityLevel.NORMAL)
            if vol_level == VolatilityLevel.VERY_HIGH:
                return MarketRegime.HIGH_VOLATILITY

            # 3. Microstructure Breakout/Breakdown overrides
            if structure.predicted_regime in [MarketRegime.BREAKOUT, MarketRegime.BREAKDOWN]:
                # Confirm with volatility or volume trend if needed, but structure takes priority here
                return structure.predicted_regime

            # 4. Low Volatility Override
            if vol_level == VolatilityLevel.VERY_LOW:
                return MarketRegime.LOW_VOLATILITY

            # 5. Trend-level classification (default priority)
            if trend.predicted_regime in [MarketRegime.TRENDING_BULLISH, MarketRegime.TRENDING_BEARISH]:
                return trend.predicted_regime

            # 6. Fallback
            if structure.predicted_regime == MarketRegime.REVERSAL:
                return MarketRegime.REVERSAL

            # Standard range-bound default
            return MarketRegime.RANGE_BOUND

        except Exception as exc:
            raise ConsensusException(f"ConsensusEngine failed to resolve regime: {exc}") from exc
