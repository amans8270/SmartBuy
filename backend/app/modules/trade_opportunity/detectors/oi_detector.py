"""Option OI Shift Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class OIDetector(OpportunityDetector):

    """Detects institutional option writing shifts via PCR and OI changes."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        pcr = market_data.get("PCR", 1.0)
        pcr_prev = market_data.get("PCR_prev", 1.0)

        # Check if PCR shifted significantly
        shift = abs(pcr - pcr_prev)
        if shift >= 0.15:
            candidates.append({
                "instrument": symbol,
                "strategy": "OI Shift",
                "reason": f"PCR shifted significantly from {pcr_prev:.2f} to {pcr:.2f}",
                "volatility_score": 60.0,
                "volume_score": 85.0,
            })
            logger.info("oi_shift_detected", symbol=symbol, shift=shift)

        return candidates
