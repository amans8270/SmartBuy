"""Approval Health Service — monitors indicators of health in the approval workflow engine."""

from __future__ import annotations

import time
from uuid import UUID

import structlog

from backend.app.core.constants.app import ServiceStatus
from backend.app.modules.approval.cache.approval_cache import ApprovalCache
from backend.app.modules.approval.domain.entities import ApprovalStatus
from backend.app.modules.approval.repositories.approval_repository import ApprovalRepository
from backend.app.shared.schemas.health import DependencyHealth

logger = structlog.get_logger(__name__)


class ApprovalHealthService:
    """Computes health status, metrics, and prevents workflow lock deadlocks."""

    def __init__(self, repository: ApprovalRepository, cache: ApprovalCache) -> None:
        self._repo = repository
        self._cache = cache

    async def get_health_metrics(self) -> dict:
        """Collect and return real-time metrics of the approval system."""
        # 1. Count pending sessions
        pending_session = await self._repo.get_pending_session()
        pending_count = 1 if pending_session else 0

        # 2. Count total, expired and approved sessions for stats
        history = await self._repo.list_history(limit=100)
        total = len(history)

        expired_count = sum(1 for s in history if s.status in (ApprovalStatus.EXPIRED, "EXPIRED"))
        approved_count = sum(1 for s in history if s.status in (ApprovalStatus.APPROVED, "APPROVED"))
        rejected_count = sum(1 for s in history if s.status in (ApprovalStatus.REJECTED, "REJECTED"))

        timeout_rate = (expired_count / total) if total > 0 else 0.0

        # 3. Check workflow lock status
        active_lock = False
        if pending_session:
            active_lock = await self._cache.is_locked(pending_session.correlation_id)

        # 4. Latency metric placeholder (can track via audit timestamps)
        avg_latency_ms = 0.0
        approved_sessions = [s for s in history if s.approved_at]
        if approved_sessions:
            latencies = [
                (s.approved_at - s.created_at).total_seconds() * 1000
                for s in approved_sessions
            ]
            avg_latency_ms = sum(latencies) / len(latencies)

        return {
            "pending_sessions": pending_count,
            "timeout_rate": round(timeout_rate, 4),
            "approved_count": approved_count,
            "rejected_count": rejected_count,
            "expired_count": expired_count,
            "total_processed": total,
            "workflow_lock_active": active_lock,
            "average_approval_latency_ms": round(avg_latency_ms, 2),
        }

    async def health(self) -> DependencyHealth:
        """FastAPI health probe entrypoint."""
        start = time.perf_counter()
        try:
            metrics = await self.get_health_metrics()
            latency = (time.perf_counter() - start) * 1000
            return DependencyHealth(
                status=ServiceStatus.HEALTHY,
                latency_ms=latency,
                details=metrics,
            )
        except Exception as exc:
            latency = (time.perf_counter() - start) * 1000
            return DependencyHealth(
                status=ServiceStatus.UNHEALTHY,
                latency_ms=latency,
                details={"error": str(exc)},
            )
