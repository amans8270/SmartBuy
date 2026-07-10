"""Probability engine service."""

from backend.app.modules.research.domain.entities import ResearchReport


class ProbabilityEngine:
    """Calculates trade setup probability score based on research results."""

    def calculate_probability(
        self,
        report: ResearchReport,
        action: str,
        option_type: str,
    ) -> float:
        """Calculate probability score."""
        score = 50.0

        trend_dir = report.trend_analysis.direction
        mom_over = report.momentum_analysis.overbought_oversold

        if action == "BUY":
            # Direct trend matching
            if trend_dir == "BULLISH" and option_type == "CE":
                score += 20.0
            elif trend_dir == "BEARISH" and option_type == "PE":
                score += 20.0

            # Momentum headwinds
            if mom_over == "OVERBOUGHT":
                score -= 15.0

        # Clamp between 10 and 95
        return max(10.0, min(95.0, score))
