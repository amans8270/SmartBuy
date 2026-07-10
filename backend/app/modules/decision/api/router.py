"""Decision API router."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.decision.domain.entities import TradeRecommendation

router = APIRouter(prefix="/decision", tags=["decision"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/{correlation_id}", response_model=TradeRecommendation)
async def get_trade_recommendation(
    correlation_id: UUID,
    container: ContainerDep,
) -> TradeRecommendation:
    """Retrieve the latest trade recommendation associated with a correlation ID."""
    recommendation = await container.recommendation_repository.get(correlation_id)
    if recommendation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trade recommendation not found for correlation ID: {correlation_id}",
        )
    return recommendation
