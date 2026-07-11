"""Redis cache interface for Strategy Intelligence Engine."""

import json
from typing import List, Optional, Dict
import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.strategy_engine.domain.entities import StrategyRanking, StrategyEvaluationResult

logger = structlog.get_logger(__name__)


class StrategyCache:
    """Caching boundary for strategy eligibility results, scores, and rankings."""

    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 3600) -> None:
        self._redis_manager = redis_manager
        self._ttl = ttl_seconds

    def _get_ranking_key(self, symbol: str, timeframe: str) -> str:
        return f"strategy:ranking:{symbol.upper()}:{timeframe.upper()}"

    def _get_eligible_key(self, symbol: str, timeframe: str) -> str:
        return f"strategy:eligible:{symbol.upper()}:{timeframe.upper()}"

    async def get_rankings(self, symbol: str, timeframe: str) -> List[StrategyRanking]:
        """Fetch cached strategy rankings from Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_ranking_key(symbol, timeframe)
            data_str = await client.get(key)
            if data_str:
                data = json.loads(data_str)
                return [StrategyRanking.model_validate(item) for item in data]
        except Exception as exc:
            logger.warn("strategy_cache_rankings_read_failed", error=str(exc))
        return []

    async def set_rankings(self, symbol: str, timeframe: str, rankings: List[StrategyRanking]) -> None:
        """Cache strategy rankings list to Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_ranking_key(symbol, timeframe)
            data_str = json.dumps([r.model_dump() for r in rankings])
            await client.set(key, data_str, ex=self._ttl)
        except Exception as exc:
            logger.warn("strategy_cache_rankings_write_failed", error=str(exc))

    async def get_eligible_strategies(self, symbol: str, timeframe: str) -> List[str]:
        """Fetch list of eligible strategy names from Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_eligible_key(symbol, timeframe)
            data_str = await client.get(key)
            if data_str:
                return json.loads(data_str)
        except Exception as exc:
            logger.warn("strategy_cache_eligible_read_failed", error=str(exc))
        return []

    async def set_eligible_strategies(self, symbol: str, timeframe: str, strategy_names: List[str]) -> None:
        """Cache eligible strategies list to Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_eligible_key(symbol, timeframe)
            data_str = json.dumps(strategy_names)
            await client.set(key, data_str, ex=self._ttl)
        except Exception as exc:
            logger.warn("strategy_cache_eligible_write_failed", error=str(exc))
