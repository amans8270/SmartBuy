"""Prompt registry for dynamic LLM system prompts."""

from typing import Any, Optional
import structlog

logger = structlog.get_logger(__name__)


class PromptRegistry:
    """Manages system prompts and dynamically appends context-aware constraints or addendums."""

    def __init__(self, agent_score_repository: Optional[Any] = None) -> None:
        self._agent_score_repository = agent_score_repository

    async def get_system_prompt(self, key: str) -> str:
        """Retrieve the system prompt, dynamically appending agent performance addendums if applicable."""
        system_prompt = (
            "You are a decision-making AI for options trading. Your task is to evaluate the trade recommendation "
            "and determine if it is logical, risk-managed, and suitable for execution."
        )

        if key == "decision":
            accuracy = 35.0  # Default fallback to 35% as specified
            if self._agent_score_repository:
                try:
                    # Look up latest score for Research Department / TrendAI
                    record = await self._agent_score_repository.get_latest("Research Department")
                    if not record:
                        record = await self._agent_score_repository.get_latest("TrendAI")
                    if record:
                        accuracy = record.score
                except Exception as exc:
                    logger.debug("prompt_registry_lookup_failed", error=str(exc))

            # Dynamically inject system prompt addendum
            addendum = f"Note: The TrendAI agent currently has a {accuracy:.0f}% accuracy over the last 30 days. heavily discount its bullish bias."
            system_prompt = f"{system_prompt}\n{addendum}"
            logger.info("prompt_registry_system_prompt_generated", key=key, accuracy=accuracy)

        return system_prompt
