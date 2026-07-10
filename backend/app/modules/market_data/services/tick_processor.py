"""Tick processor service."""

from uuid import uuid4
import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.market_data.domain.entities import Tick
from backend.app.modules.market_data.repositories.tick_repository import TickRepository
from backend.app.modules.market_data.services.candle_builder import CandleBuilder
from backend.app.shared.events.market import TickReceived

logger = structlog.get_logger(__name__)


class TickProcessor:
    """Process incoming ticks: store, publish event, and build candles."""

    def __init__(
        self,
        tick_repository: TickRepository,
        candle_builder: CandleBuilder,
        event_publisher: EventPublisher,
    ) -> None:
        self._tick_repository = tick_repository
        self._candle_builder = candle_builder
        self._event_publisher = event_publisher

    async def process_tick(self, tick: Tick) -> None:
        """Validate, persist, publish event, and aggregate to candles."""
        # Save to database
        await self._tick_repository.save(tick)

        # Publish TickReceived event
        timestamp_ns = int(tick.timestamp.timestamp() * 1e9)
        event = TickReceived(
            correlation_id=uuid4(),
            symbol=tick.symbol,
            price=tick.price,
            volume=tick.volume,
            timestamp_ns=timestamp_ns,
        )
        await self._event_publisher.publish(event)

        # Feed to candle builder
        await self._candle_builder.process_tick(tick)
