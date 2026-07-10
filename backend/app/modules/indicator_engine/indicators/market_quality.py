"""Market Quality indicators implementation (Trend Strength, Momentum, Volatility, Liquidity, Participation, and Market Quality Score)."""

import pandas as pd
import numpy as np
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue, MarketQuality
from backend.app.modules.indicator_engine.indicators.trend import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


@IndicatorRegistry.register(
    "MarketQualityMetrics",
    "1.0.0",
    ["close", "volume"],
    20,
    ["1M", "5M", "15M", "DAILY"],
    dependencies=["EMA_20", "EMA_50", "RSI", "ATR", "LiquidityMetrics", "RelativeVolume"],
)
class MarketQualityMetricsCalculator(BaseCalculator):
    """Calculates overall composite Market Quality scores scaled from 0 to 100."""

    def calculate(
        self,
        name: str,
        symbol: str,
        timeframe: str,
        candles: list[Candle],
        calculated_indicators: dict[str, list[float]] | None = None,
    ) -> list[IndicatorValue]:
        df = self._candles_to_df(candles)
        if len(df) == 0:
            return []

        # Pull dependencies
        ema_20 = None
        ema_50 = None
        rsi = 50.0
        atr = 1.0
        liq_score = 50.0
        rel_vol = 1.0

        if calculated_indicators:
            ema_20_vals = calculated_indicators.get("EMA_20")
            ema_50_vals = calculated_indicators.get("EMA_50")
            if ema_20_vals and ema_50_vals:
                ema_20 = ema_20_vals[-1]
                ema_50 = ema_50_vals[-1]

            rsi_vals = calculated_indicators.get("RSI")
            if rsi_vals:
                rsi = rsi_vals[-1]

            atr_vals = calculated_indicators.get("ATR")
            if atr_vals:
                atr = atr_vals[-1]

            # Liquidity score is the primary value of LiquidityMetrics
            liq_vals = calculated_indicators.get("LiquidityMetrics")
            if liq_vals:
                liq_score = liq_vals[-1]

            rvol_vals = calculated_indicators.get("RelativeVolume")
            if rvol_vals:
                rel_vol = rvol_vals[-1]

        # 1. Trend Strength (0-100) based on EMA_20 / EMA_50 separation pct
        if ema_20 is not None and ema_50 is not None and ema_50 > 0:
            trend_strength = min(100.0, abs(ema_20 - ema_50) / ema_50 * 500.0)
        else:
            trend_strength = 20.0  # default/neutral

        # 2. Momentum Strength (0-100) based on RSI distance from 50
        momentum_strength = min(100.0, abs(rsi - 50.0) * 2.0)

        # 3. Volatility Score (0-100): lower relative volatility => higher score
        close = df["close"].iloc[-1]
        rel_volatility = atr / close if close > 0 else 0.01
        # Scale: 0.005 (0.5%) rel vol is perfect (100 score), 0.05 (5%) is very high (0 score)
        volatility_score = max(0.0, min(100.0, 100.0 - (rel_volatility * 2000.0)))

        # 4. Liquidity Score (0-100)
        liquidity_score = max(0.0, min(100.0, liq_score))

        # 5. Participation Score (0-100) based on RelativeVolume (ratio near 1.0 or higher is better)
        participation_score = min(100.0, rel_vol * 50.0)

        # Composite score
        market_quality_score = (
            trend_strength
            + momentum_strength
            + volatility_score
            + liquidity_score
            + participation_score
        ) / 5.0

        mq = MarketQuality(
            symbol=symbol,
            timeframe=timeframe,
            timestamp=df["timestamp"].iloc[-1],
            trend_strength=float(trend_strength),
            momentum_strength=float(momentum_strength),
            volatility_score=float(volatility_score),
            liquidity_score=float(liquidity_score),
            participation_score=float(participation_score),
            market_quality_score=float(market_quality_score),
        )

        return [
            IndicatorValue(
                name="MarketQualityMetrics",
                value=float(market_quality_score),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata=mq.model_dump(),
            )
        ]
