"""Analytics API router."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.analytics.domain.entities import (
    PerformanceMetrics,
    EquityPoint,
    DailyPerformance,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/performance", response_model=PerformanceMetrics)
async def get_performance_metrics(
    container: ContainerDep,
    from_date: Annotated[date, Query(alias="from")],
    to_date: Annotated[date, Query(alias="to")],
) -> PerformanceMetrics:
    """Retrieve summarized performance metrics in date range."""
    return await container.analytics_service.calculate_performance_metrics(
        from_date, to_date
    )


@router.get("/equity-curve", response_model=list[EquityPoint])
async def get_equity_curve(
    container: ContainerDep,
    from_date: Annotated[date, Query(alias="from")],
    to_date: Annotated[date, Query(alias="to")],
) -> list[EquityPoint]:
    """Retrieve equity curve points in date range."""
    return await container.analytics_service.get_equity_curve(from_date, to_date)


@router.get("/daily", response_model=list[DailyPerformance])
async def get_daily_performance(
    container: ContainerDep,
    from_date: Annotated[date, Query(alias="from")],
    to_date: Annotated[date, Query(alias="to")],
) -> list[DailyPerformance]:
    """Retrieve daily performance breakdown in date range."""
    return await container.analytics_service.get_daily_performance(from_date, to_date)
