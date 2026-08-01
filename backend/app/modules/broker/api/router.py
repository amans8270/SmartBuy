"""Broker API router (JWT-protected). OAuth callback is public — see oauth_public.py."""

import base64
import json
from datetime import UTC, datetime, timedelta
from uuid import UUID
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing_extensions import Annotated

from backend.app.api.dependencies import CurrentUserIdDep
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.broker.domain.entities import BrokerOrder, FundsResponse, BrokerProfile, BrokerToken, BrokerPosition, BrokerHolding

router = APIRouter(prefix="/broker", tags=["broker"])
ContainerDep = Annotated[Container, Depends(get_container)]


# ─── Schemas ──────────────────────────────────────────────────────────────────

class SetTokenRequest(BaseModel):
    access_token: str


class TokenStatusResponse(BaseModel):
    has_token: bool
    is_valid: bool
    expires_at: str | None = None
    minutes_remaining: int | None = None
    source: str = "none"  # "database" | "env" | "none"


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _decode_jwt_exp(token: str) -> datetime | None:
    """Decode the exp claim from a JWT without verifying the signature."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        payload_b64 = parts[1]
        # Add padding
        payload_b64 += "=" * (4 - len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
        exp = payload.get("exp")
        if exp:
            return datetime.fromtimestamp(int(exp), tz=UTC)
        return None
    except Exception:
        return None



@router.get("/login")
async def get_login_url(
    container: ContainerDep,
    user_id: CurrentUserIdDep,
) -> dict[str, str]:
    """Return Upstox OAuth URL with signed state bound to the current user."""
    state = container.broker_oauth_service.create_oauth_state(user_id)
    url = container.broker_oauth_service.get_authorization_url(state=state)
    return {"url": url, "state": state}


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


@router.post("/set-token", response_model=TokenStatusResponse)
async def set_daily_token(
    body: SetTokenRequest,
    container: ContainerDep,
    user_id: CurrentUserIdDep,
) -> TokenStatusResponse:
    """Accept a daily Upstox trading access token pasted by the user.

    The token is validated (JWT expiry decoded), encrypted, and saved to the
    database.  Returns the expiry timestamp and minutes remaining.
    """
    token = body.access_token.strip()
    if not token or len(token) < 20:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid access token — please paste the full JWT from Upstox.",
        )

    expires_at = _decode_jwt_exp(token)
    now = datetime.now(UTC)

    if expires_at and expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Token has already expired at {expires_at.isoformat()}. Please generate a fresh token from Upstox.",
        )

    # Encrypt and persist
    encrypted = container.broker_token_manager.encrypt(token)
    broker_token = BrokerToken(
        client_id=container.settings.upstox_client_id,
        access_token=encrypted,
        refresh_token=None,
        expires_at=expires_at or (now + timedelta(hours=24)),
    )
    await container.broker_token_repository.save(broker_token)

    minutes_remaining = int((broker_token.expires_at - now).total_seconds() / 60) if broker_token.expires_at else None

    return TokenStatusResponse(
        has_token=True,
        is_valid=True,
        expires_at=broker_token.expires_at.isoformat() if broker_token.expires_at else None,
        minutes_remaining=minutes_remaining,
        source="database",
    )


@router.get("/token-status", response_model=TokenStatusResponse)
async def get_token_status(container: ContainerDep) -> TokenStatusResponse:
    """Return the current trading token validity status and time remaining."""
    now = datetime.now(UTC)
    client_id = container.settings.upstox_client_id

    # 1. Try database token first
    db_token = await container.broker_token_repository.get(client_id)
    if db_token:
        try:
            raw = container.broker_token_manager.decrypt(db_token.access_token)
            expires_at = _decode_jwt_exp(raw) or db_token.expires_at
            is_valid = bool(expires_at and expires_at > now)
            mins = int((expires_at - now).total_seconds() / 60) if (expires_at and is_valid) else 0
            return TokenStatusResponse(
                has_token=True,
                is_valid=is_valid,
                expires_at=expires_at.isoformat() if expires_at else None,
                minutes_remaining=mins if is_valid else 0,
                source="database",
            )
        except Exception:
            pass

    # 2. Fall back to env token
    env_token = container.settings.upstox_access_token
    if env_token:
        expires_at = _decode_jwt_exp(env_token)
        is_valid = bool(expires_at and expires_at > now)
        mins = int((expires_at - now).total_seconds() / 60) if (expires_at and is_valid) else 0
        return TokenStatusResponse(
            has_token=True,
            is_valid=is_valid,
            expires_at=expires_at.isoformat() if expires_at else None,
            minutes_remaining=mins if is_valid else 0,
            source="env",
        )

    return TokenStatusResponse(has_token=False, is_valid=False, source="none")
