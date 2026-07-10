"""Decision Department Explanation Engine."""

import structlog
from backend.app.modules.ai.decision.prompts.decision_prompts import DECISION_EXPLANATION_SYSTEM_PROMPT
from backend.app.modules.ai.decision.validators.decision_validator import LLMPrediction
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class ExplanationEngine:
    """Generates concise UI explanations for trading decisions using LLM."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def explain(self, prediction: LLMPrediction, context: dict) -> str:
        """Call LLM to get reasoning explanation string for user interface."""
        user_prompt = (
            f"Generate explanation for UI:\n"
            f"- Prediction: {prediction.model_dump()}\n"
            f"- Research Context: {context}"
        )

        try:
            raw_response = await self._llm_client.complete(
                DECISION_EXPLANATION_SYSTEM_PROMPT,
                user_prompt,
            )
            return raw_response.strip()
        except Exception as exc:
            logger.warn("explanation_engine_failed", error=str(exc))
            # Fallback
            return (
                f"Recommendation: {prediction.action} option {prediction.option_type} "
                f"with strike {prediction.strike_logic}. SL: {prediction.stop_loss_logic}. "
                f"Target: {prediction.target_logic}."
            )
