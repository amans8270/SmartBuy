"""Explanation Generator."""

from typing import List, Dict, Any
from backend.app.modules.decision.domain.enums import DecisionRecommendation


class ExplanationGenerator:
    """Compiles clean, human-readable explanations explaining why a decision was reached."""

    def generate_explanation(
        self,
        recommendation: DecisionRecommendation,
        evidence_score: float,
        probability: float,
        contradictions: int,
        market_regime: str,
        mentor_context: Dict[str, Any] = None,
    ) -> List[str]:
        """Produce details of decision reasons."""
        reasons = []

        if recommendation == DecisionRecommendation.REJECT:
            reasons.append("Debate critical checks failed or evidence score too low.")
            if contradictions > 0:
                reasons.append(f"Detected {contradictions} indicator contradiction edges.")
        elif recommendation == DecisionRecommendation.WAIT:
            reasons.append("Opportunity side is configured as WAIT state.")
            reasons.append("Market volatility profile is transitioning.")
        else:
            reasons.append(f"Evidence scoring resolved to {evidence_score:.1f}% confidence.")
            reasons.append(f"Current market regime is {market_regime}.")
            reasons.append(f"Historical similar setup probability is {probability * 100.0:.1f}%.")
            if contradictions == 0:
                reasons.append("No significant contradictions found in multi-agent graph.")
            else:
                reasons.append(f"Contradictions resolved safely: {contradictions} edge(s).")

        if mentor_context and mentor_context.get("mentor_instructions"):
            reasons.append(f"Mentor guidance: {mentor_context.get('mentor_instructions')}")

        return reasons
