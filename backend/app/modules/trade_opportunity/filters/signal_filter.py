"""Signal Filter for Trade Opportunity eligibility."""

from typing import List, Tuple
import structlog

logger = structlog.get_logger(__name__)


class SignalFilter:
    """Filters out opportunities that fail baseline strategy eligibility, liquidity, or market quality metrics."""

    def is_eligible(
        self,
        strategy_name: str,
        eligible_strategies: List[str],
        market_quality_score: float,
        liquidity_score: float,
        session: str,
        regime_confidence: float,
    ) -> Tuple[bool, str]:
        """Verify the candidate opportunity meets all active safety and session thresholds."""
        # 1. Strategy Eligibility
        if strategy_name not in eligible_strategies:
            # VWAP Bounce is mapped to "VWAP Bounce" etc
            matched = False
            for s in eligible_strategies:
                if strategy_name.lower().replace(" ", "") in s.lower().replace(" ", "") or s.lower().replace(" ", "") in strategy_name.lower().replace(" ", ""):
                    matched = True
                    break
            if not matched:
                return False, f"Strategy '{strategy_name}' is not currently eligible"

        # 2. Market Quality Score
        if market_quality_score < 45.0:
            return False, f"Market Quality ({market_quality_score:.1f}) is below minimum threshold (45.0)"

        # 3. Liquidity Score
        if liquidity_score < 40.0 and strategy_name != "Liquidity Sweep":
            return False, f"Liquidity Score ({liquidity_score:.1f}) is insufficient for strategy"

        # 4. Session Restriction
        if session.upper() in ["POST_MARKET"]:
            return False, f"Trading session '{session}' is not supported for opportunity execution"

        # 5. Confidence
        if regime_confidence < 50.0:
            return False, f"Regime Confidence ({regime_confidence:.1f}) is below safe execution limit"

        return True, "Baseline filters passed"
