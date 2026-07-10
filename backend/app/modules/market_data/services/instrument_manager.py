"""Instrument Manager Service."""

from datetime import date
from typing import Optional
import structlog
from backend.app.modules.market_data.domain.entities import Instrument
from backend.app.modules.market_data.storage.persistence_service import PersistenceService
from backend.app.modules.market_data.cache.cache_manager import CacheManager
from backend.app.modules.market_data.exceptions import InstrumentException

logger = structlog.get_logger(__name__)


class InstrumentManager:
    """Manages active trading instruments and contract lifecycles (expired updates)."""

    def __init__(self, persistence_service: PersistenceService, cache_manager: CacheManager) -> None:
        self._persistence = persistence_service
        self._cache = cache_manager

    async def register_instrument(self, instrument: Instrument) -> None:
        """Register a new active contract definition."""
        try:
            # 1. Save to DB
            await self._persistence.save_instrument(instrument)
            # 2. Cache in Redis
            await self._cache.set_instrument(instrument)
        except Exception as ex:
            logger.error("instrument_registration_failed", token=instrument.token, error=str(ex))
            raise InstrumentException(f"Failed to register instrument: {ex}") from ex

    async def get_instrument(self, token: str) -> Optional[Instrument]:
        """Fetch instrument metadata from cache or DB."""
        # Try cache first
        instrument = await self._cache.get_instrument(token)
        if not instrument:
            # Fallback to DB
            all_insts = await self._persistence.get_all_instruments()
            for inst in all_insts:
                if inst.token == token:
                    await self._cache.set_instrument(inst)  # Fill cache
                    return inst
        return instrument

    async def get_instruments_by_symbol(self, symbol: str) -> list[Instrument]:
        """Fetch active contracts matching the symbol name."""
        all_insts = await self._persistence.get_all_instruments()
        return [inst for inst in all_insts if inst.symbol == symbol.upper()]

    async def clean_expired_contracts(self, current_date: date) -> int:
        """Scan active contracts and automatically remove expired ones."""
        removed_count = 0
        try:
            all_insts = await self._persistence.get_all_instruments()
            for inst in all_insts:
                if inst.expiry and inst.expiry < current_date:
                    # Remove from DB
                    await self._persistence.delete_instrument(inst.token)
                    
                    # Remove from Redis cache by setting it to empty/deleting
                    try:
                        client = self._cache._redis.client
                        await client.hdel("market:instruments", inst.token)
                    except Exception as redis_ex:
                        logger.warn("failed_to_clear_expired_instrument_redis", token=inst.token, error=str(redis_ex))
                        # Clear fallback cache
                        self._cache._fallback_cache.pop(f"market:instruments:{inst.token}", None)
                        
                    removed_count += 1
                    logger.info("expired_instrument_removed", token=inst.token, symbol=inst.symbol, expiry=inst.expiry)
            return removed_count
        except Exception as ex:
            logger.error("clean_expired_contracts_failed", error=str(ex))
            raise InstrumentException(f"Failed to clear expired instruments: {ex}") from ex
