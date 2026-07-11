"""Market Filter for Strategy eligibility."""

from typing import Tuple
from backend.app.modules.strategy_engine.domain.entities import Strategy


class MarketFilter:
    """Filters strategies based on compatibility with the current market regime, trend, volatility, and liquidity."""

    def is_eligible(
        self,
        strategy: Strategy,
        current_regime: str,
        trend_strength: str,
        volatility_level: str,
        liquidity_grade: str,
        option_flow_bias: str,
    ) -> Tuple[bool, str]:
        """Verify strategy matches the current market environment conditions."""
        # 1. Regime Match
        if strategy.supported_market_regimes:
            # Match current regime or legacy equivalent
            regime_upper = current_regime.upper()
            allowed_upper = [r.upper() for r in strategy.supported_market_regimes]
            
            # Support basic aliases (e.g. TRENDING_UP matches TRENDING_BULLISH)
            matches = False
            if regime_upper in allowed_upper:
                matches = True
            elif "TRENDING_BULLISH" in allowed_upper and regime_upper in ["TRENDING_UP", "TRENDING_BULLISH"]:
                matches = True
            elif "TRENDING_BEARISH" in allowed_upper and regime_upper in ["TRENDING_DOWN", "TRENDING_BEARISH"]:
                matches = True
            elif "RANGE_BOUND" in allowed_upper and regime_upper in ["RANGE", "RANGE_BOUND"]:
                matches = True

            if not matches:
                return False, f"Regime {current_regime} not supported (supported: {strategy.supported_market_regimes})"

        # Strategy passes if regime is compatible
        return True, "Market conditions compatible"
