"""Integration tests for all newly added endpoints (Market Data, Indicators, Market Regime)."""

from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.core.config.settings import Settings
from backend.app.modules.market_data.domain.entities import Candle, OptionChainData
from backend.app.modules.market_regime.domain.enums import MarketRegime


class FakeRedis:
    async def get(self, key: str) -> str | None:
        return None

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        pass

    async def aclose(self) -> None:
        pass


def test_market_data_endpoints(app: FastAPI) -> None:
    with TestClient(app) as client:
        container = app.state.container

        # Mock Candle Repository
        candle = Candle(
            symbol="NIFTY",
            timeframe="1M",
            open=24500.0,
            high=24600.0,
            low=24400.0,
            close=24550.0,
            volume=5000,
            timestamp=datetime.now(UTC),
        )
        container.market_data_service.get_latest_candle = AsyncMock(return_value=candle)
        container.candle_repository.get_history = AsyncMock(return_value=[candle])
        container.persistence_service.get_candles = AsyncMock(return_value=[candle])

        # Mock Option Chain Repository
        chain = OptionChainData(
            symbol="NIFTY",
            expiry=date(2026, 7, 10),
            strike_prices=[24000.0],
            calls=[],
            puts=[],
            snapshot_timestamp=datetime.now(UTC),
            underlying_price=24050.0,
            pcr=1.0,
            atm_strike=24000.0,
        )
        container.market_data_service.get_option_chain = AsyncMock(return_value=chain)
        container.cache_manager.get_latest_option_chain = AsyncMock(return_value=chain)
        container.persistence_service.get_latest_option_chain = AsyncMock(return_value=chain)
        container.market_data_service.get_live_price = AsyncMock(return_value=24500.0)
        container.cache_manager.get_market_status = AsyncMock(return_value="OPEN")
        container.market_data_service.get_market_status = MagicMock(return_value="OPEN")

        # 1. Get candles
        res = client.get("/api/v1/market/candles/NIFTY/1M")
        assert res.status_code == 200
        assert res.json()["symbol"] == "NIFTY"

        # 2. Get history
        res = client.get(
            "/api/v1/market/candles/NIFTY/1M/history?from=2026-07-10T09:30:00Z&to=2026-07-10T10:30:00Z"
        )
        assert res.status_code == 200
        assert len(res.json()) == 1

        # 3. Get option chain
        res = client.get("/api/v1/market/option-chain/NIFTY")
        assert res.status_code == 200
        assert res.json()["symbol"] == "NIFTY"

        # 4. Get status
        res = client.get("/api/v1/market/status")
        assert res.status_code == 200
        assert "status" in res.json()

        # 5. Get live price
        res = client.get("/api/v1/market/live/NIFTY")
        assert res.status_code == 200
        assert res.json()["price"] == 24500.0


def test_indicator_endpoints(app: FastAPI) -> None:
    with TestClient(app) as client:
        container = app.state.container

        from datetime import timedelta as datetime_timedelta
        from backend.app.modules.indicator_engine.schemas.entities import (
            IndicatorSet,
            IndicatorValue,
            TrendIndicators,
            MomentumIndicators,
            VolumeIndicators,
            VolatilityIndicators,
            LiquidityIndicators,
        )

        now = datetime(2026, 7, 10, 9, 30, tzinfo=UTC)
        ema9_val = IndicatorValue(name="EMA_9", value=101.5, timestamp=now, symbol="NIFTY", timeframe="1M")
        rsi_val = IndicatorValue(name="RSI", value=55.0, timestamp=now, symbol="NIFTY", timeframe="1M")

        canned_set = IndicatorSet(
            symbol="NIFTY",
            timeframe="1M",
            timestamp=now,
            trend=TrendIndicators(),
            momentum=MomentumIndicators(),
            volume=VolumeIndicators(),
            volatility=VolatilityIndicators(),
            liquidity=LiquidityIndicators(),
            indicators={"EMA_9": ema9_val, "RSI": rsi_val},
        )

        # Mock calculate_all on the service — avoids Redis/DB/computation
        container.indicator_engine_service.calculate_all = AsyncMock(return_value=canned_set)

        # 1. Get all indicators
        res = client.get("/api/v1/indicators/NIFTY/1M")
        assert res.status_code == 200
        assert res.json()["symbol"] == "NIFTY"
        assert "EMA_9" in res.json()["indicators"]

        # 2. Get specific indicator
        res = client.get("/api/v1/indicators/NIFTY/1M/RSI")
        assert res.status_code == 200
        assert res.json()["name"] == "RSI"



def test_market_regime_endpoints(app: FastAPI) -> None:
    with TestClient(app) as client:
        container = app.state.container

        # Mock analyze_regime to return TRENDING_UP
        container.regime_detector.analyze_regime = AsyncMock(return_value=MarketRegime.TRENDING_UP)

        res = client.get("/api/v1/market-regime/NIFTY/1M")
        assert res.status_code == 200
        assert res.json() == "TRENDING_UP"


def datetime_timedelta(minutes=0):
    from datetime import timedelta
    return timedelta(minutes=minutes)
