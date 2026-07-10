"""Application constants."""

from enum import StrEnum


class ServiceStatus(StrEnum):
    """Common service status values."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class RuntimeStatus(StrEnum):
    """Runtime status values exposed by the status endpoint."""

    READY = "ready"
    STARTING = "starting"
    STOPPING = "stopping"
