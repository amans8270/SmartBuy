"""Replay Processor for Market Regime Engine."""

from datetime import date, datetime, timezone
import structlog
from typing import List

from backend.app.modules.market_regime.domain.entities import RegimeContext
from backend.app.modules.market_regime.domain.exceptions import RegimeException
from backend.app.modules.market_regime.services.regime_coordinator import RegimeCoordinator

logger = structlog.get_logger(__name__)


class ReplayProcessor:
    """Executes deterministic historical replays of regime classifications."""

    def __init__(self, coordinator: RegimeCoordinator) -> None:
        self._coordinator = coordinator

    async def replay_session(self, symbol: str, timeframe: str, start_dt: datetime, end_dt: datetime) -> int:
        """Fetch historical data and replay tick-by-tick or bar-by-bar to test classifications."""
        logger.info("regime_replay_session_started", symbol=symbol, timeframe=timeframe)
        
        # 1. Fetch all candles in range
        candles = await self._coordinator._candle_repository.get_history(
            symbol=symbol,
            timeframe=timeframe,
            start_time=start_dt,
            end_time=end_dt,
        )

        if not candles:
            logger.warn("regime_replay_no_data", symbol=symbol)
            return 0

        # Sort candles by timestamp to ensure determinism
        candles = sorted(candles, key=lambda c: c.timestamp)
        logger.info("regime_replay_processing_candles", count=len(candles))

        processed_count = 0
        
        # 2. Iterate bar-by-bar simulating incremental history
        # We need at least 50 bars to compute valid technical indicators (or 20 for basic trend)
        for i in range(20, len(candles) + 1):
            sub_candles = candles[:i]
            current_bar = sub_candles[-1]
            
            # Extract timestamp
            timestamp = current_bar.timestamp
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)

            try:
                # Override coordinator get_recent mock to return only this subset of candles
                original_get_recent = self._coordinator._candle_repository.get_recent
                
                async def mock_get_recent(symbol: str, timeframe: str, count: int):
                    return sub_candles[-count:]
                
                self._coordinator._candle_repository.get_recent = mock_get_recent
                
                # Execute classification for this slice
                await self._coordinator.process_classification(symbol, timeframe)
                processed_count += 1
                
                # Restore original repo method
                self._coordinator._candle_repository.get_recent = original_get_recent

            except Exception as exc:
                logger.error("regime_replay_bar_failed", index=i, error=str(exc))
                raise RegimeException(f"Replay failed at index {i}: {exc}") from exc

        logger.info("regime_replay_session_completed", processed=processed_count)
        return processed_count
