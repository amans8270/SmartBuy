"""Unit tests for technical indicator calculators."""

from datetime import UTC, datetime, timedelta

import pytest

from backend.app.modules.indicator_engine.services.calculators.adx import ADXCalculator
from backend.app.modules.indicator_engine.services.calculators.atr import ATRCalculator
from backend.app.modules.indicator_engine.services.calculators.bollinger_bands import (
    BollingerBandsCalculator,
)
from backend.app.modules.indicator_engine.services.calculators.ema import EMACalculator
from backend.app.modules.indicator_engine.services.calculators.macd import MACDCalculator
from backend.app.modules.indicator_engine.services.calculators.rsi import RSICalculator
from backend.app.modules.indicator_engine.services.calculators.supertrend import (
    SuperTrendCalculator,
)
from backend.app.modules.indicator_engine.services.calculators.volume import (
    VolumeIndicatorCalculator,
)
from backend.app.modules.indicator_engine.services.calculators.vwap import VWAPCalculator
from backend.app.modules.market_data.domain.entities import Candle


@pytest.fixture
def sample_candles() -> list[Candle]:
    """Generate 50 candles with realistic trend."""
    start_time = datetime(2026, 7, 10, 9, 30, tzinfo=UTC)
    candles = []
    price = 100.0

    for i in range(50):
        # Create a slight upward trend
        price += 0.5 if i % 2 == 0 else -0.2
        candles.append(
            Candle(
                symbol="TEST",
                timeframe="1M",
                open=price - 0.1,
                high=price + 0.3,
                low=price - 0.2,
                close=price,
                volume=100 + i,
                timestamp=start_time + timedelta(minutes=i),
                oi=1000 + i,
            )
        )
    return candles


def test_ema_calculator(sample_candles: list[Candle]) -> None:
    calc = EMACalculator(periods=[9, 20])
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 2
    assert results[0].name == "EMA_9"
    assert results[0].value > 0.0
    assert results[1].name == "EMA_20"
    assert results[1].value > 0.0


def test_vwap_calculator(sample_candles: list[Candle]) -> None:
    calc = VWAPCalculator()
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "VWAP"
    assert results[0].value > 0.0


def test_rsi_calculator(sample_candles: list[Candle]) -> None:
    calc = RSICalculator(period=14)
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "RSI"
    assert 0.0 <= results[0].value <= 100.0


def test_macd_calculator(sample_candles: list[Candle]) -> None:
    calc = MACDCalculator()
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "MACD"
    assert "macd_line" in results[0].metadata
    assert "signal_line" in results[0].metadata
    assert "histogram" in results[0].metadata


def test_atr_calculator(sample_candles: list[Candle]) -> None:
    calc = ATRCalculator(period=14)
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "ATR"
    assert results[0].value >= 0.0


def test_adx_calculator(sample_candles: list[Candle]) -> None:
    calc = ADXCalculator(period=14)
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "ADX"
    assert 0.0 <= results[0].value <= 100.0


def test_supertrend_calculator(sample_candles: list[Candle]) -> None:
    calc = SuperTrendCalculator()
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "SuperTrend"
    assert results[0].metadata["trend_direction"] in ["Bullish", "Bearish"]


def test_bollinger_bands_calculator(sample_candles: list[Candle]) -> None:
    calc = BollingerBandsCalculator()
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "BollingerBands"
    assert results[0].metadata["upper_band"] >= results[0].metadata["middle_band"]
    assert results[0].metadata["middle_band"] >= results[0].metadata["lower_band"]


def test_volume_calculator(sample_candles: list[Candle]) -> None:
    calc = VolumeIndicatorCalculator()
    results = calc.calculate("TEST", "1M", sample_candles)

    assert len(results) == 1
    assert results[0].name == "Volume"
    assert results[0].metadata["volume_ratio"] > 0.0
