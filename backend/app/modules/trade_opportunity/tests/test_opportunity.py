"""Trade Opportunity Engine unit and integration tests."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from backend.app.modules.trade_opportunity.cache.opportunity_cache import OpportunityCache
from backend.app.modules.trade_opportunity.detectors.breakout_detector import BreakoutDetector
from backend.app.modules.trade_opportunity.detectors.liquidity_detector import LiquidityDetector
from backend.app.modules.trade_opportunity.detectors.oi_detector import OIDetector
from backend.app.modules.trade_opportunity.detectors.pullback_detector import EMAPullbackDetector
from backend.app.modules.trade_opportunity.detectors.trend_detector import TrendDetector
from backend.app.modules.trade_opportunity.detectors.volatility_detector import VolatilityDetector
from backend.app.modules.trade_opportunity.detectors.volume_detector import VolumeSpikeDetector
from backend.app.modules.trade_opportunity.detectors.vwap_detector import VWAPDetector
from backend.app.modules.trade_opportunity.domain.entities import TradeOpportunity
from backend.app.modules.trade_opportunity.domain.enums import OpportunityStatus
from backend.app.modules.trade_opportunity.domain.exceptions import ValidationException
from backend.app.modules.trade_opportunity.filters.duplicate_detector import DuplicateDetector
from backend.app.modules.trade_opportunity.filters.signal_filter import SignalFilter
from backend.app.modules.trade_opportunity.scoring.priority_engine import PriorityEngine
from backend.app.modules.trade_opportunity.scoring.quality_scorer import QualityScorer
from backend.app.modules.trade_opportunity.services.opportunity_coordinator import (
    OpportunityCoordinator,
)
from backend.app.modules.trade_opportunity.tasks.replay_processor import ReplayProcessor
from backend.app.modules.trade_opportunity.validators.opportunity_validator import (
    OpportunityValidator,
)


@pytest.fixture
def base_time() -> datetime:
    return datetime(2026, 7, 10, 9, 30, tzinfo=UTC)


def test_independent_detectors() -> None:
    # 1. VWAP Detector
    vwap = VWAPDetector()
    res = vwap.detect("NIFTY", {"LTP": 24000.0, "VWAP": 24010.0})
    assert len(res) == 1
    assert res[0]["strategy"] == "VWAP Bounce"

    # 2. Breakout Detector
    brk = BreakoutDetector()
    res = brk.detect("NIFTY", {"LTP": 24000.0, "High": 24000.0, "Low": 23900.0})
    assert len(res) == 1
    assert res[0]["strategy"] == "Breakout Candidate"

    # 3. Pullback Detector
    pull = EMAPullbackDetector()
    res = pull.detect("NIFTY", {"LTP": 24000.0, "EMA_20": 24010.0})
    assert len(res) == 1

    # 4. Volume Spike Detector
    vol = VolumeSpikeDetector()
    res = vol.detect("NIFTY", {"Volume": 1000.0, "Volume_MA": 300.0})
    assert len(res) == 1

    # 5. OI Shift Detector
    oi = OIDetector()
    res = oi.detect("NIFTY", {"PCR": 1.2, "PCR_prev": 1.0})
    assert len(res) == 1

    # 6. Liquidity Sweep Detector
    liq = LiquidityDetector()
    res = liq.detect("NIFTY", {"LiquidityScore": 30.0})
    assert len(res) == 1

    # 7. Trend Detector
    trnd = TrendDetector()
    res = trnd.detect("NIFTY", {"ADX": 40.0})
    assert len(res) == 1

    # 8. Volatility Detector
    vlt = VolatilityDetector()
    res = vlt.detect("NIFTY", {"ATR_ratio": 2.0})
    assert len(res) == 1


def test_signal_filters() -> None:
    filt = SignalFilter()
    
    # Passing checks
    ok, _ = filt.is_eligible("VWAP Bounce", ["VWAP Bounce"], 80.0, 80.0, "MORNING_TREND", 85.0)
    assert ok is True

    # Failed strategy checks
    ok, _ = filt.is_eligible("VWAP Bounce", ["EMA Pullback"], 80.0, 80.0, "MORNING_TREND", 85.0)
    assert ok is False


def test_duplicate_detector() -> None:
    detector = DuplicateDetector()
    
    # First time seeing candidate
    ok = detector.check_and_update("NIFTY", "24000 CE", "VWAP Bounce", 100.0, "TRENDING_BULLISH", 85.0)
    assert ok is True

    # Duplicate call - should return False
    ok = detector.check_and_update("NIFTY", "24000 CE", "VWAP Bounce", 100.0, "TRENDING_BULLISH", 85.0)
    assert ok is False

    # Price shifted >= 2% - should return True
    ok = detector.check_and_update("NIFTY", "24000 CE", "VWAP Bounce", 103.0, "TRENDING_BULLISH", 85.0)
    assert ok is True


def test_quality_scorer_and_priority() -> None:
    scorer = QualityScorer()
    priority = PriorityEngine()

    score = scorer.compute(90, 85, 90, 85, 80, 80, 80, 85)
    assert score >= 80.0
    
    priority_int, priority_enum = priority.assign(score)
    assert priority_int in [1, 2, 3]


def test_opportunity_validator() -> None:
    validator = OpportunityValidator()
    
    cand = {
        "instrument": "NIFTY",
        "option": "24000 CE",
        "strategy": "VWAP Bounce",
        "score": 90.0,
        "reason": "Test reason",
        "market_regime": "TRENDING_BULLISH",
        # Deterministic in-window timestamp: 05:30 UTC = 11:00 IST, Monday
        "created_at": datetime(2026, 8, 3, 5, 30, tzinfo=UTC),
    }
    
    # Valid candidate
    validator.validate(cand)

    # Invalid instrument
    cand["instrument"] = "INVALID"
    with pytest.raises(ValidationException):
        validator.validate(cand)


@pytest.mark.asyncio
async def test_coordinator_scanning_flow(base_time) -> None:
    rabbitmq = MagicMock()
    dlq = MagicMock()
    settings = MagicMock()
    
    repo = MagicMock()
    repo.save = AsyncMock()
    repo.save_score = AsyncMock()
    repo.save_event = AsyncMock()
    repo.update_status = AsyncMock()
    
    event_pub = MagicMock()
    event_pub.publish = AsyncMock()
    
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(return_value=None)
    redis_client.set = AsyncMock()
    redis_mgr.client = redis_client
    
    mdata_service = MagicMock()
    mdata_service.get_option_chain = AsyncMock(return_value=None)
    
    coord = OpportunityCoordinator(
        rabbitmq_manager=rabbitmq,
        dead_letter_repository=dlq,
        settings=settings,
        opportunity_repository=repo,
        event_publisher=event_pub,
        redis_manager=redis_mgr,
        market_data_service=mdata_service,
        # Offline component test running at an unknown wall-clock day/time:
        # the market-window gate is covered by dedicated validator tests.
        enforce_trading_window=False,
    )
    
    opps = await coord.process_scans("NIFTY", "1M")
    assert isinstance(opps, list)
    
    # Health checks report
    report = coord.health.get_health_report()
    assert report["status"] == "HEALTHY"


@pytest.mark.asyncio
async def test_replay_processor(base_time) -> None:
    coord = MagicMock()
    coord.process_scans = AsyncMock()
    coord.health = MagicMock()
    
    processor = ReplayProcessor(coord)
    ticks = await processor.replay_session("NIFTY", "1M", base_time, base_time + timedelta(hours=1))
    assert ticks == 10
    assert coord.process_scans.call_count == 10


def test_api_endpoints() -> None:
    from backend.app.core.dependency_injection.container import get_container
    from backend.app.modules.trade_opportunity.api.router import router as opportunity_router
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    
    app = FastAPI()
    app.include_router(opportunity_router)
    
    opp_id = uuid4()
    opp = TradeOpportunity(
        opportunity_id=opp_id,
        instrument="NIFTY",
        option="24000 CE",
        strategy="VWAP Bounce",
        score=95.0,
        priority=1,
        status=OpportunityStatus.VALIDATED,
        market_regime="TRENDING_BULLISH",
        reason="Test reason",
        created_at=datetime.now(UTC),
    )
    
    mock_container = MagicMock()
    mock_container.opportunity_repository.list_active = AsyncMock(return_value=[opp])
    mock_container.opportunity_repository.get_history = AsyncMock(return_value=[])
    mock_container.opportunity_repository.get = AsyncMock(return_value=opp)
    mock_container.opportunity_coordinator.health.get_health_report = MagicMock(return_value={"status": "HEALTHY"})
    mock_container.opportunity_coordinator._cache.get_opportunities = AsyncMock(return_value=[opp])
    
    app.dependency_overrides[get_container] = lambda: mock_container
    
    client = TestClient(app)
    
    # 1. GET /opportunities/current-opportunities
    res = client.get("/opportunities/current-opportunities")
    assert res.status_code == 200
    
    # 2. GET /opportunities/opportunity-history
    res = client.get("/opportunities/opportunity-history")
    assert res.status_code == 200

    # 3. GET /opportunities/high-priority
    res = client.get("/opportunities/high-priority")
    assert res.status_code == 200

    # 4. GET /opportunities/opportunity-details
    res = client.get(f"/opportunities/opportunity-details?opportunity_id={opp_id}")
    assert res.status_code == 200

    # 5. GET /opportunities/health
    res = client.get("/opportunities/health")
    assert res.status_code == 200
    assert res.json() == {"status": "HEALTHY"}


@pytest.mark.asyncio
async def test_cache_failure_recovery() -> None:
    # Test Redis client failures recovery path
    redis_mgr = MagicMock()
    redis_client = MagicMock()
    redis_client.get = AsyncMock(side_effect=Exception("Redis connection error"))
    redis_client.set = AsyncMock(side_effect=Exception("Redis connection error"))
    redis_mgr.client = redis_client
    
    cache = OpportunityCache(redis_mgr)
    
    # Fetch current - should return empty list gracefully
    opps = await cache.get_opportunities("NIFTY")
    assert opps == []

    # Write - should not raise
    await cache.set_opportunities("NIFTY", [])
