"""State transition repository."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import StateTransitionRecord
from backend.app.core.state_machine.models import StateTransition, SystemState

if TYPE_CHECKING:
    from backend.app.core.state_machine.machine import StateMachine


class StateRepository:
    """Persistence boundary for state-machine transitions."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save_transition(self, transition: StateTransition) -> None:
        """Persist a state transition."""

        async with self._database_manager.session() as session:
            session.add(
                StateTransitionRecord(
                    transition_id=transition.transition_id,
                    workflow_id=transition.workflow_id,
                    correlation_id=transition.correlation_id,
                    previous_state=transition.previous_state.value,
                    next_state=transition.next_state.value,
                    trigger_event=transition.trigger_event,
                    initiating_module=transition.initiating_module,
                    timestamp=transition.timestamp,
                    metadata_=transition.metadata,
                ),
            )
            await session.commit()

    async def get_current_state(self, workflow_id: UUID) -> SystemState | None:
        """Return the latest state for a workflow."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StateTransitionRecord)
                .where(StateTransitionRecord.workflow_id == workflow_id)
                .order_by(StateTransitionRecord.timestamp.desc())
                .limit(1),
            )
            record = result.scalar_one_or_none()
            return SystemState(record.next_state) if record else None

    async def get_workflow_history(self, workflow_id: UUID) -> list[StateTransition]:
        """Return a workflow's transition history."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StateTransitionRecord)
                .where(StateTransitionRecord.workflow_id == workflow_id)
                .order_by(StateTransitionRecord.timestamp.asc()),
            )
            return [_transition_from_record(record) for record in result.scalars()]

    async def recover_workflow(self, workflow_id: UUID) -> StateMachine:
        """Rehydrate a state machine from persisted transitions."""

        from backend.app.core.state_machine.machine import StateMachine

        history = await self.get_workflow_history(workflow_id)
        machine = StateMachine(state_repository=self)
        machine.restore(workflow_id=workflow_id, transitions=history)
        return machine

    async def get_latest_workflow_id(self) -> UUID | None:
        """Return the most recently persisted workflow id, if any."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(StateTransitionRecord.workflow_id)
                .order_by(StateTransitionRecord.timestamp.desc())
                .limit(1),
            )
            return result.scalar_one_or_none()


def _transition_from_record(record: StateTransitionRecord) -> StateTransition:
    if record.previous_state is None:
        raise ValueError("State transition record is missing previous_state")
    return StateTransition(
        transition_id=record.transition_id,
        workflow_id=record.workflow_id,
        correlation_id=record.correlation_id,
        previous_state=SystemState(record.previous_state),
        next_state=SystemState(record.next_state),
        trigger_event=record.trigger_event,
        initiating_module=record.initiating_module,
        timestamp=record.timestamp,
        metadata=record.metadata_ or {},
    )
