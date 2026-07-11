"""Regime Confidence Engine."""

from backend.app.modules.market_regime.domain.entities import ClassifierResult
from backend.app.modules.market_regime.domain.exceptions import ConsensusException


class ConfidenceEngine:
    """Calculates overall regime classification confidence using weighted contributor scores."""

    def compute(
        self,
        trend: ClassifierResult,
        volatility: ClassifierResult,
        liquidity: ClassifierResult,
        structure: ClassifierResult,
        option_flow: ClassifierResult,
    ) -> float:
        """Calculate weighted confidence from all active classifiers."""
        try:
            # Extract confidence scores (0-100)
            c_trend = trend.confidence
            c_struct = structure.confidence
            c_vol = volatility.confidence
            c_opt = option_flow.confidence
            c_liq = liquidity.confidence

            # Weights: Trend 30%, Structure 25%, Volatility 20%, Option Flow 15%, Liquidity 10%
            weighted_score = (
                (c_trend * 0.30) +
                (c_struct * 0.25) +
                (c_vol * 0.20) +
                (c_opt * 0.15) +
                (c_liq * 0.10)
            )

            return float(min(100.0, max(0.0, weighted_score)))

        except Exception as exc:
            raise ConsensusException(f"ConfidenceEngine calculation failed: {exc}") from exc
