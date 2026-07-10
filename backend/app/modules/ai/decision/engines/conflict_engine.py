"""Decision Department Conflict Engine."""

import structlog
from backend.app.modules.ai.decision.prompts.decision_prompts import DECISION_CONFLICT_SYSTEM_PROMPT
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class ConflictEngine:
    """Scans agent reports for contradictions using LLM."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def scan_conflicts(self, context: dict) -> list[str]:
        """Ask LLM to find conflicts in the reports."""
        user_prompt = f"Analyze research reports and detail conflicts:\n{context}"

        try:
            raw_response = await self._llm_client.complete(
                DECISION_CONFLICT_SYSTEM_PROMPT,
                user_prompt,
            )
            cleaned = raw_response.strip()
            if not cleaned or cleaned.upper() == "NONE":
                return []

            # Parse lines as conflict strings
            lines = [line.strip("-* ").strip() for line in cleaned.split("\n") if line.strip()]
            return [line for line in lines if line and line.upper() != "NONE"]
        except Exception as exc:
            logger.warn("conflict_engine_failed", error=str(exc))
            return []
