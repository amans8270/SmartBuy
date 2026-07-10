"""Tick processor service."""

import structlog
from backend.app.modules.market_data.domain.entities import Tick
from backend.app.modules.market_data.exceptions import InvalidTickException
from backend.app.modules.market_data.validators.market_validator import MarketValidator
from backend.app.modules.market_data.storage.persistence_service import PersistenceService
from backend.app.modules.market_data.cache.cache_manager import CacheManager
from backend.app.modules.market_data.publishers.market_publisher import MarketPublisher
from backend.app.modules.market_data.builders.candle_builder import CandleBuilder

logger = structlog.get_logger(__name__)


class TickProcessor:
    """Validate, normalize, store, cache, and publish live ticks."""

    def __init__(
        self,
        validator: MarketValidator,
        persistence_service: PersistenceService,
        cache_manager: CacheManager,
        publisher: MarketPublisher,
        candle_builder: CandleBuilder,
    ) -> None:
        self._validator = validator
        self._persistence = persistence_service
        self._cache = cache_manager
        self._publisher = publisher
        self._candle_builder = candle_builder

        # Stats for health monitoring
        self.processed_count: int = 0
        self.dropped_count: int = 0

    async def process_tick(self, tick: Tick) -> None:
        """Validate, persist, cache, and trigger candle aggregation."""
        try:
            # 1. Validate
            self._validator.validate_tick(tick)

            # 2. Persist
            tick_id = await self._persistence.save_tick(tick)

            # 3. Cache
            await self._cache.set_latest_tick(tick)

            # 4. Publish processed and stored events
            await self._publisher.publish_tick_processed(tick)
            await self._publisher.publish_tick_stored(tick, tick_id)

            # 5. Feed into Candle Builder
            await self._candle_builder.process_tick(tick)

            self.processed_count += 1

        except InvalidTickException as ex:
            self.dropped_count += 1
            logger.warn(
                "tick_validation_rejected",
                symbol=tick.instrument,
                timestamp=tick.timestamp.isoformat(),
                reason=str(ex),
            )
        except Exception as ex:
            self.dropped_count += 1
            logger.error(
                "tick_processing_failed",
                symbol=tick.instrument,
                error=str(ex),
            )
