"""Market Quality Classifier for Market Regime Engine."""

from backend.app.modules.market_regime.domain.enums import MarketQualityGrade
from backend.app.modules.market_regime.domain.entities import RegimeContext, MarketQualityScore
from backend.app.modules.market_regime.domain.exceptions import ClassificationException


class MarketQualityClassifier:
    """Computes a composite market quality score (0 to 100) and assigns a quality grade (A-F)."""

    def classify(self, context: RegimeContext) -> MarketQualityScore:
        """Calculate market quality based on liquidity, trend, participation, volatility, and option activity."""
        try:
            # 1. Fetch values or default fallbacks
            liq_score = 75.0
            trend_strength_val = 60.0
            participation_val = 70.0
            volatility_val = 80.0
            option_val = 65.0

            # Pull from composite market_quality if pre-calculated
            mq = context.market_quality
            if mq:
                liq_score = mq.liquidity_score
                trend_strength_val = mq.trend_strength
                participation_val = mq.participation_score
                volatility_val = mq.volatility_score
                # Rest can use default

            # If option PCR is healthy (closer to 1.0), option_val is high
            if context.option_chain:
                pcr = context.option_chain.pcr if context.option_chain.pcr is not None else 1.0
                option_val = max(0.0, 100.0 - abs(pcr - 1.0) * 100.0)

            # Compute weighted score
            liquidity_contribution = float(liq_score * 0.25)
            trend_contribution = float(trend_strength_val * 0.20)
            participation_contribution = float(participation_val * 0.20)
            volatility_contribution = float(volatility_val * 0.20)
            options_contribution = float(option_val * 0.15)

            score = float(min(100.0, max(0.0, (
                liquidity_contribution +
                trend_contribution +
                participation_contribution +
                volatility_contribution +
                options_contribution
            ))))

            # Assign grade
            if score >= 85.0:
                grade = MarketQualityGrade.A
            elif score >= 70.0:
                grade = MarketQualityGrade.B
            elif score >= 55.0:
                grade = MarketQualityGrade.C
            elif score >= 40.0:
                grade = MarketQualityGrade.D
            else:
                grade = MarketQualityGrade.F

            return MarketQualityScore(
                score=score,
                grade=grade,
                liquidity_contribution=liquidity_contribution,
                trend_contribution=trend_contribution,
                volatility_contribution=volatility_contribution,
                participation_contribution=participation_contribution,
                options_contribution=options_contribution,
            )

        except Exception as exc:
            raise ClassificationException(f"MarketQualityClassifier failed: {exc}") from exc
