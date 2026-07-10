"""Broker layer event consumer."""

from typing import Any
import structlog
from backend.app.core.config.settings import Settings
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.shared.events.market import (
    TickReceived,
    OptionChainReceived,
    HistoricalDataReceived,
    MarketStatusUpdated,
    InstrumentUpdated,
)

logger = structlog.get_logger(__name__)


class BrokerConsumer(EventSubscriber):
    """Listens to AMQP broker layer messages and forwards them to the Market Coordinator."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        coordinator: Any,  # Avoid circular import, typed as Any
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="broker_market_data",
        )
        self._coordinator = coordinator

    @handle(TickReceived)
    async def handle_tick_received(self, event: TickReceived) -> None:
        """Handle incoming live tick stream feed."""
        logger.debug("broker_tick_received_event", symbol=event.symbol, price=event.price)
        await self._coordinator.on_tick_received(event)

    @handle(OptionChainReceived)
    async def handle_option_chain_received(self, event: OptionChainReceived) -> None:
        """Handle incoming option chain feed updates."""
        logger.info("broker_option_chain_received_event", symbol=event.symbol)
        await self._coordinator.on_option_chain_received(event)

    @handle(HistoricalDataReceived)
    async def handle_historical_data_received(self, event: HistoricalDataReceived) -> None:
        """Handle historical data downloads completed."""
        logger.info("broker_historical_data_received_event", symbol=event.symbol)
        await self._coordinator.on_historical_data_received(event)

    @handle(MarketStatusUpdated)
    async def handle_market_status_updated(self, event: MarketStatusUpdated) -> None:
        """Handle market operational state transitions."""
        logger.info("broker_market_status_updated_event", status=event.status)
        await self._coordinator.on_market_status_updated(event)

    @handle(InstrumentUpdated)
    async def handle_instrument_updated(self, event: InstrumentUpdated) -> None:
        """Handle instrument registry sync syncs."""
        logger.info("broker_instrument_updated_event", symbol=event.symbol, token=event.token)
        await self._coordinator.on_instrument_updated(event)
