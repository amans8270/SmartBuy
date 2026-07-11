"""Redis cache for storing active position telemetry and state."""

from __future__ import annotations

import json
from typing import Optional
from uuid import UUID

import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.position.domain.entities import ActivePosition

logger = structlog.get_logger(__name__)


class PositionCache:
    """Manages Redis-backed caching of active position state and real-time performance indicators."""

    def __init__(self, redis_manager: RedisManager) -> None:
        self._redis = redis_manager
        self._key_prefix = "pme:position"

    async def cache_position(self, position: ActivePosition) -> None:
        """Cache the full active position details and key parameters in Redis."""
        key = f"{self._key_prefix}:active"
        pnl_key = f"{self._key_prefix}:pnl"
        sl_key = f"{self._key_prefix}:stoploss"
        target_key = f"{self._key_prefix}:target"
        state_key = f"{self._key_prefix}:state"

        data = position.model_dump_json()
        client = self._redis.client

        await client.set(key, data, ex=86400)  # 24 hours expiry
        await client.set(pnl_key, str(position.pnl), ex=86400)
        await client.set(sl_key, str(position.current_stop_loss), ex=86400)
        await client.set(target_key, str(position.target_1), ex=86400)
        await client.set(state_key, position.status.value, ex=86400)

    async def get_position(self) -> Optional[ActivePosition]:
        """Fetch the cached active position from Redis."""
        key = f"{self._key_prefix}:active"
        client = self._redis.client
        data = await client.get(key)
        if not data:
            return None
        try:
            dict_data = json.loads(data)
            return ActivePosition(**dict_data)
        except Exception as exc:
            logger.error("failed_parsing_cached_position", error=str(exc))
            return None

    async def clear(self) -> None:
        """Clear active position indicators from Redis."""
        client = self._redis.client
        await client.delete(
            f"{self._key_prefix}:active",
            f"{self._key_prefix}:pnl",
            f"{self._key_prefix}:stoploss",
            f"{self._key_prefix}:target",
            f"{self._key_prefix}:state",
        )
