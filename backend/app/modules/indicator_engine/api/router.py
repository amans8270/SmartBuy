"""Indicator Engine REST router."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.indicator_engine.domain.entities import (
    IndicatorSet,
    IndicatorValue,
)

router = APIRouter(prefix="/indicators", tags=["indicators"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/{symbol}/{timeframe}", response_model=IndicatorSet)
async def get_all_indicators(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> IndicatorSet:
    """Return all technical indicators calculated for the given symbol and timeframe."""
    try:
        return await container.indicator_engine_service.calculate_all(
            symbol, timeframe
        )
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/{symbol}/{timeframe}/{indicator}", response_model=IndicatorValue)
async def get_indicator(
    symbol: str,
    timeframe: str,
    indicator: str,
    container: ContainerDep,
) -> IndicatorValue:
    """Return a single technical indicator value for the given symbol and timeframe."""
    try:
        return await container.indicator_engine_service.calculate_indicator(
            symbol, timeframe, indicator
        )
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))
