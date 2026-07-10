"""Decision Department Recommendation Engine."""

import structlog
from backend.app.modules.ai.decision.prompts.decision_prompts import DECISION_RECOMMENDATION_SYSTEM_PROMPT
from backend.app.modules.ai.decision.validators.decision_validator import LLMPrediction, validate_prediction
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class RecommendationEngine:
    """Makes the final trade recommendation call using LLM with zero temperature style constraints."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def recommend(self, context: dict) -> LLMPrediction:
        """Evaluate context and produce validated prediction."""
        user_prompt = f"Evaluate the Decision Context (Research + Mentor):\n{context}"

        try:
            raw_response = await self._llm_client.complete(
                DECISION_RECOMMENDATION_SYSTEM_PROMPT,
                user_prompt,
            )
            # Standardize JSON cleanups
            cleaned = raw_response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

            return validate_prediction(cleaned)
        except Exception as exc:
            logger.exception("recommendation_engine_failed", error=str(exc))
            return LLMPrediction(
                action="WAIT",
                option_type="NONE",
                strike_logic="NONE",
                stop_loss_logic="Error executing recommendation LLM call.",
                target_logic="None",
            )
