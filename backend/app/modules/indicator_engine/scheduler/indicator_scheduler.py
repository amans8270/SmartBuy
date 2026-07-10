"""Indicator scheduler for handling incoming candle and options chain events."""

import structlog
from backend.app.modules.indicator_engine.services.indicator_coordinator import IndicatorCoordinator
from backend.app.shared.events.market import CandleClosed, OptionChainUpdated

logger = structlog.get_logger(__name__)


class IndicatorScheduler:
    """Listens to market events and schedules technical/options calculations."""

    def __init__(self, coordinator: IndicatorCoordinator) -> None:
        self._coordinator = coordinator

    async def handle_candle_closed(self, event: CandleClosed) -> None:
        """Trigger technical indicators calculation for closed candle."""
        logger.info(
            "indicator_scheduler_candle_closed",
            symbol=event.symbol,
            timeframe=event.timeframe,
            timestamp=event.timestamp,
        )
        try:
            await self._coordinator.calculate_all(event.symbol, event.timeframe)
        except Exception as exc:
            logger.error(
                "indicator_scheduler_candle_closed_failed",
                symbol=event.symbol,
                timeframe=event.timeframe,
                error=str(exc),
            )

    async def handle_option_chain_updated(self, event: OptionChainUpdated) -> None:
        """Trigger options Greeks and PCR calculations on chain update."""
        logger.info(
            "indicator_scheduler_option_chain_updated",
            symbol=event.symbol,
            expiry=event.expiry,
            timestamp=event.snapshot_timestamp,
        )
        try:
            await self._coordinator.calculate_option_chain(event.symbol)
        except Exception as exc:
            logger.error(
                "indicator_scheduler_option_chain_calculation_failed",
                symbol=event.symbol,
                error=str(exc),
            )
