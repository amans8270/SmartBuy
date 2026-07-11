"""Health monitoring service for execution latency and telemetry."""

from __future__ import annotations

from typing import Any, Dict

import structlog

from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.services.execution_queue import ExecutionQueue

logger = structlog.get_logger(__name__)


class HealthService:
    """Monitors Execution Engine system health, active workflows, and latencies."""

    def __init__(
        self,
        repository: ExecutionRepository,
        queue: ExecutionQueue,
    ) -> None:
        self._repo = repository
        self._queue = queue
        self._sync_failures = 0
        # Latency trackers in milliseconds (rolling/mock telemetry)
        self.broker_latency_ms = 45.0
        self.order_latency_ms = 120.0
        self.fill_latency_ms = 350.0

    def record_sync_failure(self) -> None:
        """Increment synchronization failures."""
        self._sync_failures += 1

    async def check_health(self) -> dict[str, Any]:
        """Perform system health checks and return telemetry data."""
        # Query total retry count from database
        sessions = await self._repo.get_all_sessions(limit=1000)
        total_retries = sum(s.retry_count for s in sessions)
        failed_count = sum(1 for s in sessions if s.status == "FAILED")
        filled_count = sum(1 for s in sessions if s.status == "FILLED")

        active_executions = self._queue.get_active_count()

        status = "HEALTHY"
        if failed_count > 10 or self._sync_failures > 5:
            status = "DEGRADED"

        health_data = {
            "status": status,
            "telemetry": {
                "broker_latency_ms": self.broker_latency_ms,
                "order_latency_ms": self.order_latency_ms,
                "fill_latency_ms": self.fill_latency_ms,
                "active_executions": active_executions,
                "total_retries": total_retries,
                "synchronization_failures": self._sync_failures,
                "completed_executions": filled_count,
                "failed_executions": failed_count,
            },
        }

        logger.info("execution_health_checked", status=status, active=active_executions)
        return health_data
