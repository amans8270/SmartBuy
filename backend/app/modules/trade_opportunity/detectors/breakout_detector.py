"""Breakout Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class BreakoutDetector(OpportunityDetector):

    """Detects breakouts or breakdowns out of consolidation ranges or Bollinger Bands."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        ltp = market_data.get("LTP", 0.0)
        high = market_data.get("High", 0.0)
        low = market_data.get("Low", 0.0)

        if ltp == 0.0 or high == 0.0 or low == 0.0:
            return candidates

        # Check for breakout near high
        if ltp >= high * 0.999:
            candidates.append({
                "instrument": symbol,
                "strategy": "Breakout Candidate",
                "reason": f"LTP ({ltp}) is breaking out near high ({high})",
                "volatility_score": 85.0,
                "volume_score": 80.0,
            })
            logger.info("breakout_candidate_detected", symbol=symbol, ltp=ltp)
        # Check for breakdown near low
        elif ltp <= low * 1.001:
            candidates.append({
                "instrument": symbol,
                "strategy": "Breakdown Candidate",
                "reason": f"LTP ({ltp}) is breaking down near low ({low})",
                "volatility_score": 85.0,
                "volume_score": 80.0,
            })
            logger.info("breakdown_candidate_detected", symbol=symbol, ltp=ltp)

        return candidates
