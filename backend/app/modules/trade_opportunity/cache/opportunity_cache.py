"""Redis cache interface for Trade Opportunity Engine."""

import json
from typing import List, Dict, Any, Optional

import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.trade_opportunity.domain.entities import TradeOpportunity

logger = structlog.get_logger(__name__)


class OpportunityCache:
    """Caching boundary for Trade Opportunities lists, ranking scores, and high priority queues."""

    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 3600) -> None:
        self._redis_manager = redis_manager
        self._ttl = ttl_seconds

    def _get_opportunities_key(self, instrument: str) -> str:
        return f"opportunity:current:{instrument.upper()}"

    def _get_high_priority_key(self) -> str:
        return "opportunity:queue:high_priority"

    async def get_opportunities(self, instrument: str) -> List[TradeOpportunity]:
        """Fetch cached active opportunities list from Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_opportunities_key(instrument)
            data_str = await client.get(key)
            if data_str:
                data = json.loads(data_str)
                return [TradeOpportunity.model_validate(item) for item in data]
        except Exception as exc:
            logger.warn("opportunity_cache_read_failed", error=str(exc))
        return []

    async def set_opportunities(self, instrument: str, opportunities: List[TradeOpportunity]) -> None:
        """Cache current opportunities list to Redis."""
        try:
            client = self._redis_manager.client
            key = self._get_opportunities_key(instrument)
            data_str = json.dumps([opp.model_dump(mode="json") for opp in opportunities])
            await client.set(key, data_str, ex=self._ttl)
        except Exception as exc:
            logger.warn("opportunity_cache_write_failed", error=str(exc))

    async def push_high_priority(self, opp: TradeOpportunity) -> None:
        """Push a priority 1 candidate opportunity onto the high priority Redis queue."""
        try:
            client = self._redis_manager.client
            key = self._get_high_priority_key()
            data_str = json.dumps(opp.model_dump(mode="json"))
            await client.rpush(key, data_str)
        except Exception as exc:
            logger.warn("opportunity_cache_push_priority_failed", error=str(exc))

    async def pop_high_priority(self) -> Optional[TradeOpportunity]:
        """Pop a candidate opportunity off the high priority queue."""
        try:
            client = self._redis_manager.client
            key = self._get_high_priority_key()
            data_str = await client.lpop(key)
            if data_str:
                return TradeOpportunity.model_validate(json.loads(data_str))
        except Exception as exc:
            logger.warn("opportunity_cache_pop_priority_failed", error=str(exc))
        return None
