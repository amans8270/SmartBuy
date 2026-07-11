"""Strategy Intelligence Engine unit and integration tests."""

from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4, UUID
import pytest

from backend.app.modules.strategy_engine.domain.entities import Strategy, StrategyEvaluationResult, StrategyRanking

from backend.app.modules.strategy_engine.domain.enums import TradingSession, StrategyStatus
from backend.app.modules.strategy_engine.domain.exceptions import ValidationException
from backend.app.modules.strategy_engine.registry.strategy_loader import StrategyLoader
from backend.app.modules.strategy_engine.registry.strategy_registry import StrategyRegistry
from backend.app.modules.strategy_engine.filters.session_filter import SessionFilter
from backend.app.modules.strategy_engine.filters.market_filter import MarketFilter
from backend.app.modules.strategy_engine.filters.confidence_filter import ConfidenceFilter
from backend.app.modules.strategy_engine.evaluator.prerequisite_engine import PrerequisiteEngine
from backend.app.modules.strategy_engine.evaluator.strategy_evaluator import StrategyEvaluator
from backend.app.modules.strategy_engine.scoring.scoring_engine import ScoringEngine
from backend.app.modules.strategy_engine.ranking.ranking_engine import RankingEngine
from backend.app.modules.strategy_engine.validator.strategy_validator import StrategyValidator
from backend.app.modules.strategy_engine.cache.strategy_cache import StrategyCache
from backend.app.modules.strategy_engine.services.opportunity_engine import TradeOpportunityEngine
from backend.app.modules.strategy_engine.services.strategy_coordinator import StrategyCoordinator
from backend.app.modules.strategy_engine.tasks.replay_processor import ReplayProcessor
from backend.app.core.state_machine.models import SystemState


@pytest.fixture
def base_time() -> datetime:
    return datetime(2026, 7, 10, 9, 30, tzinfo=timezone.utc)


def test_validator_raises_on_invalid_properties() -> None:
    validator = StrategyValidator()
    
    # 1. Missing name
    strat = Strategy(
        strategy_id=uuid4(),
        name="",
        description="Test",
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )
    with pytest.raises(ValidationException, match="Strategy name cannot be empty"):
        validator.validate(strat)

    # 2. Invalid priority
    strat_priority = Strategy(
        strategy_id=uuid4(),
        name="Valid",
        description="Test",
        priority=0,
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )
    with pytest.raises(ValidationException, match="Strategy priority"):
        validator.validate(strat_priority)


def test_session_filter() -> None:
    session_filter = SessionFilter()
    strat = Strategy(
        strategy_id=uuid4(),
        name="VWAP Bounce",
        description="Bounces off VWAP",
        allowed_sessions=[TradingSession.MORNING_TREND, TradingSession.AFTERNOON],
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )
    
    # Allowed session
    ok, _ = session_filter.is_eligible(strat, TradingSession.MORNING_TREND, is_expiry_day=False)
    assert ok is True

    # Denied session
    ok, _ = session_filter.is_eligible(strat, TradingSession.LUNCH, is_expiry_day=False)
    assert ok is False

    # Expiry session match
    strat_expiry = Strategy(
        strategy_id=uuid4(),
        name="Expiry Mo",
        description="Runs on expiry",
        allowed_sessions=[TradingSession.EXPIRY_SESSION],
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )
    ok, _ = session_filter.is_eligible(strat_expiry, TradingSession.CLOSING, is_expiry_day=True)
    assert ok is True


def test_market_filter() -> None:
    market_filter = MarketFilter()
    strat = Strategy(
        strategy_id=uuid4(),
        name="EMA Pullback",
        description="EMA Pullback",
        supported_market_regimes=["TRENDING_BULLISH", "BREAKOUT"],
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )

    # Regime matches
    ok, _ = market_filter.is_eligible(strat, "TRENDING_BULLISH", "STRONG", "NORMAL", "GOOD", "NEUTRAL")
    assert ok is True

    # Regime mismatched
    ok, _ = market_filter.is_eligible(strat, "RANGE_BOUND", "NONE", "NORMAL", "GOOD", "NEUTRAL")
    assert ok is False


def test_confidence_filter() -> None:
    conf_filter = ConfidenceFilter()
    strat = Strategy(
        strategy_id=uuid4(),
        name="Test",
        description="Test",
        min_market_quality=80.0,
        min_confidence=75.0,
        min_liquidity=85.0,
        min_trend_strength=50.0,
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )

    # All thresholds satisfied
    ok, _ = conf_filter.is_eligible(strat, 85.0, 80.0, 90.0, 60.0)
    assert ok is True

    # Quality failed
    ok, _ = conf_filter.is_eligible(strat, 70.0, 80.0, 90.0, 60.0)
    assert ok is False


def test_scoring_engine() -> None:
    scoring = ScoringEngine()
    strat = Strategy(
        strategy_id=uuid4(),
        name="Test",
        description="Test",
        supported_market_regimes=["TRENDING_BULLISH"],
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )
    
    score = scoring.compute(
        strategy=strat,
        current_regime="TRENDING_BULLISH",
        trend_strength="STRONG",
        trend_strength_score=90.0,
        volatility_level="NORMAL",
        liquidity_grade="EXCELLENT",
        liquidity_score=95.0,
        option_flow_bias="LONG_BUILDUP",
        market_quality_score=90.0,
        regime_confidence=85.0,
    )
    
    # Perfect score check (should be high)
    assert score > 80.0
    assert score <= 100.0


def test_ranking_engine() -> None:
    ranking = RankingEngine()
    id_a = uuid4()
    id_b = uuid4()
    
    results = [
        StrategyEvaluationResult(strategy_id=id_a, strategy_name="A", eligible=True, score=85.0, priority=2, timestamp=datetime.now(timezone.utc)),
        StrategyEvaluationResult(strategy_id=id_b, strategy_name="B", eligible=True, score=95.0, priority=1, timestamp=datetime.now(timezone.utc)),
    ]

    
    ranked = ranking.rank(results)
    assert len(ranked) == 2
    assert ranked[0].strategy_id == id_b
    assert ranked[1].strategy_id == id_a


@pytest.mark.asyncio
async def test_opportunity_engine() -> None:
    # Mock Market Data Service
    mdata = MagicMock()
    chain = MagicMock()
    chain.underlying_price = 24120.0
    
    contract_ce = MagicMock()
    contract_ce.strike = 24100.0
    contract_ce.last_price = 150.0
    
    chain.calls = [contract_ce]
    chain.puts = []
    
    mdata.get_option_chain = AsyncMock(return_value=chain)
    
    opp_engine = TradeOpportunityEngine(mdata)
    
    id_strat = uuid4()
    rankings = [
        StrategyRanking(strategy="VWAP Bounce", strategy_id=id_strat, score=95.0, priority=1)
    ]
    
    opps = await opp_engine.scan_opportunities("NIFTY", "1M", rankings, {"LTP": 24120.0})
    assert len(opps) == 1
    assert opps[0].entry_price == 150.0
    assert opps[0].stop_loss == 120.0
    assert opps[0].target == 195.0


@pytest.mark.asyncio
async def test_coordinator_evaluation_flow(base_time) -> None:
    # Setup mocks for StrategyCoordinator
    rabbitmq = MagicMock()
    dlq = MagicMock()
    settings = MagicMock()
    
    repo = MagicMock()
    # Mock list_all returns our 15 seeded strategies
    from backend.app.modules.strategy_engine.services.default_strategies import seed_default_strategies
    defaults = seed_default_strategies()
    repo.list_all = AsyncMock(return_value=defaults)
    repo.save_evaluation = AsyncMock()
    repo.save_ranking = AsyncMock()
    
    state_machine = MagicMock()
    state_machine.get_current_state = MagicMock(return_value=SystemState.MARKET_ANALYSIS)
    
    pos_mgr = MagicMock()
    pos_mgr.get_active_position = MagicMock(return_value=None)
    
    event_pub = MagicMock()
    event_pub.publish = AsyncMock()
    
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_client.set = AsyncMock()
    redis_mgr.client = redis_client
    
    mdata_service = MagicMock()
    mdata_service.get_option_chain = AsyncMock(return_value=None)
    
    coord = StrategyCoordinator(
        rabbitmq_manager=rabbitmq,
        dead_letter_repository=dlq,
        settings=settings,
        strategy_repository=repo,
        state_machine=state_machine,
        position_manager=pos_mgr,
        event_publisher=event_pub,
        redis_manager=redis_mgr,
        market_data_service=mdata_service,
    )
    
    await coord.initialize_strategies()
    assert len(coord.registry.get_all()) == 15
    
    # Run evaluation
    rankings = await coord.evaluate_all_strategies("NIFTY", "1M")
    assert isinstance(rankings, list)
    
    # Health checks assert
    report = coord.health.get_health_report()
    assert report["latest_eligible_count"] >= 0
    assert report["status"] == "HEALTHY"


@pytest.mark.asyncio
async def test_replay_processor(base_time) -> None:
    coord = MagicMock()
    coord.evaluate_all_strategies = AsyncMock()
    coord.health = MagicMock()
    
    processor = ReplayProcessor(coord)
    ticks = await processor.replay_session("NIFTY", "1M", base_time, base_time + timedelta(hours=1))
    assert ticks == 10
    assert coord.evaluate_all_strategies.call_count == 10


def test_api_endpoints() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from backend.app.modules.strategy_engine.api.router import router as strategy_router
    from backend.app.core.dependency_injection.container import get_container
    
    app = FastAPI()
    app.include_router(strategy_router)
    
    strat_id = uuid4()
    strat = Strategy(
        strategy_id=strat_id,
        name="VWAP Bounce",
        description="Bounces off VWAP",
        supported_instruments=["NIFTY"],
        supported_timeframes=["1M"],
    )
    
    mock_container = MagicMock()
    mock_container.strategy_engine.get_strategies = AsyncMock(return_value=[strat])
    mock_container.strategy_engine.get_signals = AsyncMock(return_value=[])
    mock_container.strategy_engine.add_strategy = AsyncMock()
    mock_container.strategy_engine.update_strategy = AsyncMock()
    mock_container.strategy_engine.disable_strategy = AsyncMock()
    mock_container.strategy_engine._cache.get_eligible_strategies = AsyncMock(return_value=["VWAP Bounce"])
    mock_container.strategy_engine._cache.get_rankings = AsyncMock(return_value=[])
    mock_container.strategy_coordinator.registry.get_all = MagicMock(return_value=[strat])
    mock_container.strategy_coordinator.registry.get = MagicMock(return_value=strat)
    mock_container.strategy_coordinator.health.get_health_report = MagicMock(return_value={"status": "HEALTHY"})
    mock_container.strategy_repository.get = AsyncMock(return_value=strat)
    mock_container.strategy_repository.get_evaluations_history = AsyncMock(return_value=[])
    
    app.dependency_overrides[get_container] = lambda: mock_container
    
    client = TestClient(app)

    
    # 1. GET /strategies
    res = client.get("/strategies")
    assert res.status_code == 200
    
    # 2. POST /strategies
    res = client.post("/strategies", json={
        "name": "New Strategy",
        "description": "Desc",
        "entry_conditions": [],
        "priority": 5
    })
    assert res.status_code == 201

    # 3. PUT /strategies/{id}
    res = client.put(f"/strategies/{strat_id}", json={
        "name": "Updated Strategy"
    })
    assert res.status_code == 200

    # 4. DELETE /strategies/{id}
    res = client.delete(f"/strategies/{strat_id}")
    assert res.status_code == 204

    # 5. GET /strategies/signals
    res = client.get("/strategies/signals?from=2026-07-10T09:30:00&to=2026-07-10T10:30:00")
    assert res.status_code == 200

    # 6. GET /strategies/current-strategies
    res = client.get("/strategies/current-strategies")
    assert res.status_code == 200
    assert res.json() == ["VWAP Bounce"]

    # 7. GET /strategies/strategy-rankings
    res = client.get("/strategies/strategy-rankings")
    assert res.status_code == 200

    # 8. GET /strategies/strategy-history
    res = client.get(f"/strategies/strategy-history?strategy_id={strat_id}")
    assert res.status_code == 200

    # 9. GET /strategies/strategy-registry
    res = client.get("/strategies/strategy-registry")
    assert res.status_code == 200

    # 10. GET /strategies/strategy-configurations
    res = client.get("/strategies/strategy-configurations")
    assert res.status_code == 200

    # 11. GET /strategies/health
    res = client.get("/strategies/health")
    assert res.status_code == 200
    assert res.json() == {"status": "HEALTHY"}


@pytest.mark.asyncio
async def test_cache_and_loader_coverage() -> None:
    # 1. Test loader parser
    repo = MagicMock()
    loader = StrategyLoader(repo)
    data = [{
        "strategy_id": str(uuid4()),
        "name": "JSON strategy",
        "description": "Desc",
        "supported_instruments": ["NIFTY"],
        "supported_timeframes": ["1M"],
    }]
    import json
    loaded = loader.parse_from_json(json.dumps(data))
    assert len(loaded) == 1
    assert loaded[0].name == "JSON strategy"

    # 2. Test cache fallbacks
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(side_effect=Exception("Redis dead"))
    redis_client.set = AsyncMock(side_effect=Exception("Redis dead"))
    redis_mgr.client = redis_client
    
    cache = StrategyCache(redis_mgr)
    ranks = await cache.get_rankings("NIFTY", "1M")
    assert ranks == []

    await cache.set_rankings("NIFTY", "1M", [])


