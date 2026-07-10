"""Market data event publisher."""

from datetime import datetime
from uuid import uuid4
import structlog
from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.market_data.domain.entities import (
    Tick,
    Candle,
    OptionChain,
    MarketSnapshot,
)
from backend.app.shared.events.market import (
    TickProcessed,
    TickStored,
    CandleStarted,
    CandleUpdated,
    CandleClosed,
    OptionChainUpdated,
    SnapshotCreated,
    ReplayStarted,
    ReplayFinished,
    MarketOpened,
    MarketClosed,
    TradingWindowStarted,
    TradingWindowEnded,
)
from backend.app.modules.market_data.websocket.manager import ws_manager

logger = structlog.get_logger(__name__)


class MarketPublisher:
    """Orchestrates system-wide domain events publishing (RabbitMQ) and UI broadcasts (WebSockets)."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._publisher = event_publisher

    async def publish_tick_processed(self, tick: Tick) -> None:
        """Publish TickProcessed event and broadcast tick via WebSocket."""
        timestamp_ns = int(tick.timestamp.timestamp() * 1e9)
        event = TickProcessed(
            correlation_id=uuid4(),
            symbol=tick.instrument,
            price=tick.ltp,
            volume=tick.volume,
            timestamp_ns=timestamp_ns,
        )
        await self._publisher.publish(event)
        try:
            await ws_manager.broadcast_tick(tick)
        except Exception as ex:
            logger.error("ws_broadcast_tick_failed", symbol=tick.instrument, error=str(ex))

    async def publish_tick_stored(self, tick: Tick, tick_id: str) -> None:
        """Publish TickStored event."""
        timestamp_ns = int(tick.timestamp.timestamp() * 1e9)
        event = TickStored(
            correlation_id=uuid4(),
            symbol=tick.instrument,
            price=tick.ltp,
            volume=tick.volume,
            timestamp_ns=timestamp_ns,
            tick_id=tick_id,
        )
        await self._publisher.publish(event)

    async def publish_candle_started(self, candle: Candle) -> None:
        """Publish CandleStarted event."""
        event = CandleStarted(
            correlation_id=uuid4(),
            symbol=candle.instrument,
            timeframe=candle.timeframe,
            open=candle.open,
            candle_timestamp=candle.timestamp.isoformat(),
        )
        await self._publisher.publish(event)

    async def publish_candle_updated(self, candle: Candle) -> None:
        """Publish CandleUpdated event."""
        event = CandleUpdated(
            correlation_id=uuid4(),
            symbol=candle.instrument,
            timeframe=candle.timeframe,
            open=candle.open,
            high=candle.high,
            low=candle.low,
            close=candle.close,
            volume=candle.volume,
            candle_timestamp=candle.timestamp.isoformat(),
        )
        await self._publisher.publish(event)

    async def publish_candle_closed(self, candle: Candle) -> None:
        """Publish CandleClosed event and broadcast candle via WebSocket."""
        event = CandleClosed(
            correlation_id=uuid4(),
            symbol=candle.instrument,
            timeframe=candle.timeframe,
            open=candle.open,
            high=candle.high,
            low=candle.low,
            close=candle.close,
            volume=candle.volume,
            candle_timestamp=candle.timestamp.isoformat(),
        )
        await self._publisher.publish(event)
        try:
            await ws_manager.broadcast_candle(candle)
        except Exception as ex:
            logger.error("ws_broadcast_candle_failed", symbol=candle.instrument, error=str(ex))

    async def publish_option_chain_updated(self, option_chain: OptionChain) -> None:
        """Publish OptionChainUpdated event and broadcast option chain via WebSocket."""
        event = OptionChainUpdated(
            correlation_id=uuid4(),
            symbol=option_chain.symbol,
            expiry=option_chain.expiry.isoformat(),
            strike_count=len(option_chain.strike_prices),
            underlying_price=option_chain.underlying_price,
            snapshot_timestamp=option_chain.snapshot_timestamp.isoformat(),
        )
        await self._publisher.publish(event)
        try:
            await ws_manager.broadcast_option_chain(option_chain)
        except Exception as ex:
            logger.error("ws_broadcast_option_chain_failed", symbol=option_chain.symbol, error=str(ex))

    async def publish_snapshot_created(self, snapshot: MarketSnapshot) -> None:
        """Publish SnapshotCreated event and broadcast snapshot via WebSocket."""
        event = SnapshotCreated(
            correlation_id=uuid4(),
            symbol=snapshot.symbol,
            current_price=snapshot.current_price,
            snapshot_timestamp=snapshot.timestamp.isoformat(),
            replay_flag=snapshot.replay_flag,
        )
        await self._publisher.publish(event)
        try:
            await ws_manager.broadcast_snapshot(snapshot)
        except Exception as ex:
            logger.error("ws_broadcast_snapshot_failed", symbol=snapshot.symbol, error=str(ex))

    async def publish_replay_started(self, session_id: str, start_time: datetime) -> None:
        """Publish ReplayStarted event."""
        event = ReplayStarted(
            correlation_id=uuid4(),
            session_id=session_id,
            start_timestamp=start_time.isoformat(),
        )
        await self._publisher.publish(event)

    async def publish_replay_finished(self, session_id: str, end_time: datetime) -> None:
        """Publish ReplayFinished event."""
        event = ReplayFinished(
            correlation_id=uuid4(),
            session_id=session_id,
            end_timestamp=end_time.isoformat(),
        )
        await self._publisher.publish(event)

    async def publish_market_opened(self, market: str, session_date: str, open_timestamp: str) -> None:
        """Publish MarketOpened event."""
        event = MarketOpened(
            correlation_id=uuid4(),
            market=market,
            session_date=session_date,
            open_timestamp=open_timestamp,
        )
        await self._publisher.publish(event)
        try:
            from backend.app.modules.market_data.domain.enums import MarketStatus
            await ws_manager.broadcast_market_status(MarketStatus.OPEN)
        except Exception as ex:
            logger.error("ws_broadcast_market_opened_failed", error=str(ex))

    async def publish_market_closed(self, market: str, session_date: str, close_timestamp: str) -> None:
        """Publish MarketClosed event."""
        event = MarketClosed(
            correlation_id=uuid4(),
            market=market,
            session_date=session_date,
            close_timestamp=close_timestamp,
        )
        await self._publisher.publish(event)
        try:
            from backend.app.modules.market_data.domain.enums import MarketStatus
            await ws_manager.broadcast_market_status(MarketStatus.CLOSED)
        except Exception as ex:
            logger.error("ws_broadcast_market_closed_failed", error=str(ex))

    async def publish_trading_window_started(
        self, market: str, session_date: str, start_timestamp: str, window_type: str
    ) -> None:
        """Publish TradingWindowStarted event."""
        event = TradingWindowStarted(
            correlation_id=uuid4(),
            market=market,
            session_date=session_date,
            start_timestamp=start_timestamp,
            window_type=window_type,
        )
        await self._publisher.publish(event)

    async def publish_trading_window_ended(
        self, market: str, session_date: str, end_timestamp: str, window_type: str
    ) -> None:
        """Publish TradingWindowEnded event."""
        event = TradingWindowEnded(
            correlation_id=uuid4(),
            market=market,
            session_date=session_date,
            end_timestamp=end_timestamp,
            window_type=window_type,
        )
        await self._publisher.publish(event)
