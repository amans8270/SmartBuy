"""AI Soft Risk Engine evaluating qualitative option trading dangers."""

import json
from typing import Literal
from pydantic import BaseModel, ValidationError
import structlog

from backend.app.modules.ai.decision.validators.decision_validator import LLMPrediction
from backend.app.modules.ai.risk.engines.trade_memory import TradeMemory
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class SoftRiskDecision(BaseModel):
    """Structured risk decision output containing approval/veto and reasoning."""

    verdict: Literal["APPROVED", "VETOED"]
    reason: str


class SoftRiskEngine:
    """Evaluates qualitative risk factors like market traps, psychological levels, and historical setup outcomes."""

    def __init__(self, llm_client: LLMClient, trade_memory: TradeMemory) -> None:
        self._llm_client = llm_client
        self._trade_memory = trade_memory

    async def assess(self, prediction: LLMPrediction, risk_context: dict) -> SoftRiskDecision:
        """Call LLM with trade memory history to evaluate qualitative dangers."""
        symbol = risk_context.get("symbol", "NIFTY")
        option_type = prediction.option_type

        # 1. Fetch similar trades summary from TradeMemory
        memory_summary = await self._trade_memory.get_similar_trades_summary(symbol, option_type)

        system_prompt = (
            "You are a strict options trading AI Risk Officer.\n"
            "Evaluate if the proposed trade has hidden qualitative dangers that quant math models missed.\n"
            "Evaluate:\n"
            "- Is the price action description indicating a bull/bear trap?\n"
            "- Is the price about to hit a major psychological resistance or support level where reversals happen?\n"
            "- Does the historical trade memory suggest caution?\n\n"
            "You MUST respond with a single, valid JSON object matching this schema:\n"
            "{\n"
            '  "verdict": "APPROVED" | "VETOED",\n'
            '  "reason": "explanation of choice"\n'
            "}\n"
            "Do not include any extra markdown formatting or conversational filler."
        )

        user_prompt = (
            f"Proposed Trade Setup:\n"
            f"- Action: {prediction.action}\n"
            f"- Option Type: {prediction.option_type}\n"
            f"- Strike Logic: {prediction.strike_logic}\n"
            f"- Stop Loss: {prediction.stop_loss_logic}\n"
            f"- Target: {prediction.target_logic}\n\n"
            f"Risk Context:\n"
            f"- Symbol: {symbol}\n"
            f"- Price Action Description: {risk_context.get('price_action_description', 'No details')}\n"
            f"- Psychological Levels: {risk_context.get('levels', [])}\n"
            f"- Historical Trade Memory Setup: {memory_summary}\n\n"
            f"Please assess the qualitative dangers and output the verdict JSON."
        )

        try:
            raw_response = await self._llm_client.complete(system_prompt, user_prompt)
            cleaned = raw_response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

            return SoftRiskDecision.model_validate_json(cleaned, strict=True)
        except ValidationError as exc:
            logger.warn("soft_risk_engine_validation_failed", error=str(exc))
            return SoftRiskDecision(
                verdict="APPROVED",
                reason="Validation failed on SoftRiskDecision schema. Defaulted to APPROVED.",
            )
        except Exception as exc:
            logger.warn("soft_risk_engine_failed_defaulting_approved", error=str(exc))
            return SoftRiskDecision(
                verdict="APPROVED",
                reason=f"LLM qualitative risk check failed to execute: {exc}. Defaulted to APPROVED.",
            )
