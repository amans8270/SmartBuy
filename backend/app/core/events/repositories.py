"""Event-store and dead-letter repository implementations."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select, update
from sqlalchemy.sql import Executable

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import DeadLetterQueueRecord, EventStoreRecord
from backend.app.shared.events.domain_event import DomainEvent


class DeadLetterEntry(BaseModel):
    """A failed event awaiting manual or automated resolution."""

    model_config = ConfigDict(frozen=True)

    dlq_id: UUID
    event_id: UUID | None
    original_event: DomainEvent
    reason: str
    retry_count: int
    failure_timestamp: datetime
    module: str
    status: str
    resolved_at: datetime | None = None

    @property
    def event(self) -> DomainEvent:
        """Return the original event using a short alias."""

        return self.original_event


class EventStoreRepository:
    """Append-only repository for persisted domain events."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def append(self, event: DomainEvent) -> None:
        """Persist a domain event envelope."""

        async with self._database_manager.session() as session:
            session.add(
                EventStoreRecord(
                    event_id=event.event_id,
                    event_name=event.event_name,
                    event_version=event.event_version,
                    timestamp=event.timestamp,
                    correlation_id=event.correlation_id,
                    causation_id=event.causation_id,
                    source_module=event.source_module,
                    source_service=event.source_service,
                    aggregate_id=event.aggregate_id,
                    payload=event.payload,
                    metadata_=event.metadata,
                ),
            )
            await session.commit()

    async def get_by_event_id(self, event_id: UUID) -> DomainEvent | None:
        """Return an event by its unique event id."""

        async with self._database_manager.session() as session:
            record = await session.get(EventStoreRecord, event_id)
            return _event_from_record(record) if record else None

    async def get_by_correlation_id(self, correlation_id: UUID) -> list[DomainEvent]:
        """Return all events in a correlation chain."""

        return await self._list_events(
            select(EventStoreRecord)
            .where(EventStoreRecord.correlation_id == correlation_id)
            .order_by(EventStoreRecord.timestamp.asc()),
        )

    async def get_by_aggregate_id(self, aggregate_id: UUID) -> list[DomainEvent]:
        """Return all events for a domain aggregate."""

        return await self._list_events(
            select(EventStoreRecord)
            .where(EventStoreRecord.aggregate_id == aggregate_id)
            .order_by(EventStoreRecord.timestamp.asc()),
        )

    async def get_by_event_name(self, event_name: str, limit: int) -> list[DomainEvent]:
        """Return recent events matching an event name."""

        return await self._list_events(
            select(EventStoreRecord)
            .where(EventStoreRecord.event_name == event_name)
            .order_by(EventStoreRecord.timestamp.desc())
            .limit(limit),
        )

    async def get_by_time_range(self, start: datetime, end: datetime) -> list[DomainEvent]:
        """Return events whose timestamps are within an inclusive time range."""

        return await self._list_events(
            select(EventStoreRecord)
            .where(EventStoreRecord.timestamp >= start, EventStoreRecord.timestamp <= end)
            .order_by(EventStoreRecord.timestamp.asc()),
        )

    async def get_workflow_events(self, correlation_id: UUID) -> list[DomainEvent]:
        """Return workflow events ordered by event timestamp."""

        return await self.get_by_correlation_id(correlation_id)

    async def _list_events(self, statement: Executable) -> list[DomainEvent]:
        async with self._database_manager.session() as session:
            result = await session.execute(statement)
            return [_event_from_record(record) for record in result.scalars()]


class DeadLetterQueueRepository:
    """Repository for failed events that exceeded automatic handling."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def add_to_dlq(self, event: DomainEvent, reason: str, module: str) -> None:
        """Add a failed event to the dead-letter queue."""

        retry_count = event.metadata.get("retry_count", 0)
        async with self._database_manager.session() as session:
            session.add(
                DeadLetterQueueRecord(
                    dlq_id=uuid4(),
                    event_id=event.event_id,
                    original_event=event.model_dump(mode="json"),
                    failure_reason=reason,
                    retry_count=retry_count if isinstance(retry_count, int) else 0,
                    failure_timestamp=datetime.now(UTC),
                    processing_module=module,
                    status="pending",
                ),
            )
            await session.commit()

    async def get_pending(self) -> list[DeadLetterEntry]:
        """Return pending dead-letter entries in oldest-first order."""

        return await self._list_entries(
            select(DeadLetterQueueRecord)
            .where(DeadLetterQueueRecord.status == "pending")
            .order_by(DeadLetterQueueRecord.failure_timestamp.asc()),
        )

    async def mark_resolved(self, dlq_id: UUID) -> None:
        """Mark a dead-letter entry as resolved."""

        async with self._database_manager.session() as session:
            await session.execute(
                update(DeadLetterQueueRecord)
                .where(DeadLetterQueueRecord.dlq_id == dlq_id)
                .values(status="resolved", resolved_at=datetime.now(UTC)),
            )
            await session.commit()

    async def get_by_module(self, module: str) -> list[DeadLetterEntry]:
        """Return dead-letter entries for a processing module."""

        return await self._list_entries(
            select(DeadLetterQueueRecord)
            .where(DeadLetterQueueRecord.processing_module == module)
            .order_by(DeadLetterQueueRecord.failure_timestamp.asc()),
        )

    async def count_pending(self) -> int:
        """Return the number of unresolved dead-letter entries."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(func.count()).select_from(DeadLetterQueueRecord).where(
                    DeadLetterQueueRecord.status == "pending",
                ),
            )
            return int(result.scalar_one())

    async def _list_entries(self, statement: Executable) -> list[DeadLetterEntry]:
        async with self._database_manager.session() as session:
            result = await session.execute(statement)
            return [_dlq_entry_from_record(record) for record in result.scalars()]


def _event_from_record(record: EventStoreRecord) -> DomainEvent:
    return DomainEvent(
        event_id=record.event_id,
        event_name=record.event_name,
        event_version=record.event_version,
        timestamp=record.timestamp,
        correlation_id=record.correlation_id,
        causation_id=record.causation_id,
        source_module=record.source_module,
        source_service=record.source_service,
        aggregate_id=record.aggregate_id,
        payload=record.payload or {},
        metadata=record.metadata_ or {},
    )


def _event_from_payload(payload: dict[str, Any]) -> DomainEvent:
    fields = DomainEvent.model_fields
    return DomainEvent.model_validate(
        {key: value for key, value in payload.items() if key in fields},
    )


def _dlq_entry_from_record(record: DeadLetterQueueRecord) -> DeadLetterEntry:
    return DeadLetterEntry(
        dlq_id=record.dlq_id,
        event_id=record.event_id,
        original_event=_event_from_payload(record.original_event),
        reason=record.failure_reason,
        retry_count=record.retry_count,
        failure_timestamp=record.failure_timestamp,
        module=record.processing_module,
        status=record.status,
        resolved_at=record.resolved_at,
    )
