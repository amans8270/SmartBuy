"""Volatility Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class VolatilityDetector(OpportunityDetector):

    """Detects volatility squeezes or expansion breakouts."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        atr_ratio = market_data.get("ATR_ratio", 1.0)

        # Check for volatility expansion breakouts
        if atr_ratio >= 1.8:
            candidates.append({
                "instrument": symbol,
                "strategy": "IV Expansion",
                "reason": f"Volatility expansion breakout with ATR Ratio ({atr_ratio:.2f}) >= 1.8",
                "volatility_score": 95.0,
                "volume_score": 80.0,
            })
            logger.info("volatility_expansion_detected", symbol=symbol, atr_ratio=atr_ratio)

        return candidates
