"""Historical Probability Engine."""

from typing import Dict, List, Any
import structlog

logger = structlog.get_logger(__name__)


class HistoricalProbabilityEngine:
    """Estimates trade setup win probability and expected reward-to-risk ratio based on historical regimes."""

    def estimate_probability(
        self,
        strategy: str,
        market_regime: str,
        volatility_level: float,
        historical_setups: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Query similar setups and return win probability and expected R:R."""
        # 1. Gather historical stats if setups are provided
        matching_wins = 0
        total_matches = 0

        for setup in historical_setups:
            if (
                setup.get("strategy") == strategy and
                setup.get("market_regime") == market_regime
            ):
                total_matches += 1
                if setup.get("is_winning_trade", False):
                    matching_wins += 1

        # 2. Fallback to calibrated strategy/regime matrix if no historical logs match
        if total_matches > 0:
            win_probability = matching_wins / total_matches
            expected_rr = sum(s.get("rr_ratio", 2.0) for s in historical_setups) / len(historical_setups)
        else:
            # Baseline matrices based on regime strength
            strategy_clean = strategy.lower().replace(" ", "")
            regime_clean = market_regime.lower()

            if "vwap" in strategy_clean:
                win_probability = 0.72 if "bullish" in regime_clean else 0.60
                expected_rr = 2.2
            elif "sweep" in strategy_clean or "liquidity" in strategy_clean:
                win_probability = 0.78 if "bullish" in regime_clean else 0.65
                expected_rr = 2.8
            elif "expiry" in strategy_clean:
                win_probability = 0.83 if "bullish" in regime_clean else 0.55
                expected_rr = 2.4
            else:
                win_probability = 0.65
                expected_rr = 2.0

        # Adjust for volatility decay
        if volatility_level > 80.0:
            win_probability *= 0.90  # High volatility discount
            expected_rr *= 1.1      # Higher target skew

        win_probability = max(0.1, min(0.99, win_probability))
        expected_rr = max(0.5, expected_rr)

        logger.info(
            "historical_probability_estimated",
            strategy=strategy,
            win_probability=win_probability,
            expected_rr=expected_rr,
        )

        return {
            "win_probability": round(win_probability, 2),
            "expected_rr": round(expected_rr, 2),
        }
