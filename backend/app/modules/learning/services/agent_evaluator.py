"""Rule-based agent performance evaluator."""

import math
from typing import Literal, Optional

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.research.domain.entities import ResearchReport
# Support any object that has the fields.
from backend.app.modules.learning.domain.entities import AgentScore


class AgentEvaluator:
    """Evaluates agent performance based on rule-based feedback loops."""

    def evaluate(
        self,
        position: ActivePosition,
        recommendation: Optional[TradeRecommendation],
        research_report: Optional[object],  # Any object with overall_bias
    ) -> tuple[Literal["WIN", "LOSS", "BREAKEVEN"], float, float, float, list[AgentScore]]:
        """Compute scores for Research, Decision, and Execution departments.

        Returns:
            (outcome, research_score, decision_score, execution_score, agent_scores)
        """
        # Determine outcome
        if position.pnl > 0:
            outcome: Literal["WIN", "LOSS", "BREAKEVEN"] = "WIN"
        elif position.pnl < 0:
            outcome = "LOSS"
        else:
            outcome = "BREAKEVEN"

        # 1. Research Quality Score
        research_score = 50.0
        bias = getattr(research_report, "overall_bias", None)
        if bias:
            bias_upper = str(bias).upper()
            opt_upper = str(position.option_type).upper()
            if (bias_upper == "BULLISH" and opt_upper == "CE") or (
                bias_upper == "BEARISH" and opt_upper == "PE"
            ):
                if outcome == "WIN":
                    research_score = 70.0
                elif outcome == "LOSS":
                    research_score = 30.0
            else:
                # Disagreement or neutral bias
                if outcome == "WIN":
                    research_score = 40.0
                elif outcome == "LOSS":
                    research_score = 20.0

        # 2. Decision Quality Score
        # If Target 1 was hit -> 100
        # If Stop Loss was hit immediately (without target 1) -> 0
        decision_score = 50.0
        if position.highest_price_since_entry >= position.target_1:
            decision_score = 100.0
        elif position.exit_reason == "STOP_LOSS":
            decision_score = 0.0

        # 3. Execution Quality Score
        # 100 minus the slippage percentage
        execution_score = 100.0
        if recommendation and recommendation.entry_price:
            expected = recommendation.entry_price
            if isinstance(expected, (int, float)) and expected > 0:
                actual = position.entry_price
                slippage_pct = (abs(actual - expected) / expected) * 100.0
                execution_score = max(0.0, min(100.0, 100.0 - slippage_pct))

        agent_scores = [
            AgentScore(
                agent_name="Research Department",
                score=research_score,
                contribution_summary=(
                    f"Generated {bias or 'UNKNOWN'} bias. Bias matched option type and outcome was {outcome}."
                ),
            ),
            AgentScore(
                agent_name="Decision Department",
                score=decision_score,
                contribution_summary=(
                    f"Selected strike/targets. Target 1 {'was' if decision_score == 100.0 else 'was not'} hit."
                ),
            ),
            AgentScore(
                agent_name="Execution Department",
                score=execution_score,
                contribution_summary=f"Executed entry order with {100.0 - execution_score:.2f}% slippage.",
            ),
        ]

        return outcome, research_score, decision_score, execution_score, agent_scores
