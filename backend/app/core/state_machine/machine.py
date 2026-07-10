"""Atomic SmartBuy workflow state machine."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.state_machine.models import StateTransition, SystemState
from backend.app.core.state_machine.transitions import StateTransitionMatrix
from backend.app.shared.events.domain_event import DomainEvent

if TYPE_CHECKING:
    from backend.app.core.state_machine.repository import StateRepository

logger = structlog.get_logger(__name__)

_STATE_MACHINE_MODULE = "state_machine"


class StateMachine:
    """Workflow state machine with persisted transitions and state events."""

    def __init__(
        self,
        *,
        state_repository: StateRepository | None = None,
        event_publisher: EventPublisher | None = None,
        transition_matrix: StateTransitionMatrix | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._state_repository = state_repository
        self._event_publisher = event_publisher
        self._transition_matrix = transition_matrix or StateTransitionMatrix()
        self._current_state = SystemState.INITIALIZATION
        self._workflow_id: UUID | None = None
        self._correlation_id: UUID | None = None
        self._transition_history: list[StateTransition] = []
        self._state_entered_at = datetime.now(UTC)
        self._lock = asyncio.Lock()
        self._state_timeouts = _build_state_timeouts(settings)

    @property
    def workflow_id(self) -> UUID:
        """Return the initialized workflow id."""

        return self.get_workflow_id()

    @property
    def correlation_id(self) -> UUID | None:
        """Return the current correlation id."""

        return self.get_correlation_id()

    @property
    def transition_history(self) -> list[StateTransition]:
        """Return a copy of transition history."""

        return self.get_transition_history()

    async def initialize(self, workflow_id: UUID) -> None:
        """Initialize a workflow in the INITIALIZATION state."""

        async with self._lock:
            if self._transition_history:
                raise RuntimeError("State machine is already initialized")
            self._workflow_id = workflow_id
            self._correlation_id = self._correlation_id or uuid4()
            transition = StateTransition(
                workflow_id=workflow_id,
                correlation_id=self._correlation_id,
                previous_state=SystemState.INITIALIZATION,
                next_state=SystemState.INITIALIZATION,
                trigger_event="WorkflowInitialized",
                initiating_module=_STATE_MACHINE_MODULE,
            )
            await self._persist_transition(transition)
            self._current_state = SystemState.INITIALIZATION
            self._transition_history.append(transition)
            self._state_entered_at = transition.timestamp
            await self._publish_state_event(
                SystemState.INITIALIZATION,
                "Entered",
                {"context": {"workflow_id": str(workflow_id)}},
            )
            logger.info(
                "state_machine_initialized",
                workflow_id=str(workflow_id),
                correlation_id=str(self._correlation_id),
            )

    async def transition_to(
        self,
        new_state: SystemState,
        trigger_event: str,
        module: str,
        **metadata: object,
    ) -> None:
        """Transition to a new state if the transition matrix allows it."""

        async with self._lock:
            self._require_initialized()
            previous_state = self._current_state
            validation = self._transition_matrix.validate_transition(previous_state, new_state)
            if validation.is_err:
                reason = validation.error or "Invalid state transition"
                await self._publish_transition_rejected(previous_state, new_state, reason)
                logger.warning(
                    "state_transition_rejected",
                    workflow_id=str(self.get_workflow_id()),
                    from_state=previous_state.value,
                    to_state=new_state.value,
                    reason=reason,
                )
                raise ValueError(reason)

            transition = StateTransition(
                workflow_id=self.get_workflow_id(),
                correlation_id=self._require_correlation_id(),
                previous_state=previous_state,
                next_state=new_state,
                trigger_event=trigger_event,
                initiating_module=module,
                metadata=metadata,
            )

            try:
                await self._persist_transition(transition)
            except Exception as exc:
                await self._publish_state_failed(previous_state, exc)
                raise

            duration_ms = (transition.timestamp - self._state_entered_at).total_seconds() * 1000
            self._current_state = new_state
            self._transition_history.append(transition)
            self._state_entered_at = transition.timestamp

            await self._publish_state_event(
                previous_state,
                "Exited",
                {"duration_ms": duration_ms, "trigger_event": trigger_event},
            )
            await self._publish_state_event(
                new_state,
                "Entered",
                {"context": metadata, "trigger_event": trigger_event},
            )
            logger.info(
                "state_transition_completed",
                workflow_id=str(self.get_workflow_id()),
                from_state=previous_state.value,
                to_state=new_state.value,
                trigger_event=trigger_event,
                module=module,
            )

    def get_current_state(self) -> SystemState:
        """Return the current workflow state."""

        return self._current_state

    def get_workflow_id(self) -> UUID:
        """Return the workflow id."""

        return self._require_workflow_id()

    def get_correlation_id(self) -> UUID | None:
        """Return the correlation id."""

        return self._correlation_id

    def set_correlation_id(self, correlation_id: UUID) -> None:
        """Set or replace the workflow correlation id."""

        self._correlation_id = correlation_id

    def get_transition_history(self) -> list[StateTransition]:
        """Return transition history in memory."""

        return list(self._transition_history)

    def can_transition_to(self, state: SystemState) -> bool:
        """Return whether the current state can transition to another state."""

        return self._transition_matrix.is_valid_transition(self._current_state, state)

    def is_in_state(self, state: SystemState) -> bool:
        """Return whether the workflow is currently in a state."""

        return self._current_state == state

    def get_timeout_seconds(self, state: SystemState) -> float | None:
        """Return configured timeout seconds for a state."""

        return self._state_timeouts.get(state)

    def restore(self, *, workflow_id: UUID, transitions: list[StateTransition]) -> None:
        """Restore in-memory state from persisted transition history."""

        self._workflow_id = workflow_id
        self._transition_history = list(transitions)
        if transitions:
            latest_transition = transitions[-1]
            self._current_state = latest_transition.next_state
            self._correlation_id = latest_transition.correlation_id
            self._state_entered_at = latest_transition.timestamp
        else:
            self._current_state = SystemState.INITIALIZATION
            self._correlation_id = None
            self._state_entered_at = datetime.now(UTC)

    async def _persist_transition(self, transition: StateTransition) -> None:
        if self._state_repository is not None:
            await self._state_repository.save_transition(transition)

    async def _publish_state_event(
        self,
        state: SystemState,
        suffix: str,
        details: dict[str, Any],
    ) -> None:
        event_name = f"{_state_event_prefix(state)}{suffix}"
        payload = {
            "workflow_id": str(self.get_workflow_id()),
            "state_name": state.value,
            **details,
        }
        await self._publish_domain_event(event_name, payload)

    async def _publish_transition_rejected(
        self,
        from_state: SystemState,
        to_state: SystemState,
        reason: str,
    ) -> None:
        await self._publish_domain_event(
            "TransitionRejected",
            {
                "workflow_id": str(self.get_workflow_id()),
                "from_state": from_state.value,
                "to_state": to_state.value,
                "reason": reason,
            },
        )

    async def _publish_state_failed(self, state: SystemState, exc: Exception) -> None:
        await self._publish_domain_event(
            "StateFailed",
            {
                "workflow_id": str(self.get_workflow_id()),
                "state_name": state.value,
                "error_message": str(exc),
                "error_type": type(exc).__name__,
            },
        )

    async def _publish_domain_event(self, event_name: str, payload: dict[str, Any]) -> None:
        if self._event_publisher is None:
            return
        try:
            await self._event_publisher.publish(
                DomainEvent(
                    event_name=event_name,
                    correlation_id=self._require_correlation_id(),
                    source_module=_STATE_MACHINE_MODULE,
                    aggregate_id=self.get_workflow_id(),
                    payload=payload,
                ),
            )
        except Exception as exc:
            logger.exception(
                "state_event_publish_failed",
                event_name=event_name,
                workflow_id=str(self.get_workflow_id()),
                error=str(exc),
            )

    def _require_initialized(self) -> None:
        self._require_workflow_id()
        self._require_correlation_id()

    def _require_workflow_id(self) -> UUID:
        if self._workflow_id is None:
            raise RuntimeError("State machine is not initialized")
        return self._workflow_id

    def _require_correlation_id(self) -> UUID:
        if self._correlation_id is None:
            raise RuntimeError("State machine correlation id is not set")
        return self._correlation_id


def _state_event_prefix(state: SystemState) -> str:
    return "".join(part.capitalize() for part in state.value.lower().split("_"))


def _build_state_timeouts(settings: Settings | None) -> dict[SystemState, float]:
    return {
        SystemState.USER_APPROVAL: (
            settings.state_user_approval_timeout_seconds if settings else 60.0
        ),
        SystemState.ORDER_EXECUTION: (
            settings.state_order_execution_timeout_seconds if settings else 30.0
        ),
        SystemState.POSITION_EXIT: (
            settings.state_position_exit_timeout_seconds if settings else 30.0
        ),
    }
