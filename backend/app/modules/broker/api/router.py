"""Broker API router."""

from uuid import UUID
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.broker.domain.entities import BrokerOrder, FundsResponse, BrokerProfile, BrokerToken, BrokerPosition, BrokerHolding

router = APIRouter(prefix="/broker", tags=["broker"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/login")
async def get_login_url(container: ContainerDep) -> dict[str, str]:
    """Retrieve the Upstox OAuth login authorization URL."""
    url = container.broker_oauth_service.get_authorization_url()
    return {"url": url}


@router.get("/callback")
async def oauth_callback(code: str, container: ContainerDep) -> dict[str, Any]:
    """Callback endpoint for Upstox OAuth redirect. Exchanges code for token."""
    try:
        token = await container.broker_connection.authenticate(code)
        return {
            "status": "success",
            "message": "Authentication successful.",
            "client_id": token.client_id,
            "expires_at": token.expires_at.isoformat(),
        }
    except Exception as ex:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth authentication failed: {str(ex)}",
        )


@router.post("/logout")
async def logout(container: ContainerDep) -> dict[str, str]:
    """Invalidate session and disconnect stream feeds."""
    success = await container.broker_connection.logout()
    if success:
        return {"status": "success", "message": "Logged out successfully."}
    return {"status": "failed", "message": "Logout failed or no active session."}


@router.get("/funds")
async def get_funds(container: ContainerDep) -> FundsResponse:
    """Query the broker for available funds."""
    try:
        funds = await container.broker_connection.get_funds()
        return FundsResponse(
            available_cash=funds.available_cash,
            used_margin=funds.used_margin,
            total_balance=funds.margin,
        )
    except Exception as ex:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to query funds from broker: {str(ex)}",
        )


@router.get("/profile", response_model=BrokerProfile)
async def get_profile(container: ContainerDep) -> BrokerProfile:
    """Fetch authenticated client profile details."""
    try:
        return await container.broker_connection.get_profile()
    except Exception as ex:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to query profile: {str(ex)}",
        )


@router.get("/positions", response_model=list[BrokerPosition])
async def get_positions(container: ContainerDep) -> list[BrokerPosition]:
    """Fetch active net positions."""
    try:
        return await container.broker_connection.get_positions()
    except Exception as ex:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to query positions: {str(ex)}",
        )


@router.get("/holdings", response_model=list[BrokerHolding])
async def get_holdings(container: ContainerDep) -> list[BrokerHolding]:
    """Fetch portfolio holdings."""
    try:
        return await container.broker_connection.get_holdings()
    except Exception as ex:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to query holdings: {str(ex)}",
        )


@router.get("/orders/{correlation_id}", response_model=list[BrokerOrder])
async def get_orders_by_correlation(
    correlation_id: UUID,
    container: ContainerDep,
) -> list[BrokerOrder]:
    """Retrieve all orders matching correlation ID from local cache."""
    # We fetch orders matching correlation_id from broker order repository
    # Note: we use our broker_order_repository which maps broker_orders table.
    async with container.database_manager.session() as session:
        from sqlalchemy import select
        from backend.app.core.database.models import BrokerOrderRecord
        from backend.app.modules.broker.repositories.order_repository import _order_from_record
        result = await session.execute(
            select(BrokerOrderRecord)
            .where(BrokerOrderRecord.correlation_id == correlation_id)
            .order_by(BrokerOrderRecord.created_at.desc())
        )
        orders = [_order_from_record(r) for r in result.scalars().all()]
        
    if not orders:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No orders found for correlation ID: {correlation_id}",
        )
    return orders


@router.get("/health")
async def get_health(container: ContainerDep) -> dict[str, Any]:
    """Run real-time API health checks."""
    try:
        return await container.broker_connection.health()
    except Exception as ex:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Health check failed: {str(ex)}",
        )
