"""Health endpoint schemas."""

from typing import Any

from pydantic import BaseModel, Field

from backend.app.core.constants.app import ServiceStatus


class DependencyHealth(BaseModel):
    """Read model for a dependency health check."""

    status: ServiceStatus
    latency_ms: float | None = Field(default=None, ge=0)
    details: dict[str, Any] = Field(default_factory=dict)


class HealthRead(BaseModel):
    """Health endpoint response."""

    status: ServiceStatus
    database: DependencyHealth
    redis: DependencyHealth
    rabbitmq: DependencyHealth
    version: str
    uptime: float = Field(ge=0)
