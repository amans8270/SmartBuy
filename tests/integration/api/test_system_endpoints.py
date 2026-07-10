"""System endpoint integration tests."""

from backend.app.core.constants.app import ServiceStatus
from backend.app.shared.schemas.health import DependencyHealth, HealthRead
from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_version_endpoint(app: FastAPI) -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/version")

    assert response.status_code == 200
    assert response.json()["app_name"] == "SmartBuy"
    assert response.headers["X-Request-ID"]


def test_status_endpoint(app: FastAPI) -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/status")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_health_endpoint_returns_dependency_fields(app: FastAPI) -> None:
    with TestClient(app) as client:
        client.app.state.container.health_service = FakeHealthService()
        response = client.get("/api/v1/health")

    body = response.json()
    assert response.status_code == 200
    assert set(body) == {"status", "database", "redis", "rabbitmq", "version", "uptime"}
    assert body["version"] == "0.1.0"


def test_metrics_endpoint(app: FastAPI) -> None:
    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 200
    assert "smartbuy_http_requests_total" in response.text


class FakeHealthService:
    """Deterministic health service for API integration tests."""

    async def get_health(self) -> HealthRead:
        dependency = DependencyHealth(status=ServiceStatus.HEALTHY, latency_ms=1.0)
        return HealthRead(
            status=ServiceStatus.HEALTHY,
            database=dependency,
            redis=dependency,
            rabbitmq=dependency,
            version="0.1.0",
            uptime=1.0,
        )
