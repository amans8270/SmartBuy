"""Replay simulation service."""

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID, uuid4

import structlog

from backend.app.modules.replay.domain.entities import ReplaySession
from backend.app.modules.replay.repositories.replay_repository import ReplayRepository

logger = structlog.get_logger(__name__)


class ReplayService:
    """Manages active simulation replay sessions in memory."""

    def __init__(self, replay_repository: ReplayRepository) -> None:
        self._repository = replay_repository
        self._sessions: dict[UUID, ReplaySession] = {}

    async def load_replay(
        self,
        source_type: Literal["TRADE", "CORRELATION_ID", "TIME_RANGE"],
        source_id: str,
    ) -> ReplaySession:
        """Fetch historical events, initialize a replay session, and store in memory."""
        if source_type == "TRADE":
            events = await self._repository.get_events_for_trade(UUID(source_id))
        elif source_type == "CORRELATION_ID":
            events = await self._repository.get_events_for_correlation_id(UUID(source_id))
        elif source_type == "TIME_RANGE":
            # Expecting source_id to be 'start_iso,end_iso'
            parts = source_id.split(",")
            start = datetime.fromisoformat(parts[0])
            end = datetime.fromisoformat(parts[1])
            events = await self._repository.get_events_for_time_range(start, end)
        else:
            raise ValueError(f"Invalid replay source type: {source_type}")

        # Ensure events are sorted strictly by timestamp ASC
        # (Though database query sorts them, double check to satisfy constraints)
        events = sorted(events, key=lambda x: x.get("timestamp") or "")

        session = ReplaySession(
            session_id=uuid4(),
            source_type=source_type,
            source_id=source_id,
            events=events,
            current_index=0,
            status="LOADED",
            speed=1.0,
        )

        self._sessions[session.session_id] = session
        logger.info(
            "replay_session_loaded",
            session_id=str(session.session_id),
            event_count=len(events),
        )
        return session

    def get_session(self, session_id: UUID) -> Optional[ReplaySession]:
        """Retrieve an active replay session from memory."""
        return self._sessions.get(session_id)
