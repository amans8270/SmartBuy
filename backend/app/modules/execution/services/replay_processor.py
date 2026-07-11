"""Replay processor for dry-reconstructing execution workflow history."""

from __future__ import annotations

from uuid import UUID

import structlog

from backend.app.modules.execution.domain.entities import ExecutionHistoryItem
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository

logger = structlog.get_logger(__name__)


class ReplayProcessor:
    """Reconstructs state transition histories for execution sessions without broker side-effects."""

    def __init__(self, repository: ExecutionRepository) -> None:
        self._repo = repository

    async def replay_session(self, execution_id: UUID) -> list[str]:
        """Fetch status transitions and play them back sequentially. Returns state history path."""
        history_items = await self._repo.get_history(execution_id)
        if not history_items:
            logger.info("no_execution_history_found_for_replay", execution_id=str(execution_id))
            return []

        # Playback states
        state_path: list[str] = []
        if history_items:
            state_path.append(history_items[0].old_status)

        for item in history_items:
            state_path.append(item.new_status)

        logger.info(
            "execution_replay_reconstructed",
            execution_id=str(execution_id),
            path=" -> ".join(state_path),
        )
        return state_path
