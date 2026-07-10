"""Infrastructure API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.shared.schemas.health import HealthRead
from backend.app.shared.schemas.status import StatusRead
from backend.app.shared.schemas.version import VersionRead

router = APIRouter(tags=["system"])
ContainerDep = Annotated[Container, Depends(get_container)]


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
