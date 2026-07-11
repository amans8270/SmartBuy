"""VWAP Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class VWAPDetector(OpportunityDetector):

    """Detects price reversion or bounce interactions with the VWAP level."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        ltp = market_data.get("LTP", 0.0)
        vwap = market_data.get("VWAP", 0.0)

        if ltp == 0.0 or vwap == 0.0:
            return candidates

        # Check if price is within 0.1% of VWAP
        diff_pct = abs(ltp - vwap) / vwap
        if diff_pct <= 0.001:
            candidates.append({
                "instrument": symbol,
                "strategy": "VWAP Bounce",
                "reason": f"LTP ({ltp}) is within 0.1% of VWAP ({vwap})",
                "volatility_score": 50.0,
                "volume_score": 75.0,
            })
            logger.info("vwap_bounce_detected", symbol=symbol, diff_pct=diff_pct)

        return candidates
