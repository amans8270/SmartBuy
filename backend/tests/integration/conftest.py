"""Test fixtures, InMemoryEventBus, and bootstrap helpers for integration tests.

CRITICAL: No real RabbitMQ, Redis, or PostgreSQL connections are used.
All infrastructure is replaced by in-memory doubles for determinism and speed.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
import structlog

from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import StateTransition, SystemState
from backend.app.shared.events.approval import (
    UserApprovalRequested,
    UserApproved,
    UserRejected,
)
from backend.app.shared.events.constitution import (
    ConstitutionApproved,
    ConstitutionRejected,
)
from backend.app.shared.events.decision import (
    DecisionCompleted,
    RecommendationCreated,
)
from backend.app.shared.events.domain_event import DomainEvent
from backend.app.shared.events.execution import (
    ExecutionCompleted,
    ExecutionFailed,
    ExecutionRequested,
    OrderFilled,
    OrderSubmitted,
)
from backend.app.shared.events.position import (
    ExitTriggered,
    PositionClosed,
    PositionOpened,
)
from backend.app.shared.events.risk import RiskApproved, RiskRejected
from backend.app.shared.events.strategy import SignalDetected

logger = structlog.get_logger(__name__)

EventHandler = Callable[[DomainEvent], Awaitable[None] | None]


# ---------------------------------------------------------------------------
# InMemoryEventBus — deterministic, synchronous event dispatch
# ---------------------------------------------------------------------------


class InMemoryEventBus:
    """In-memory event bus that synchronously dispatches events to handlers.

    Replaces both ``EventPublisher`` and ``EventSubscriber`` for tests.
    Events are dispatched in order, handlers execute inline (awaited if async),
    and every published event is captured for assertion.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._published: list[DomainEvent] = []
        self._dispatching: bool = False
        self._deferred: list[DomainEvent] = []

    # -- Publishing ----------------------------------------------------------

    async def publish(self, event: DomainEvent) -> None:
        """Publish an event, dispatching to all registered handlers.

        If called during handler execution (re-entrant), the event is
        queued and dispatched after the current dispatch completes. This
        prevents infinite recursion while preserving causal ordering.
        """
        self._published.append(event)

        if self._dispatching:
            self._deferred.append(event)
            return

        self._dispatching = True
        try:
            await self._dispatch(event)
            # Drain deferred events published by handlers
            while self._deferred:
                deferred = self._deferred.pop(0)
                await self._dispatch(deferred)
        finally:
            self._dispatching = False

    async def _dispatch(self, event: DomainEvent) -> None:
        handlers = self._handlers.get(event.event_name, [])
        for handler in handlers:
            result = handler(event)
            if asyncio.iscoroutine(result) or asyncio.isfuture(result):
                await result

    # -- Subscribing ---------------------------------------------------------

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        """Register a handler for a specific event name."""
        self._handlers[event_name].append(handler)

    # -- Query / Assertions --------------------------------------------------

    @property
    def events(self) -> list[DomainEvent]:
        """Return all published events in chronological order."""
        return list(self._published)

    def events_named(self, name: str) -> list[DomainEvent]:
        """Return all events with a specific event_name."""
        return [e for e in self._published if e.event_name == name]

    def has_event(self, name: str) -> bool:
        """Return whether at least one event with the given name was published."""
        return any(e.event_name == name for e in self._published)

    def last_event(self, name: str) -> DomainEvent | None:
        """Return the most recent event with the given name, or None."""
        matches = self.events_named(name)
        return matches[-1] if matches else None

    def event_names(self) -> list[str]:
        """Return ordered list of published event names (with duplicates)."""
        return [e.event_name for e in self._published]

    def clear(self) -> None:
        """Reset all published events."""
        self._published.clear()
        self._deferred.clear()

    @property
    def count(self) -> int:
        return len(self._published)


# ---------------------------------------------------------------------------
# InMemoryEventPublisher — adapts InMemoryEventBus to the EventPublisher API
# ---------------------------------------------------------------------------


class InMemoryEventPublisher:
    """Wraps InMemoryEventBus with the same interface as ``EventPublisher``."""

    def __init__(self, bus: InMemoryEventBus) -> None:
        self._bus = bus

    async def publish(self, event: DomainEvent) -> None:
        await self._bus.publish(event)


# ---------------------------------------------------------------------------
# Test System Bootstrap
# ---------------------------------------------------------------------------


@dataclass
class TestSystem:
    """Wired-up test system with all in-memory components.

    Usage in tests::

        system = await bootstrap_test_system()
        await system.state_machine.initialize(uuid4())
        await system.transition(SystemState.PRE_MARKET, "TestSetup")
        await system.emit(some_event)
        assert system.bus.has_event("SomeEvent")
    """

    bus: InMemoryEventBus
    publisher: InMemoryEventPublisher
    state_machine: StateMachine
    workflow_id: UUID = field(default_factory=uuid4)
    correlation_id: UUID = field(default_factory=uuid4)

    async def initialize(self) -> None:
        """Initialize the state machine with the workflow and correlation IDs."""
        self.state_machine.set_correlation_id(self.correlation_id)
        await self.state_machine.initialize(self.workflow_id)

    async def transition(
        self,
        to_state: SystemState,
        trigger: str = "TestTrigger",
        module: str = "test",
    ) -> None:
        """Convenience method to transition the state machine."""
        await self.state_machine.transition_to(to_state, trigger, module)

    async def emit(self, event: DomainEvent) -> None:
        """Publish an event through the bus."""
        await self.publisher.publish(event)

    @property
    def current_state(self) -> SystemState:
        return self.state_machine.get_current_state()


async def bootstrap_test_system() -> TestSystem:
    """Create a fully wired in-memory test system.

    The state machine uses:
    - No state repository (in-memory only)
    - An InMemoryEventPublisher backed by the shared InMemoryEventBus
    - Default StateTransitionMatrix (production rules)
    """
    bus = InMemoryEventBus()
    publisher = InMemoryEventPublisher(bus)

    state_machine = StateMachine(
        state_repository=None,
        event_publisher=publisher,
        transition_matrix=None,  # Uses default production matrix
        settings=None,  # Uses default timeouts
    )

    system = TestSystem(
        bus=bus,
        publisher=publisher,
        state_machine=state_machine,
    )
    return system


# ---------------------------------------------------------------------------
# Event Factory Helpers
# ---------------------------------------------------------------------------


def make_signal_detected(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    signal_type: str = "BULLISH_BREAKOUT",
    ltp: float = 150.0,
) -> SignalDetected:
    """Create a SignalDetected event."""
    return SignalDetected(
        correlation_id=correlation_id,
        source_module="strategy",
        symbol=symbol,
        timeframe="5m",
        signal_type=signal_type,
        ltp=ltp,
        timestamp=datetime.now(UTC).isoformat(),
    )


def make_recommendation_created(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    direction: str = "BUY",
    entry_price: float = 150.0,
    confidence: float = 85.0,
) -> RecommendationCreated:
    """Create a RecommendationCreated event."""
    return RecommendationCreated(
        correlation_id=correlation_id,
        source_module="decision",
        symbol=symbol,
        direction=direction,
        entry_price=entry_price,
        stop_loss=130.0,
        target_price=180.0,
        confidence=confidence,
        reason="Strong bullish breakout with RSI > 50",
    )


def make_decision_completed(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    decision: str = "BUY",
    confidence: float = 85.0,
) -> DecisionCompleted:
    """Create a DecisionCompleted event."""
    return DecisionCompleted(
        correlation_id=correlation_id,
        source_module="decision",
        symbol=symbol,
        decision=decision,
        confidence=confidence,
        reasons=["Strong trend", "RSI > 50"],
    )


def make_risk_approved(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    direction: str = "BUY",
) -> RiskApproved:
    """Create a RiskApproved event."""
    return RiskApproved(
        correlation_id=correlation_id,
        source_module="risk",
        symbol=symbol,
        direction=direction,
        risk_score=25.0,
        risk_amount=5000.0,
        max_loss=2500.0,
    )


def make_risk_rejected(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    direction: str = "BUY",
    reason: str = "Daily loss limit exceeded",
) -> RiskRejected:
    """Create a RiskRejected event."""
    return RiskRejected(
        correlation_id=correlation_id,
        source_module="risk",
        symbol=symbol,
        direction=direction,
        rejection_reason=reason,
        risk_score=95.0,
    )


def make_constitution_approved(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    direction: str = "BUY",
) -> ConstitutionApproved:
    """Create a ConstitutionApproved event."""
    return ConstitutionApproved(
        correlation_id=correlation_id,
        source_module="constitution",
        symbol=symbol,
        direction=direction,
        rules_checked=["lot_size_rule", "trading_window_rule", "max_position_rule"],
    )


def make_constitution_rejected(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    direction: str = "BUY",
    violated_rule: str = "trading_window_rule",
    details: str = "Outside trading hours (09:20-15:00 IST)",
) -> ConstitutionRejected:
    """Create a ConstitutionRejected event."""
    return ConstitutionRejected(
        correlation_id=correlation_id,
        source_module="constitution",
        symbol=symbol,
        direction=direction,
        violated_rule=violated_rule,
        violation_details=details,
    )


def make_user_approved(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
) -> UserApproved:
    """Create a UserApproved event."""
    return UserApproved(
        correlation_id=correlation_id,
        source_module="approval",
        approval_request_id=uuid4(),
        symbol=symbol,
        approved_by=uuid4(),
        approved_at=datetime.now(UTC),
    )


def make_user_rejected(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    reason: str = "Not confident in this setup",
) -> UserRejected:
    """Create a UserRejected event."""
    return UserRejected(
        correlation_id=correlation_id,
        source_module="approval",
        approval_request_id=uuid4(),
        symbol=symbol,
        rejected_by=uuid4(),
        rejection_reason=reason,
        rejected_at=datetime.now(UTC),
    )


def make_execution_requested(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    direction: str = "BUY",
    quantity: int = 50,
    entry_price: float = 150.0,
    stop_loss: float = 130.0,
) -> ExecutionRequested:
    """Create an ExecutionRequested event."""
    return ExecutionRequested(
        correlation_id=correlation_id,
        source_module="execution",
        symbol=symbol,
        direction=direction,
        quantity=quantity,
        entry_price=entry_price,
        stop_loss=stop_loss,
    )


def make_order_filled(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    filled_price: float = 150.0,
    filled_quantity: int = 50,
) -> OrderFilled:
    """Create an OrderFilled event."""
    return OrderFilled(
        correlation_id=correlation_id,
        source_module="execution",
        order_id=uuid4(),
        symbol=symbol,
        filled_quantity=filled_quantity,
        filled_price=filled_price,
        fill_timestamp=datetime.now(UTC).isoformat(),
    )


def make_execution_completed(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    direction: str = "BUY",
    filled_price: float = 150.0,
    filled_quantity: int = 50,
) -> ExecutionCompleted:
    """Create an ExecutionCompleted event."""
    return ExecutionCompleted(
        correlation_id=correlation_id,
        source_module="execution",
        order_id=uuid4(),
        symbol=symbol,
        direction=direction,
        filled_quantity=filled_quantity,
        filled_price=filled_price,
        status="FILLED",
    )


def make_execution_failed(
    correlation_id: UUID,
    symbol: str = "NIFTY24500CE",
    reason: str = "Broker rejected order: insufficient margin",
) -> ExecutionFailed:
    """Create an ExecutionFailed event."""
    return ExecutionFailed(
        correlation_id=correlation_id,
        source_module="execution",
        symbol=symbol,
        reason=reason,
    )


def make_position_opened(
    correlation_id: UUID,
    position_id: UUID | None = None,
    symbol: str = "NIFTY24500CE",
    entry_price: float = 150.0,
    quantity: int = 50,
) -> PositionOpened:
    """Create a PositionOpened event."""
    return PositionOpened(
        correlation_id=correlation_id,
        source_module="position",
        position_id=position_id or uuid4(),
        symbol=symbol,
        direction="BUY",
        quantity=quantity,
        entry_price=entry_price,
        stop_loss=130.0,
        target_price=180.0,
    )


def make_exit_triggered(
    correlation_id: UUID,
    position_id: UUID | None = None,
    symbol: str = "NIFTY24500CE",
    trigger_type: str = "STOP_LOSS",
    exit_price: float = 130.0,
) -> ExitTriggered:
    """Create an ExitTriggered event."""
    return ExitTriggered(
        correlation_id=correlation_id,
        source_module="position",
        position_id=position_id or uuid4(),
        symbol=symbol,
        trigger_type=trigger_type,
        exit_price=exit_price,
        reason=f"Exit triggered by {trigger_type}",
    )


def make_position_closed(
    correlation_id: UUID,
    position_id: UUID | None = None,
    symbol: str = "NIFTY24500CE",
    entry_price: float = 150.0,
    exit_price: float = 180.0,
    quantity: int = 50,
) -> PositionClosed:
    """Create a PositionClosed event."""
    pnl = (exit_price - entry_price) * quantity
    pnl_pct = ((exit_price - entry_price) / entry_price) * 100.0 if entry_price else 0
    return PositionClosed(
        correlation_id=correlation_id,
        source_module="position",
        position_id=position_id or uuid4(),
        symbol=symbol,
        direction="BUY",
        exit_price=exit_price,
        entry_price=entry_price,
        quantity=quantity,
        pnl=pnl,
        pnl_pct=pnl_pct,
    )


# ---------------------------------------------------------------------------
# Pytest Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def event_loop():
    """Provide a fresh event loop per test (required for async tests)."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def system() -> TestSystem:
    """Create and initialize a test system."""
    sys = await bootstrap_test_system()
    await sys.initialize()
    return sys


@pytest.fixture
def correlation_id() -> UUID:
    """Provide a fresh correlation ID for each test."""
    return uuid4()
