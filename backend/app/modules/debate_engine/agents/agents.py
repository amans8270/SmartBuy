"""Specialized Debate Agents."""

import json
from typing import Dict, Any, List
import structlog

from backend.app.shared.interfaces.llm_client import LLMClient
from backend.app.modules.debate_engine.agents.base import AbstractDebateAgent
from backend.app.modules.debate_engine.domain.entities import BullCase, BearCase, RiskCase
from backend.app.modules.debate_engine.domain.enums import DebateStance

logger = structlog.get_logger(__name__)


class BullCaseAgent(AbstractDebateAgent):
    """Bull Case Agent: Constructs the absolute strongest argument for taking the trade."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Bull Case Agent")

    def get_system_prompt(self) -> str:
        return (
            "You are Bull Case Agent, a specialized quantitative researcher. "
            "Your task is to build the strongest possible bullish argument for taking this trade setup. "
            "Highlight supportive indicators, ignore contradictory indicators, and estimate maximum upside. "
            "You must return your output in JSON format matching this schema: "
            '{"confidence": 95, "arguments": ["argument 1", "argument 2"]}'
        )

    async def build_bull_case(self, context: Dict[str, Any]) -> BullCase:
        """Execute debate logic and return structured BullCase entity."""
        raw_text = await self.execute_debate(context)
        confidence = 75.0
        arguments = ["Strong option PCR open interest supporting entry."]

        # Attempt to parse json
        try:
            # Clean string if LLM returned markdown wrap
            cleaned = raw_text.strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(cleaned)
            confidence = float(data.get("confidence", 75.0))
            arguments = list(data.get("arguments", arguments))
        except Exception:
            logger.warn("bull_agent_json_parsing_failed_using_defaults")
            # fallback parsing
            if "bullish" in raw_text.lower():
                confidence = 90.0

        return BullCase(
            stance=DebateStance.BULL,
            confidence=confidence,
            arguments=arguments,
        )


class BearCaseAgent(AbstractDebateAgent):
    """Bear Case Agent: Constructs the absolute strongest argument against taking the trade."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Bear Case Agent")

    def get_system_prompt(self) -> str:
        return (
            "You are Bear Case Agent, an independent quantitative reviewer. "
            "Identify why this trade is a trap. Highlight conflicting indicators, "
            "detect overconfidence, and search for weak points. "
            "You must return your output in JSON format matching this schema: "
            '{"confidence": 80, "arguments": ["weakness 1", "weakness 2"]}'
        )

    async def build_bear_case(self, context: Dict[str, Any]) -> BearCase:
        """Execute debate logic and return structured BearCase entity."""
        raw_text = await self.execute_debate(context)
        confidence = 60.0
        arguments = ["Momentum indicator divergence suggests buying exhaustion."]

        try:
            cleaned = raw_text.strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(cleaned)
            confidence = float(data.get("confidence", 60.0))
            arguments = list(data.get("arguments", arguments))
        except Exception:
            logger.warn("bear_agent_json_parsing_failed_using_defaults")
            if "bearish" in raw_text.lower():
                confidence = 85.0

        return BearCase(
            stance=DebateStance.BEAR,
            confidence=confidence,
            arguments=arguments,
        )


class RiskCaseAgent(AbstractDebateAgent):
    """Risk Case Agent: Conducts a critical vulnerability and invalidation audit."""

    def __init__(self, llm_client: LLMClient) -> None:
        super().__init__(llm_client, "Risk Case Agent")

    def get_system_prompt(self) -> str:
        return (
            "You are Risk Case Agent, an institutional risk officer. "
            "Audit all invalidation conditions for this setup. Focus on poor reward-risk ratios, "
            "options time decay, theta decay near expiry, low liquidity spreads, and high volatility. "
            "You must return your output in JSON format matching this schema: "
            '{"confidence": 85, "risks": ["risk 1", "risk 2"]}'
        )

    async def build_risk_case(self, context: Dict[str, Any]) -> RiskCase:
        """Execute debate logic and return structured RiskCase entity."""
        raw_text = await self.execute_debate(context)
        confidence = 70.0
        risks = ["High bid-ask spread liquidity risk near option strike."]

        try:
            cleaned = raw_text.strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(cleaned)
            confidence = float(data.get("confidence", 70.0))
            risks = list(data.get("risks", risks))
        except Exception:
            logger.warn("risk_agent_json_parsing_failed_using_defaults")
            if "risk" in raw_text.lower():
                confidence = 80.0

        return RiskCase(
            stance=DebateStance.RISK,
            confidence=confidence,
            risks=risks,
        )
