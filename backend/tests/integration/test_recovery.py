"""Recovery and state restoration tests for the SmartBuy workflow.

These tests verify that the StateMachine can be fully restored to its correct
state from a historical list of persisted StateTransition objects. This
simulates a system crash, restart, or DB reconnection.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import StateTransition, SystemState

from .conftest import (
    TestSystem,
    bootstrap_test_system,
)


class TestStateRecovery:
    """State machine crash recovery / restoration tests."""

    @pytest.mark.asyncio
    async def test_recovery_from_empty_history(self) -> None:
        """Restoring from empty history initializes the state machine to INITIALIZATION."""
        system = await bootstrap_test_system()
        workflow_id = uuid4()
        
        # Restore empty history
        system.state_machine.restore(workflow_id=workflow_id, transitions=[])
        
        assert system.current_state == SystemState.INITIALIZATION
        assert system.state_machine.get_workflow_id() == workflow_id
        assert system.state_machine.correlation_id is None
        assert len(system.state_machine.get_transition_history()) == 0

    @pytest.mark.asyncio
    async def test_recovery_to_mid_workflow_state(self) -> None:
        """Restoring from a transition history sets the current state to the last next_state."""
        system = await bootstrap_test_system()
        workflow_id = uuid4()
        correlation_id = uuid4()
        now = datetime.now(UTC)

        # Build list of transitions simulating initialization -> PRE_MARKET -> MARKET_ANALYSIS
        transitions = [
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                previous_state=SystemState.INITIALIZATION,
                next_state=SystemState.INITIALIZATION,
                trigger_event="WorkflowInitialized",
                initiating_module="state_machine",
                timestamp=now - timedelta(minutes=10),
            ),
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                previous_state=SystemState.INITIALIZATION,
                next_state=SystemState.PRE_MARKET,
                trigger_event="SystemReady",
                initiating_module="system",
                timestamp=now - timedelta(minutes=5),
            ),
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                previous_state=SystemState.PRE_MARKET,
                next_state=SystemState.MARKET_ANALYSIS,
                trigger_event="MarketOpened",
                initiating_module="market_data",
                timestamp=now,
            ),
        ]

        # Restore history
        system.state_machine.restore(workflow_id=workflow_id, transitions=transitions)

        assert system.current_state == SystemState.MARKET_ANALYSIS
        assert system.state_machine.get_workflow_id() == workflow_id
        assert system.state_machine.correlation_id == correlation_id
        assert len(system.state_machine.get_transition_history()) == 3
        assert system.state_machine.get_transition_history() == transitions

    @pytest.mark.asyncio
    async def test_can_continue_workflow_after_recovery(self) -> None:
        """Once recovered, the state machine can transition normally to allowed states."""
        system = await bootstrap_test_system()
        workflow_id = uuid4()
        correlation_id = uuid4()
        now = datetime.now(UTC)

        transitions = [
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                previous_state=SystemState.INITIALIZATION,
                next_state=SystemState.INITIALIZATION,
                trigger_event="WorkflowInitialized",
                initiating_module="state_machine",
                timestamp=now - timedelta(minutes=5),
            ),
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                previous_state=SystemState.INITIALIZATION,
                next_state=SystemState.PRE_MARKET,
                trigger_event="SystemReady",
                initiating_module="system",
                timestamp=now - timedelta(minutes=2),
            ),
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                previous_state=SystemState.PRE_MARKET,
                next_state=SystemState.MARKET_ANALYSIS,
                trigger_event="MarketOpened",
                initiating_module="market_data",
                timestamp=now,
            ),
        ]

        # Restore state
        system.state_machine.restore(workflow_id=workflow_id, transitions=transitions)

        # Transition forward to SIGNAL_CANDIDATE
        await system.transition(SystemState.SIGNAL_CANDIDATE, "SignalDetected", "strategy")
        
        assert system.current_state == SystemState.SIGNAL_CANDIDATE
        assert len(system.state_machine.get_transition_history()) == 4
        assert system.state_machine.get_transition_history()[-1].previous_state == SystemState.MARKET_ANALYSIS
        assert system.state_machine.get_transition_history()[-1].next_state == SystemState.SIGNAL_CANDIDATE

    @pytest.mark.asyncio
    async def test_recovery_preserves_correlation_id(self) -> None:
        """The correlation ID is successfully recovered from the last transition."""
        system = await bootstrap_test_system()
        workflow_id = uuid4()
        correlation_id = uuid4()
        
        transitions = [
            StateTransition(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                previous_state=SystemState.INITIALIZATION,
                next_state=SystemState.INITIALIZATION,
                trigger_event="WorkflowInitialized",
                initiating_module="state_machine",
            )
        ]
        
        system.state_machine.restore(workflow_id=workflow_id, transitions=transitions)
        assert system.state_machine.correlation_id == correlation_id
