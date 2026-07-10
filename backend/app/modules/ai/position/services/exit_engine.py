"""AI exit evaluation engine using LLM."""

import re
import structlog
from backend.app.modules.ai.position.domain.entities import ExitEvaluation, PositionSnapshot
from backend.app.modules.ai.position.domain.enums import ExitAction
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class ExitEngine:
    """Uses an LLM to evaluate active positions and recommend exits or stop-loss adjustments."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def evaluate(self, snapshot: PositionSnapshot) -> ExitEvaluation:
        """Evaluate the position snapshot and return the recommended action."""
        system_prompt = (
            "You are an expert options trading risk manager AI. "
            "Your job is to evaluate active long option positions and recommend one of three actions:\n"
            "- TIGHTEN_SL: Bring the stop-loss level closer (e.g. to breakeven or locking in profit) "
            "because the price has moved in our favor but momentum is stalling or showing signs of reversal.\n"
            "- HOLD: Keep the position as-is, letting the trade play out normally according to its initial plan.\n"
            "- EXIT_NOW: Close the position immediately because of an urgent reversal, strong resistance, "
            "severe momentum loss, or high risk of theta decay with time elapsed.\n\n"
            "You must return your response in the following exact format:\n"
            "ACTION: <TIGHTEN_SL | HOLD | EXIT_NOW>\n"
            "REASONING: <1-2 sentences explaining why>\n"
            "CONFIDENCE: <confidence score between 0.0 and 1.0>\n"
            "Do not include any extra introductory or concluding text."
        )

        user_prompt = (
            f"Active Position Evaluation Request:\n"
            f"- Symbol: {snapshot.symbol}\n"
            f"- Option Type: long CE/PE\n"
            f"- Entry Price: {snapshot.entry_price:.2f}\n"
            f"- Current Price: {snapshot.current_price:.2f}\n"
            f"- Current Stop-Loss: {snapshot.current_stop_loss:.2f}\n"
            f"- Target 1: {snapshot.target_1:.2f}\n"
            f"- Current P&L: {snapshot.pnl:.2f} points ({snapshot.pnl_percent:.2f}%)\n"
            f"- Time Elapsed: {snapshot.elapsed_minutes:.1f} minutes\n"
            f"- High reached since entry: {snapshot.highest_price_since_entry:.2f}\n"
            f"- Low reached since entry: {snapshot.lowest_price_since_entry:.2f}\n"
            f"- Recent Price Action Summary: {snapshot.market_action_summary}\n\n"
            f"Please evaluate and recommend an action."
        )

        try:
            raw_response = await self._llm_client.complete(system_prompt, user_prompt)
            logger.info("exit_engine_raw_response", raw=raw_response, position_id=str(snapshot.position_id))
            return self._parse_response(raw_response)
        except Exception as exc:
            logger.exception("exit_engine_evaluation_failed", position_id=str(snapshot.position_id), error=str(exc))
            return ExitEvaluation(
                action=ExitAction.HOLD,
                reasoning=f"LLM call failed: {exc}. Defaulted to HOLD.",
                confidence=0.0,
                raw_response=None,
            )

    def _parse_response(self, raw: str) -> ExitEvaluation:
        # Default fallback
        action = ExitAction.HOLD
        reasoning = "Failed to parse LLM response. Defaulted to HOLD."
        confidence = 0.5

        # Normalize lines
        lines = [line.strip() for line in raw.split("\n") if line.strip()]

        action_match = re.search(r"ACTION:\s*(TIGHTEN_SL|HOLD|EXIT_NOW)", raw, re.IGNORECASE)
        reasoning_match = re.search(r"REASONING:\s*(.+)", raw, re.IGNORECASE)
        confidence_match = re.search(r"CONFIDENCE:\s*([0-9.]+)", raw, re.IGNORECASE)

        if action_match:
            action_str = action_match.group(1).upper()
            action = ExitAction(action_str)

        if reasoning_match:
            reasoning = reasoning_match.group(1).strip()

        if confidence_match:
            try:
                confidence = float(confidence_match.group(1))
            except ValueError:
                pass

        return ExitEvaluation(
            action=action,
            reasoning=reasoning,
            confidence=confidence,
            raw_response=raw,
        )
