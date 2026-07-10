"""State-machine recovery services."""

from uuid import UUID

import structlog

from backend.app.core.events.repositories import EventStoreRepository
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import SystemState
from backend.app.core.state_machine.repository import StateRepository
from backend.app.shared.events.domain_event import DomainEvent

logger = structlog.get_logger(__name__)


class StateRecoveryService:
    """Recover workflow state after process restarts."""

    def __init__(
        self,
        state_repository: StateRepository,
        event_store_repository: EventStoreRepository,
    ) -> None:
        self._state_repository = state_repository
        self._event_store_repository = event_store_repository

    async def recover_active_workflow(self) -> StateMachine | None:
        """Recover the latest active workflow, if one exists."""

        workflow_id = await self._state_repository.get_latest_workflow_id()
        if workflow_id is None:
            logger.info("state_recovery_no_workflow_found")
            return None

        machine = await self._state_repository.recover_workflow(workflow_id)
        checks = {
            "active_position": await self._has_active_position(),
            "pending_approval": await self._has_pending_approval(),
            "open_order": await self._has_open_order(),
        }
        logger.info(
            "state_recovery_workflow_recovered",
            workflow_id=str(workflow_id),
            current_state=machine.get_current_state().value,
            **checks,
        )
        return machine

    async def recover_from_restart(self) -> None:
        """Run recovery checks after application restart."""

        machine = await self.recover_active_workflow()
        if machine is None:
            return
        current_state = machine.get_current_state()
        if current_state in {
            SystemState.USER_APPROVAL,
            SystemState.ORDER_EXECUTION,
            SystemState.POSITION_ACTIVE,
            SystemState.POSITION_MANAGEMENT,
            SystemState.POSITION_EXIT,
        }:
            logger.warning(
                "state_recovery_attention_required",
                workflow_id=str(machine.get_workflow_id()),
                current_state=current_state.value,
            )

    async def _has_active_position(self) -> bool:
        opened = await self._event_store_repository.get_by_event_name("PositionOpened", 500)
        closed = await self._event_store_repository.get_by_event_name("PositionClosed", 500)
        closed_ids = {_payload_identifier(event, "position_id") for event in closed}
        return any(_payload_identifier(event, "position_id") not in closed_ids for event in opened)

    async def _has_pending_approval(self) -> bool:
        requested = await self._event_store_repository.get_by_event_name(
            "UserApprovalRequested",
            500,
        )
        terminal = []
        for event_name in ("UserApproved", "UserRejected", "ApprovalExpired"):
            terminal.extend(await self._event_store_repository.get_by_event_name(event_name, 500))
        terminal_ids = {_payload_identifier(event, "approval_request_id") for event in terminal}
        return any(
            _payload_identifier(event, "approval_request_id") not in terminal_ids
            for event in requested
        )

    async def _has_open_order(self) -> bool:
        submitted = await self._event_store_repository.get_by_event_name("OrderSubmitted", 500)
        terminal = []
        for event_name in ("OrderFilled", "OrderRejected", "OrderCancelled", "ExecutionCompleted"):
            terminal.extend(await self._event_store_repository.get_by_event_name(event_name, 500))
        terminal_ids = {_payload_identifier(event, "order_id") for event in terminal}
        return any(
            _payload_identifier(event, "order_id") not in terminal_ids for event in submitted
        )


def _payload_identifier(event: DomainEvent, key: str) -> UUID | str | None:
    value = event.payload.get(key)
    return str(value) if value is not None else None
