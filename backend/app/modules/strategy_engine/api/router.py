"""Strategy Engine API router."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.strategy_engine.api.schemas import (
    StrategyCreate,
    StrategyResponse,
    StrategyUpdate,
)
from backend.app.modules.strategy_engine.domain.entities import Strategy

router = APIRouter(prefix="/strategies", tags=["strategies"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("", response_model=list[StrategyResponse])
async def list_all_strategies(container: ContainerDep) -> list[Strategy]:
    """Retrieve all available strategies."""
    return await container.strategy_engine.get_strategies()


@router.post("", response_model=StrategyResponse, status_code=status.HTTP_201_CREATED)
async def create_strategy(
    payload: StrategyCreate,
    container: ContainerDep,
) -> Strategy:
    """Create a new custom strategy with validated rule conditions."""
    strategy = Strategy(
        name=payload.name,
        description=payload.description,
        entry_conditions=payload.entry_conditions,
        priority=payload.priority,
    )
    await container.strategy_engine.add_strategy(strategy)
    return strategy


@router.put("/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(
    strategy_id: UUID,
    payload: StrategyUpdate,
    container: ContainerDep,
) -> Strategy:
    """Update configurations of an existing strategy."""
    strategy = container.strategy_engine.strategies.get(strategy_id)
    if not strategy:
        # Fallback to database lookups
        strategy = await container.strategy_repository.get(strategy_id)

    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Strategy not found: {strategy_id}",
        )

    # Perform updates
    update_data = payload.model_dump(exclude_unset=True)
    merged_data = strategy.model_dump()
    merged_data.update(update_data)
    
    updated_strategy = Strategy(**merged_data)
    await container.strategy_engine.update_strategy(updated_strategy)
    return updated_strategy


@router.delete("/{strategy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disable_strategy(
    strategy_id: UUID,
    container: ContainerDep,
) -> None:
    """Soft-delete/disable a strategy by strategy ID."""
    strategy = container.strategy_engine.strategies.get(strategy_id)
    if not strategy:
        strategy = await container.strategy_repository.get(strategy_id)

    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Strategy not found: {strategy_id}",
        )

    await container.strategy_engine.disable_strategy(strategy_id)


@router.get("/signals", response_model=list[dict])
async def get_signals_history(
    container: ContainerDep,
    start: datetime = Query(alias="from"),
    end: datetime = Query(alias="to"),
) -> list[dict]:
    """Retrieve historical logs of triggered strategy signals."""
    return await container.strategy_engine.get_signals(start, end)
