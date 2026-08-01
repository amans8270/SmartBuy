"""Risk API router."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.risk.domain.entities import RiskAssessment
from backend.app.shared.utils.market_hours import ist_today

router = APIRouter(prefix="/risk", tags=["risk"])
ContainerDep = Annotated[Container, Depends(get_container)]


class DailyRiskStatus(BaseModel):
    """Response model for daily risk status."""
    realized_pnl_today: float
    max_daily_loss: float
    daily_remaining: float


@router.get("/daily-status", response_model=DailyRiskStatus)
async def get_daily_risk_status(container: ContainerDep) -> DailyRiskStatus:
    """Return the current daily P&L status."""
    redis_client = container.redis_manager.client
    today_str = ist_today().isoformat()
    raw = await redis_client.get(f"risk:daily_pnl:{today_str}")
    realized = float(raw.decode() if isinstance(raw, bytes) else raw) if raw else 0.0
    # Match DailyLossTracker semantics: only realized LOSSES consume capacity.
    daily_used = max(0.0, -realized)
    return DailyRiskStatus(
        realized_pnl_today=realized,
        max_daily_loss=container.settings.max_daily_loss,
        daily_remaining=max(0.0, container.settings.max_daily_loss - daily_used),
    )


@router.get("/{correlation_id}", response_model=RiskAssessment)
async def get_risk_assessment(
    correlation_id: UUID,
    container: ContainerDep,
) -> RiskAssessment:
    """Retrieve the latest risk assessment for a correlation ID."""
    assessment = await container.risk_repository.get(correlation_id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Risk assessment not found for correlation ID: {correlation_id}",
        )
    return assessment
