"""Execution API router."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.broker.domain.entities import BrokerOrder

router = APIRouter(prefix="/execution", tags=["execution"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/orders/{correlation_id}", response_model=list[BrokerOrder])
async def get_execution_orders(
    correlation_id: UUID,
    container: ContainerDep,
) -> list[BrokerOrder]:
    """Retrieve all orders placed during execution for a correlation ID."""
    orders = await container.order_repository.get_by_correlation_id(correlation_id)
    if not orders:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No execution orders found for correlation ID: {correlation_id}",
        )
    return orders
