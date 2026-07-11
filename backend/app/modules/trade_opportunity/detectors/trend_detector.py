"""Trend Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class TrendDetector(OpportunityDetector):

    """Detects strong trend alignment and continuation signals."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        adx = market_data.get("ADX", 20.0)

        # Check for very strong trend indicators
        if adx >= 35.0:
            candidates.append({
                "instrument": symbol,
                "strategy": "Trend Continuation",
                "reason": f"Strong trend detected with ADX value ({adx:.1f}) >= 35.0",
                "volatility_score": 70.0,
                "volume_score": 75.0,
            })
            logger.info("trend_continuation_detected", symbol=symbol, adx=adx)

        return candidates
