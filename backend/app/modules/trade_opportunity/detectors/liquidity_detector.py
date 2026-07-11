"""Liquidity Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class LiquidityDetector(OpportunityDetector):

    """Detects liquidity sweep patterns or depth anomalies."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        liquidity_score = market_data.get("LiquidityScore", 70.0)

        # Check for liquidity sweeps on low liquidity scores
        if liquidity_score < 40.0:
            candidates.append({
                "instrument": symbol,
                "strategy": "Liquidity Sweep",
                "reason": f"Low liquidity score ({liquidity_score}) indicates possible sweep or wide spreads",
                "volatility_score": 80.0,
                "volume_score": 50.0,
            })
            logger.info("liquidity_sweep_detected", symbol=symbol, score=liquidity_score)

        return candidates
