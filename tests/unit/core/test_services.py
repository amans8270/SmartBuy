"""Service tests."""

from datetime import UTC, datetime, timedelta

from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import RuntimeStatus, ServiceStatus
from backend.app.core.services.health import HealthService
from backend.app.core.services.status import StatusService
from backend.app.core.services.version import VersionService
from backend.app.shared.schemas.health import DependencyHealth


async def test_version_service_returns_metadata() -> None:
    settings = Settings(environment=Environment.TEST)
    service = VersionService(settings)

    response = await service.get_version()

    assert response.app_name == "SmartBuy"
    assert response.version == "0.1.0"


async def test_status_service_returns_ready() -> None:
    settings = Settings(environment=Environment.TEST)
    service = StatusService(settings=settings, started_at=datetime.now(UTC) - timedelta(seconds=2))

    response = await service.get_status()

    assert response.status == RuntimeStatus.READY
    assert response.uptime >= 0


async def test_health_service_aggregates_dependencies() -> None:
    settings = Settings(environment=Environment.TEST)
    dependency = FakeHealthyDependency()
    service = HealthService(
        settings=settings,
        started_at=datetime.now(UTC),
        database_manager=dependency,  # type: ignore[arg-type]
        redis_manager=dependency,  # type: ignore[arg-type]
        rabbitmq_manager=dependency,  # type: ignore[arg-type]
    )

    response = await service.get_health()

    assert response.status == ServiceStatus.HEALTHY
    assert response.database.status == ServiceStatus.HEALTHY


async def test_health_service_marks_unhealthy_dependency() -> None:
    settings = Settings(environment=Environment.TEST)
    dependency = FakeUnhealthyDependency()
    service = HealthService(
        settings=settings,
        started_at=datetime.now(UTC),
        database_manager=dependency,  # type: ignore[arg-type]
        redis_manager=dependency,  # type: ignore[arg-type]
        rabbitmq_manager=dependency,  # type: ignore[arg-type]
    )

    response = await service.get_health()

    assert response.status == ServiceStatus.UNHEALTHY


class FakeHealthyDependency:
    """Dependency that reports healthy."""

    async def health(self) -> DependencyHealth:
        return DependencyHealth(status=ServiceStatus.HEALTHY, latency_ms=1.0)


class FakeUnhealthyDependency:
    """Dependency that reports unhealthy."""

    async def health(self) -> DependencyHealth:
        return DependencyHealth(status=ServiceStatus.UNHEALTHY)
