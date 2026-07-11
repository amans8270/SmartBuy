"""Redis cache interface for Market Regime Engine."""

import json
from typing import Optional
import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.market_regime.domain.entities import MarketRegimeResult

logger = structlog.get_logger(__name__)


class RegimeCache:
    """Caching boundary for storing and retrieving current regime classifications."""

    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 86400) -> None:
        self._redis_manager = redis_manager
        self._ttl = ttl_seconds

    def _get_key(self, symbol: str, timeframe: str) -> str:
        return f"regime:{symbol.upper()}:{timeframe.upper()}"

    async def get(self, symbol: str, timeframe: str) -> Optional[MarketRegimeResult]:
        """Fetch cached regime result from Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_key(symbol, timeframe)
            data_str = await client.get(key)
            if data_str:
                return MarketRegimeResult.model_validate_json(data_str)
        except Exception as exc:
            logger.warn("regime_cache_read_failed", error=str(exc))
        return None

    async def set(self, result: MarketRegimeResult) -> None:
        """Cache a regime classification to Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_key(result.symbol, result.timeframe)
            data_str = result.model_dump_json()
            await client.set(key, data_str, ex=self._ttl)
            
            # Also set helper fields for fast querying
            prefix = f"regime:{result.symbol.upper()}:{result.timeframe.upper()}"
            await client.set(f"{prefix}:current", result.regime.value, ex=self._ttl)
            await client.set(f"{prefix}:confidence", str(result.confidence), ex=self._ttl)
            await client.set(f"{prefix}:quality", result.quality.value, ex=self._ttl)
            await client.set(f"{prefix}:trend", result.trend_strength.value, ex=self._ttl)
            await client.set(f"{prefix}:liquidity", result.liquidity_grade.value, ex=self._ttl)

        except Exception as exc:
            logger.warn("regime_cache_write_failed", error=str(exc))
