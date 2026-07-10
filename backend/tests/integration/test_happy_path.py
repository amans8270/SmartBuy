"""Happy Path: Full successful trade lifecycle test.

This is the single most important test in the SmartBuy system. It proves
that a trade flows from Signal → Research → Decision → Risk → Constitution →
User Approval → Execution → Position Active → Exit → Post-Trade Analysis
with deterministic state transitions and correct event ordering.

The test does NOT instantiate real department services. Instead, it uses
the InMemoryEventBus and directly drives the StateMachine through each
transition, verifying events and state at every step. This validates:

1. The state transition matrix is correctly defined.
2. Events can be published at each workflow stage.
3. State transitions follow the exact expected order.
4. The full lifecycle from INITIALIZATION to POST_TRADE_ANALYSIS completes.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from backend.app.core.state_machine.models import SystemState
from backend.app.shared.events.domain_event import DomainEvent

from .conftest import (
    TestSystem,
    bootstrap_test_system,
    make_constitution_approved,
    make_decision_completed,
    make_execution_completed,
    make_execution_requested,
    make_exit_triggered,
    make_order_filled,
    make_position_closed,
    make_position_opened,
    make_recommendation_created,
    make_risk_approved,
    make_signal_detected,
    make_user_approved,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _advance_to_market_analysis(system: TestSystem) -> None:
    """Drive the state machine from INITIALIZATION → MARKET_ANALYSIS."""
    await system.transition(SystemState.PRE_MARKET, "SystemReady", "system")
    await system.transition(SystemState.MARKET_ANALYSIS, "MarketOpened", "market_data")
    assert system.current_state == SystemState.MARKET_ANALYSIS


async def _run_full_happy_path(system: TestSystem) -> dict[str, DomainEvent]:
    """Execute the complete happy-path lifecycle and return key events.

    Returns a dict keyed by event name for assertion convenience.
    """
    cid = system.correlation_id

    # Step 1: INITIALIZATION → PRE_MARKET → MARKET_ANALYSIS
    await _advance_to_market_analysis(system)

    # Step 2: Signal detected → SIGNAL_CANDIDATE
    signal = make_signal_detected(cid)
    await system.emit(signal)
    await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected", "strategy")
    assert system.current_state == SystemState.SIGNAL_CANDIDATE

    # Step 3: Research complete → RESEARCH_COMPLETE
    await system.transition(
        SystemState.RESEARCH_COMPLETE, "ResearchComplete", "research"
    )
    assert system.current_state == SystemState.RESEARCH_COMPLETE

    # Step 4: Decision made → DECISION_PENDING
    recommendation = make_recommendation_created(cid)
    decision = make_decision_completed(cid)
    await system.emit(recommendation)
    await system.emit(decision)
    await system.transition(SystemState.DECISION_PENDING, "DecisionCompleted", "decision")
    assert system.current_state == SystemState.DECISION_PENDING

    # Step 5: Risk approved → RISK_VALIDATION
    risk_event = make_risk_approved(cid)
    await system.emit(risk_event)
    await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
    assert system.current_state == SystemState.RISK_VALIDATION

    # Step 6: Constitution approved → CONSTITUTION_VALIDATION
    constitution_event = make_constitution_approved(cid)
    await system.emit(constitution_event)
    await system.transition(
        SystemState.CONSTITUTION_VALIDATION,
        "ConstitutionApproved",
        "constitution",
    )
    assert system.current_state == SystemState.CONSTITUTION_VALIDATION

    # Step 7: User approves → USER_APPROVAL
    user_event = make_user_approved(cid)
    await system.emit(user_event)
    await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested", "approval")
    assert system.current_state == SystemState.USER_APPROVAL

    # Step 8: Execution → ORDER_EXECUTION
    exec_req = make_execution_requested(cid)
    await system.emit(exec_req)
    await system.transition(SystemState.ORDER_EXECUTION, "UserApproved", "execution")
    assert system.current_state == SystemState.ORDER_EXECUTION

    # Step 9: Order filled → POSITION_ACTIVE
    fill_event = make_order_filled(cid)
    exec_completed = make_execution_completed(cid)
    await system.emit(fill_event)
    await system.emit(exec_completed)
    position_id = uuid4()
    pos_opened = make_position_opened(cid, position_id=position_id)
    await system.emit(pos_opened)
    await system.transition(SystemState.POSITION_ACTIVE, "OrderFilled", "execution")
    assert system.current_state == SystemState.POSITION_ACTIVE

    # Step 10: Position exit triggered → POSITION_EXIT
    exit_event = make_exit_triggered(cid, position_id=position_id, trigger_type="TARGET_2", exit_price=180.0)
    await system.emit(exit_event)
    await system.transition(SystemState.POSITION_EXIT, "ExitTriggered", "position")
    assert system.current_state == SystemState.POSITION_EXIT

    # Step 11: Position closed → POST_TRADE_ANALYSIS
    closed_event = make_position_closed(
        cid, position_id=position_id, exit_price=180.0
    )
    await system.emit(closed_event)
    await system.transition(
        SystemState.POST_TRADE_ANALYSIS, "PositionClosed", "position"
    )
    assert system.current_state == SystemState.POST_TRADE_ANALYSIS

    return {e.event_name: e for e in system.bus.events}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestHappyPath:
    """Full lifecycle: SignalDetected → PositionClosed → PostTradeAnalysis."""

    @pytest.mark.asyncio
    async def test_full_lifecycle_reaches_post_trade(self) -> None:
        """The complete happy path ends in POST_TRADE_ANALYSIS."""
        system = await bootstrap_test_system()
        await system.initialize()
        events = await _run_full_happy_path(system)

        assert system.current_state == SystemState.POST_TRADE_ANALYSIS
        assert "SignalDetected" in events
        assert "PositionClosed" in events

    @pytest.mark.asyncio
    async def test_state_transitions_are_monotonic(self) -> None:
        """Each transition moves forward through the workflow (no backtracking in happy path)."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _run_full_happy_path(system)

        expected_order = [
            SystemState.INITIALIZATION,  # initial
            SystemState.PRE_MARKET,
            SystemState.MARKET_ANALYSIS,
            SystemState.SIGNAL_CANDIDATE,
            SystemState.RESEARCH_COMPLETE,
            SystemState.DECISION_PENDING,
            SystemState.RISK_VALIDATION,
            SystemState.CONSTITUTION_VALIDATION,
            SystemState.USER_APPROVAL,
            SystemState.ORDER_EXECUTION,
            SystemState.POSITION_ACTIVE,
            SystemState.POSITION_EXIT,
            SystemState.POST_TRADE_ANALYSIS,
        ]
        history = system.state_machine.get_transition_history()
        actual_states = [t.next_state for t in history]
        assert actual_states == expected_order

    @pytest.mark.asyncio
    async def test_all_critical_events_published(self) -> None:
        """Every workflow-critical event type was published during the happy path."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _run_full_happy_path(system)

        critical_events = [
            "SignalDetected",
            "RecommendationCreated",
            "DecisionCompleted",
            "RiskApproved",
            "ConstitutionApproved",
            "UserApproved",
            "ExecutionRequested",
            "OrderFilled",
            "ExecutionCompleted",
            "PositionOpened",
            "ExitTriggered",
            "PositionClosed",
        ]
        for event_name in critical_events:
            assert system.bus.has_event(event_name), (
                f"Missing critical event: {event_name}"
            )

    @pytest.mark.asyncio
    async def test_correlation_id_is_consistent(self) -> None:
        """All business events share the same correlation ID."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _run_full_happy_path(system)

        cid = system.correlation_id
        # Filter out state machine internal events (they also use the correlation)
        business_events = [
            e for e in system.bus.events
            if not e.event_name.endswith("Entered") and not e.event_name.endswith("Exited")
        ]
        for event in business_events:
            assert event.correlation_id == cid, (
                f"Event {event.event_name} has wrong correlation_id "
                f"{event.correlation_id} (expected {cid})"
            )

    @pytest.mark.asyncio
    async def test_transition_history_is_complete(self) -> None:
        """The state machine records every transition in its history."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _run_full_happy_path(system)

        history = system.state_machine.get_transition_history()
        # INITIALIZATION → PRE_MARKET → ... → POST_TRADE_ANALYSIS = 13 transitions
        # (including the initial INITIALIZATION → INITIALIZATION)
        assert len(history) == 13

    @pytest.mark.asyncio
    async def test_pnl_in_position_closed_is_positive_for_target(self) -> None:
        """When exit is at target (180), PnL should be positive."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _run_full_happy_path(system)

        closed_event = system.bus.last_event("PositionClosed")
        assert closed_event is not None
        # Entry 150, exit 180, quantity 50 → PnL = 1500
        assert closed_event.pnl == 1500.0
        assert closed_event.pnl_pct == pytest.approx(20.0)


class TestHappyPathStateChecks:
    """Verify individual state transition validity."""

    @pytest.mark.asyncio
    async def test_initialization_to_pre_market(self) -> None:
        """INITIALIZATION → PRE_MARKET is a valid transition."""
        system = await bootstrap_test_system()
        await system.initialize()
        assert system.current_state == SystemState.INITIALIZATION

        await system.transition(SystemState.PRE_MARKET, "SystemReady")
        assert system.current_state == SystemState.PRE_MARKET

    @pytest.mark.asyncio
    async def test_pre_market_to_market_analysis(self) -> None:
        """PRE_MARKET → MARKET_ANALYSIS is a valid transition."""
        system = await bootstrap_test_system()
        await system.initialize()
        await system.transition(SystemState.PRE_MARKET, "SystemReady")

        await system.transition(SystemState.MARKET_ANALYSIS, "MarketOpened")
        assert system.current_state == SystemState.MARKET_ANALYSIS

    @pytest.mark.asyncio
    async def test_market_analysis_to_signal_candidate(self) -> None:
        """MARKET_ANALYSIS → SIGNAL_CANDIDATE is valid."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_market_analysis(system)

        await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected")
        assert system.current_state == SystemState.SIGNAL_CANDIDATE

    @pytest.mark.asyncio
    async def test_order_execution_to_position_active(self) -> None:
        """ORDER_EXECUTION → POSITION_ACTIVE is valid."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_market_analysis(system)

        # Drive through to ORDER_EXECUTION
        await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected")
        await system.transition(SystemState.RESEARCH_COMPLETE, "ResearchComplete")
        await system.transition(SystemState.DECISION_PENDING, "DecisionCompleted")
        await system.transition(SystemState.RISK_VALIDATION, "RiskApproved")
        await system.transition(SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved")
        await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested")
        await system.transition(SystemState.ORDER_EXECUTION, "UserApproved")

        await system.transition(SystemState.POSITION_ACTIVE, "OrderFilled")
        assert system.current_state == SystemState.POSITION_ACTIVE

    @pytest.mark.asyncio
    async def test_position_active_to_exit(self) -> None:
        """POSITION_ACTIVE → POSITION_EXIT is valid."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_market_analysis(system)

        # Drive through to POSITION_ACTIVE
        for state in [
            SystemState.SIGNAL_CANDIDATE,
            SystemState.RESEARCH_COMPLETE,
            SystemState.DECISION_PENDING,
            SystemState.RISK_VALIDATION,
            SystemState.CONSTITUTION_VALIDATION,
            SystemState.USER_APPROVAL,
            SystemState.ORDER_EXECUTION,
            SystemState.POSITION_ACTIVE,
        ]:
            await system.transition(state, "AutoAdvance")

        await system.transition(SystemState.POSITION_EXIT, "ExitTriggered")
        assert system.current_state == SystemState.POSITION_EXIT

    @pytest.mark.asyncio
    async def test_post_trade_loops_back_to_pre_market(self) -> None:
        """POST_TRADE_ANALYSIS → PRE_MARKET allows the system to recycle."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _run_full_happy_path(system)

        assert system.current_state == SystemState.POST_TRADE_ANALYSIS
        await system.transition(SystemState.PRE_MARKET, "TradeReviewComplete")
        assert system.current_state == SystemState.PRE_MARKET


class TestEventBusIntegrity:
    """Tests focused on InMemoryEventBus correctness."""

    @pytest.mark.asyncio
    async def test_handler_receives_published_event(self) -> None:
        """A subscribed handler is called when a matching event is published."""
        system = await bootstrap_test_system()
        received: list[DomainEvent] = []
        system.bus.subscribe("SignalDetected", lambda e: received.append(e))

        signal = make_signal_detected(system.correlation_id)
        await system.emit(signal)

        assert len(received) == 1
        assert received[0].event_name == "SignalDetected"

    @pytest.mark.asyncio
    async def test_multiple_handlers_all_fire(self) -> None:
        """Multiple handlers for the same event all receive it."""
        system = await bootstrap_test_system()
        calls_a: list[str] = []
        calls_b: list[str] = []
        system.bus.subscribe("RiskApproved", lambda e: calls_a.append("a"))
        system.bus.subscribe("RiskApproved", lambda e: calls_b.append("b"))

        await system.emit(make_risk_approved(system.correlation_id))

        assert calls_a == ["a"]
        assert calls_b == ["b"]

    @pytest.mark.asyncio
    async def test_unsubscribed_events_are_ignored(self) -> None:
        """Events with no handlers are still recorded but not dispatched."""
        system = await bootstrap_test_system()
        await system.emit(make_signal_detected(system.correlation_id))

        assert system.bus.has_event("SignalDetected")
        assert system.bus.count == 1

    @pytest.mark.asyncio
    async def test_reentrant_publish_preserves_order(self) -> None:
        """Events published inside a handler are deferred and processed in order."""
        system = await bootstrap_test_system()

        async def on_signal(event: DomainEvent) -> None:
            # Handler publishes another event
            await system.emit(make_risk_approved(event.correlation_id))

        system.bus.subscribe("SignalDetected", on_signal)
        await system.emit(make_signal_detected(system.correlation_id))

        names = system.bus.event_names()
        assert names == ["SignalDetected", "RiskApproved"]

    @pytest.mark.asyncio
    async def test_clear_resets_bus(self) -> None:
        """clear() removes all tracked events."""
        system = await bootstrap_test_system()
        await system.emit(make_signal_detected(system.correlation_id))
        assert system.bus.count == 1

        system.bus.clear()
        assert system.bus.count == 0
        assert system.bus.events == []
