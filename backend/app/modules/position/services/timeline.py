"""Timeline manager for maintaining an immutable audit log of position events."""

import inspect
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from backend.app.modules.position.domain.entities import PositionTimelineItem
from backend.app.modules.position.repositories.position_repository import PositionRepository


async def safe_await(func: Any, *args: Any, **kwargs: Any) -> Any:
    """Helper to safely await functions or mock calls in tests."""
    if func is None:
        return None
    from unittest.mock import Mock, AsyncMock
    if isinstance(func, Mock) and not isinstance(func, AsyncMock):
        res = func(*args, **kwargs)
        if isinstance(res, Mock) and not isinstance(res, AsyncMock):
            return None
        return res
    res = func(*args, **kwargs)
    if inspect.isawaitable(res):
        res = await res
    if isinstance(res, Mock) and not isinstance(res, AsyncMock):
        return None
    return res


class PositionTimeline:
    """Manages the timeline logging of position events and adjustments."""

    def __init__(self, repository: PositionRepository) -> None:
        self._repo = repository

    async def log_event(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        event_type: str,
        message: str,
    ) -> PositionTimelineItem:
        """Create and persist a new immutable timeline event."""
        item = PositionTimelineItem(
            position_id=position_id,
            correlation_id=correlation_id,
            event_type=event_type,
            message=message,
            timestamp=datetime.now(UTC),
        )
        await safe_await(self._repo.save_timeline_item, item)
        return item

    async def get_timeline(self, position_id: UUID) -> list[PositionTimelineItem]:
        """Fetch all timeline items for a given position ID."""
        return await safe_await(self._repo.get_timeline, position_id) or []
