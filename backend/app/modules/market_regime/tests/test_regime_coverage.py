"""Unit tests specifically written to cover all remaining branches and edge cases for the Market Regime Engine."""

from datetime import UTC, datetime, timedelta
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
from backend.app.modules.market_regime.domain.entities import RegimeContext, ClassifierResult, SessionInfo, MarketRegimeResult
from backend.app.modules.market_regime.domain.exceptions import (
    ValidationException,
    ClassificationException,
    ConsensusException,
)
from backend.app.modules.market_regime.validators.regime_validator import RegimeValidator
from backend.app.modules.market_regime.classifiers.liquidity_classifier import LiquidityClassifier
from backend.app.modules.market_regime.classifiers.market_quality_classifier import MarketQualityClassifier
from backend.app.modules.market_regime.classifiers.option_flow_classifier import OptionFlowClassifier
from backend.app.modules.market_regime.classifiers.session_classifier import SessionClassifier
from backend.app.modules.market_regime.classifiers.structure_classifier import StructureClassifier
from backend.app.modules.market_regime.classifiers.trend_classifier import TrendClassifier
from backend.app.modules.market_regime.classifiers.volatility_classifier import VolatilityClassifier
from backend.app.modules.market_regime.services.consensus_engine import ConsensusEngine
from backend.app.modules.market_regime.services.confidence_engine import ConfidenceEngine
from backend.app.modules.market_regime.services.regime_coordinator import RegimeCoordinator
from backend.app.modules.market_regime.repositories.regime_repository import RegimeRepository
from backend.app.modules.market_regime.health.health_service import RegimeHealthService
from backend.app.modules.market_regime.cache.regime_cache import RegimeCache

from backend.app.shared.events.indicator import IndicatorsCalculated, MarketQualityUpdated
from backend.app.shared.events.market import OptionChainUpdated, ReplayStarted


@pytest.fixture
def base_time() -> datetime:
    return datetime(2026, 7, 10, 9, 30, tzinfo=UTC)


def make_minimal_context(base_time) -> RegimeContext:
    candles = [
        Candle(symbol="NIFTY", timeframe="1M", open=100.0, high=100.1, low=99.9, close=100.0, volume=100, timestamp=base_time)
    ]
    return RegimeContext(
        symbol="NIFTY",
        timeframe="1M",
        timestamp=base_time,
        candles=candles,
        indicator_set=IndicatorSet(
            symbol="NIFTY", timeframe="1M", timestamp=base_time,
            trend=TrendIndicators(), momentum=MomentumIndicators(),
            volume=VolumeIndicators(), volatility=VolatilityIndicators(),
            liquidity=LiquidityIndicators(),
        ),
    )


# ── Validator Edge Cases ──────────────────────────────────────────────────────

def test_validator_missing_symbol(base_time) -> None:
    context = make_minimal_context(base_time)
    validator = RegimeValidator()
    
    # Missing symbol
    context_dict = context.model_dump()
    context_dict["symbol"] = ""
    bad_context = RegimeContext(**context_dict)
    with pytest.raises(ValidationException, match="Symbol is missing"):
        validator.validate_context(bad_context)


def test_validator_missing_timeframe(base_time) -> None:
    context = make_minimal_context(base_time)
    validator = RegimeValidator()
    
    context_dict = context.model_dump()
    context_dict["timeframe"] = ""
    bad_context = RegimeContext(**context_dict)
    with pytest.raises(ValidationException, match="Timeframe is missing"):
        validator.validate_context(bad_context)


def test_validator_missing_candles(base_time) -> None:
    context = make_minimal_context(base_time)
    validator = RegimeValidator()
    
    context_dict = context.model_dump()
    context_dict["candles"] = []
    bad_context = RegimeContext(**context_dict)
    with pytest.raises(ValidationException, match="No candle history"):
        validator.validate_context(bad_context)


def test_validator_timestamp_out_of_sync(base_time) -> None:
    context = make_minimal_context(base_time)
    validator = RegimeValidator()
    
    context_dict = context.model_dump()
    context_dict["timestamp"] = base_time + timedelta(days=2)  # 2 days out of sync
    bad_context = RegimeContext(**context_dict)
    with pytest.raises(ValidationException, match="out of sync"):
        validator.validate_context(bad_context)


def test_validator_instrument_mismatch(base_time) -> None:
    context = make_minimal_context(base_time)
    validator = RegimeValidator()
    
    # Change symbol to NIFTY, but candle has BANKNIFTY
    bad_candle = Candle(symbol="BANKNIFTY", timeframe="1M", open=100.0, high=100.1, low=99.9, close=100.0, volume=100, timestamp=base_time)
    bad_context = RegimeContext(
        symbol="NIFTY",
        timeframe="1M",
        timestamp=base_time,
        candles=[bad_candle],
        indicator_set=context.indicator_set,
    )
    with pytest.raises(ValidationException, match="does not match context symbol"):
        validator.validate_context(bad_context)


# ── Liquidity Classifier Edge Cases ──────────────────────────────────────────

def test_liquidity_classifier_grades(base_time) -> None:
    classifier = LiquidityClassifier()
    candles = [Candle(symbol="NIFTY", timeframe="1M", open=100.0, high=100.1, low=99.9, close=100.0, volume=100, timestamp=base_time)]

    # EXCELLENT
    ind_set = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(liquidity_score=90.0),
    )
    context = RegimeContext(symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles, indicator_set=ind_set)
    res = classifier.classify(context)
    assert res.signals["grade"] == LiquidityGrade.EXCELLENT

    # GOOD
    ind_set2 = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(liquidity_score=75.0),
    )
    context2 = RegimeContext(symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles, indicator_set=ind_set2)
    res = classifier.classify(context2)
    assert res.signals["grade"] == LiquidityGrade.GOOD

    # AVERAGE
    ind_set3 = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(liquidity_score=60.0),
    )
    context3 = RegimeContext(symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles, indicator_set=ind_set3)
    res = classifier.classify(context3)
    assert res.signals["grade"] == LiquidityGrade.AVERAGE

    # POOR
    ind_set4 = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(liquidity_score=30.0),
    )
    context4 = RegimeContext(symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles, indicator_set=ind_set4)
    res = classifier.classify(context4)
    assert res.signals["grade"] == LiquidityGrade.POOR


# ── Market Quality Classifier Edge Cases ──────────────────────────────────────

def test_market_quality_classifier_grades(base_time) -> None:
    classifier = MarketQualityClassifier()
    candles = [Candle(symbol="NIFTY", timeframe="1M", open=100.0, high=100.1, low=99.9, close=100.0, volume=100, timestamp=base_time)]

    # Grade A
    mq_a = MarketQuality(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend_strength=90.0, momentum_strength=90.0, volatility_score=90.0,
        liquidity_score=90.0, participation_score=90.0, market_quality_score=90.0
    )
    ind_set_a = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(), market_quality=mq_a
    )
    context_a = RegimeContext(symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles, indicator_set=ind_set_a, market_quality=mq_a)
    res = classifier.classify(context_a)
    assert res.grade == MarketQualityGrade.A

    # Grade C
    mq_c = MarketQuality(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend_strength=60.0, momentum_strength=60.0, volatility_score=60.0,
        liquidity_score=60.0, participation_score=60.0, market_quality_score=60.0
    )
    ind_set_c = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(), market_quality=mq_c
    )
    context_c = RegimeContext(symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles, indicator_set=ind_set_c, market_quality=mq_c)
    res = classifier.classify(context_c)
    assert res.grade == MarketQualityGrade.C

    # Grade F
    mq_f = MarketQuality(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend_strength=20.0, momentum_strength=20.0, volatility_score=20.0,
        liquidity_score=20.0, participation_score=20.0, market_quality_score=20.0
    )
    ind_set_f = IndicatorSet(
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
        liquidity=LiquidityIndicators(), market_quality=mq_f
    )
    context_f = RegimeContext(symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles, indicator_set=ind_set_f, market_quality=mq_f)
    res = classifier.classify(context_f)
    assert res.grade == MarketQualityGrade.F


# ── Session Classifier Edge Cases ─────────────────────────────────────────────

def test_session_classifier_times(base_time) -> None:
    classifier = SessionClassifier()

    # Opening Session (09:20 IST -> 03:50 UTC)
    dt = datetime(2026, 7, 10, 3, 50, tzinfo=UTC)
    info, regime = classifier.classify(dt)
    assert info.session_type == TradingSession.OPENING

    # Mid Session (12:00 IST -> 06:30 UTC)
    dt = datetime(2026, 7, 10, 6, 30, tzinfo=UTC)
    info, regime = classifier.classify(dt)
    assert info.session_type == TradingSession.MID_SESSION

    # Lunch (13:15 IST -> 07:45 UTC)
    dt = datetime(2026, 7, 10, 7, 45, tzinfo=UTC)
    info, regime = classifier.classify(dt)
    assert info.session_type == TradingSession.LUNCH
    assert regime == MarketRegime.LUNCH_SESSION

    # Closing Session (15:15 IST -> 09:45 UTC)
    dt = datetime(2026, 7, 10, 9, 45, tzinfo=UTC)
    info, regime = classifier.classify(dt)
    assert info.session_type == TradingSession.CLOSING
    assert regime == MarketRegime.CLOSING_SESSION

    # Post Market (16:00 IST -> 10:30 UTC)
    dt = datetime(2026, 7, 10, 10, 30, tzinfo=UTC)
    info, regime = classifier.classify(dt)
    assert info.session_type == TradingSession.POST_MARKET

    # Expiry Day Check (Explicit Date during market hours)
    dt_market = datetime(2026, 7, 10, 4, 30, tzinfo=UTC)  # 10:00 IST
    info, regime = classifier.classify(dt_market, expiry_date="2026-07-10")
    assert info.is_expiry_day is True
    assert regime == MarketRegime.EXPIRY_DAY



# ── Volatility Classifier Edge Cases ──────────────────────────────────────────

def test_volatility_classifier_low(base_time) -> None:
    candles = [
        Candle(symbol="NIFTY", timeframe="1M", open=100.0, high=100.01, low=99.99, close=100.0, volume=100, timestamp=base_time + timedelta(minutes=i))
        for i in range(50)
    ]
    context = RegimeContext(
        symbol="NIFTY", timeframe="1M", timestamp=candles[-1].timestamp, candles=candles,
        indicator_set=IndicatorSet(
            symbol="NIFTY", timeframe="1M", timestamp=candles[-1].timestamp,
            trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(),
            volatility=VolatilityIndicators(atr=0.01, historical_volatility=1.0), liquidity=LiquidityIndicators(),
        )
    )
    classifier = VolatilityClassifier()
    res = classifier.classify(context)
    assert res.predicted_regime == MarketRegime.LOW_VOLATILITY


# ── Option Flow Classifier Edge Cases ─────────────────────────────────────────

def test_option_flow_buildups(base_time) -> None:
    classifier = OptionFlowClassifier()
    candles = [Candle(symbol="NIFTY", timeframe="1M", open=100.0, high=100.1, low=99.9, close=100.0, volume=100, timestamp=base_time)]

    # Short Buildup (PCR Low)
    option_chain_short = OptionChain(
        symbol="NIFTY", expiry=datetime(2026, 7, 16).date(), strike_prices=[100.0],
        calls=[OptionData(strike=100.0, ce_oi=3000, ce_volume=100)],
        puts=[OptionData(strike=100.0, pe_oi=1000, pe_volume=100)],
        snapshot_timestamp=base_time, underlying_price=100.0, pcr=0.3,
    )
    context = RegimeContext(
        symbol="NIFTY", timeframe="1M", timestamp=base_time, candles=candles,
        indicator_set=IndicatorSet(
            symbol="NIFTY", timeframe="1M", timestamp=base_time,
            trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
            liquidity=LiquidityIndicators(),
        ),
        option_chain=option_chain_short,
    )
    res = classifier.classify(context)
    assert res.signals["flow_bias"] == OptionFlowBias.AGGRESSIVE_CALL_WRITING


# ── Structure Classifier Swing Patterns ───────────────────────────────────────

def test_structure_choch_bos(base_time) -> None:
    classifier = StructureClassifier()
    candles = []
    
    # Generate prices with clear peaks/troughs
    prices = [100, 102, 101, 103, 102, 104, 103, 105, 104, 106, 105] * 2  # Total 22 bars to detect swing points
    for i, p in enumerate(prices):
        candles.append(Candle(
            symbol="NIFTY", timeframe="1M", open=p, high=p+0.5, low=p-0.5, close=p, volume=100, timestamp=base_time+timedelta(minutes=i)
        ))

    context = RegimeContext(
        symbol="NIFTY", timeframe="1M", timestamp=candles[-1].timestamp, candles=candles,
        indicator_set=IndicatorSet(
            symbol="NIFTY", timeframe="1M", timestamp=candles[-1].timestamp,
            trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
            liquidity=LiquidityIndicators(),
        )
    )
    res = classifier.classify(context)
    assert res.signals["market_structure"] is not None


# ── Consensus Engine Edge Cases ───────────────────────────────────────────────

def test_consensus_engine_overrides(base_time) -> None:
    engine = ConsensusEngine()
    
    trend = ClassifierResult(predicted_regime=MarketRegime.TRENDING_BULLISH, confidence=80.0, signals={"trend_strength": TrendStrength.STRONG})
    volatility = ClassifierResult(predicted_regime=MarketRegime.HIGH_VOLATILITY, confidence=90.0, signals={"level": VolatilityLevel.VERY_HIGH})
    structure = ClassifierResult(predicted_regime=MarketRegime.BREAKOUT, confidence=85.0, signals={"market_structure": MarketStructure.EXPANSION})
    session_info = SessionInfo(session_type=TradingSession.MORNING_TREND, is_expiry_day=False, timestamp=base_time)

    # Volatility override takes priority over breakout/trend
    res = engine.resolve(trend, volatility, structure, session_info, None)
    assert res == MarketRegime.HIGH_VOLATILITY

    # Breakout override takes priority over trend
    volatility_low = ClassifierResult(predicted_regime=None, confidence=50.0, signals={"level": VolatilityLevel.NORMAL})
    res = engine.resolve(trend, volatility_low, structure, session_info, None)
    assert res == MarketRegime.BREAKOUT

    # Session override takes priority over volatility
    res = engine.resolve(trend, volatility, structure, session_info, MarketRegime.LUNCH_SESSION)
    assert res == MarketRegime.LUNCH_SESSION


# ── Health Service Tests ──────────────────────────────────────────────────────

def test_health_service() -> None:
    health = RegimeHealthService()
    
    # Initial state
    report = health.get_health_report()
    assert report["status"] == "HEALTHY"
    assert report["total_errors"] == 0

    # Record errors and checks
    health.record_error()
    report = health.get_health_report()
    assert report["status"] == "DEGRADED"
    assert report["total_errors"] == 1

    # Record change
    health.record_change("TRENDING_BULLISH")
    health.record_change("HIGH_VOLATILITY")
    health.record_change("BREAKOUT")
    health.record_change("RANGE_BOUND")
    health.record_change("CLOSING_SESSION")
    
    report = health.get_health_report()
    assert report["confidence_stability"] == "VOLATILE_TRANSITIONS"
    assert len(report["recent_regimes_path"]) == 5


# ── Cache Edge Cases ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_cache_fallback() -> None:
    redis_client = MagicMock()
    redis_client.get = AsyncMock(side_effect=Exception("Redis connection error"))
    redis_client.set = AsyncMock(side_effect=Exception("Redis connection error"))
    redis_mgr = MagicMock()
    redis_mgr.client = redis_client
    
    cache = RegimeCache(redis_mgr)
    
    # Read should return None silently on error
    val = await cache.get("NIFTY", "1M")
    assert val is None

    # Write should handle error silently
    result = MarketRegimeResult(
        regime=MarketRegime.RANGE_BOUND,
        confidence=80.0,
        quality=MarketQualityGrade.B,
        risk=RiskGrade.LOW,
        recommended_strategies=[],
        avoid=[],
        timestamp=datetime.now(),
        symbol="NIFTY",
        timeframe="1M",
        trend_strength=TrendStrength.NONE,
        volatility_level=VolatilityLevel.NORMAL,
        liquidity_grade=LiquidityGrade.GOOD,
        market_structure=MarketStructure.CORRECTION,
        option_flow_bias=OptionFlowBias.NEUTRAL,
        session_type=TradingSession.MORNING_TREND,
        market_quality_score=70.0,
    )
    await cache.set(result)  # Should not raise exception


# ── Regime Coordinator Event Handler Tests ────────────────────────────────────

@pytest.mark.asyncio
async def test_coordinator_handles_events(base_time) -> None:
    rabbitmq = MagicMock()
    dlq = MagicMock()
    settings = MagicMock()
    settings.rabbitmq_url = "amqp://guest:guest@localhost:5672/"
    
    candle_repo = MagicMock()
    candles = [Candle(symbol="NIFTY", timeframe="1M", open=100.0, high=101.0, low=99.0, close=100.0, volume=100, timestamp=base_time)]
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
        symbol="NIFTY", timeframe="1M", timestamp=base_time,
        trend=TrendIndicators(), momentum=MomentumIndicators(), volume=VolumeIndicators(), volatility=VolatilityIndicators(),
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
    
    # Verify handles don't raise
    from uuid import uuid4
    cid = uuid4()
    await coord.on_indicators_calculated(IndicatorsCalculated(correlation_id=cid, symbol="NIFTY", indicators=[], timestamp=base_time.isoformat()))
    await coord.on_option_chain_updated(OptionChainUpdated(correlation_id=cid, symbol="NIFTY", expiry=base_time.date().isoformat(), strike_count=1, underlying_price=100.0, snapshot_timestamp=base_time.isoformat()))
    await coord.on_market_quality_updated(MarketQualityUpdated(
        correlation_id=cid, symbol="NIFTY", timeframe="1M",
        trend_strength=80.0, momentum_strength=80.0, volatility_score=80.0,
        liquidity_score=80.0, participation_score=80.0, market_quality_score=80.0,
        timestamp=base_time.isoformat()
    ))
    await coord.on_replay_started(ReplayStarted(correlation_id=cid, session_id="test", start_timestamp=base_time.isoformat()))
