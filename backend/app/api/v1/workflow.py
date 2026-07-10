"""FastAPI endpoints for AI Governor state exposure."""

from fastapi import APIRouter, Depends
from typing_extensions import Annotated

from backend.app.api.responses import APIResponse
from backend.app.core.dependency_injection.container import Container, get_container

router = APIRouter()
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/active", response_model=APIResponse)
async def get_active_workflow_context(container: ContainerDep) -> APIResponse:
    """Retrieve the current active workflow context and system/position states."""
    context = container.governor.get_active_workflow()
    pnl = 0.0

    active_position = container.position_manager.get_active_position()
    if active_position:
        pnl = active_position.pnl

    if context:
        data = {
            "workflow_id": str(context.workflow_id),
            "correlation_id": str(context.correlation_id),
            "ai_state": context.ai_state,
            "system_state": container.state_machine.get_current_state().value,
            "pnl": pnl,
            "market_snapshot": context.market_snapshot,
            "indicators": context.indicators,
            "regime": context.regime,
        }
        return APIResponse(success=True, data=data)

    # Return system state even if context is idle
    data = {
        "workflow_id": None,
        "correlation_id": None,
        "ai_state": "IDLE",
        "system_state": container.state_machine.get_current_state().value,
        "pnl": pnl,
    }
    return APIResponse(success=True, data=data)


@router.get("/history", response_model=APIResponse)
async def get_workflow_history(container: ContainerDep) -> APIResponse:
    """Retrieve transition logs history from the system state machine."""
    transitions = container.state_machine.transition_history
    data = []
    for t in transitions:
        data.append(
            {
                "workflow_id": str(t.workflow_id),
                "correlation_id": str(t.correlation_id),
                "previous_state": t.previous_state.value if t.previous_state else None,
                "next_state": t.next_state.value if t.next_state else None,
                "trigger_event": t.trigger_event,
                "initiating_module": t.initiating_module,
                "timestamp": t.timestamp.isoformat() if t.timestamp else None,
            }
        )
    return APIResponse(success=True, data=data)
