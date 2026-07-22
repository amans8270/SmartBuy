"""FastAPI routing endpoints for the Execution Engine."""

from __future__ import annotations

from typing import List
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.app.api.dependencies import TraderUserDep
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


def get_repository(request: Request) -> ExecutionRepository:
    return request.app.state.container.execution_repository


def get_order_manager(request: Request):
    return request.app.state.container.execution_order_manager


def get_health_service(request: Request):
    return request.app.state.container.execution_health_service


def get_replay_processor(request: Request):
    return request.app.state.container.execution_replay_processor


# Static paths MUST be registered before /{execution_id}


@router.get("", response_model=List[ExecutionSessionDTO])
async def get_executions(
    limit: int = 50,
    offset: int = 0,
    repo: ExecutionRepository = Depends(get_repository),
) -> List[ExecutionSessionDTO]:
    """Fetch execution session records with pagination."""
    sessions = await repo.get_all_sessions(limit=limit, offset=offset)
    return [ExecutionSessionDTO.model_validate(s) for s in sessions]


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
    _user: TraderUserDep,
    order_mgr=Depends(get_order_manager),
) -> dict:
    """Cancel an active open order at the broker."""
    try:
        success = await order_mgr.cancel_order(req.order_id)
        if success:
            return {"status": "SUCCESS", "message": f"Cancellation request sent for order {req.order_id}."}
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
    _user: TraderUserDep,
    order_mgr=Depends(get_order_manager),
) -> dict:
    """Modify open order via cancel-and-replace using original order fields only."""
    try:
        old_order = await order_mgr._repo.get_order(req.order_id)
        if not old_order:
            raise HTTPException(status_code=404, detail="Order not found")
        if not old_order.symbol or old_order.symbol.upper() == "UNKNOWN":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Cannot modify order: original symbol missing",
            )
        if not old_order.direction:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Cannot modify order: original direction missing",
            )
        new_qty = req.new_quantity if req.new_quantity is not None else old_order.quantity
        new_price = req.new_price if req.new_price is not None else old_order.price
        if new_qty is None or int(new_qty) <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="new_quantity must be a positive integer",
            )

        await order_mgr.cancel_order(req.order_id)

        execution_id = getattr(old_order, "execution_id", None) or old_order.order_id
        correlation_id = old_order.correlation_id

        new_order = await order_mgr.submit_order(
            execution_id=execution_id,
            correlation_id=correlation_id,
            symbol=old_order.symbol,
            direction=old_order.direction,
            quantity=int(new_qty),
            order_type=old_order.order_type or "LIMIT",
            price=float(new_price) if new_price is not None else None,
            trigger_price=old_order.trigger_price,
        )

        return {
            "status": "SUCCESS",
            "message": f"Modified order {req.order_id} via cancel-replace.",
            "new_order_id": str(new_order.order_id),
        }
    except HTTPException:
        raise
    except ExecutionException as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    except Exception:
        logger.exception("order_modification_failed", order_id=str(req.order_id))
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Order modification failed",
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
