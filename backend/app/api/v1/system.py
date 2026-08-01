"""Infrastructure API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi import status as http_status

from backend.app.api.dependencies import get_current_user
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.core.services.engine_control import MarketClosedError
from backend.app.modules.auth.domain.entities import User
from backend.app.shared.schemas.health import HealthRead
from backend.app.shared.schemas.status import EngineStatusRead, StatusRead
from backend.app.shared.schemas.version import VersionRead

router = APIRouter(tags=["system"])
ContainerDep = Annotated[Container, Depends(get_container)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]


@router.get("/health", response_model=HealthRead)
async def health(container: ContainerDep) -> HealthRead:
    """Return dependency health, application version, and uptime."""

    return await container.health_service.get_health()


@router.get("/version", response_model=VersionRead)
async def version(container: ContainerDep) -> VersionRead:
    """Return application version metadata."""

    return await container.version_service.get_version()


@router.get("/status", response_model=StatusRead)
async def status(container: ContainerDep) -> StatusRead:
    """Return process status."""

    return await container.status_service.get_status()


@router.get("/engine/status", response_model=EngineStatusRead)
async def engine_status(container: ContainerDep) -> EngineStatusRead:
    """Return trading engine active/stopped operational status."""

    return await container.engine_control_service.get_status()


@router.post("/engine/start", response_model=EngineStatusRead)
async def engine_start(
    user: CurrentUserDep,
    container: ContainerDep,
) -> EngineStatusRead:
    """Start trading engine execution pipeline (requires authentication).

    Rejects with 400 {code: market_closed} outside Indian market hours.
    """

    operator = user.email or user.username or "Operator"
    try:
        return await container.engine_control_service.start_engine(user_identifier=operator)
    except MarketClosedError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "market_closed",
                "message": str(exc),
                "next_open_ist": exc.next_open_ist,
            },
        ) from exc


@router.post("/engine/stop", response_model=EngineStatusRead)
async def engine_stop(
    user: CurrentUserDep,
    container: ContainerDep,
) -> EngineStatusRead:
    """Stop trading engine execution pipeline (requires authentication)."""

    return await container.engine_control_service.stop_engine()

