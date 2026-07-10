"""State machine tests."""

from uuid import uuid4

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import StateTransition, SystemState
from backend.app.core.state_machine.recovery import StateRecoveryService
from backend.app.core.state_machine.repository import StateRepository, _transition_from_record
from backend.app.core.state_machine.transitions import StateTransitionMatrix
from backend.app.shared.events.domain_event import DomainEvent


def test_system_state_has_required_states() -> None:
    assert [state.value for state in SystemState] == [
        "INITIALIZATION",
        "PRE_MARKET",
        "MARKET_ANALYSIS",
        "SIGNAL_CANDIDATE",
        "RESEARCH_COMPLETE",
        "DECISION_PENDING",
        "RISK_VALIDATION",
        "CONSTITUTION_VALIDATION",
        "USER_APPROVAL",
        "ORDER_EXECUTION",
        "POSITION_ACTIVE",
        "POSITION_MANAGEMENT",
        "POSITION_EXIT",
        "POST_TRADE_ANALYSIS",
    ]


def test_transition_matrix_validates_allowed_and_rejected_transitions() -> None:
    matrix = StateTransitionMatrix()

    assert matrix.is_valid_transition(SystemState.INITIALIZATION, SystemState.PRE_MARKET)
    assert matrix.get_allowed_transitions(SystemState.USER_APPROVAL) == [
        SystemState.ORDER_EXECUTION,
        SystemState.DECISION_PENDING,
        SystemState.PRE_MARKET,
    ]
    assert matrix.validate_transition(
        SystemState.INITIALIZATION,
        SystemState.PRE_MARKET,
    ).is_ok
    rejected = matrix.validate_transition(
        SystemState.INITIALIZATION,
        SystemState.ORDER_EXECUTION,
    )
    assert rejected.is_err
    assert rejected.value is False
    assert "Invalid transition" in rejected.error


async def test_state_machine_initializes_and_transitions_atomically() -> None:
    repository = FakeStateRepository()
    publisher = FakeEventPublisher()
    machine = StateMachine(state_repository=repository, event_publisher=publisher)
    workflow_id = uuid4()
    correlation_id = uuid4()
    machine.set_correlation_id(correlation_id)

    await machine.initialize(workflow_id)
    await machine.transition_to(SystemState.PRE_MARKET, "MarketPreparing", "market")

    assert machine.get_workflow_id() == workflow_id
    assert machine.get_correlation_id() == correlation_id
    assert machine.get_current_state() == SystemState.PRE_MARKET
    assert machine.can_transition_to(SystemState.MARKET_ANALYSIS)
    assert machine.is_in_state(SystemState.PRE_MARKET)
    assert [transition.next_state for transition in repository.transitions] == [
        SystemState.INITIALIZATION,
        SystemState.PRE_MARKET,
    ]
    assert [event.event_name for event in publisher.events] == [
        "InitializationEntered",
        "InitializationExited",
        "PreMarketEntered",
    ]


async def test_state_machine_rejects_invalid_transition_and_publishes_event() -> None:
    repository = FakeStateRepository()
    publisher = FakeEventPublisher()
    machine = StateMachine(state_repository=repository, event_publisher=publisher)
    await machine.initialize(uuid4())

    with pytest.raises(ValueError):
        await machine.transition_to(SystemState.ORDER_EXECUTION, "TooSoon", "test")

    assert machine.get_current_state() == SystemState.INITIALIZATION
    assert len(repository.transitions) == 1
    assert publisher.events[-1].event_name == "TransitionRejected"


async def test_state_machine_publishes_state_failed_when_persistence_fails() -> None:
    repository = FakeStateRepository()
    publisher = FakeEventPublisher()
    machine = StateMachine(state_repository=repository, event_publisher=publisher)
    await machine.initialize(uuid4())
    repository.fail = True

    with pytest.raises(RuntimeError, match="database failed"):
        await machine.transition_to(SystemState.PRE_MARKET, "MarketPreparing", "market")

    assert machine.get_current_state() == SystemState.INITIALIZATION
    assert publisher.events[-1].event_name == "StateFailed"


def test_state_machine_restore_and_timeouts() -> None:
    workflow_id = uuid4()
    correlation_id = uuid4()
    transition = StateTransition(
        workflow_id=workflow_id,
        correlation_id=correlation_id,
        previous_state=SystemState.INITIALIZATION,
        next_state=SystemState.USER_APPROVAL,
        trigger_event="ApprovalNeeded",
        initiating_module="approval",
    )
    machine = StateMachine(
        settings=Settings(
            environment=Environment.TEST,
            state_user_approval_timeout_seconds=12,
            state_order_execution_timeout_seconds=8,
            state_position_exit_timeout_seconds=6,
        ),
    )

    machine.restore(workflow_id=workflow_id, transitions=[transition])

    assert machine.get_current_state() == SystemState.USER_APPROVAL
    assert machine.get_transition_history() == [transition]
    assert machine.get_timeout_seconds(SystemState.USER_APPROVAL) == 12
    assert machine.get_timeout_seconds(SystemState.ORDER_EXECUTION) == 8
    assert machine.get_timeout_seconds(SystemState.POSITION_EXIT) == 6
    assert machine.get_timeout_seconds(SystemState.PRE_MARKET) is None


async def test_state_repository_recover_workflow_uses_persisted_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workflow_id = uuid4()
    transition = StateTransition(
        workflow_id=workflow_id,
        correlation_id=uuid4(),
        previous_state=SystemState.INITIALIZATION,
        next_state=SystemState.PRE_MARKET,
        trigger_event="MarketPreparing",
        initiating_module="market",
    )
    repository = StateRepository(FakeDatabaseManager(FakeStateSession()))  # type: ignore[arg-type]

    async def fake_history(_workflow_id: object) -> list[StateTransition]:
        return [transition]

    monkeypatch.setattr(repository, "get_workflow_history", fake_history)

    machine = await repository.recover_workflow(workflow_id)

    assert machine.get_current_state() == SystemState.PRE_MARKET
    assert machine.get_workflow_id() == workflow_id


async def test_state_recovery_service_recovers_latest_workflow_with_checks() -> None:
    workflow_id = uuid4()
    recovered_machine = StateMachine()
    recovered_machine.restore(
        workflow_id=workflow_id,
        transitions=[
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=uuid4(),
                previous_state=SystemState.INITIALIZATION,
                next_state=SystemState.POSITION_ACTIVE,
                trigger_event="PositionOpened",
                initiating_module="position",
            ),
        ],
    )
    state_repository = FakeRecoveringStateRepository(workflow_id, recovered_machine)
    event_repository = FakeEventStoreRepository(
        {
            "PositionOpened": [
                DomainEvent(
                    event_name="PositionOpened",
                    correlation_id=uuid4(),
                    source_module="position",
                    payload={"position_id": "pos-1"},
                ),
            ],
            "UserApprovalRequested": [
                DomainEvent(
                    event_name="UserApprovalRequested",
                    correlation_id=uuid4(),
                    source_module="approval",
                    payload={"approval_request_id": "approval-1"},
                ),
            ],
            "OrderSubmitted": [
                DomainEvent(
                    event_name="OrderSubmitted",
                    correlation_id=uuid4(),
                    source_module="execution",
                    payload={"order_id": "order-1"},
                ),
            ],
        },
    )
    service = StateRecoveryService(
        state_repository,  # type: ignore[arg-type]
        event_repository,  # type: ignore[arg-type]
    )

    machine = await service.recover_active_workflow()
    await service.recover_from_restart()

    assert machine is recovered_machine
    assert event_repository.requested_names == [
        "PositionOpened",
        "PositionClosed",
        "UserApprovalRequested",
        "UserApproved",
        "UserRejected",
        "ApprovalExpired",
        "OrderSubmitted",
        "OrderFilled",
        "OrderRejected",
        "OrderCancelled",
        "ExecutionCompleted",
        "PositionOpened",
        "PositionClosed",
        "UserApprovalRequested",
        "UserApproved",
        "UserRejected",
        "ApprovalExpired",
        "OrderSubmitted",
        "OrderFilled",
        "OrderRejected",
        "OrderCancelled",
        "ExecutionCompleted",
    ]


async def test_state_recovery_service_returns_none_without_workflow() -> None:
    service = StateRecoveryService(
        FakeRecoveringStateRepository(None, None),  # type: ignore[arg-type]
        FakeEventStoreRepository({}),  # type: ignore[arg-type]
    )

    assert await service.recover_active_workflow() is None


def test_transition_from_record_maps_database_values() -> None:
    transition = StateTransition(
        workflow_id=uuid4(),
        correlation_id=uuid4(),
        previous_state=SystemState.INITIALIZATION,
        next_state=SystemState.PRE_MARKET,
        trigger_event="MarketPreparing",
        initiating_module="market",
        metadata={"symbol": "NIFTY"},
    )
    record = type(
        "Record",
        (),
        {
            "transition_id": transition.transition_id,
            "workflow_id": transition.workflow_id,
            "correlation_id": transition.correlation_id,
            "previous_state": transition.previous_state.value,
            "next_state": transition.next_state.value,
            "trigger_event": transition.trigger_event,
            "initiating_module": transition.initiating_module,
            "timestamp": transition.timestamp,
            "metadata_": transition.metadata,
        },
    )()

    assert _transition_from_record(record) == transition


class FakeStateRepository:
    """Fake transition repository."""

    def __init__(self) -> None:
        self.transitions: list[StateTransition] = []
        self.fail = False

    async def save_transition(self, transition: StateTransition) -> None:
        if self.fail:
            raise RuntimeError("database failed")
        self.transitions.append(transition)


class FakeEventPublisher:
    """Fake event publisher."""

    def __init__(self) -> None:
        self.events: list[DomainEvent] = []

    async def publish(self, event: DomainEvent) -> None:
        self.events.append(event)


class FakeRecoveringStateRepository:
    """Fake recovery repository."""

    def __init__(self, workflow_id: object, machine: StateMachine | None) -> None:
        self.workflow_id = workflow_id
        self.machine = machine

    async def get_latest_workflow_id(self) -> object:
        return self.workflow_id

    async def recover_workflow(self, _workflow_id: object) -> StateMachine:
        if self.machine is None:
            raise AssertionError("no machine configured")
        return self.machine


class FakeEventStoreRepository:
    """Fake event-store repository."""

    def __init__(self, events_by_name: dict[str, list[DomainEvent]]) -> None:
        self.events_by_name = events_by_name
        self.requested_names: list[str] = []

    async def get_by_event_name(self, event_name: str, _limit: int) -> list[DomainEvent]:
        self.requested_names.append(event_name)
        return self.events_by_name.get(event_name, [])


class FakeDatabaseManager:
    """Fake database manager."""

    def __init__(self, session: "FakeStateSession") -> None:
        self._session = session

    def session(self) -> "FakeStateSessionContext":
        return FakeStateSessionContext(self._session)


class FakeStateSessionContext:
    """Fake state session context."""

    def __init__(self, session: "FakeStateSession") -> None:
        self._session = session

    async def __aenter__(self) -> "FakeStateSession":
        return self._session

    async def __aexit__(self, *_args: object) -> None:
        return None


class FakeStateSession:
    """Fake state session."""
