"""Rejection flow tests: Risk, Constitution, and User rejections.

These tests prove that when a department rejects a trade at any stage,
the state machine correctly reverts to the appropriate earlier state
and the rejection event is published.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from backend.app.core.state_machine.models import SystemState

from .conftest import (
    TestSystem,
    bootstrap_test_system,
    make_constitution_approved,
    make_constitution_rejected,
    make_decision_completed,
    make_risk_approved,
    make_risk_rejected,
    make_signal_detected,
    make_user_rejected,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _advance_to_decision_pending(system: TestSystem) -> None:
    """Drive the state machine to DECISION_PENDING."""
    await system.transition(SystemState.PRE_MARKET, "SystemReady", "system")
    await system.transition(SystemState.MARKET_ANALYSIS, "MarketOpened", "market_data")
    await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected", "strategy")
    await system.transition(SystemState.RESEARCH_COMPLETE, "ResearchComplete", "research")
    await system.transition(SystemState.DECISION_PENDING, "DecisionCompleted", "decision")
    assert system.current_state == SystemState.DECISION_PENDING


async def _advance_to_risk_validation(system: TestSystem) -> None:
    """Drive the state machine to RISK_VALIDATION."""
    await _advance_to_decision_pending(system)
    await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
    assert system.current_state == SystemState.RISK_VALIDATION


async def _advance_to_constitution_validation(system: TestSystem) -> None:
    """Drive the state machine to CONSTITUTION_VALIDATION."""
    await _advance_to_risk_validation(system)
    await system.transition(
        SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved", "constitution"
    )
    assert system.current_state == SystemState.CONSTITUTION_VALIDATION


async def _advance_to_user_approval(system: TestSystem) -> None:
    """Drive the state machine to USER_APPROVAL."""
    await _advance_to_constitution_validation(system)
    await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested", "approval")
    assert system.current_state == SystemState.USER_APPROVAL


# ---------------------------------------------------------------------------
# Risk Rejection Tests
# ---------------------------------------------------------------------------


class TestRiskRejection:
    """Risk department rejects a trade → state reverts to MARKET_ANALYSIS."""

    @pytest.mark.asyncio
    async def test_risk_rejection_reverts_to_market_analysis(self) -> None:
        """When risk rejects, the workflow goes back to MARKET_ANALYSIS."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_risk_validation(system)

        # Risk rejects → emit event and revert state
        reject_event = make_risk_rejected(system.correlation_id)
        await system.emit(reject_event)
        await system.transition(
            SystemState.MARKET_ANALYSIS, "RiskRejected", "risk"
        )

        assert system.current_state == SystemState.MARKET_ANALYSIS
        assert system.bus.has_event("RiskRejected")

    @pytest.mark.asyncio
    async def test_risk_rejection_event_contains_reason(self) -> None:
        """The RiskRejected event carries a meaningful rejection reason."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_risk_validation(system)

        reason = "Exceeded daily loss limit of ₹5000"
        reject_event = make_risk_rejected(system.correlation_id, reason=reason)
        await system.emit(reject_event)

        event = system.bus.last_event("RiskRejected")
        assert event is not None
        assert event.rejection_reason == reason

    @pytest.mark.asyncio
    async def test_risk_rejection_can_retry_new_signal(self) -> None:
        """After risk rejection, the system can pick up a new signal."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_risk_validation(system)

        # Reject and revert
        await system.emit(make_risk_rejected(system.correlation_id))
        await system.transition(SystemState.MARKET_ANALYSIS, "RiskRejected", "risk")

        # New signal arrives → system can advance again
        await system.transition(
            SystemState.SIGNAL_CANDIDATE, "SignalDetected", "strategy"
        )
        assert system.current_state == SystemState.SIGNAL_CANDIDATE

    @pytest.mark.asyncio
    async def test_risk_rejection_preserves_transition_history(self) -> None:
        """The rejection is recorded in the state machine's transition history."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_risk_validation(system)

        await system.emit(make_risk_rejected(system.correlation_id))
        await system.transition(SystemState.MARKET_ANALYSIS, "RiskRejected", "risk")

        history = system.state_machine.get_transition_history()
        trigger_events = [t.trigger_event for t in history]
        assert "RiskRejected" in trigger_events


# ---------------------------------------------------------------------------
# Constitution Rejection Tests
# ---------------------------------------------------------------------------


class TestConstitutionRejection:
    """Constitution rejects a trade → state reverts to DECISION_PENDING."""

    @pytest.mark.asyncio
    async def test_constitution_rejection_reverts_to_decision_pending(self) -> None:
        """When constitution rejects, workflow goes back to DECISION_PENDING."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_constitution_validation(system)

        reject_event = make_constitution_rejected(system.correlation_id)
        await system.emit(reject_event)
        await system.transition(
            SystemState.DECISION_PENDING, "ConstitutionRejected", "constitution"
        )

        assert system.current_state == SystemState.DECISION_PENDING
        assert system.bus.has_event("ConstitutionRejected")

    @pytest.mark.asyncio
    async def test_constitution_rejection_contains_violated_rule(self) -> None:
        """The ConstitutionRejected event identifies the specific violated rule."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_constitution_validation(system)

        reject = make_constitution_rejected(
            system.correlation_id,
            violated_rule="max_position_rule",
            details="Already have 1 active position (max=1)",
        )
        await system.emit(reject)

        event = system.bus.last_event("ConstitutionRejected")
        assert event is not None
        assert event.violated_rule == "max_position_rule"
        assert "active position" in event.violation_details

    @pytest.mark.asyncio
    async def test_constitution_can_also_revert_to_risk(self) -> None:
        """CONSTITUTION_VALIDATION → RISK_VALIDATION is an allowed revert path."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_constitution_validation(system)

        # The transition matrix allows CONSTITUTION_VALIDATION → RISK_VALIDATION
        await system.transition(
            SystemState.RISK_VALIDATION, "ConstitutionRejected", "constitution"
        )
        assert system.current_state == SystemState.RISK_VALIDATION

    @pytest.mark.asyncio
    async def test_trading_window_violation_rejects(self) -> None:
        """A trading-window violation triggers ConstitutionRejected."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_constitution_validation(system)

        reject = make_constitution_rejected(
            system.correlation_id,
            violated_rule="trading_window_rule",
            details="Current time 15:25 IST is outside trading window (09:20-15:00)",
        )
        await system.emit(reject)
        await system.transition(
            SystemState.DECISION_PENDING, "ConstitutionRejected", "constitution"
        )

        event = system.bus.last_event("ConstitutionRejected")
        assert event.violated_rule == "trading_window_rule"
        assert system.current_state == SystemState.DECISION_PENDING


# ---------------------------------------------------------------------------
# User Rejection Tests
# ---------------------------------------------------------------------------


class TestUserRejection:
    """User rejects a pending trade → state reverts to DECISION_PENDING."""

    @pytest.mark.asyncio
    async def test_user_rejection_reverts_to_decision_pending(self) -> None:
        """When the user rejects, the workflow goes back to DECISION_PENDING."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_user_approval(system)

        reject_event = make_user_rejected(system.correlation_id)
        await system.emit(reject_event)
        await system.transition(
            SystemState.DECISION_PENDING, "UserRejected", "approval"
        )

        assert system.current_state == SystemState.DECISION_PENDING
        assert system.bus.has_event("UserRejected")

    @pytest.mark.asyncio
    async def test_user_rejection_contains_reason(self) -> None:
        """The UserRejected event carries the human's rejection reason."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_user_approval(system)

        reason = "Market looks choppy, want to wait for clearer signal"
        reject = make_user_rejected(system.correlation_id, reason=reason)
        await system.emit(reject)

        event = system.bus.last_event("UserRejected")
        assert event is not None
        assert event.rejection_reason == reason

    @pytest.mark.asyncio
    async def test_user_can_also_revert_to_pre_market(self) -> None:
        """USER_APPROVAL → PRE_MARKET is an allowed revert path (full reset)."""
        system = await bootstrap_test_system()
        await system.initialize()
        await _advance_to_user_approval(system)

        # This represents a "done for the day" rejection
        await system.transition(
            SystemState.PRE_MARKET, "UserRejected", "approval"
        )
        assert system.current_state == SystemState.PRE_MARKET


# ---------------------------------------------------------------------------
# Chained Rejection Tests
# ---------------------------------------------------------------------------


class TestChainedRejections:
    """Multiple rejections in sequence before a final success."""

    @pytest.mark.asyncio
    async def test_risk_reject_then_success_on_retry(self) -> None:
        """A risk rejection followed by a new signal that succeeds through risk."""
        system = await bootstrap_test_system()
        await system.initialize()

        # First attempt — rejected by risk
        await _advance_to_risk_validation(system)
        await system.emit(make_risk_rejected(system.correlation_id))
        await system.transition(SystemState.MARKET_ANALYSIS, "RiskRejected", "risk")

        # Second attempt — new signal, risk approves
        await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected2", "strategy")
        await system.transition(SystemState.RESEARCH_COMPLETE, "ResearchComplete", "research")
        await system.transition(SystemState.DECISION_PENDING, "DecisionCompleted", "decision")
        await system.emit(make_risk_approved(system.correlation_id))
        await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")

        assert system.current_state == SystemState.RISK_VALIDATION
        assert system.bus.has_event("RiskRejected")
        assert system.bus.has_event("RiskApproved")

    @pytest.mark.asyncio
    async def test_constitution_reject_then_user_reject_then_success(self) -> None:
        """Constitution rejects, then user rejects on retry, then final success."""
        system = await bootstrap_test_system()
        await system.initialize()

        # Attempt 1: Constitution rejects
        await _advance_to_constitution_validation(system)
        await system.emit(make_constitution_rejected(system.correlation_id))
        await system.transition(
            SystemState.DECISION_PENDING, "ConstitutionRejected", "constitution"
        )
        assert system.current_state == SystemState.DECISION_PENDING

        # Attempt 2: Risk re-validates, constitution passes, user rejects
        await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
        await system.transition(
            SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved", "constitution"
        )
        await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested", "approval")
        await system.emit(make_user_rejected(system.correlation_id))
        await system.transition(SystemState.DECISION_PENDING, "UserRejected", "approval")
        assert system.current_state == SystemState.DECISION_PENDING

        # Attempt 3: Everything passes
        await system.transition(SystemState.RISK_VALIDATION, "RiskApproved", "risk")
        await system.transition(
            SystemState.CONSTITUTION_VALIDATION, "ConstitutionApproved", "constitution"
        )
        await system.transition(SystemState.USER_APPROVAL, "UserApprovalRequested", "approval")
        await system.transition(SystemState.ORDER_EXECUTION, "UserApproved", "execution")
        assert system.current_state == SystemState.ORDER_EXECUTION

        # Verify rejection events
        assert len(system.bus.events_named("ConstitutionRejected")) == 1
        assert len(system.bus.events_named("UserRejected")) == 1


# ---------------------------------------------------------------------------
# Invalid Transition Tests
# ---------------------------------------------------------------------------


class TestInvalidTransitions:
    """State machine rejects transitions that violate the transition matrix."""

    @pytest.mark.asyncio
    async def test_cannot_skip_from_signal_to_user_approval(self) -> None:
        """SIGNAL_CANDIDATE → USER_APPROVAL is not allowed."""
        system = await bootstrap_test_system()
        await system.initialize()
        await system.transition(SystemState.PRE_MARKET, "SystemReady")
        await system.transition(SystemState.MARKET_ANALYSIS, "MarketOpened")
        await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected")

        with pytest.raises(ValueError, match="Invalid transition"):
            await system.transition(SystemState.USER_APPROVAL, "CheatAttempt")

    @pytest.mark.asyncio
    async def test_cannot_go_from_position_active_to_market_analysis(self) -> None:
        """POSITION_ACTIVE → MARKET_ANALYSIS is not allowed (must exit first)."""
        system = await bootstrap_test_system()
        await system.initialize()
        await system.transition(SystemState.PRE_MARKET, "SystemReady")
        await system.transition(SystemState.MARKET_ANALYSIS, "MarketOpened")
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

        with pytest.raises(ValueError, match="Invalid transition"):
            await system.transition(SystemState.MARKET_ANALYSIS, "IllegalSkip")

    @pytest.mark.asyncio
    async def test_cannot_reinitialize_state_machine(self) -> None:
        """Calling initialize() a second time raises RuntimeError."""
        system = await bootstrap_test_system()
        await system.initialize()

        with pytest.raises(RuntimeError, match="already initialized"):
            await system.state_machine.initialize(uuid4())

    @pytest.mark.asyncio
    async def test_invalid_transition_does_not_change_state(self) -> None:
        """After a rejected transition, the state remains unchanged."""
        system = await bootstrap_test_system()
        await system.initialize()
        await system.transition(SystemState.PRE_MARKET, "SystemReady")

        original_state = system.current_state
        with pytest.raises(ValueError):
            await system.transition(SystemState.POSITION_ACTIVE, "InvalidJump")

        assert system.current_state == original_state
