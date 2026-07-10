"""Liquidity indicators implementation (Spread, Depth Ratio, Liquidity Score, Slippage, Execution Quality)."""

import pandas as pd
import numpy as np
from backend.app.modules.indicator_engine.registry.indicator_registry import IndicatorRegistry
from backend.app.modules.indicator_engine.schemas.entities import IndicatorValue
from backend.app.modules.indicator_engine.indicators.trend import BaseCalculator
from backend.app.modules.market_data.domain.entities import Candle


@IndicatorRegistry.register("LiquidityMetrics", "1.0.0", ["close", "volume"], 1, ["1M", "5M", "15M", "DAILY"])
class LiquidityMetricsCalculator(BaseCalculator):
    """Execution liquidity metrics calculator."""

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

        close = df["close"].iloc[-1]
        volume = df["volume"].iloc[-1]

        # Since candles don't have order book bid/ask data, we model spread and depth
        # using trading volume and close price as proxies (high volume = lower spread)
        spread_pct = 0.0005 if volume > 1000 else (0.0020 if volume > 100 else 0.0050)
        bid_ask_spread = close * spread_pct
        depth_ratio = 1.0  # Assumed balanced book in proxy model

        # Liquidity Score: higher volume and lower spread => higher score (0-100)
        liquidity_score = min(100.0, max(0.0, 100.0 - (spread_pct * 10000) + (volume / 50.0)))
        
        # Slippage estimate (basis points)
        slippage_estimate = max(1.0, 20.0 - (volume / 200.0) + (spread_pct * 5000))
        
        # Execution Quality Score (0-100)
        execution_quality_score = min(100.0, max(0.0, 100.0 - slippage_estimate))

        return [
            IndicatorValue(
                name="LiquidityMetrics",
                value=float(liquidity_score),
                timestamp=df["timestamp"].iloc[-1],
                symbol=symbol,
                timeframe=timeframe,
                metadata={
                    "bid_ask_spread": float(bid_ask_spread),
                    "depth_ratio": float(depth_ratio),
                    "liquidity_score": float(liquidity_score),
                    "slippage_estimate": float(slippage_estimate),
                    "execution_quality_score": float(execution_quality_score),
                },
            )
        ]
