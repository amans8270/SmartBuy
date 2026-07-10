"""Broker API router."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.broker.domain.entities import BrokerOrder, FundsResponse

router = APIRouter(prefix="/broker", tags=["broker"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/funds", response_model=FundsResponse)
async def get_funds(container: ContainerDep) -> FundsResponse:
    """Query the broker for available funds."""
    return await container.broker_connection.get_funds()


@router.get("/orders/{correlation_id}", response_model=list[BrokerOrder])
async def get_orders(
    correlation_id: UUID,
    container: ContainerDep,
) -> list[BrokerOrder]:
    """Retrieve all orders for a correlation ID."""
    orders = await container.order_repository.get_by_correlation_id(correlation_id)
    if not orders:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No orders found for correlation ID: {correlation_id}",
        )
    return orders
