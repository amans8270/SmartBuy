"""Market Data Engine Health Service."""

from datetime import UTC, datetime
from typing import Any
import structlog
from backend.app.modules.market_data.services.tick_processor import TickProcessor
from backend.app.modules.market_data.storage.persistence_service import PersistenceService
from backend.app.modules.market_data.cache.cache_manager import CacheManager

logger = structlog.get_logger(__name__)


class MarketDataHealthService:
    """Monitors live ticks processing rates, packet drop ratios, storage, and caching health."""

    def __init__(
        self,
        tick_processor: TickProcessor,
        persistence_service: PersistenceService,
        cache_manager: CacheManager,
        started_at: datetime,
    ) -> None:
        self._tick_processor = tick_processor
        self._persistence = persistence_service
        self._cache = cache_manager
        self._started_at = started_at

    async def get_health_status(self) -> dict[str, Any]:
        """Audit current latency, packet loss, tick rates, and storage/cache connectivity."""
        uptime = (datetime.now(UTC) - self._started_at).total_seconds()
        uptime_safe = max(uptime, 1.0)

        processed = self._tick_processor.processed_count
        dropped = self._tick_processor.dropped_count
        total_packets = processed + dropped

        tick_rate = processed / uptime_safe
        packet_loss_pct = (dropped / total_packets * 100.0) if total_packets > 0 else 0.0

        # Check Cache status
        cache_healthy = False
        try:
            redis_health = await self._cache._redis.health()
            cache_healthy = (redis_health.status == "healthy")
        except Exception:
            pass

        # Check DB status
        db_healthy = False
        try:
            db_health = await self._persistence._db.health()
            db_healthy = (db_health.status == "healthy")
        except Exception:
            pass

        status = "HEALTHY"
        if not db_healthy or not cache_healthy:
            status = "DEGRADED"
        if packet_loss_pct > 10.0:
            status = "DEGRADED"

        return {
            "status": status,
            "timestamp": datetime.now(UTC).isoformat(),
            "uptime_seconds": uptime,
            "metrics": {
                "ticks_processed": processed,
                "ticks_dropped": dropped,
                "tick_rate_sec": tick_rate,
                "packet_loss_percent": packet_loss_pct,
            },
            "dependencies": {
                "redis_cache_healthy": cache_healthy,
                "postgres_db_healthy": db_healthy,
            }
        }
