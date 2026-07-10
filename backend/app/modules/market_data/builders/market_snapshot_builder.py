"""Market Snapshot Builder."""

from datetime import UTC, datetime
import structlog
from backend.app.modules.market_data.domain.entities import MarketSnapshot, Candle, OptionChain
from backend.app.modules.market_data.domain.enums import MarketStatus, TradingSessionType
from backend.app.modules.market_data.storage.persistence_service import PersistenceService
from backend.app.modules.market_data.cache.cache_manager import CacheManager
from backend.app.modules.market_data.builders.candle_builder import CandleBuilder

logger = structlog.get_logger(__name__)


class MarketSnapshotBuilder:
    """Assembles unified, immutable market state snapshots."""

    def __init__(
        self,
        persistence_service: PersistenceService,
        cache_manager: CacheManager,
        candle_builder: CandleBuilder,
    ) -> None:
        self._persistence = persistence_service
        self._cache = cache_manager
        self._candle_builder = candle_builder

    async def build_snapshot(
        self,
        symbol: str,
        current_price: float,
        market_status: MarketStatus,
        replay_flag: bool = False,
    ) -> MarketSnapshot:
        """Fetch current context and build an immutable MarketSnapshot."""
        symbol_upper = symbol.upper()
        now_utc = datetime.now(UTC)

        # 1. Get current (active) and previous (closed) candles (default to 1M timeframe)
        current_candle = self._candle_builder.get_active_candle(symbol_upper, "1M")
        
        # Fetch previous candle from persistence (or use latest from cache)
        previous_candle = None
        candles = await self._persistence.get_candles(symbol_upper, "1M", limit=2)
        if candles:
            # If the current active candle exists, the last item in historical list might be the closed one
            # otherwise it might be the current one. Let's select the latest candle that doesn't match active candle timestamp
            if current_candle:
                for c in reversed(candles):
                    if c.timestamp < current_candle.timestamp:
                        previous_candle = c
                        break
            else:
                previous_candle = candles[-1] if candles else None

        # 2. Get latest option chain
        option_chain = await self._cache.get_latest_option_chain(symbol_upper)
        if not option_chain:
            option_chain = await self._persistence.get_latest_option_chain(symbol_upper)

        # 3. Determine trading window type
        trading_window = None
        if market_status == MarketStatus.OPEN:
            # Map current hour to pre-defined sessions
            hour = now_utc.hour
            if hour < 11:
                trading_window = TradingSessionType.OPENING
            elif hour < 14:
                trading_window = TradingSessionType.MIDDAY
            else:
                trading_window = TradingSessionType.CLOSING

        # 4. Build and return snapshot
        return MarketSnapshot(
            symbol=symbol_upper,
            current_price=current_price,
            current_candle=current_candle,
            previous_candle=previous_candle,
            option_chain=option_chain,
            market_status=market_status,
            timestamp=now_utc,
            trading_window=trading_window,
            replay_flag=replay_flag,
        )
