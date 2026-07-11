"""Consensus Engine for Debate Engine."""

from typing import List
import structlog

from backend.app.modules.debate_engine.domain.entities import (
    BullCase, BearCase, RiskCase, CounterEvidence, DebateConsensus
)
from backend.app.modules.debate_engine.domain.enums import DebateOutcome

logger = structlog.get_logger(__name__)


class ConsensusEngine:
    """Combines stances, confidence scores, and counter-evidence to produce a final DebateOutcome."""

    def evaluate_consensus(
        self,
        bull: BullCase,
        bear: BearCase,
        risk: RiskCase,
        counter_evidence: List[CounterEvidence],
    ) -> DebateConsensus:
        """Resolve opposing arguments into a consensus outcome, strength, and uncertainty metrics."""
        # 1. Count contradictions
        contradictions_count = len(counter_evidence)

        # 2. Determine Outcome
        # If Bear Case or Risk Case is overwhelmingly confident and contradictions exist
        if (bear.confidence >= 85.0 or risk.confidence >= 85.0) and contradictions_count >= 2:
            outcome = DebateOutcome.FAILED
        elif bear.confidence + risk.confidence >= 140.0:
            outcome = DebateOutcome.WEAK
        else:
            outcome = DebateOutcome.PASSED

        # 3. Calculate Strength (0.0 to 100.0)
        # Upward weighted by Bull, offset by Bear, Risk, and contradictions
        strength_raw = (bull.confidence * 1.2) - (bear.confidence * 0.3) - (risk.confidence * 0.3) - (contradictions_count * 4.0)
        debate_strength = max(0.0, min(100.0, strength_raw))

        # 4. Calculate Uncertainty
        uncertainty_raw = (bear.confidence * 0.4) + (risk.confidence * 0.4) + (contradictions_count * 5.0)
        remaining_uncertainty = max(0.0, min(100.0, uncertainty_raw))

        logger.info(
            "debate_consensus_evaluated",
            outcome=outcome.value,
            strength=debate_strength,
            uncertainty=remaining_uncertainty,
        )

        return DebateConsensus(
            debate_outcome=outcome,
            debate_strength=round(debate_strength, 2),
            contradictions=contradictions_count,
            remaining_uncertainty=round(remaining_uncertainty, 2),
        )
