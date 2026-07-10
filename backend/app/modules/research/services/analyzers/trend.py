"""Trend analyzer service."""

from typing import Any

from backend.app.modules.research.domain.entities import TrendResult
from backend.app.modules.research.services.analyzers.base import BaseAnalyzer


class TrendAnalyzer(BaseAnalyzer):
    """Analyzes moving average alignments to determine macro trend."""

    async def analyze(self, data: dict[str, Any]) -> TrendResult:
        """Analyze EMA trends.

        Expected indicators in data: 'EMA_9', 'EMA_20', 'EMA_50'.
        """
        ema_9 = float(data.get("EMA_9", 0.0))
        ema_20 = float(data.get("EMA_20", 0.0))
        ema_50 = float(data.get("EMA_50", 0.0))

        if ema_9 > ema_20 > ema_50:
            direction = "BULLISH"
            ema_alignment = "bullish"
        elif ema_9 < ema_20 < ema_50:
            direction = "BEARISH"
            ema_alignment = "bearish"
        else:
            direction = "NEUTRAL"
            ema_alignment = "mixed"

        if ema_50 > 0:
            spread_pct = (abs(ema_9 - ema_50) / ema_50) * 100
            # Normalize spread: e.g. a 2% spread is very strong trend
            strength = round(min(100.0, spread_pct * 25.0), 2)
        else:
            strength = 0.0

        return TrendResult(
            direction=direction,
            strength=strength,
            ema_alignment=ema_alignment,
        )
