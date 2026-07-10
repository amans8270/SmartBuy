"""Timeout handling tests for the SmartBuy workflow.

These tests verify that the state machine correctly models timeout
scenarios, particularly for the USER_APPROVAL state where the human
trader has a limited window to approve or reject a trade.

Since we do not use real timers in integration tests, these tests
verify the STRUCTURAL correctness of timeout flows — that is, the
state machine allows the reversion transitions that a timeout handler
would trigger.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from backend.app.core.state_machine.models import SystemState
from backend.app.shared.events.approval import ApprovalExpired

from .conftest import (
    TestSystem,
    bootstrap_test_system,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _advance_to_user_approval(system: TestSystem) -> None:
    """Drive the state machine to USER_APPROVAL."""
    await system.transition(SystemState.PRE_MARKET, "SystemReady", "system")
    await system.transition(SystemState.MARKET_ANALYSIS, "MarketOpened", "market_data")
    await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected", "strategy")
    await system.transition(SystemState.RESEARCH_COMPLETE, "ResearchComplete", "research")
    await system.transition(SystemState.DECISION_PENDING, "DecisionCompleted", "decision")
    await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
    await system.transition(
        SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved", "constitution"
    )
    await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested", "approval")
    assert system.current_state == SystemState.USER_APPROVAL


async def _advance_to_order_execution(system: TestSystem) -> None:
    """Drive the state machine to ORDER_EXECUTION."""
    await _advance_to_user_approval(system)
    await system.transition(SystemState.ORDER_EXECUTION, "UserApproved", "execution")
    assert system.current_state == SystemState.ORDER_EXECUTION


# ---------------------------------------------------------------------------
# Approval Timeout Tests
# ---------------------------------------------------------------------------


class TestApprovalTimeout:
    """USER_APPROVAL timeout → state reverts to DECISION_PENDING."""

    @pytest.mark.asyncio
    async def test_approval_timeout_reverts_to_decision_pending(self) -> None:
        """When approval times out, workflow goes back to DECISION_PENDING."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_user_approval(system)

        # Simulate timeout by publishing ApprovalExpired and reverting state
        expired_event = ApprovalExpired(
            correlation_id=system.correlation_id,
            source_module="approval",
            approval_request_id=uuid4(),
            symbol="NIFTY24500CE",
            expired_at=datetime.now(UTC),
        )
        await system.emit(expired_event)
        await system.transition(
            SystemState.DECISION_PENDING, "ApprovalExpired", "approval"
        )

        assert system.current_state == SystemState.DECISION_PENDING
        assert system.bus.has_event("ApprovalExpired")

    @pytest.mark.asyncio
    async def test_approval_timeout_allows_retry(self) -> None:
        """After approval timeout, the system can try a new cycle."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_user_approval(system)

        # Timeout
        expired_event = ApprovalExpired(
            correlation_id=system.correlation_id,
            source_module="approval",
            approval_request_id=uuid4(),
            symbol="NIFTY24500CE",
            expired_at=datetime.now(UTC),
        )
        await system.emit(expired_event)
        await system.transition(
            SystemState.DECISION_PENDING, "ApprovalExpired", "approval"
        )

        # Re-enter validation cycle
        await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
        await system.transition(
            SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved", "constitution"
        )
        await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested", "approval")
        assert system.current_state == SystemState.USER_APPROVAL

    @pytest.mark.asyncio
    async def test_approval_timeout_can_revert_to_pre_market(self) -> None:
        """USER_APPROVAL → PRE_MARKET is a valid timeout escape route (end of day)."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_user_approval(system)

        await system.transition(
            SystemState.PRE_MARKET, "ApprovalExpired", "approval"
        )
        assert system.current_state == SystemState.PRE_MARKET

    @pytest.mark.asyncio
    async def test_state_machine_reports_timeout_configuration(self) -> None:
        """The state machine has a configured timeout for USER_APPROVAL."""
        system = await bootstrap_test_system()
        timeout = system.state_machine.get_timeout_seconds(SystemState.USER_APPROVAL)

        # Default timeout is 60 seconds (from _build_state_timeouts with settings=None)
        assert timeout == 60.0

    @pytest.mark.asyncio
    async def test_order_execution_has_timeout(self) -> None:
        """ORDER_EXECUTION also has a configured timeout (broker response)."""
        system = await bootstrap_test_system()
        timeout = system.state_machine.get_timeout_seconds(SystemState.ORDER_EXECUTION)

        assert timeout == 30.0

    @pytest.mark.asyncio
    async def test_position_exit_has_timeout(self) -> None:
        """POSITION_EXIT has a configured timeout."""
        system = await bootstrap_test_system()
        timeout = system.state_machine.get_timeout_seconds(SystemState.POSITION_EXIT)

        assert timeout == 30.0

    @pytest.mark.asyncio
    async def test_non_timeout_states_return_none(self) -> None:
        """States without configured timeouts return None."""
        system = await bootstrap_test_system()

        assert system.state_machine.get_timeout_seconds(SystemState.MARKET_ANALYSIS) is None
        assert system.state_machine.get_timeout_seconds(SystemState.POSITION_ACTIVE) is None
        assert system.state_machine.get_timeout_seconds(SystemState.PRE_MARKET) is None


# ---------------------------------------------------------------------------
# Execution Timeout Tests
# ---------------------------------------------------------------------------


class TestExecutionTimeout:
    """ORDER_EXECUTION timeout → broker didn't respond, revert."""

    @pytest.mark.asyncio
    async def test_execution_timeout_reverts_to_user_approval(self) -> None:
        """When execution times out, the trade can go back for re-approval."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_order_execution(system)

        # Timeout: ORDER_EXECUTION → USER_APPROVAL is allowed
        await system.transition(
            SystemState.USER_APPROVAL, "ExecutionTimeout", "execution"
        )
        assert system.current_state == SystemState.USER_APPROVAL

    @pytest.mark.asyncio
    async def test_execution_timeout_can_proceed_to_exit(self) -> None:
        """ORDER_EXECUTION → POSITION_EXIT is allowed (emergency exit)."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_order_execution(system)

        # Emergency: broker partially filled then timed out
        await system.transition(
            SystemState.POSITION_EXIT, "ExecutionTimeout", "execution"
        )
        assert system.current_state == SystemState.POSITION_EXIT


# ---------------------------------------------------------------------------
# Multiple Timeout Cycles
# ---------------------------------------------------------------------------


class TestMultipleTimeoutCycles:
    """Test that the system handles repeated timeout-retry cycles."""

    @pytest.mark.asyncio
    async def test_three_approval_timeouts_then_success(self) -> None:
        """Approval times out 3 times, then the user finally approves."""
        system = await bootstrap_test_system()
        await system.initialize()

        for attempt in range(3):
            # Advance to USER_APPROVAL
            if attempt == 0:
                await _advance_to_user_approval(system)
            else:
                # Re-enter from DECISION_PENDING
                await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
                await system.transition(
                    SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved", "constitution"
                )
                await system.transition(
                    SystemState.USER_APPROVAL, "UserApprovalRequested", "approval"
                )

            assert system.current_state == SystemState.USER_APPROVAL

            # Timeout → revert to DECISION_PENDING
            expired_event = ApprovalExpired(
                correlation_id=system.correlation_id,
                source_module="approval",
                approval_request_id=uuid4(),
                symbol="NIFTY24500CE",
                expired_at=datetime.now(UTC),
            )
            await system.emit(expired_event)
            await system.transition(
                SystemState.DECISION_PENDING, "ApprovalExpired", "approval"
            )

        # 4th time: user approves
        await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
        await system.transition(
            SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved", "constitution"
        )
        await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested", "approval")
        await system.transition(SystemState.ORDER_EXECUTION, "UserApproved", "execution")

        assert system.current_state == SystemState.ORDER_EXECUTION
        assert len(system.bus.events_named("ApprovalExpired")) == 3

    @pytest.mark.asyncio
    async def test_transition_history_tracks_all_cycles(self) -> None:
        """Transition history captures every advance and reversion across cycles."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_user_approval(system)

        # Timeout → revert
        expired_event = ApprovalExpired(
            correlation_id=system.correlation_id,
            source_module="approval",
            approval_request_id=uuid4(),
            symbol="NIFTY24500CE",
            expired_at=datetime.now(UTC),
        )
        await system.emit(expired_event)
        await system.transition(
            SystemState.DECISION_PENDING, "ApprovalExpired", "approval"
        )

        history = system.state_machine.get_transition_history()
        # Find the reversion transition
        reversion = [
            t for t in history
            if t.previous_state == SystemState.USER_APPROVAL
            and t.next_state == SystemState.DECISION_PENDING
        ]
        assert len(reversion) == 1
        assert reversion[0].trigger_event == "ApprovalExpired"
