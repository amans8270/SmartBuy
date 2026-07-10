"""Replay database repository fetching historical event store records."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, or_

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import EventStoreRecord, PositionRecord


class ReplayRepository:
    """Persistence boundary for querying historical trade events from event store."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get_events_for_trade(self, position_id: UUID) -> list[dict]:
        """Fetch all events related to a position and its preceding workflow context."""
        async with self._database_manager.session() as session:
            # 1. Retrieve correlation_id from positions table
            pos_result = await session.execute(
                select(PositionRecord).where(PositionRecord.position_id == position_id).limit(1)
            )
            pos_rec = pos_result.scalar_one_or_none()
            
            correlation_id = pos_rec.correlation_id if pos_rec else None

            # 2. Query event store for matching correlation_id or aggregate_id = position_id
            conditions = []
            if correlation_id:
                conditions.append(EventStoreRecord.correlation_id == correlation_id)
            conditions.append(EventStoreRecord.aggregate_id == position_id)

            if not conditions:
                return []

            stmt = (
                select(EventStoreRecord)
                .where(or_(*conditions))
                .order_by(EventStoreRecord.timestamp.asc())
            )
            result = await session.execute(stmt)
            records = result.scalars().all()

            return [
                {
                    "event_id": str(r.event_id),
                    "event_name": r.event_name,
                    "event_version": r.event_version,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                    "correlation_id": str(r.correlation_id),
                    "source_module": r.source_module,
                    "payload": r.payload,
                    "metadata": r.metadata_,
                }
                for r in records
            ]

    async def get_events_for_correlation_id(self, correlation_id: UUID) -> list[dict]:
        """Fetch all events matching a correlation ID sorted chronologically."""
        async with self._database_manager.session() as session:
            stmt = (
                select(EventStoreRecord)
                .where(EventStoreRecord.correlation_id == correlation_id)
                .order_by(EventStoreRecord.timestamp.asc())
            )
            result = await session.execute(stmt)
            records = result.scalars().all()
            return [
                {
                    "event_id": str(r.event_id),
                    "event_name": r.event_name,
                    "event_version": r.event_version,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                    "correlation_id": str(r.correlation_id),
                    "source_module": r.source_module,
                    "payload": r.payload,
                    "metadata": r.metadata_,
                }
                for r in records
            ]

    async def get_events_for_time_range(self, start: datetime, end: datetime) -> list[dict]:
        """Fetch all events in a specific time range sorted chronologically."""
        async with self._database_manager.session() as session:
            stmt = (
                select(EventStoreRecord)
                .where(EventStoreRecord.timestamp >= start, EventStoreRecord.timestamp <= end)
                .order_by(EventStoreRecord.timestamp.asc())
            )
            result = await session.execute(stmt)
            records = result.scalars().all()
            return [
                {
                    "event_id": str(r.event_id),
                    "event_name": r.event_name,
                    "event_version": r.event_version,
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                    "correlation_id": str(r.correlation_id),
                    "source_module": r.source_module,
                    "payload": r.payload,
                    "metadata": r.metadata_,
                }
                for r in records
            ]
