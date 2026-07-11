"""Volume Spike Detector."""

from typing import Dict, List, Any
from backend.app.modules.trade_opportunity.detectors.opportunity_detector import OpportunityDetector
import structlog

logger = structlog.get_logger(__name__)


class VolumeSpikeDetector(OpportunityDetector):

    """Detects institutional interest via sudden high-volume anomalies."""

    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        candidates = []
        volume = market_data.get("Volume", 0.0)
        volume_ma = market_data.get("Volume_MA", 0.0)

        if volume == 0.0 or volume_ma == 0.0:
            return candidates

        # Check if volume is 2.5x the average volume MA
        if volume >= volume_ma * 2.5:
            candidates.append({
                "instrument": symbol,
                "strategy": "Momentum Expansion",
                "reason": f"Volume spike detected: {volume} is 2.5x volume MA ({volume_ma})",
                "volatility_score": 75.0,
                "volume_score": 95.0,
            })
            logger.info("volume_spike_detected", symbol=symbol, volume=volume)

        return candidates
