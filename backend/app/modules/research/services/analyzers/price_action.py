"""Price action analyzer service."""

from typing import Any

from backend.app.modules.research.domain.entities import PriceActionResult
from backend.app.modules.research.services.analyzers.base import BaseAnalyzer


class PriceActionAnalyzer(BaseAnalyzer):
    """Analyzes recent structural highs and lows to map price action structures."""

    async def analyze(self, data: dict[str, Any]) -> PriceActionResult:
        """Analyze price action structures."""
        current_price = float(data.get("current_price", data.get("ltp", 0.0)))
        prev_day_high = float(data.get("prev_day_high", 0.0))
        prev_day_low = float(data.get("prev_day_low", 0.0))

        nearest_support = float(data.get("nearest_support", 0.0))
        nearest_resistance = float(data.get("nearest_resistance", 0.0))

        if current_price > prev_day_high and prev_day_high > 0:
            structure = "BULLISH"
        elif current_price < prev_day_low and prev_day_low > 0:
            structure = "BEARISH"
        else:
            structure = "NEUTRAL"

        return PriceActionResult(
            structure=structure,
            nearest_support=nearest_support,
            nearest_resistance=nearest_resistance,
        )
