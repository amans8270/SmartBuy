"""Explanation engine service."""

from backend.app.modules.research.domain.entities import ResearchReport


class ExplanationEngine:
    """Generates human-readable trade reasoning templates."""

    def generate_reasoning(
        self,
        report: ResearchReport,
        symbol: str,
        option_type: str,
        strike_price: float,
        stop_loss: float,
    ) -> str:
        """Generate formatted reasoning explanation string."""
        bias = report.overall_bias
        trend = report.trend_analysis
        opts = report.options_analysis

        if bias == "BULLISH":
            return (
                f"Bullish setup detected. EMA alignment is strongly bullish ({trend.ema_alignment}). "
                f"PCR at {opts.pcr_value:.2f} supports bullish sentiment. "
                f"Entering ATM {option_type} at strike {strike_price:.0f} with SL at {stop_loss:.1f}."
            )
        elif bias == "BEARISH":
            return (
                f"Bearish setup detected. EMA alignment is strongly bearish ({trend.ema_alignment}). "
                f"PCR at {opts.pcr_value:.2f} supports bearish sentiment. "
                f"Entering ATM {option_type} at strike {strike_price:.0f} with SL at {stop_loss:.1f}."
            )
        else:
            return "Neutral market state detected. Standing aside to avoid whipsaws."
