"""EMA Pullback Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class EMAPullbackDetector(OpportunityDetector):

    """Detects price pullbacks to key EMA levels during strong trends."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        ltp = market_data.get("LTP", 0.0)
        ema_20 = market_data.get("EMA_20", 0.0)

        if ltp == 0.0 or ema_20 == 0.0:
            return candidates

        # Check if price pulled back to 20 EMA
        diff_pct = abs(ltp - ema_20) / ema_20
        if diff_pct <= 0.0015:
            candidates.append({
                "instrument": symbol,
                "strategy": "EMA Pullback",
                "reason": f"LTP ({ltp}) pulled back to EMA 20 ({ema_20})",
                "volatility_score": 60.0,
                "volume_score": 65.0,
            })
            logger.info("ema_pullback_detected", symbol=symbol, diff_pct=diff_pct)

        return candidates
