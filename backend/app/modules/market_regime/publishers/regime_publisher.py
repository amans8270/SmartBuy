"""Publisher for Market Regime events."""

from uuid import uuid4
from datetime import datetime
import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.market_regime.domain.entities import MarketRegimeResult
from backend.app.modules.market_regime.domain.events import (
    RegimeChanged,
    RegimeConfidenceUpdated,
    MarketQualityUpdated,
    TrendChanged,
    VolatilityChanged,
    LiquidityChanged,
)

logger = structlog.get_logger(__name__)


class RegimePublisher:
    """Manages publishing all domain event transitions for the Market Regime Engine."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._event_publisher = event_publisher

    async def publish_regime_result(self, result: MarketRegimeResult, old_result: MarketRegimeResult | None) -> None:
        """Publish events for any transitions in regime, trend, volatility, liquidity, or quality."""
        correlation_id = uuid4()
        timestamp_str = result.timestamp.isoformat()

        # 1. Regime changed
        if not old_result or old_result.regime != result.regime:
            old_regime_val = old_result.regime.value if old_result else "UNKNOWN"
            await self._event_publisher.publish(
                RegimeChanged(
                    correlation_id=correlation_id,
                    symbol=result.symbol,
                    timeframe=result.timeframe,
                    old_regime=old_regime_val,
                    new_regime=result.regime.value,
                    timestamp=timestamp_str,
                )
            )

        # 2. Confidence updated
        if not old_result or old_result.confidence != result.confidence:
            await self._event_publisher.publish(
                RegimeConfidenceUpdated(
                    correlation_id=correlation_id,
                    symbol=result.symbol,
                    timeframe=result.timeframe,
                    confidence=result.confidence,
                    timestamp=timestamp_str,
                )
            )

        # 3. Market Quality updated
        if not old_result or old_result.market_quality_score != result.market_quality_score:
            await self._event_publisher.publish(
                MarketQualityUpdated(
                    correlation_id=correlation_id,
                    symbol=result.symbol,
                    timeframe=result.timeframe,
                    score=result.market_quality_score,
                    grade=result.quality.value,
                    timestamp=timestamp_str,
                )
            )

        # 4. Trend changed
        if not old_result or old_result.trend_strength != result.trend_strength:
            old_trend = old_result.trend_strength.value if old_result else "UNKNOWN"
            await self._event_publisher.publish(
                TrendChanged(
                    correlation_id=correlation_id,
                    symbol=result.symbol,
                    timeframe=result.timeframe,
                    old_trend=old_trend,
                    new_trend=result.trend_strength.value,
                    timestamp=timestamp_str,
                )
            )

        # 5. Volatility changed
        if not old_result or old_result.volatility_level != result.volatility_level:
            old_vol = old_result.volatility_level.value if old_result else "UNKNOWN"
            await self._event_publisher.publish(
                VolatilityChanged(
                    correlation_id=correlation_id,
                    symbol=result.symbol,
                    timeframe=result.timeframe,
                    old_volatility=old_vol,
                    new_volatility=result.volatility_level.value,
                    timestamp=timestamp_str,
                )
            )

        # 6. Liquidity changed
        if not old_result or old_result.liquidity_grade != result.liquidity_grade:
            old_liq = old_result.liquidity_grade.value if old_result else "UNKNOWN"
            await self._event_publisher.publish(
                LiquidityChanged(
                    correlation_id=correlation_id,
                    symbol=result.symbol,
                    timeframe=result.timeframe,
                    old_liquidity=old_liq,
                    new_liquidity=result.liquidity_grade.value,
                    timestamp=timestamp_str,
                )
            )
