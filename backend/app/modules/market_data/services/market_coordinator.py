"""Market Data Coordinator."""

from datetime import date, datetime, timezone
import structlog
from backend.app.modules.market_data.domain.entities import (
    Tick,
    Candle,
    OptionChain,
    Instrument,
)
from backend.app.modules.market_data.domain.enums import MarketStatus
from backend.app.shared.events.market import (
    TickReceived,
    OptionChainReceived,
    HistoricalDataReceived,
    MarketStatusUpdated,
    InstrumentUpdated,
)
from backend.app.modules.market_data.services.tick_processor import TickProcessor
from backend.app.modules.market_data.services.option_chain_processor import OptionChainProcessor
from backend.app.modules.market_data.services.market_session_service import MarketSessionService
from backend.app.modules.market_data.services.instrument_manager import InstrumentManager
from backend.app.modules.market_data.storage.persistence_service import PersistenceService
from backend.app.modules.market_data.cache.cache_manager import CacheManager
from backend.app.modules.market_data.builders.market_snapshot_builder import MarketSnapshotBuilder
from backend.app.modules.market_data.publishers.market_publisher import MarketPublisher

logger = structlog.get_logger(__name__)


class MarketDataCoordinator:
    """Central orchestrator for the Market Data Engine. Handles data routing, snapshots, and states."""

    def __init__(
        self,
        tick_processor: TickProcessor,
        option_chain_processor: OptionChainProcessor,
        market_session_service: MarketSessionService,
        instrument_manager: InstrumentManager,
        persistence_service: PersistenceService,
        cache_manager: CacheManager,
        snapshot_builder: MarketSnapshotBuilder,
        publisher: MarketPublisher,
    ) -> None:
        self._tick_processor = tick_processor
        self._option_chain_processor = option_chain_processor
        self._session_service = market_session_service
        self._instrument_manager = instrument_manager
        self._persistence = persistence_service
        self._cache = cache_manager
        self._snapshot_builder = snapshot_builder
        self._publisher = publisher

        self._last_snapshot_time: dict[str, float] = {}

    async def on_tick_received(self, event: TickReceived) -> None:
        """Route raw tick feed events into the normalization and aggregation processors."""
        # Convert timestamp ns to datetime UTC
        ts = datetime.fromtimestamp(event.timestamp_ns / 1e9, tz=timezone.utc)
        
        # Build normalized Tick model
        tick = Tick(
            instrument=event.symbol,
            exchange="NSE",  # Default to NSE exchange
            timestamp=ts,
            ltp=event.price,
            volume=event.volume,
            oi=None,
            bid=None,
            ask=None,
            bid_quantity=None,
            ask_quantity=None,
            atp=None,
        )

        # 1. Process tick
        await self._tick_processor.process_tick(tick)

        # 2. Build and publish snapshots
        symbol_upper = tick.instrument.upper()
        now = datetime.now(timezone.utc).timestamp()
        last_snap = self._last_snapshot_time.get(symbol_upper, 0.0)

        # Build snapshot every 5 seconds or on important events
        if now - last_snap >= 5.0:
            status = self._session_service.current_status
            snapshot = await self._snapshot_builder.build_snapshot(
                symbol=symbol_upper,
                current_price=tick.ltp,
                market_status=status,
            )
            # Store in DB and Cache
            await self._persistence.save_market_snapshot(snapshot)
            await self._cache.set_latest_snapshot(snapshot)
            # Publish snapshot event
            await self._publisher.publish_snapshot_created(snapshot)
            self._last_snapshot_time[symbol_upper] = now

    async def on_option_chain_received(self, event: OptionChainReceived) -> None:
        """Process raw option chain feed details."""
        expiry_date = date.fromisoformat(event.expiry)
        snap_time = datetime.fromisoformat(event.snapshot_timestamp)

        # Calculate Greeks/PCR and update option chain details
        option_chain = await self._option_chain_processor.process_option_chain(
            symbol=event.symbol,
            expiry=expiry_date,
            underlying_price=event.underlying_price,
            calls_raw=event.calls,
            puts_raw=event.puts,
            snapshot_timestamp=snap_time,
        )
        logger.debug("option_chain_routed_successfully", symbol=event.symbol)

    async def on_historical_data_received(self, event: HistoricalDataReceived) -> None:
        """Bulk import and store historical candle segments."""
        candles_saved = 0
        for candle_dict in event.candles:
            ts = datetime.fromisoformat(candle_dict["timestamp"])
            candle = Candle(
                instrument=event.symbol,
                timeframe=event.timeframe,
                open=float(candle_dict["open"]),
                high=float(candle_dict["high"]),
                low=float(candle_dict["low"]),
                close=float(candle_dict["close"]),
                volume=int(candle_dict["volume"]),
                oi=candle_dict.get("oi"),
                timestamp=ts,
            )
            await self._persistence.save_candle(candle)
            candles_saved += 1

        logger.info("historical_data_imported", symbol=event.symbol, count=candles_saved)

    async def on_market_status_updated(self, event: MarketStatusUpdated) -> None:
        """Update trading session state and publish state transition signals."""
        session_date = date.fromisoformat(event.session_date)
        now_utc = datetime.now(timezone.utc)
        status_upper = event.status.upper()

        if status_upper == "OPEN":
            await self._session_service.open_market(session_date, now_utc)
            await self._cache.set_market_status(MarketStatus.OPEN)
            await self._publisher.publish_market_opened(
                market="NSE",
                session_date=event.session_date,
                open_timestamp=now_utc.isoformat(),
            )
            # Publish trading window start
            await self._publisher.publish_trading_window_started(
                market="NSE",
                session_date=event.session_date,
                start_timestamp=now_utc.isoformat(),
                window_type="OPENING",
            )
        elif status_upper == "CLOSED":
            await self._session_service.close_market(session_date, now_utc)
            await self._cache.set_market_status(MarketStatus.CLOSED)
            await self._publisher.publish_market_closed(
                market="NSE",
                session_date=event.session_date,
                close_timestamp=now_utc.isoformat(),
            )
            # Publish trading window end
            await self._publisher.publish_trading_window_ended(
                market="NSE",
                session_date=event.session_date,
                end_timestamp=now_utc.isoformat(),
                window_type="CLOSING",
            )
        else:
            logger.warn("unhandled_market_status_received", status=event.status)

    async def on_instrument_updated(self, event: InstrumentUpdated) -> None:
        """Register instrument definitions from synced updates."""
        exp_date = date.fromisoformat(event.expiry) if event.expiry else None
        instrument = Instrument(
            token=event.token,
            symbol=event.symbol,
            expiry=exp_date,
            strike=event.strike,
            option_type=event.option_type,
            lot_size=event.lot_size,
            exchange=event.exchange,
            segment=event.segment,
        )
        await self._instrument_manager.register_instrument(instrument)
        logger.info("instrument_updated_successfully", token=event.token, symbol=event.symbol)
