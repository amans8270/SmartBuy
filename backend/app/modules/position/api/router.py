"""Position API router with endpoints for active positions, history, timeline, metrics, and manual exits."""

from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing_extensions import Annotated
import structlog

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.position.domain.entities import (
    ActivePosition,
    PnLMetrics,
    PositionMetrics,
    PositionTimelineItem,
)
from backend.app.modules.position.services.pnl_engine import PnLEngine
from backend.app.shared.events.market import TickReceived

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/position", tags=["position"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/current", response_model=Optional[ActivePosition])
async def get_current_position(container: ContainerDep) -> Optional[ActivePosition]:
    """Retrieve the current active position if it exists."""
    coord = getattr(container, "position_coordinator", None) or getattr(container, "position_manager", None)
    if coord and hasattr(coord, "get_active_position"):
        return coord.get_active_position()
    return getattr(container.position_manager, "active_position", None)


@router.get("/history", response_model=list[ActivePosition])
async def get_position_history(
    container: ContainerDep,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[ActivePosition]:
    """Retrieve historical closed positions."""
    return await container.position_repository.get_closed_positions(limit=limit, offset=offset)


@router.get("/pnl", response_model=Optional[PnLMetrics])
async def get_position_pnl(container: ContainerDep) -> Optional[PnLMetrics]:
    """Retrieve live calculated P&L metrics for the active position."""
    coordinator = container.position_coordinator
    active = coordinator.get_active_position()
    if not active:
        return None
    return PnLEngine.calculate_metrics(active)


@router.get("/timeline", response_model=list[PositionTimelineItem])
async def get_position_timeline(
    container: ContainerDep,
    position_id: Optional[UUID] = None,
) -> list[PositionTimelineItem]:
    """Retrieve event timelines for a specific position (defaults to the active position)."""
    pid = position_id
    if not pid:
        coordinator = container.position_coordinator
        active = coordinator.get_active_position()
        if not active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active position found to fetch timeline.",
            )
        pid = active.position_id

    return await container.position_repository.get_timeline(pid)


@router.get("/metrics", response_model=Optional[PositionMetrics])
async def get_position_metrics(container: ContainerDep) -> Optional[PositionMetrics]:
    """Retrieve the latest options Greeks and bid/ask metrics for the active position."""
    coordinator = container.position_coordinator
    active = coordinator.get_active_position()
    if not active:
        return None
    return await container.position_repository.get_latest_metrics(active.position_id)


@router.post("/manual-exit", status_code=status.HTTP_200_OK)
async def post_manual_exit(container: ContainerDep) -> dict[str, str]:
    """Triggers an immediate manual exit evaluation and order placement."""
    coordinator = container.position_coordinator
    active = coordinator.get_active_position()
    if not active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active position to exit.",
        )

    # Trigger exit recommendations using manual flag
    # Let the coordinator handle evaluation and order routing
    # We will simulate a manual tick trigger
    import time

    await coordinator.on_tick_received(
        TickReceived(
            correlation_id=active.correlation_id,
            symbol=active.symbol,
            price=active.current_price,
            volume=0,
            timestamp_ns=time.time_ns(),
            metadata={"manual_exit_requested": True},  # Pass manual flag in metadata
        )
    )

    logger.info("manual_exit_triggered_via_api", position_id=str(active.position_id))
    return {"message": f"Manual exit triggered for position {active.position_id}"}
