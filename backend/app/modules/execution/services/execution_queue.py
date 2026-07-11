"""Active execution workflow tracker queue."""

from __future__ import annotations

from typing import Set
from uuid import UUID

import structlog

logger = structlog.get_logger(__name__)


class ExecutionQueue:
    """Tracks active, in-flight execution session IDs to prevent race conditions and concurrent overlap."""

    def __init__(self) -> None:
        self._active_ids: Set[UUID] = set()

    def register(self, execution_id: UUID) -> bool:
        """Register a session as active. Returns False if already registered."""
        if execution_id in self._active_ids:
            return False
        self._active_ids.add(execution_id)
        logger.debug("execution_session_registered_in_queue", execution_id=str(execution_id))
        return True

    def deregister(self, execution_id: UUID) -> None:
        """Remove session registration from active queue."""
        self._active_ids.discard(execution_id)
        logger.debug("execution_session_deregistered_from_queue", execution_id=str(execution_id))

    def is_active(self, execution_id: UUID) -> bool:
        """Check if a session is currently registered in queue."""
        return execution_id in self._active_ids

    def get_active_count(self) -> int:
        """Get total active in-flight executions."""
        return len(self._active_ids)
