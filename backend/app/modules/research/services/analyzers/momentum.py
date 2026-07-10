"""Momentum analyzer service."""

from typing import Any

from backend.app.modules.research.domain.entities import MomentumResult
from backend.app.modules.research.services.analyzers.base import BaseAnalyzer


class MomentumAnalyzer(BaseAnalyzer):
    """Analyzes RSI and MACD to gauge market momentum."""

    async def analyze(self, data: dict[str, Any]) -> MomentumResult:
        """Analyze momentum.

        Expected indicators in data: 'RSI' (or 'RSI_14') and MACD.
        """
        rsi = float(data.get("RSI", data.get("RSI_14", 50.0)))

        macd_hist = 0.0
        macd_val = data.get("MACD")
        if macd_val is not None:
            if isinstance(macd_val, dict):
                macd_hist = float(macd_val.get("metadata", {}).get("histogram", 0.0))
            elif hasattr(macd_val, "metadata"):
                macd_hist = float(macd_val.metadata.get("histogram", 0.0))
            else:
                try:
                    macd_hist = float(macd_val)
                except (ValueError, TypeError):
                    pass
        else:
            macd_hist = float(data.get("MACD_histogram", data.get("MACD_hist", 0.0)))

        if rsi > 80:
            overbought_oversold = "OVERBOUGHT"
        elif rsi < 20:
            overbought_oversold = "OVERSOLD"
        else:
            overbought_oversold = "NORMAL"

        return MomentumResult(
            rsi_value=rsi,
            macd_signal=macd_hist,
            overbought_oversold=overbought_oversold,
        )
