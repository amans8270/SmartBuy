"""Options chain analyzer service."""

from typing import Any

from backend.app.modules.research.domain.entities import OptionsResult
from backend.app.modules.research.services.analyzers.base import BaseAnalyzer


class OptionsChainAnalyzer(BaseAnalyzer):
    """Analyzes option chain put/call ratios and OI distributions."""

    async def analyze(self, data: dict[str, Any]) -> OptionsResult:
        """Analyze option chain metrics."""
        put_oi = float(data.get("put_oi") or 0.0)
        call_oi = float(data.get("call_oi") or 0.0)
        max_pain = float(data.get("max_pain") or 0.0)

        pcr = float(data.get("pcr") or data.get("put_call_ratio") or 1.0)
        if call_oi > 0 and "pcr" not in data and "put_call_ratio" not in data:
            pcr = put_oi / call_oi

        calls_strikes = data.get("calls_strikes", {})
        puts_strikes = data.get("puts_strikes", {})

        resistance = 0.0
        support = 0.0
        if calls_strikes:
            try:
                resistance = float(max(calls_strikes, key=lambda k: float(calls_strikes[k])))
            except ValueError:
                pass
        if puts_strikes:
            try:
                support = float(max(puts_strikes, key=lambda k: float(puts_strikes[k])))
            except ValueError:
                pass

        # Allow override from top level
        resistance = float(data.get("nearest_resistance", data.get("highest_call_oi_strike", resistance)))
        support = float(data.get("nearest_support", data.get("highest_put_oi_strike", support)))

        oi_concentration_side = "calls" if call_oi > put_oi else "puts"

        return OptionsResult(
            pcr_value=pcr,
            max_pain=max_pain,
            oi_concentration=oi_concentration_side,
        )
