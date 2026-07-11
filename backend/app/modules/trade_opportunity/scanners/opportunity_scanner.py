"""Opportunity Scanner."""

from typing import List, Dict, Any
import structlog

from backend.app.modules.trade_opportunity.detectors.vwap_detector import VWAPDetector
from backend.app.modules.trade_opportunity.detectors.breakout_detector import BreakoutDetector
from backend.app.modules.trade_opportunity.detectors.pullback_detector import EMAPullbackDetector
from backend.app.modules.trade_opportunity.detectors.volume_detector import VolumeSpikeDetector
from backend.app.modules.trade_opportunity.detectors.oi_detector import OIDetector
from backend.app.modules.trade_opportunity.detectors.liquidity_detector import LiquidityDetector
from backend.app.modules.trade_opportunity.detectors.trend_detector import TrendDetector
from backend.app.modules.trade_opportunity.detectors.volatility_detector import VolatilityDetector

logger = structlog.get_logger(__name__)


class OpportunityScanner:
    """Orchestrates 8 independent technical detectors to discover candidate trade setups."""

    def __init__(self) -> None:
        self._detectors = [
            VWAPDetector(),
            BreakoutDetector(),
            EMAPullbackDetector(),
            VolumeSpikeDetector(),
            OIDetector(),
            LiquidityDetector(),
            TrendDetector(),
            VolatilityDetector(),
        ]

    def scan(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        """Run all independent detectors and aggregate discovered candidates."""
        candidates = []
        symbol_upper = symbol.upper()
        if symbol_upper not in ["NIFTY", "BANKNIFTY", "SENSEX"]:
            logger.debug("opportunity_scanner_skipped_unsupported_instrument", symbol=symbol)
            return candidates

        for detector in self._detectors:
            try:
                results = detector.detect(symbol, market_data)
                candidates.extend(results)
            except Exception as exc:
                logger.error(
                    "opportunity_detector_execution_failed",
                    detector=detector.__class__.__name__,
                    symbol=symbol,
                    error=str(exc)
                )

        return candidates
