"""Event repository tests."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from backend.app.core.events.repositories import (
    DeadLetterQueueRepository,
    EventStoreRepository,
)
from backend.app.shared.events.domain_event import DomainEvent


async def test_event_store_repository_append_and_queries() -> None:
    event = DomainEvent(
        event_name="DemoEvent",
        correlation_id=uuid4(),
        source_module="demo",
        aggregate_id=uuid4(),
        payload={"value": 1},
    )
    record = event_record(event)
    session = FakeSession(records=[record], get_record=record)
    repository = EventStoreRepository(FakeDatabaseManager(session))  # type: ignore[arg-type]

    await repository.append(event)

    assert session.added[0].event_id == event.event_id
    assert session.commits == 1
    assert await repository.get_by_event_id(event.event_id) == event
    assert await repository.get_by_correlation_id(event.correlation_id) == [event]
    assert await repository.get_by_aggregate_id(event.aggregate_id) == [event]
    assert await repository.get_by_event_name("DemoEvent", 10) == [event]
    assert await repository.get_by_time_range(event.timestamp, event.timestamp) == [event]
    assert await repository.get_workflow_events(event.correlation_id) == [event]


async def test_event_store_repository_returns_none_for_missing_event() -> None:
    repository = EventStoreRepository(FakeDatabaseManager(FakeSession()))  # type: ignore[arg-type]

    assert await repository.get_by_event_id(uuid4()) is None


async def test_dead_letter_repository_add_query_resolve_and_count() -> None:
    event = DomainEvent(
        event_name="DemoEvent",
        correlation_id=uuid4(),
        source_module="demo",
        metadata={"retry_count": 3},
    )
    record = SimpleNamespace(
        dlq_id=uuid4(),
        event_id=event.event_id,
        original_event=event.model_dump(mode="json"),
        failure_reason="boom",
        retry_count=3,
        failure_timestamp=datetime.now(UTC),
        processing_module="demo",
        status="pending",
        resolved_at=None,
    )
    session = FakeSession(records=[record], scalar=1)
    repository = DeadLetterQueueRepository(FakeDatabaseManager(session))  # type: ignore[arg-type]

    await repository.add_to_dlq(event, "boom", "demo")
    pending = await repository.get_pending()
    by_module = await repository.get_by_module("demo")
    await repository.mark_resolved(record.dlq_id)
    count = await repository.count_pending()

    assert session.added[0].event_id == event.event_id
    assert pending[0].original_event == event
    assert pending[0].event == event
    assert by_module[0].module == "demo"
    assert session.commits == 2
    assert count == 1


def event_record(event: DomainEvent) -> SimpleNamespace:
    """Build a lightweight event-store record."""

    return SimpleNamespace(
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
    )


class FakeDatabaseManager:
    """Fake database manager with a single session."""

    def __init__(self, session: "FakeSession") -> None:
        self._session = session

    def session(self) -> "FakeSessionContext":
        return FakeSessionContext(self._session)


class FakeSessionContext:
    """Async context manager for fake sessions."""

    def __init__(self, session: "FakeSession") -> None:
        self._session = session

    async def __aenter__(self) -> "FakeSession":
        return self._session

    async def __aexit__(self, *_args: object) -> None:
        return None


class FakeSession:
    """Fake SQLAlchemy session."""

    def __init__(
        self,
        *,
        records: list[object] | None = None,
        get_record: object | None = None,
        scalar: int = 0,
    ) -> None:
        self.records = records or []
        self.get_record = get_record
        self.scalar = scalar
        self.added: list[object] = []
        self.commits = 0
        self.executed: list[object] = []

    def add(self, record: object) -> None:
        self.added.append(record)

    async def commit(self) -> None:
        self.commits += 1

    async def get(self, _model: object, _identifier: object) -> object | None:
        return self.get_record

    async def execute(self, statement: object) -> "FakeResult":
        self.executed.append(statement)
        return FakeResult(self.records, self.scalar)


class FakeResult:
    """Fake SQLAlchemy result."""

    def __init__(self, records: list[object], scalar: int) -> None:
        self._records = records
        self._scalar = scalar

    def scalars(self) -> list[object]:
        return self._records

    def scalar_one(self) -> int:
        return self._scalar
