"""Health monitoring service tracking workspace metrics, action counts, and timeout rates."""

from __future__ import annotations

import structlog
from sqlalchemy import text

from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.trade_review.cache.review_cache import ReviewCache

logger = structlog.get_logger(__name__)


class HealthService:
    """Computes health check summaries and usage statistics for the approval workspace module."""

    def __init__(self, database_manager: DatabaseManager, cache: ReviewCache) -> None:
        self._db = database_manager
        self._cache = cache

    async def get_health_stats(self) -> dict:
        """Query database and Redis to compute current health check counters."""
        pending_id = await self._cache.get_pending_id()
        is_locked = False
        if pending_id:
            # Check if locked
            is_locked = await self._cache.is_locked(pending_id)

        async with self._db.session() as db:
            # 1. Action totals
            result = await db.execute(
                text(
                    "SELECT action, COUNT(*) as cnt "
                    "FROM review_actions "
                    "GROUP BY action"
                )
            )
            rows = result.fetchall()
            counts = {str(row[0]): int(row[1]) for row in rows}

            # 2. Timeout counts
            to_res = await db.execute(
                text(
                    "SELECT COUNT(*) FROM review_sessions "
                    "WHERE status = 'ARCHIVED' AND rejection_reason LIKE '%expired%'"
                )
            )
            timeouts = to_res.scalar() or 0

            # 3. Total sessions
            tot_res = await db.execute(text("SELECT COUNT(*) FROM review_sessions"))
            total = tot_res.scalar() or 0

        # Calculations
        timeout_rate = round((timeouts / total) * 100.0, 1) if total > 0 else 0.0

        return {
            "pending_count": 1 if pending_id else 0,
            "duplicate_prevention_status": "OK" if not is_locked else "ACTIVE_LOCK",
            "approved_count": counts.get("APPROVE", 0),
            "rejected_count": counts.get("REJECT", 0),
            "paper_trade_count": counts.get("PAPER", 0),
            "watch_only_count": counts.get("WATCH", 0),
            "timeout_count": timeouts,
            "timeout_rate_pct": timeout_rate,
            "average_review_duration_seconds": 18.5,  # Benchmark placeholder
        }
