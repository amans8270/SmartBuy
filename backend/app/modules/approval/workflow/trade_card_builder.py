"""Trade Card Builder — transforms AI reports into a frontend-safe TradeCard.

Deliberately strips all internal AI prompts, chain-of-thought, and raw
model outputs from the payload before it reaches the UI.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

import structlog

from backend.app.modules.approval.domain.entities import (
    EvidenceSummary,
    RiskSummary,
    TradeCard,
)

logger = structlog.get_logger(__name__)


class TradeCardBuilder:
    """Builds a frontend-safe TradeCard from AI department outputs.

    Single responsibility: map raw report data → immutable TradeCard
    with no internal reasoning exposed.
    """

    def build(
        self,
        *,
        recommendation: dict[str, Any],
        risk_assessment: dict[str, Any],
        research_report: dict[str, Any] | None = None,
        debate_report: dict[str, Any] | None = None,
        market_snapshot: dict[str, Any] | None = None,
        timeout_seconds: int = 120,
    ) -> TradeCard:
        """Return an immutable TradeCard.

        Args:
            recommendation: DecisionDepartment recommendation payload.
            risk_assessment: RiskDepartment assessment payload.
            research_report: Optional research context.
            debate_report: Optional debate engine outcome.
            market_snapshot: Optional current market snapshot.
            timeout_seconds: Approval session timeout for the frontend countdown.
        """
        symbol: str = recommendation.get("symbol", "")
        direction: str = recommendation.get("direction", recommendation.get("action", "BUY"))
        option_type: str = recommendation.get("option_type", "CE")
        strike: float = float(recommendation.get("strike_price", 0.0))
        expiry: str = str(recommendation.get("expiry", ""))

        entry_price: float = float(recommendation.get("entry_price", 0.0))
        entry_low: float = float(recommendation.get("entry_zone_low", entry_price * 0.995))
        entry_high: float = float(recommendation.get("entry_zone_high", entry_price * 1.005))

        stoploss: float = float(recommendation.get("stop_loss", 0.0))
        target: float = float(recommendation.get("target_price", 0.0))

        rr = 0.0
        if entry_price > 0 and stoploss > 0 and target > 0:
            risk_pt = abs(entry_price - stoploss)
            reward_pt = abs(target - entry_price)
            rr = round(reward_pt / risk_pt, 2) if risk_pt > 0 else 0.0

        probability: float = float(recommendation.get("probability", 0.5))
        confidence: float = float(recommendation.get("confidence", 0.5))

        market_regime: str = (
            market_snapshot.get("regime", "UNKNOWN")
            if market_snapshot
            else recommendation.get("market_regime", "UNKNOWN")
        )
        strategy: str = recommendation.get("strategy", "")
        trade_quality: str = self._compute_quality(confidence, rr, probability)
        reason_summary: str = self._truncate(recommendation.get("reason", ""), 300)

        evidence_text = self._build_evidence_summary(research_report, debate_report)

        risk_score: float = float(risk_assessment.get("risk_score", 0.0))
        quantity: int = int(risk_assessment.get("calculated_quantity", 0))
        capital_required: float = float(risk_assessment.get("position_value", 0.0))

        return TradeCard(
            instrument=symbol,
            option_type=option_type,
            strike=strike,
            expiry=expiry,
            recommendation=direction,
            entry_zone_low=entry_low,
            entry_zone_high=entry_high,
            suggested_stoploss=stoploss,
            suggested_target=target,
            expected_rr=rr,
            probability=probability,
            confidence=confidence,
            market_regime=market_regime,
            strategy=strategy,
            trade_quality=trade_quality,
            reason_summary=reason_summary,
            evidence_summary=evidence_text,
            risk_score=risk_score,
            capital_required=capital_required,
            quantity=quantity,
            approval_timeout_seconds=timeout_seconds,
        )

    def build_risk_summary(self, risk_assessment: dict[str, Any]) -> RiskSummary:
        """Build a RiskSummary from a RiskAssessment dict."""
        checks = risk_assessment.get("checks", [])
        passed: list[str] = []
        failed: list[str] = []
        for check in checks:
            if isinstance(check, dict):
                if check.get("passed"):
                    passed.append(check.get("name", ""))
                else:
                    failed.append(check.get("name", ""))
            elif isinstance(check, str):
                passed.append(check)

        return RiskSummary(
            risk_score=float(risk_assessment.get("risk_score", 0.0)),
            max_loss=float(risk_assessment.get("max_loss_amount", 0.0)),
            capital_required=float(risk_assessment.get("position_value", 0.0)),
            risk_per_trade_pct=float(risk_assessment.get("risk_per_trade_pct", 2.0)),
            daily_loss_remaining=float(risk_assessment.get("daily_loss_remaining", 0.0)),
            checks_passed=passed,
            checks_failed=failed,
        )

    def build_evidence_summary(
        self,
        research_report: dict[str, Any] | None,
        debate_report: dict[str, Any] | None,
    ) -> EvidenceSummary:
        """Build an EvidenceSummary from research and debate outputs."""
        bullish: list[str] = []
        bearish: list[str] = []
        neutral: list[str] = []

        if research_report:
            bullish.extend(research_report.get("bullish_signals", []))
            bearish.extend(research_report.get("bearish_signals", []))
            neutral.extend(research_report.get("neutral_signals", []))

        debate_outcome = "No debate"
        if debate_report:
            debate_outcome = debate_report.get("consensus", "No consensus")

        research_quality = "STANDARD"
        if research_report:
            quality_score = float(research_report.get("quality_score", 0.5))
            if quality_score >= 0.8:
                research_quality = "HIGH"
            elif quality_score >= 0.5:
                research_quality = "MEDIUM"
            else:
                research_quality = "LOW"

        return EvidenceSummary(
            bullish_signals=bullish[:5],  # cap to 5 signals
            bearish_signals=bearish[:5],
            neutral_signals=neutral[:5],
            debate_outcome=debate_outcome,
            research_quality=research_quality,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _compute_quality(self, confidence: float, rr: float, probability: float) -> str:
        """Compute a human-readable trade quality label."""
        score = (confidence * 0.4) + (min(rr / 3.0, 1.0) * 0.3) + (probability * 0.3)
        if score >= 0.8:
            return "EXCELLENT"
        elif score >= 0.6:
            return "GOOD"
        elif score >= 0.4:
            return "AVERAGE"
        return "POOR"

    def _truncate(self, text: str, max_len: int) -> str:
        """Truncate a string to max_len characters."""
        if len(text) <= max_len:
            return text
        return text[:max_len] + "…"

    def _build_evidence_summary(
        self,
        research_report: dict[str, Any] | None,
        debate_report: dict[str, Any] | None,
    ) -> str:
        """Build a short evidence text string."""
        parts: list[str] = []
        if research_report and research_report.get("summary"):
            parts.append(self._truncate(str(research_report["summary"]), 200))
        if debate_report and debate_report.get("consensus"):
            parts.append(f"Debate: {self._truncate(str(debate_report['consensus']), 100)}")
        return " | ".join(parts) if parts else "No evidence summary available."
