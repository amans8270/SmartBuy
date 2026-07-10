"""Decision Department Probability Engine."""

import re
import structlog
from backend.app.modules.ai.decision.prompts.decision_prompts import DECISION_PROBABILITY_SYSTEM_PROMPT
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class ProbabilityEngine:
    """Calculates thesis success probability score using LLM."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def calculate(self, context: dict) -> int:
        """Call LLM and strictly parse probability score (0-100)."""
        user_prompt = f"Evaluate this research context:\n{context}\n\nProbability score (0-100):"

        try:
            raw_response = await self._llm_client.complete(
                DECISION_PROBABILITY_SYSTEM_PROMPT,
                user_prompt,
            )
            # Normalize and extract digits
            cleaned = raw_response.strip()
            digits = re.findall(r"\d+", cleaned)
            if digits:
                score = int(digits[0])
                if 0 <= score <= 100:
                    return score

            logger.warn("probability_engine_parse_warning", response=raw_response, fallback=50)
            return 50
        except Exception as exc:
            logger.warn("probability_engine_failed", error=str(exc), fallback=50)
            return 50
class BaseLLM:
    """BaseLLM compat wrapper if needed."""
