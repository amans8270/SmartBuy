"""Market data engine facade service."""

import structlog

from backend.app.modules.market_data.domain.entities import Candle, OptionChainData, Tick
from backend.app.modules.market_data.domain.enums import MarketStatus
from backend.app.modules.market_data.integrations.base_feed import BaseMarketFeed
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.modules.market_data.repositories.option_chain_repository import (
    OptionChainRepository,
)
from backend.app.modules.market_data.repositories.tick_repository import TickRepository
from backend.app.modules.market_data.services.candle_builder import CandleBuilder
from backend.app.modules.market_data.services.market_session_service import MarketSessionService
from backend.app.modules.market_data.services.option_chain_processor import OptionChainProcessor
from backend.app.modules.market_data.services.tick_processor import TickProcessor

logger = structlog.get_logger(__name__)


class MarketDataService:
    """Facade for the Market Data Engine."""

    def __init__(
        self,
        feed: BaseMarketFeed,
        tick_processor: TickProcessor,
        option_chain_processor: OptionChainProcessor,
        market_session_service: MarketSessionService,
        candle_repository: CandleRepository,
        option_chain_repository: OptionChainRepository,
        tick_repository: TickRepository,
        candle_builder: CandleBuilder,
    ) -> None:
        self._feed = feed
        self._tick_processor = tick_processor
        self._option_chain_processor = option_chain_processor
        self._market_session_service = market_session_service
        self._candle_repository = candle_repository
        self._option_chain_repository = option_chain_repository
        self._tick_repository = tick_repository
        self._candle_builder = candle_builder
        self._live_prices: dict[str, float] = {}

        # Connect callbacks
        self._feed.register_tick_handler(self._on_tick)
        self._feed.register_option_chain_handler(self._on_option_chain)

    async def start(self) -> None:
        """Start the data feed."""
        await self._feed.start()

    async def stop(self) -> None:
        """Stop the data feed."""
        await self._feed.stop()

    async def subscribe_to_symbols(self, symbols: list[str]) -> None:
        """Subscribe to live market feeds for the list of symbols."""
        await self._feed.subscribe_symbols(symbols)

    async def get_latest_candle(self, symbol: str, timeframe: str) -> Candle | None:
        """Return the active candle or the latest committed candle."""
        active = self._candle_builder.get_active_candle(symbol, timeframe)
        if active is not None:
            return active
        return await self._candle_repository.get_latest(symbol, timeframe)

    async def get_candles(self, symbol: str, timeframe: str, count: int) -> list[Candle]:
        """Return the specified number of recent candles."""
        return await self._candle_repository.get_recent(symbol, timeframe, count)

    async def get_option_chain(self, symbol: str) -> OptionChainData | None:
        """Return the latest option-chain snapshot."""
        return await self._option_chain_repository.get_latest(symbol)

    def get_market_status(self) -> MarketStatus:
        """Return the current market status."""
        return self._market_session_service.current_status

    async def get_live_price(self, symbol: str) -> float:
        """Return the latest cached price or fetch the last tick from the DB."""
        upper_sym = symbol.upper()
        if upper_sym in self._live_prices:
            return self._live_prices[upper_sym]

        latest_tick = await self._tick_repository.get_latest(upper_sym)
        if latest_tick is not None:
            self._live_prices[upper_sym] = latest_tick.price
            return latest_tick.price

        raise ValueError(f"No price data available for symbol: {symbol}")

    async def _on_tick(self, tick: Tick) -> None:
        self._live_prices[tick.symbol.upper()] = tick.price
        await self._tick_processor.process_tick(tick)
        try:
            from backend.app.modules.market_data.websocket.market_ws import ws_manager
            await ws_manager.broadcast_tick(tick)
        except Exception as exc:
            logger.error("tick_ws_broadcast_failed", error=str(exc))

    async def _on_option_chain(self, option_chain: OptionChainData) -> None:
        calls_raw = [
            {
                "strike": c.strike,
                "ce_price": c.ce_price,
                "ce_oi": c.ce_oi,
                "ce_volume": c.ce_volume,
                "iv": c.iv,
                "delta": c.delta,
                "gamma": c.gamma,
                "theta": c.theta,
                "vega": c.vega,
            }
            for c in option_chain.calls
        ]
        puts_raw = [
            {
                "strike": p.strike,
                "pe_price": p.pe_price,
                "pe_oi": p.pe_oi,
                "pe_volume": p.pe_volume,
                "iv": p.iv,
                "delta": p.delta,
                "gamma": p.gamma,
                "theta": p.theta,
                "vega": p.vega,
            }
            for p in option_chain.puts
        ]
        processed = await self._option_chain_processor.process_option_chain(
            symbol=option_chain.symbol,
            expiry=option_chain.expiry,
            underlying_price=option_chain.underlying_price,
            calls_raw=calls_raw,
            puts_raw=puts_raw,
            snapshot_timestamp=option_chain.snapshot_timestamp,
        )
        try:
            from backend.app.modules.market_data.websocket.market_ws import ws_manager
            await ws_manager.broadcast_option_chain(processed)
        except Exception as exc:
            logger.error("option_chain_ws_broadcast_failed", error=str(exc))
