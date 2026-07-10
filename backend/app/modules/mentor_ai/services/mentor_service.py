"""Mentor AI service coordinating chat flows and daily context caching."""

from datetime import UTC, datetime
import json
from typing import Optional
from uuid import UUID

import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.mentor_ai.domain.entities import ChatMessage, MentorContext
from backend.app.modules.mentor_ai.repositories.mentor_repository import MentorRepository
from backend.app.modules.mentor_ai.services.context_extractor import ContextExtractor

logger = structlog.get_logger(__name__)


class MentorService:
    """Orchestrates chatbot message cycles and caches daily trading contexts in Redis."""

    def __init__(
        self,
        redis_manager: RedisManager,
        mentor_repository: MentorRepository,
    ) -> None:
        self._redis_manager = redis_manager
        self._repository = mentor_repository
        self._extractor = ContextExtractor()

    async def get_cached_context(self) -> Optional[MentorContext]:
        """Fetch today's cached context directly from Redis."""
        today_str = datetime.now(UTC).date().isoformat()
        key = f"mentor:context:today:{today_str}"
        redis_client = self._redis_manager.client
        data = await redis_client.get(key)
        if data:
            try:
                parsed = json.loads(data)
                # Parse date string
                parsed["date"] = datetime.strptime(parsed["date"], "%Y-%m-%d").date()
                return MentorContext(**parsed)
            except Exception as exc:
                logger.error("parse_cached_context_failed", error=str(exc))
        return None

    async def process_chat_message(self, session_id: UUID, user_message: str) -> ChatMessage:
        """Process chat message, update database, and update today's context in Redis."""
        # 1. Save user message to database
        user_msg = ChatMessage(
            session_id=session_id,
            role="user",
            content=user_message,
        )
        await self._repository.save_message(user_msg)

        # 2. Extract context
        extracted = self._extractor.extract_context(user_message)
        today = datetime.now(UTC).date()

        # Check database for today's context
        existing = await self._repository.get_context_for_date(today)
        if existing:
            # Overwrite fields with latest updates, append notes
            context = MentorContext(
                context_id=existing.context_id,
                date=today,
                bias=extracted.bias,
                focus=extracted.focus if extracted.focus != "General Trading" else existing.focus,
                avoid=extracted.avoid if extracted.avoid != "None" else existing.avoid,
                watch_levels=extracted.watch_levels if extracted.watch_levels else existing.watch_levels,
                context_confidence=extracted.confidence,
                raw_notes=existing.raw_notes + "\n" + user_message,
                created_at=existing.created_at,
            )
        else:
            context = MentorContext(
                date=today,
                bias=extracted.bias,
                focus=extracted.focus,
                avoid=extracted.avoid,
                watch_levels=extracted.watch_levels,
                context_confidence=extracted.confidence,
                raw_notes=user_message,
            )

        # Save today's context in DB
        await self._repository.save_context(context)

        # 3. Cache today's context in Redis (24-hour TTL)
        redis_client = self._redis_manager.client
        key = f"mentor:context:today:{today.isoformat()}"
        # Dump schema, converting dates to string
        dumped = context.model_dump()
        dumped["date"] = dumped["date"].isoformat()
        dumped["created_at"] = dumped["created_at"].isoformat()
        await redis_client.setex(key, 86400, json.dumps(dumped))

        # 4. Generate system response
        levels_str = ", ".join(map(str, context.watch_levels)) if context.watch_levels else "None"
        response_content = (
            f"Understood. Updated today's bias to {context.bias}. "
            f"Focus set to {context.focus}. "
            f"Watch levels: {levels_str}."
        )

        system_msg = ChatMessage(
            session_id=session_id,
            role="system",
            content=response_content,
        )
        await self._repository.save_message(system_msg)

        logger.info(
            "mentor_chat_processed",
            session_id=str(session_id),
            bias=context.bias,
            confidence=context.context_confidence,
        )
        return system_msg
