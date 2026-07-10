"""Post-trade LLM post-mortem analyzer."""

import re
import structlog
from typing import Any, Optional
from uuid import uuid4

from backend.app.modules.learning.domain.entities import PostMortem
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class TradeAnalyzer:
    """Performs LLM-based post-mortems on completed trades to identify thesis failures and lessons."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def analyze(
        self,
        position: Any,
        recommendation: Optional[Any],
        research_report: Optional[Any],
    ) -> PostMortem:
        """Run post-mortem analysis on a closed position using LLM."""
        bias = getattr(research_report, "overall_bias", "NEUTRAL")
        direction = getattr(position, "direction", "BUY")  # Default to BUY
        opt_type = getattr(position, "option_type", "CE")
        entry_price = getattr(position, "entry_price", 0.0)
        exit_price = getattr(position, "exit_price", 0.0)
        pnl = getattr(position, "pnl", 0.0)
        outcome = "WIN" if pnl > 0 else ("LOSS" if pnl < 0 else "BREAKEVEN")

        # Compile indicator snapshots
        indicator_snapshot = {}
        if research_report:
            # Extract indicators from trend/momentum/options analysis if present
            for attr in ["trend_analysis", "momentum_analysis", "options_analysis", "price_action_analysis"]:
                val = getattr(research_report, attr, None)
                if val:
                    if hasattr(val, "model_dump"):
                        indicator_snapshot[attr] = val.model_dump()
                    elif isinstance(val, dict):
                        indicator_snapshot[attr] = val

        system_prompt = (
            "You are an elite options trading mentor AI. Your job is to analyze completed trades, "
            "explain why they won or lost, and highlight the exact indicators or market patterns that "
            "the research team might have missed or misread at the time of entry.\n\n"
            "You must return your response in this exact format:\n"
            "ANALYSIS: <multiline detailed analysis paragraph>\n"
            "FAILURE_REASONS: <comma-separated list of short failure/success key reasons>\n"
            "Do not include any extra markdown formatting or conversational filler."
        )

        user_prompt = (
            f"Trade Post-Mortem Request:\n"
            f"- Trade Outcome: {outcome} (P&L: {pnl:.2f})\n"
            f"- Research Team Thesis: {bias}\n"
            f"- Trade Setup: Long {opt_type} (Direction: {direction})\n"
            f"- Entry Price: {entry_price:.2f}, Exit Price: {exit_price:.2f}\n"
            f"- Indicator state at entry: {indicator_snapshot}\n\n"
        )

        if outcome == "LOSS":
            user_prompt += (
                f"The research said {bias}. The trade lost {pnl:.2f}. "
                f"Analyze the indicators AT THE TIME OF ENTRY and explain why the thesis failed. "
                f"Identify what counter-evidence was ignored."
            )
        elif outcome == "WIN":
            user_prompt += (
                f"The research said {bias}. The trade won {pnl:.2f}. "
                f"Explain what indicators confirmed the thesis perfectly and what went right."
            )
        else:
            user_prompt += (
                f"The trade was flat/breakeven. Explain if the exit was justified "
                f"or if the thesis simply ran out of time/momentum."
            )

        try:
            raw_response = await self._llm_client.complete(system_prompt, user_prompt)
            logger.info("trade_analyzer_post_mortem_response", position_id=str(position.position_id), raw=raw_response)
            return self._parse_response(position.position_id, position.correlation_id, outcome, raw_response, indicator_snapshot, bias, opt_type, entry_price, exit_price, pnl)
        except Exception as exc:
            logger.exception("trade_analyzer_analysis_failed", position_id=str(position.position_id), error=str(exc))
            return PostMortem(
                post_mortem_id=uuid4(),
                position_id=position.position_id,
                correlation_id=position.correlation_id,
                outcome=outcome,
                analysis_text=f"LLM Post-Mortem failed due to system exception: {exc}",
                failure_reasons=["LLM_API_ERROR"] if outcome == "LOSS" else [],
                indicator_snapshot=indicator_snapshot,
                research_bias=bias,
                trade_direction=opt_type,
                entry_price=entry_price,
                exit_price=exit_price,
                pnl=pnl,
            )

    def _parse_response(
        self,
        position_id: Any,
        correlation_id: Any,
        outcome: str,
        raw: str,
        indicators: dict,
        bias: str,
        opt_type: str,
        entry_price: float,
        exit_price: float,
        pnl: float,
    ) -> PostMortem:
        analysis_text = raw
        failure_reasons = []

        # Find ANALYSIS
        analysis_match = re.search(r"ANALYSIS:\s*(.*?)(?=FAILURE_REASONS:|$)", raw, re.DOTALL | re.IGNORECASE)
        if analysis_match:
            analysis_text = analysis_match.group(1).strip()

        # Find FAILURE_REASONS
        reasons_match = re.search(r"FAILURE_REASONS:\s*(.*)", raw, re.IGNORECASE)
        if reasons_match:
            reasons_str = reasons_match.group(1).strip()
            failure_reasons = [r.strip() for r in reasons_str.split(",") if r.strip()]

        return PostMortem(
            post_mortem_id=uuid4(),
            position_id=position_id,
            correlation_id=correlation_id,
            outcome=outcome,
            analysis_text=analysis_text,
            failure_reasons=failure_reasons,
            indicator_snapshot=indicators,
            research_bias=bias,
            trade_direction=opt_type,
            entry_price=entry_price,
            exit_price=exit_price,
            pnl=pnl,
        )
