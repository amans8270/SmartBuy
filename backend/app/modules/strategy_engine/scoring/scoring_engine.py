"""Scoring Engine for strategy match matrix."""

from typing import List
from backend.app.modules.strategy_engine.domain.entities import Strategy


class ScoringEngine:
    """Computes a match score (0-100) for a strategy using trend, liquidity, volatility, quality, and option flow metrics."""

    def compute(
        self,
        strategy: Strategy,
        current_regime: str,
        trend_strength: str,
        trend_strength_score: float,
        volatility_level: str,
        liquidity_grade: str,
        liquidity_score: float,
        option_flow_bias: str,
        market_quality_score: float,
        regime_confidence: float,
    ) -> float:
        """Calculate weighted score from 0 to 100 representing how well the strategy fits current market conditions."""
        # 1. Regime Match (25%)
        regime_score = 0.0
        if strategy.supported_market_regimes:
            if current_regime.upper() in [r.upper() for r in strategy.supported_market_regimes]:
                regime_score = 25.0
            else:
                regime_score = 10.0
        else:
            regime_score = 25.0

        # 2. Trend alignment (20%)
        # Convert trend_strength_score (0-100) to contribution
        trend_contribution = float(trend_strength_score * 0.20)

        # 3. Liquidity (20%)
        liquidity_contribution = float(liquidity_score * 0.20)

        # 4. Volatility alignment (15%)
        vol_contribution = 10.0
        vol_upper = volatility_level.upper()
        if vol_upper in ["NORMAL"]:
            vol_contribution = 15.0
        elif vol_upper in ["LOW", "HIGH"]:
            vol_contribution = 12.0
        elif vol_upper in ["VERY_LOW", "VERY_HIGH"]:
            vol_contribution = 7.0

        # 5. Market Quality (10%)
        quality_contribution = float(market_quality_score * 0.10)

        # 6. Option Activity (10%)
        option_contribution = 5.0
        opt_upper = option_flow_bias.upper()
        if opt_upper in ["LONG_BUILDUP", "AGGRESSIVE_PUT_WRITING"]:
            # Bullish option flow matches bullish strategies
            option_contribution = 10.0
        elif opt_upper in ["SHORT_BUILDUP", "AGGRESSIVE_CALL_WRITING"]:
            # Bearish option flow matches bearish strategies
            option_contribution = 10.0
        elif opt_upper in ["NEUTRAL"]:
            option_contribution = 8.0

        total_score = (
            regime_score +
            trend_contribution +
            liquidity_contribution +
            vol_contribution +
            quality_contribution +
            option_contribution
        )

        return float(min(100.0, max(0.0, total_score)))
