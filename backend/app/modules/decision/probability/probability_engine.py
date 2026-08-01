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

        # 2. Empirical estimate wins; otherwise fall back to an honestly-flagged
        # neutral prior. (The previous "calibrated matrix" claimed 72–83% win
        # rates with no backing data — dangerous fiction downstream.)
        ungrounded_prior = total_matches == 0
        if total_matches > 0:
            win_probability = matching_wins / total_matches
            expected_rr = sum(s.get("rr_ratio", 2.0) for s in historical_setups) / len(historical_setups)
        else:
            # Neutral prior: we simply do not know. 0.50 break-even and the
            # minimum viable R:R — NOT presented as empirical evidence.
            win_probability = 0.50
            expected_rr = 1.5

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
            ungrounded_prior=ungrounded_prior,
        )

        return {
            "win_probability": round(win_probability, 2),
            "expected_rr": round(expected_rr, 2),
            "ungrounded_prior": ungrounded_prior,
        }
