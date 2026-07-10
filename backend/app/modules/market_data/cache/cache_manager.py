"""Redis caching layer for Market Data Engine."""

import json
from typing import Any, Optional
import structlog
from backend.app.core.redis.manager import RedisManager
from backend.app.modules.market_data.domain.entities import (
    Tick,
    Candle,
    OptionChain,
    MarketSnapshot,
    Instrument,
)
from backend.app.modules.market_data.domain.enums import MarketStatus
from backend.app.modules.market_data.exceptions import CacheException

logger = structlog.get_logger(__name__)


class CacheManager:
    """Caching layer manager using Redis hash maps and keys with configurable TTL."""

    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 86400) -> None:
        self._redis = redis_manager
        self._ttl = ttl_seconds
        # In-memory fallback if Redis is unavailable during dev or tests
        self._fallback_cache: dict[str, str] = {}

    def _get_key(self, prefix: str, identifier: str) -> str:
        return f"market:{prefix}:{identifier.upper()}"

    async def set_latest_tick(self, tick: Tick) -> None:
        """Cache the latest tick for a symbol."""
        key = self._get_key("tick", tick.instrument)
        data = tick.model_dump_json()
        try:
            client = self._redis.client
            await client.set(key, data, ex=self._ttl)
        except Exception as ex:
            logger.warn("redis_cache_failed_falling_back", key=key, error=str(ex))
            self._fallback_cache[key] = data

    async def get_latest_tick(self, symbol: str) -> Optional[Tick]:
        """Retrieve the latest cached tick for a symbol."""
        key = self._get_key("tick", symbol)
        try:
            client = self._redis.client
            data = await client.get(key)
        except Exception as ex:
            logger.warn("redis_get_failed_falling_back", key=key, error=str(ex))
            data = self._fallback_cache.get(key)

        if data:
            return Tick.model_validate_json(data)
        return None

    async def set_latest_candle(self, candle: Candle) -> None:
        """Cache the latest candle for a symbol and timeframe."""
        key = f"market:candle:{candle.instrument.upper()}:{candle.timeframe.upper()}"
        data = candle.model_dump_json()
        try:
            client = self._redis.client
            await client.set(key, data, ex=self._ttl)
        except Exception as ex:
            logger.warn("redis_cache_failed_falling_back", key=key, error=str(ex))
            self._fallback_cache[key] = data

    async def get_latest_candle(self, symbol: str, timeframe: str) -> Optional[Candle]:
        """Retrieve the latest cached candle."""
        key = f"market:candle:{symbol.upper()}:{timeframe.upper()}"
        try:
            client = self._redis.client
            data = await client.get(key)
        except Exception as ex:
            logger.warn("redis_get_failed_falling_back", key=key, error=str(ex))
            data = self._fallback_cache.get(key)

        if data:
            return Candle.model_validate_json(data)
        return None

    async def set_latest_option_chain(self, option_chain: OptionChain) -> None:
        """Cache option chain snapshot."""
        key = self._get_key("option_chain", option_chain.symbol)
        data = option_chain.model_dump_json()
        try:
            client = self._redis.client
            await client.set(key, data, ex=self._ttl)
        except Exception as ex:
            logger.warn("redis_cache_failed_falling_back", key=key, error=str(ex))
            self._fallback_cache[key] = data

    async def get_latest_option_chain(self, symbol: str) -> Optional[OptionChain]:
        """Retrieve the latest cached option chain."""
        key = self._get_key("option_chain", symbol)
        try:
            client = self._redis.client
            data = await client.get(key)
        except Exception as ex:
            logger.warn("redis_get_failed_falling_back", key=key, error=str(ex))
            data = self._fallback_cache.get(key)

        if data:
            return OptionChain.model_validate_json(data)
        return None

    async def set_latest_snapshot(self, snapshot: MarketSnapshot) -> None:
        """Cache unified market state snapshot."""
        key = self._get_key("snapshot", snapshot.symbol)
        data = snapshot.model_dump_json()
        try:
            client = self._redis.client
            await client.set(key, data, ex=self._ttl)
        except Exception as ex:
            logger.warn("redis_cache_failed_falling_back", key=key, error=str(ex))
            self._fallback_cache[key] = data

    async def get_latest_snapshot(self, symbol: str) -> Optional[MarketSnapshot]:
        """Retrieve the latest cached snapshot."""
        key = self._get_key("snapshot", symbol)
        try:
            client = self._redis.client
            data = await client.get(key)
        except Exception as ex:
            logger.warn("redis_get_failed_falling_back", key=key, error=str(ex))
            data = self._fallback_cache.get(key)

        if data:
            return MarketSnapshot.model_validate_json(data)
        return None

    async def set_instrument(self, instrument: Instrument) -> None:
        """Cache contract details in Redis hash maps."""
        key = "market:instruments"
        field = instrument.token
        data = instrument.model_dump_json()
        try:
            client = self._redis.client
            await client.hset(key, field, data)
        except Exception as ex:
            logger.warn("redis_cache_failed_falling_back", key=f"{key}:{field}", error=str(ex))
            self._fallback_cache[f"{key}:{field}"] = data

    async def get_instrument(self, token: str) -> Optional[Instrument]:
        """Retrieve cached instrument detail."""
        key = "market:instruments"
        field = token
        try:
            client = self._redis.client
            data = await client.hget(key, field)
        except Exception as ex:
            logger.warn("redis_get_failed_falling_back", key=f"{key}:{field}", error=str(ex))
            data = self._fallback_cache.get(f"{key}:{field}")

        if data:
            return Instrument.model_validate_json(data)
        return None

    async def set_market_status(self, status: MarketStatus) -> None:
        """Cache the current market status."""
        key = "market:status"
        data = status.value
        try:
            client = self._redis.client
            await client.set(key, data)
        except Exception as ex:
            logger.warn("redis_cache_failed_falling_back", key=key, error=str(ex))
            self._fallback_cache[key] = data

    async def get_market_status(self) -> Optional[MarketStatus]:
        """Retrieve cached market status."""
        key = "market:status"
        try:
            client = self._redis.client
            data = await client.get(key)
        except Exception as ex:
            logger.warn("redis_get_failed_falling_back", key=key, error=str(ex))
            data = self._fallback_cache.get(key)

        if data:
            return MarketStatus(data)
        return None
