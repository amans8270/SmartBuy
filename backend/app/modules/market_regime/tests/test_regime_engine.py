"""Comprehensive unit and integration tests for the Market Regime Engine."""

import asyncio
from datetime import UTC, datetime, timedelta
import time
from unittest.mock import AsyncMock, MagicMock
import pytest

from backend.app.modules.market_data.domain.entities import Candle, OptionChain, OptionData
from backend.app.modules.indicator_engine.schemas.entities import (
    IndicatorSet,
    TrendIndicators,
    MomentumIndicators,
    VolumeIndicators,
    VolatilityIndicators,
    LiquidityIndicators,
    MarketQuality,
)
from backend.app.modules.market_regime.domain.enums import (
    MarketRegime,
    TrendStrength,
    VolatilityLevel,
    LiquidityGrade,
    OptionFlowBias,
    TradingSession,
    MarketQualityGrade,
    RiskGrade,
    MarketStructure,
)
from backend.app.modules.market_regime.domain.entities import RegimeContext, ClassifierResult, SessionInfo
from backend.app.modules.market_regime.classifiers.trend_classifier import TrendClassifier
from backend.app.modules.market_regime.classifiers.volatility_classifier import VolatilityClassifier
from backend.app.modules.market_regime.classifiers.liquidity_classifier import LiquidityClassifier
from backend.app.modules.market_regime.classifiers.structure_classifier import StructureClassifier
from backend.app.modules.market_regime.classifiers.option_flow_classifier import OptionFlowClassifier
from backend.app.modules.market_regime.classifiers.session_classifier import SessionClassifier
from backend.app.modules.market_regime.classifiers.market_quality_classifier import MarketQualityClassifier
from backend.app.modules.market_regime.services.confidence_engine import ConfidenceEngine
from backend.app.modules.market_regime.services.consensus_engine import ConsensusEngine
from backend.app.modules.market_regime.services.regime_coordinator import RegimeCoordinator
from backend.app.modules.market_regime.tasks.replay_processor import ReplayProcessor


@pytest.fixture
def base_time() -> datetime:
    return datetime(2026, 7, 10, 9, 30, tzinfo=UTC)


def make_context(
    prices: list[float],
    base_time: datetime,
    high_low_offset: float = 0.5,
    volume_base: int = 100,
    indicator_set: IndicatorSet = None,
    option_chain: OptionChain = None,
) -> RegimeContext:
    candles = [
        Candle(
            symbol="NIFTY",
            timeframe="1M",
            open=price,
            high=price + high_low_offset,
            low=price - high_low_offset,
            close=price,
            volume=volume_base,
            timestamp=base_time + timedelta(minutes=i),
        )
        for i, price in enumerate(prices)
    ]
    
    if not indicator_set:
        indicator_set = IndicatorSet(
            symbol="NIFTY",
            timeframe="1M",
            timestamp=candles[-1].timestamp,
            trend=TrendIndicators(),
            momentum=MomentumIndicators(),
            volume=VolumeIndicators(),
            volatility=VolatilityIndicators(),
            liquidity=LiquidityIndicators(),
        )

    return RegimeContext(
        symbol="NIFTY",
        timeframe="1M",
        timestamp=candles[-1].timestamp,
        candles=candles,
        indicator_set=indicator_set,
        option_chain=option_chain,
    )


# ── Classifier Tests ──────────────────────────────────────────────────────────

def test_trend_classifier_bullish(base_time) -> None:
    prices = [100.0 + i * 0.5 for i in range(50)]
    context = make_context(prices, base_time)
    
    classifier = TrendClassifier()
    result = classifier.classify(context)
    
    assert result.predicted_regime == MarketRegime.TRENDING_BULLISH
    assert result.confidence > 50.0
    assert result.signals["trend_strength"] in [TrendStrength.STRONG, TrendStrength.MODERATE]


def test_trend_classifier_bearish(base_time) -> None:
    prices = [100.0 - i * 0.5 for i in range(50)]
    context = make_context(prices, base_time)
    
    classifier = TrendClassifier()
    result = classifier.classify(context)
    
    assert result.predicted_regime == MarketRegime.TRENDING_BEARISH
    assert result.confidence > 50.0


def test_volatility_classifier_high(base_time) -> None:
    prices = [100.0] * 50
    # Create an ATR spike in the last few bars
    candles = [
        Candle(
            symbol="NIFTY",
            timeframe="1M",
            open=100.0,
            high=100.0 + (5.0 if i >= 45 else 0.2),
            low=100.0 - (5.0 if i >= 45 else 0.2),
            close=100.0,
            volume=100,
            timestamp=base_time + timedelta(minutes=i),
        )
        for i in range(50)
    ]
    context = RegimeContext(
        symbol="NIFTY",
        timeframe="1M",
        timestamp=candles[-1].timestamp,
        candles=candles,
        indicator_set=IndicatorSet(
            symbol="NIFTY", timeframe="1M", timestamp=candles[-1].timestamp,
            trend=TrendIndicators(), momentum=MomentumIndicators(),
            volume=VolumeIndicators(), volatility=VolatilityIndicators(),
            liquidity=LiquidityIndicators(),
        ),
    )
    
    classifier = VolatilityClassifier()
    result = classifier.classify(context)
    
    assert result.predicted_regime == MarketRegime.HIGH_VOLATILITY
    assert result.signals["level"] == VolatilityLevel.VERY_HIGH


def test_structure_classifier_breakout(base_time) -> None:
    candles = []
    # 1. Wide candles for the first 35
    for i in range(35):
        candles.append(Candle(
            symbol="NIFTY", timeframe="1M", open=100.0, high=101.5, low=98.5, close=100.0, volume=100, timestamp=base_time + timedelta(minutes=i)
        ))
    # 2. Narrow candles for the next 9 (compression)
    for i in range(35, 44):
        candles.append(Candle(
            symbol="NIFTY", timeframe="1M", open=100.0, high=100.2, low=99.8, close=100.0, volume=100, timestamp=base_time + timedelta(minutes=i)
        ))
    # 3. Breakout candle
    candles.append(Candle(
        symbol="NIFTY", timeframe="1M", open=100.0, high=105.0, low=99.8, close=104.5, volume=100, timestamp=base_time + timedelta(minutes=44)
    ))

    context = RegimeContext(
        symbol="NIFTY",
        timeframe="1M",
        timestamp=candles[-1].timestamp,
        candles=candles,
        indicator_set=IndicatorSet(
            symbol="NIFTY", timeframe="1M", timestamp=candles[-1].timestamp,
            trend=TrendIndicators(), momentum=MomentumIndicators(),
            volume=VolumeIndicators(), volatility=VolatilityIndicators(),
            liquidity=LiquidityIndicators(),
        ),
    )
    
    classifier = StructureClassifier()
    result = classifier.classify(context)
    
    assert result.predicted_regime == MarketRegime.BREAKOUT
    assert result.signals["compression_state"] is True



def test_option_flow_classifier_bullish(base_time) -> None:
    context = make_context([100.0] * 20, base_time)
    option_chain = OptionChain(
        symbol="NIFTY",
        expiry=datetime(2026, 7, 16).date(),
        strike_prices=[100.0],
        calls=[OptionData(strike=100.0, ce_oi=1000, ce_volume=100)],
        puts=[OptionData(strike=100.0, pe_oi=3000, pe_volume=100)],  # Heavy put writing
        snapshot_timestamp=base_time,
        underlying_price=100.0,
        pcr=3.0,
    )
    context = RegimeContext(
        symbol="NIFTY",
        timeframe="1M",
        timestamp=base_time,
        candles=context.candles,
        indicator_set=context.indicator_set,
        option_chain=option_chain,
    )
    
    classifier = OptionFlowClassifier()
    result = classifier.classify(context)
    
    assert result.signals["flow_bias"] == OptionFlowBias.AGGRESSIVE_PUT_WRITING


def test_session_classifier_ist(base_time) -> None:
    classifier = SessionClassifier()
    
    # Afternoon session check (14:00 IST)
    dt = datetime(2026, 7, 10, 8, 30, tzinfo=UTC)  # 14:00 IST is 08:30 UTC
    info, regime = classifier.classify(dt)
    
    assert info.session_type == TradingSession.AFTERNOON
    assert regime is None


def test_market_quality_classifier(base_time) -> None:
    context = make_context([100.0] * 20, base_time)
    classifier = MarketQualityClassifier()
    result = classifier.classify(context)
    
    assert result.score > 0.0
    assert result.grade in [MarketQualityGrade.B, MarketQualityGrade.A, MarketQualityGrade.C]


# ── Engine Tests ──────────────────────────────────────────────────────────────

def test_confidence_consensus_resolution(base_time) -> None:
    trend = ClassifierResult(predicted_regime=MarketRegime.TRENDING_BULLISH, confidence=80.0, signals={"trend_strength": TrendStrength.STRONG})
    volatility = ClassifierResult(predicted_regime=None, confidence=50.0, signals={"level": VolatilityLevel.NORMAL})
    liquidity = ClassifierResult(predicted_regime=None, confidence=70.0, signals={"grade": LiquidityGrade.GOOD})
    structure = ClassifierResult(predicted_regime=None, confidence=50.0, signals={"market_structure": MarketStructure.IMPULSE})
    option_flow = ClassifierResult(predicted_regime=None, confidence=60.0, signals={"flow_bias": OptionFlowBias.NEUTRAL})
    
    # 1. Confidence Engine
    conf_engine = ConfidenceEngine()
    overall_conf = conf_engine.compute(trend, volatility, liquidity, structure, option_flow)
    assert 50.0 <= overall_conf <= 80.0

    # 2. Consensus Engine
    consensus = ConsensusEngine()
    session_info = SessionInfo(session_type=TradingSession.MORNING_TREND, is_expiry_day=False, timestamp=base_time)
    
    resolved = consensus.resolve(trend, volatility, structure, session_info, None)
    assert resolved == MarketRegime.TRENDING_BULLISH


# ── Benchmark / Stress Tests ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_coordinator_integration_benchmark(base_time) -> None:
    # Set up mocks for dependencies
    rabbitmq = MagicMock()
    dlq = MagicMock()
    settings = MagicMock()
    settings.rabbitmq_url = "amqp://guest:guest@localhost:5672/"
    
    candle_repo = MagicMock()
    prices = [100.0 + i * 0.2 for i in range(100)]
    candles = [
        Candle(
            symbol="NIFTY", timeframe="1M", open=p, high=p+0.1, low=p-0.1, close=p, volume=100, timestamp=base_time+timedelta(minutes=i)
        )
        for i, p in enumerate(prices)
    ]
    candle_repo.get_recent = AsyncMock(return_value=candles)
    
    regime_repo = MagicMock()
    regime_repo.save_result = AsyncMock()
    regime_repo.save_transition = AsyncMock()
    regime_repo.get_latest = AsyncMock(return_value=None)
    
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_client.set = AsyncMock()
    redis_mgr.client = redis_client
    
    pub = MagicMock()
    pub.publish = AsyncMock()
    
    market_data = MagicMock()
    market_data.get_option_chain = AsyncMock(return_value=None)
    
    indicator_service = MagicMock()
    ind_set = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=candles[-1].timestamp,
        trend=TrendIndicators(vwap=105.0), momentum=MomentumIndicators(),
        volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(),
    )
    indicator_service.calculate_all = AsyncMock(return_value=ind_set)
    
    coord = RegimeCoordinator(
        rabbitmq_manager=rabbitmq,
        dead_letter_repository=dlq,
        settings=settings,
        candle_repository=candle_repo,
        regime_repository=regime_repo,
        redis_manager=redis_mgr,
        event_publisher=pub,
        market_data_service=market_data,
        indicator_engine_service=indicator_service,
    )
    
    # Process classification
    result = await coord.process_classification("NIFTY", "1M")
    
    assert result.regime in [MarketRegime.TRENDING_BULLISH, MarketRegime.TRENDING_UP]
    assert result.confidence > 0.0
    assert regime_repo.save_result.called
    assert pub.publish.called


@pytest.mark.asyncio
async def test_replay_processor_deterministic(base_time) -> None:
    # Set up mock coordinator
    coord = MagicMock(spec=RegimeCoordinator)
    coord.process_classification = AsyncMock()
    
    candle_repo = MagicMock()
    candles = [
        Candle(symbol="NIFTY", timeframe="1M", open=100.0, high=101.0, low=99.0, close=100.0, volume=100, timestamp=base_time+timedelta(minutes=i))
        for i in range(50)
    ]
    candle_repo.get_history = AsyncMock(return_value=candles)
    coord._candle_repository = candle_repo
    
    processor = ReplayProcessor(coord)
    count = await processor.replay_session("NIFTY", "1M", base_time, base_time + timedelta(hours=1))
    
    assert count == len(candles) - 20 + 1
    assert coord.process_classification.call_count == count
