"""Mentor Coordinator for managing chat flow, saving to Redis, and acknowledging the user."""

from datetime import datetime, UTC
import json
from typing import Sequence
import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.ai.mentor.context_extractor import ContextExtractor, ExtractedMentorContext
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class MentorCoordinator:
    """Coordinates Mentor AI chat processing, session storage, and WebSocket acknowledgment framing."""

    def __init__(self, llm_client: LLMClient, redis_manager: RedisManager) -> None:
        self._llm_client = llm_client
        self._redis_manager = redis_manager
        self._context_extractor = ContextExtractor(llm_client)

    async def handle_message(
        self,
        new_message: str,
        chat_history: list[str] = None,
    ) -> tuple[str, ExtractedMentorContext]:
        """Process incoming chat, extract context, save to Redis, and return UI acknowledgment message."""
        history = list(chat_history) if chat_history else []
        history.append(f"User: {new_message}")

        session_text = "\n".join(history)

        # 1. Extract context using LLM
        context = await self._context_extractor.extract(session_text)

        # 2. Save to Redis
        await self._save_context_to_redis(context)

        # 3. Formulate polite acknowledgment message for WebSocket/UI
        acknowledgment = f"Understood. I've updated your bias to {context.bias.capitalize()}"
        if context.focus:
            acknowledgment += f" and focused on {context.focus}"
        if context.watch_levels:
            levels_str = ", ".join(str(lvl) for lvl in context.watch_levels)
            acknowledgment += f", noting watch level(s) {levels_str}"
        acknowledgment += f". (State: {context.emotional_state.capitalize()})."

        return acknowledgment, context

    async def _save_context_to_redis(self, context: ExtractedMentorContext) -> None:
        """Save the extracted context as JSON into Redis for the decision coordinator."""
        redis_client = self._redis_manager.client
        data_json = context.model_dump_json()

        # Update latest key
        latest_key = "mentor:context:latest"
        await redis_client.set(latest_key, data_json)

        # Update today's date key
        date_str = datetime.now(UTC).strftime("%Y-%m-%d")
        today_key = f"mentor:context:today:{date_str}"
        await redis_client.set(today_key, data_json)

        logger.info(
            "mentor_coordinator_saved_context_to_redis",
            bias=context.bias,
            levels_count=len(context.watch_levels),
            keys=[latest_key, today_key],
        )
