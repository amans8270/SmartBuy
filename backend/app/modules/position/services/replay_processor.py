"""Replay processor for dry-running historical position transitions."""

from __future__ import annotations

from typing import List
from uuid import UUID

import structlog

from backend.app.modules.position.repositories.position_repository import PositionRepository

logger = structlog.get_logger(__name__)


class ReplayProcessor:
    """Safely reconstructs historical position lifecycles from database logs without executing trades."""

    def __init__(self, repository: PositionRepository) -> None:
        self._repo = repository

    async def replay_position_history(self, position_id: UUID) -> List[dict]:
        """Fetch and trace historical transitions and stop-loss changes for a position."""
        timeline = await self._repo.get_timeline(position_id)
        path = []

        for item in timeline:
            path.append({
                "timestamp": item.timestamp.isoformat(),
                "event_type": item.event_type,
                "message": item.message,
            })

        logger.info("replayed_historical_position", position_id=str(position_id), events_count=len(path))
        return path
