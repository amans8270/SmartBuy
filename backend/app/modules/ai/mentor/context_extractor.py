"""Mentor AI context extractor using LLM."""

import json
from typing import Literal, Optional
from pydantic import BaseModel, Field, ValidationError
import structlog

from backend.app.modules.ai.mentor.prompts.mentor_prompts import MENTOR_CONTEXT_EXTRACTION_SYSTEM_PROMPT
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class ExtractedMentorContext(BaseModel):
    """Structured trading intent and emotional state context extracted from user notes/chat."""

    bias: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    focus: Optional[str] = None
    avoid: Optional[str] = None
    watch_levels: list[float] = Field(default_factory=list)
    emotional_state: Literal["CALM", "FOMO", "REVENGE", "ANXIOUS", "NEUTRAL"]


class ContextExtractor:
    """Uses LLM to extract structured context and emotional state from chat history/messages."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def extract(self, session_history: str) -> ExtractedMentorContext:
        """Analyze notes/chat logs to build structured ExtractedMentorContext."""
        try:
            raw_response = await self._llm_client.complete(
                MENTOR_CONTEXT_EXTRACTION_SYSTEM_PROMPT,
                session_history,
            )
            cleaned = raw_response.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

            return ExtractedMentorContext.model_validate_json(cleaned, strict=True)
        except ValidationError as exc:
            logger.warn("mentor_llm_context_extractor_validation_failed", error=str(exc))
            return ExtractedMentorContext(
                bias="NEUTRAL",
                focus=None,
                avoid=None,
                watch_levels=[],
                emotional_state="NEUTRAL",
            )
        except Exception as exc:
            logger.warn("mentor_llm_context_extractor_failed", error=str(exc))
            # Safe default fallback
            return ExtractedMentorContext(
                bias="NEUTRAL",
                focus=None,
                avoid=None,
                watch_levels=[],
                emotional_state="NEUTRAL",
            )
