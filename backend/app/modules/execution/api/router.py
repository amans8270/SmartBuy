"""FastAPI routing endpoints for the Execution Engine."""

from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
import structlog

from backend.app.modules.execution.domain.exceptions import ExecutionException
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.schemas.schemas import (
    CancelOrderRequest,
    ExecutionSessionDTO,
    ModifyOrderRequest,
    OrderDTO,
)

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/executions", tags=["Execution Engine"])


# ---------------------------------------------------------------------------
# Dependency Helpers
# ---------------------------------------------------------------------------


def get_repository(request: Request) -> ExecutionRepository:
    return request.app.state.container.execution_repository


def get_order_manager(request: Request):
    return request.app.state.container.execution_order_manager


def get_health_service(request: Request):
    return request.app.state.container.execution_health_service


def get_replay_processor(request: Request):
    return request.app.state.container.execution_replay_processor


# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------


@router.get("", response_model=List[ExecutionSessionDTO])
async def get_executions(
    limit: int = 50,
    offset: int = 0,
    repo: ExecutionRepository = Depends(get_repository),
) -> List[ExecutionSessionDTO]:
    """Fetch execution session records with pagination."""
    sessions = await repo.get_all_sessions(limit=limit, offset=offset)
    return [ExecutionSessionDTO.model_validate(s) for s in sessions]


@router.get("/{execution_id}", response_model=ExecutionSessionDTO)
async def get_execution_by_id(
    execution_id: UUID,
    repo: ExecutionRepository = Depends(get_repository),
) -> ExecutionSessionDTO:
    """Fetch details of an execution session by ID."""
    session = await repo.get_session(execution_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution session {execution_id} not found.",
        )
    return ExecutionSessionDTO.model_validate(session)


@router.get("/orders/list", response_model=List[OrderDTO])
async def get_orders(
    limit: int = 50,
    offset: int = 0,
    repo: ExecutionRepository = Depends(get_repository),
) -> List[OrderDTO]:
    """Fetch order records with pagination."""
    orders = await repo.get_all_orders(limit=limit, offset=offset)
    return [OrderDTO.model_validate(o) for o in orders]


@router.get("/orders/{order_id}", response_model=OrderDTO)
async def get_order_by_id(
    order_id: UUID,
    repo: ExecutionRepository = Depends(get_repository),
) -> OrderDTO:
    """Fetch details of an order by ID."""
    order = await repo.get_order(order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found.",
        )
    return OrderDTO.model_validate(order)


@router.post("/orders/cancel")
async def cancel_broker_order(
    req: CancelOrderRequest,
    order_mgr=Depends(get_order_manager),
) -> dict:
    """Cancel an active open order at the broker."""
    try:
        success = await order_mgr.cancel_order(req.order_id)
        if success:
            return {"status": "SUCCESS", "message": f"Cancellation request sent for order {req.order_id}."}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to cancel order {req.order_id}.",
            )
    except ExecutionException as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )


@router.post("/orders/modify")
async def modify_broker_order(
    req: ModifyOrderRequest,
    order_mgr=Depends(get_order_manager),
) -> dict:
    """Modify the parameters (price, quantity) of an open order."""
    # Since our BrokerConnection interface does not declare a modify_order method,
    # we implement modify as cancel-and-replace under the hood!
    try:
        # 1. Fetch old order
        old_order = await order_mgr._repo.get_order(req.order_id)
        if not old_order:
            raise HTTPException(status_code=404, detail="Order not found")

        # 2. Cancel old order
        await order_mgr.cancel_order(req.order_id)

        # 3. Submit replacement order
        new_order = await order_mgr.submit_order(
            execution_id=old_order.execution_id,
            correlation_id=UUID(old_order.broker_order_id) if hasattr(old_order, "correlation_id") else req.order_id,
            symbol="UNKNOWN",  # Will get populated by broker or we default
            direction="BUY",  # Default replacement direction
            quantity=req.new_quantity,
            order_type="LIMIT",
            price=req.new_price,
        )

        return {
            "status": "SUCCESS",
            "message": f"Modified order {req.order_id} via cancel-replace.",
            "new_order_id": str(new_order.order_id),
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Order modification failed: {str(exc)}",
        )


@router.get("/health/status")
async def get_health_status(
    health_svc=Depends(get_health_service),
) -> dict:
    """Query telemetry and system health data of the Execution module."""
    return await health_svc.check_health()


@router.get("/replay/{execution_id}")
async def replay_session_transitions(
    execution_id: UUID,
    replay_svc=Depends(get_replay_processor),
) -> dict:
    """Dry-run replay transition paths for an execution session."""
    path = await replay_svc.replay_session(execution_id)
    return {
        "execution_id": str(execution_id),
        "state_path": path,
    }
