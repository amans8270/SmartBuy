"""Approval API router — FastAPI HTTP endpoints for human manual validation."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.api.responses import APIResponse
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.approval.domain.exceptions import ApprovalException
from backend.app.modules.approval.schemas.schemas import (
    ApprovalHistoryItemDTO,
    ApprovalSessionDTO,
    ApprovalStatusDTO,
    ApproveRequest,
    CountdownDTO,
    PendingApprovalDTO,
    RejectRequest,
    TradeCardDTO,
)

router = APIRouter(prefix="/approval", tags=["Manual Approval"])
ContainerDep = Annotated[Container, Depends(get_container)]

# Default trader ID for single-user system
DEFAULT_TRADER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.post("/approve", response_model=APIResponse)
async def approve_trade(
    request: ApproveRequest,
    container: ContainerDep,
) -> APIResponse:
    """Approve a pending trade recommendation, transitioning it to the execution queue."""
    try:
        archived = await container.approval_session_manager.approve_session(
            approval_id=request.approval_id,
            trader_id=DEFAULT_TRADER_ID,
            trader_ip=request.trader_ip,
        )
        return APIResponse(
            success=True,
            data={
                "approval_id": str(archived.approval_id),
                "correlation_id": str(archived.correlation_id),
                "status": archived.status,
            },
        )
    except ApprovalException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.message,
        )


@router.post("/reject", response_model=APIResponse)
async def reject_trade(
    request: RejectRequest,
    container: ContainerDep,
) -> APIResponse:
    """Reject a pending trade recommendation, aborting the workflow."""
    try:
        archived = await container.approval_session_manager.reject_session(
            approval_id=request.approval_id,
            reason=request.reason,
            trader_id=DEFAULT_TRADER_ID,
            trader_ip=request.trader_ip,
        )
        return APIResponse(
            success=True,
            data={
                "approval_id": str(archived.approval_id),
                "correlation_id": str(archived.correlation_id),
                "status": archived.status,
            },
        )
    except ApprovalException as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.message,
        )


@router.get("/pending", response_model=APIResponse)
async def get_pending_approval(container: ContainerDep) -> APIResponse:
    """Retrieve the current pending approval request awaiting human interaction."""
    session = await container.approval_repository.get_pending_session()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No pending trade recommendation awaiting approval",
        )

    card_dto = TradeCardDTO(**session.trade_card.model_dump()) if session.trade_card else None
    dto = PendingApprovalDTO(
        approval_id=session.approval_id,
        correlation_id=session.correlation_id,
        status=session.status,
        seconds_remaining=session.seconds_remaining,
        expires_at=session.expires_at,
        trade_card=card_dto,
    )
    return APIResponse(success=True, data=dto.model_dump(mode="json"))


@router.get("/status", response_model=APIResponse)
async def get_active_status(container: ContainerDep) -> APIResponse:
    """Retrieve status of the currently active pending approval session."""
    session = await container.approval_repository.get_pending_session()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active pending approval session",
        )

    dto = ApprovalStatusDTO(
        approval_id=session.approval_id,
        correlation_id=session.correlation_id,
        status=session.status,
        seconds_remaining=session.seconds_remaining,
        updated_at=session.updated_at,
    )
    return APIResponse(success=True, data=dto.model_dump(mode="json"))


@router.get("/history", response_model=APIResponse)
async def get_approval_history(
    container: ContainerDep,
    limit: int = 50,
    offset: int = 0,
) -> APIResponse:
    """Retrieve past approval sessions, newest first."""
    sessions = await container.approval_repository.list_history(limit=limit, offset=offset)
    dtos = []
    for s in sessions:
        card_dto = TradeCardDTO(**s.trade_card.model_dump()) if s.trade_card else None
        dtos.append(
            ApprovalHistoryItemDTO(
                approval_id=s.approval_id,
                correlation_id=s.correlation_id,
                status=s.status,
                created_at=s.created_at,
                updated_at=s.updated_at,
                approved_at=s.approved_at,
                rejected_at=s.rejected_at,
                expired_at=s.expired_at,
                rejection_reason=s.rejection_reason,
                trade_card=card_dto,
            )
        )
    return APIResponse(success=True, data=[d.model_dump(mode="json") for d in dtos])


@router.get("/{id}", response_model=APIResponse)
async def get_approval_session(
    id: UUID,
    container: ContainerDep,
) -> APIResponse:
    """Retrieve full details of a specific approval session by ID."""
    session = await container.approval_repository.get_session(id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Approval session not found for ID: {id}",
        )

    card_dto = TradeCardDTO(**session.trade_card.model_dump()) if session.trade_card else None
    dto = ApprovalSessionDTO(
        approval_id=session.approval_id,
        correlation_id=session.correlation_id,
        status=session.status,
        expires_in=session.expires_in,
        seconds_remaining=session.seconds_remaining,
        created_at=session.created_at,
        updated_at=session.updated_at,
        expires_at=session.expires_at,
        trade_card=card_dto,
        risk_summary=None,
        evidence_summary=None,
    )
    return APIResponse(success=True, data=dto.model_dump(mode="json"))
