"""Base indicator calculator class."""

from abc import ABC, abstractmethod

import pandas as pd

from backend.app.modules.market_data.domain.entities import Candle


class BaseCalculator(ABC):
    """Abstract base class for all indicator calculators."""

    @abstractmethod
    def calculate(self, symbol: str, timeframe: str, candles: list[Candle]) -> list:
        """Calculate indicator values for the given list of candles."""

    def _candles_to_df(self, candles: list[Candle]) -> pd.DataFrame:
        """Convert a list of Candle domain entities to a sorted pandas DataFrame."""
        if not candles:
            return pd.DataFrame(
                columns=["timestamp", "open", "high", "low", "close", "volume", "oi"]
            )

        data = [
            {
                "timestamp": c.timestamp,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
                "oi": c.oi if c.oi is not None else 0,
            }
            for c in candles
        ]
        df = pd.DataFrame(data)
        df.sort_values("timestamp", inplace=True)
        df.reset_index(drop=True, inplace=True)
        return df
