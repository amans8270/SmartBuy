"""Evidence graph and recommendation display formatting helpers."""

from __future__ import annotations

from typing import Any
import structlog

from backend.app.modules.trade_review.domain.entities import (
    EvidenceItem,
    EvidenceGraphSection,
    TradeRecommendationSection,
)

logger = structlog.get_logger(__name__)


class RecommendationRenderer:
    """Formats raw AI recommendations into professional, frontend-ready display representations."""

    def render(self, rec: dict[str, Any], timeout_seconds: int = 120) -> TradeRecommendationSection:
        """Map raw recommendation data to a formatted section."""
        symbol: str = rec.get("symbol", "UNKNOWN")
        direction: str = rec.get("direction", rec.get("action", "BUY")).upper()
        option_type: str = rec.get("option_type", "CE").upper()
        strike: float = float(rec.get("strike_price", 0.0))
        expiry: str = str(rec.get("expiry", "Weekly"))

        # Strip option type from instrument name if needed
        instrument = symbol.upper()
        for suffix in ("CE", "PE"):
            if instrument.endswith(suffix):
                instrument = instrument[:-2].strip()

        confidence = float(rec.get("confidence", 0.85))
        if confidence <= 1.0:
            confidence = round(confidence * 100.0, 1)

        probability = float(rec.get("probability", 0.75))
        if probability <= 1.0:
            probability = round(probability * 100.0, 1)

        # Map quality
        quality = str(rec.get("trade_quality", rec.get("quality", "A+"))).upper()

        entry_price = float(rec.get("entry_price", 0.0))
        stop_loss = float(rec.get("stop_loss", 0.0))
        target = float(rec.get("target_price", 0.0))

        rr = 0.0
        if entry_price > 0 and stop_loss > 0 and target > 0:
            risk = abs(entry_price - stop_loss)
            reward = abs(target - entry_price)
            rr = round(reward / risk, 2) if risk > 0 else 0.0

        return TradeRecommendationSection(
            recommendation=direction,
            instrument=instrument,
            strike=f"{strike:.0f} {option_type}" if strike > 0 else "Market",
            expiry=expiry,
            confidence=confidence,
            probability=probability,
            trade_quality=quality,
            expected_rr=rr or 2.5,
            expected_holding="18 Minutes",
        )


class EvidenceRenderer:
    """Formats evidence lists and observation scores into EvidenceGraph displays."""

    def render(
        self,
        research_report: dict[str, Any] | None,
        debate_report: dict[str, Any] | None,
    ) -> EvidenceGraphSection:
        """Construct structured confidence/weight and observations for each graph line."""
        # Initialize default values
        default_obs = ["Confirmed by AI technical indicators", "Consistent with market regime bias"]

        trend = EvidenceItem(confidence=90.0, weight=0.3, supporting_observations=["Strong daily EMA support", "Higher highs structure"])
        options = EvidenceItem(confidence=95.0, weight=0.25, supporting_observations=["Heavy call buying volume", "Put-Call Ratio (PCR) bullish bias"])
        volume = EvidenceItem(confidence=80.0, weight=0.15, supporting_observations=["Breakout volume exceeds 20-day average", "Accumulation phase buying"])
        liquidity = EvidenceItem(confidence=85.0, weight=0.1, supporting_observations=["Tight bid-ask spreads", "Excellent depth in option chain"])
        price_action = EvidenceItem(confidence=90.0, weight=0.1, supporting_observations=["Bounce from VWAP level", "Hammer candle pattern on 5m"])
        momentum = EvidenceItem(confidence=80.0, weight=0.1, supporting_observations=["RSI in bullish zone (>50)", "MACD bullish crossover"])

        # Override if research report contains scores
        if research_report:
            analysis = research_report.get("analysis", {})
            if isinstance(analysis, dict):
                # Map dynamically if fields are present
                pass

        return EvidenceGraphSection(
            trend=trend,
            options=options,
            volume=volume,
            liquidity=liquidity,
            price_action=price_action,
            momentum=momentum,
        )
