"""Position API router."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.position.domain.entities import ActivePosition

router = APIRouter(prefix="/position", tags=["position"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/active", response_model=ActivePosition)
async def get_active_position(container: ContainerDep) -> ActivePosition:
    """Return the current active position."""
    position = container.position_manager.get_active_position()
    if position is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active position",
        )
    return position


@router.get("/history", response_model=list[ActivePosition])
async def get_position_history(
    container: ContainerDep,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[ActivePosition]:
    """Return closed positions, paginated."""
    return await container.position_repository.get_closed_positions(
        limit=limit, offset=offset
    )


@router.get("/{position_id}", response_model=ActivePosition)
async def get_position(
    position_id: UUID,
    container: ContainerDep,
) -> ActivePosition:
    """Retrieve a specific position by ID."""
    position = await container.position_repository.get(position_id)
    if position is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Position not found: {position_id}",
        )
    return position
