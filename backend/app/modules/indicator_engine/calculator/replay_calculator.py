"""Replay calculator for running deterministic indicators during historical simulation."""

from datetime import datetime
from backend.app.modules.indicator_engine.calculator.calculation_engine import CalculationEngine
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.market_data.domain.entities import Candle


class ReplayCalculator:
    """Computes technical indicators deterministically at historical timestamps."""

    def __init__(self, calculation_engine: CalculationEngine) -> None:
        self._engine = calculation_engine

    async def calculate_at_timestamp(
        self,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        target_indicators: list[str],
        replay_timestamp: datetime,
    ) -> dict[str, list[IndicatorValue]]:
        """Calculate indicators using only data available up to the replay timestamp."""
        # Filter out future candles to prevent forward-looking bias
        past_candles = [c for c in candles if c.timestamp <= replay_timestamp]
        
        return await self._engine.calculate(
            symbol=symbol,
            timeframe=timeframe,
            candles=past_candles,
            target_indicators=target_indicators,
        )
