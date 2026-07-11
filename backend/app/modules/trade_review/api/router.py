"""FastAPI routing endpoints for the Trade Review Workspace & Approval Center."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
import structlog

from backend.app.modules.trade_review.domain.exceptions import ReviewException
from backend.app.modules.trade_review.schemas.schemas import (
    ApproveRequest,
    CountdownDTO,
    PaperRequest,
    PendingReviewDTO,
    RejectRequest,
    ReviewHistoryItemDTO,
    ReviewSessionDTO,
    WatchRequest,
    ReviewWorkspaceDTO,
)

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/trade-review", tags=["Trade Review Workspace"])


# ---------------------------------------------------------------------------
# Dependency Helpers
# ---------------------------------------------------------------------------


def get_session_manager(request: Request):
    return request.app.state.container.trade_review_session_manager


def get_action_service(request: Request):
    return request.app.state.container.trade_review_action_service


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------


@router.get("/current", response_model=PendingReviewDTO)
async def get_current_workspace(
    manager=Depends(get_session_manager),
) -> PendingReviewDTO:
    """Fetch the active pending review session workspace."""
    session = await manager.get_pending_session()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active pending trade review session exists.",
        )

    ws_dto = ReviewWorkspaceDTO(**session.workspace.model_dump()) if session.workspace else None
    dto = PendingReviewDTO(
        review_id=session.review_id,
        correlation_id=session.correlation_id,
        status=session.status,
        seconds_remaining=session.seconds_remaining,
        expires_at=session.expires_at,
        workspace=ws_dto,
    )
    return dto


@router.get("/history", response_model=list[ReviewHistoryItemDTO])
async def get_review_history(
    limit: int = 50,
    offset: int = 0,
    manager=Depends(get_session_manager),
) -> list[ReviewHistoryItemDTO]:
    """Fetch historic review sessions with action outcomes."""
    sessions = await manager.get_history(limit=limit, offset=offset)
    history = []
    for s in sessions:
        rec = s.workspace.section_1_recommendation if s.workspace else None
        item = ReviewHistoryItemDTO(
            review_id=s.review_id,
            correlation_id=s.correlation_id,
            status=s.status,
            created_at=s.created_at,
            actioned_at=s.actioned_at,
            rejection_reason=s.rejection_reason,
            recommendation=rec.recommendation if rec else None,
            instrument=rec.instrument if rec else None,
            trade_quality=rec.trade_quality if rec else None,
        )
        history.append(item)
    return history


@router.get("/{id}", response_model=ReviewSessionDTO)
async def get_workspace_by_id(
    id: UUID,
    manager=Depends(get_session_manager),
) -> ReviewSessionDTO:
    """Fetch a specific review workspace by its ID."""
    session = await manager.get_session(id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Review session {id} not found.",
        )

    ws_dto = ReviewWorkspaceDTO(**session.workspace.model_dump()) if session.workspace else None
    dto = ReviewSessionDTO(
        review_id=session.review_id,
        correlation_id=session.correlation_id,
        status=session.status,
        expires_in=session.expires_in,
        seconds_remaining=session.seconds_remaining,
        created_at=session.created_at,
        expires_at=session.expires_at,
        actioned_at=session.actioned_at,
        workspace=ws_dto,
    )
    return dto


@router.post("/approve", status_code=status.HTTP_200_OK)
async def approve_trade(
    req: ApproveRequest,
    action_service=Depends(get_action_service),
):
    """Trader manual action: approve live market order execution."""
    try:
        # Default mock trader ID
        trader_id = UUID("11111111-1111-1111-1111-111111111111")
        await action_service.approve_review(
            review_id=req.review_id,
            trader_id=trader_id,
            trader_ip=req.trader_ip,
        )
        return {"status": "SUCCESS", "message": "Manual approval accepted"}
    except ReviewException as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message)


@router.post("/reject", status_code=status.HTTP_200_OK)
async def reject_trade(
    req: RejectRequest,
    action_service=Depends(get_action_service),
):
    """Trader manual action: reject trade recommendation."""
    try:
        trader_id = UUID("11111111-1111-1111-1111-111111111111")
        await action_service.reject_review(
            review_id=req.review_id,
            reason=req.reason,
            trader_id=trader_id,
            trader_ip=req.trader_ip,
        )
        return {"status": "SUCCESS", "message": "Manual rejection accepted"}
    except ReviewException as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message)


@router.post("/watch", status_code=status.HTTP_200_OK)
async def watch_trade(
    req: WatchRequest,
    action_service=Depends(get_action_service),
):
    """Trader manual action: route recommendation to watch-only virtual tracking."""
    try:
        trader_id = UUID("11111111-1111-1111-1111-111111111111")
        await action_service.watch_review(
            review_id=req.review_id,
            trader_id=trader_id,
            trader_ip=req.trader_ip,
        )
        return {"status": "SUCCESS", "message": "Watch-only selection accepted"}
    except ReviewException as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message)


@router.post("/paper", status_code=status.HTTP_200_OK)
async def paper_trade(
    req: PaperRequest,
    action_service=Depends(get_action_service),
):
    """Trader manual action: route trade recommendation to virtual paper trading engine."""
    try:
        trader_id = UUID("11111111-1111-1111-1111-111111111111")
        await action_service.paper_review(
            review_id=req.review_id,
            trader_id=trader_id,
            trader_ip=req.trader_ip,
        )
        return {"status": "SUCCESS", "message": "Paper trade selection accepted"}
    except ReviewException as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message)
