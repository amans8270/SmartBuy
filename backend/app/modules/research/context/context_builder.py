"""Context Builder."""

from typing import Dict, Any
import structlog

logger = structlog.get_logger(__name__)


class ContextBuilder:
    """Compiles market data feeds, indicators, and active regime metrics into a unified context payload."""

    def build_context(
        self,
        instrument: str,
        option: str,
        strategy: str,
        market_regime: str,
        market_snapshot: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Flatten and enrich candidate opportunity variables for agent consumption."""
        context = {
            "instrument": instrument,
            "option": option,
            "strategy": strategy,
            "market_regime": market_regime,
            "timestamp": market_snapshot.get("timestamp", ""),
            "LTP": market_snapshot.get("LTP", 0.0),
            "VWAP": market_snapshot.get("VWAP", 0.0),
            "RSI_14": market_snapshot.get("RSI_14", 50.0),
            "ADX": market_snapshot.get("ADX", 20.0),
            "ATR_ratio": market_snapshot.get("ATR_ratio", 1.0),
            "PCR": market_snapshot.get("PCR", 1.0),
            "Volume": market_snapshot.get("Volume", 0.0),
            "LiquidityScore": market_snapshot.get("LiquidityScore", 70.0),
        }
        
        # Merge extra snapshot details if any
        for key, value in market_snapshot.items():
            if key not in context:
                context[key] = value

        logger.debug("opportunity_context_compiled", instrument=instrument, strategy=strategy)
        return context
