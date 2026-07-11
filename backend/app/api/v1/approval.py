"""FastAPI endpoints for Human-in-the-loop approvals."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.api.dependencies import CurrentUserIdDep
from backend.app.api.responses import APIResponse
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.ai_governor.domain.enums import AIOperationalState
from backend.app.shared.events.approval import UserApproved, UserRejected

router = APIRouter()
ContainerDep = Annotated[Container, Depends(get_container)]

# Static dummy user ID for single-user system
DEFAULT_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.get("/pending", response_model=APIResponse)
async def get_pending_approval(container: ContainerDep) -> APIResponse:
    """Retrieve the pending trade recommendation awaiting human approval."""
    context = container.governor.get_active_workflow()
    if (
        context
        and context.ai_state == AIOperationalState.WAITING_FOR_APPROVAL
        and context.recommendation
    ):
        return APIResponse(
            success=True,
            data=context.recommendation.model_dump(mode="json"),
        )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No pending trade recommendation awaiting approval",
    )


@router.post("/{correlation_id}/approve", response_model=APIResponse)
async def approve_trade(
    correlation_id: UUID,
    user_id: CurrentUserIdDep,
    container: ContainerDep,
) -> APIResponse:
    """Approve the pending trade workflow, initiating market broker execution."""
    context = container.governor.get_active_workflow()

    if not context or context.correlation_id != correlation_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending workflow context not found",
        )

    if context.ai_state != AIOperationalState.WAITING_FOR_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Workflow is not awaiting approval. Current state: {context.ai_state}",
        )

    symbol = context.recommendation.symbol if context.recommendation else "UNKNOWN"

    event = UserApproved(
        correlation_id=correlation_id,
        approval_request_id=context.workflow_id,
        symbol=symbol,
        approved_by=user_id,
        approved_at=datetime.now(UTC),
    )
    await container.event_publisher.publish(event)

    return APIResponse(
        success=True,
        data={"correlation_id": str(correlation_id), "status": "APPROVED"},
    )


@router.post("/{correlation_id}/reject", response_model=APIResponse)
async def reject_trade(
    correlation_id: UUID,
    user_id: CurrentUserIdDep,
    container: ContainerDep,
) -> APIResponse:
    """Reject the pending trade workflow, aborting the setup."""
    context = container.governor.get_active_workflow()

    if not context or context.correlation_id != correlation_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending workflow context not found",
        )

    if context.ai_state != AIOperationalState.WAITING_FOR_APPROVAL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Workflow is not awaiting approval. Current state: {context.ai_state}",
        )

    symbol = context.recommendation.symbol if context.recommendation else "UNKNOWN"

    event = UserRejected(
        correlation_id=correlation_id,
        approval_request_id=context.workflow_id,
        symbol=symbol,
        rejected_by=user_id,
        rejection_reason="Manual rejection by user",
        rejected_at=datetime.now(UTC),
    )
    await container.event_publisher.publish(event)

    return APIResponse(
        success=True,
        data={"correlation_id": str(correlation_id), "status": "REJECTED"},
    )
