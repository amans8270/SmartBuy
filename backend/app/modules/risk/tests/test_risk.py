"""Risk department unit tests."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from backend.app.modules.risk.domain.entities import RiskAssessment, RiskCheck
from backend.app.modules.risk.domain.enums import RiskDecision
from backend.app.modules.risk.services.daily_loss_tracker import DailyLossTracker
from backend.app.modules.risk.services.position_sizer import PositionSizer

# ---------------------------------------------------------------------------
# Position Sizer
# ---------------------------------------------------------------------------


class TestPositionSizer:
    """Tests for position sizing logic."""

    def setup_method(self) -> None:
        self.sizer = PositionSizer()

    def test_rounds_to_lot_size(self) -> None:
        qty, lot, rejected, msg = self.sizer.calculate(
            balance=100_000, risk_pct=2.0, entry_price=150.0, stop_loss=130.0, symbol="NIFTY"
        )
        # SL distance=20, max_risk=2000, raw=100 -> 1 lot of 75 (2025 NSE lot)
        assert qty == 75
        assert lot == 75
        assert rejected is False

    def test_rejects_if_less_than_one_lot(self) -> None:
        qty, lot, rejected, msg = self.sizer.calculate(
            balance=1_000, risk_pct=2.0, entry_price=150.0, stop_loss=130.0, symbol="NIFTY"
        )
        # max_risk=20, raw=1, lot_multiple=0
        assert qty == 0
        assert rejected is True

    def test_banknifty_lot_size(self) -> None:
        assert self.sizer.get_lot_size("BANKNIFTY24500CE") == 30

    def test_sensex_lot_size(self) -> None:
        assert self.sizer.get_lot_size("SENSEX80000CE") == 20

    def test_zero_sl_distance(self) -> None:
        qty, _, rejected, _ = self.sizer.calculate(
            balance=100_000, risk_pct=2.0, entry_price=150.0, stop_loss=150.0, symbol="NIFTY"
        )
        assert qty == 0
        assert rejected is True


# ---------------------------------------------------------------------------
# Daily Loss Tracker
# ---------------------------------------------------------------------------


class TestDailyLossTracker:
    """Tests for daily loss limit enforcement."""

    def setup_method(self) -> None:
        self.tracker = DailyLossTracker()

    def test_allows_trade(self) -> None:
        passed, used, remaining, msg = self.tracker.check(
            realized_pnl_today=-1000, potential_max_loss=600, max_daily_loss=5000
        )
        assert passed is True

    def test_blocks_trade(self) -> None:
        passed, used, remaining, msg = self.tracker.check(
            realized_pnl_today=-4500, potential_max_loss=600, max_daily_loss=5000
        )
        assert passed is False


# ---------------------------------------------------------------------------
# Risk Department
# ---------------------------------------------------------------------------


class TestRiskDepartment:
    """Tests for the risk department event handler."""

    def _make_recommendation(self, **overrides):
        from backend.app.modules.decision.domain.entities import TradeRecommendation
        defaults = dict(
            correlation_id=uuid4(),
            action="BUY",
            symbol="NIFTY",
            option_type="CE",
            strike_price=24000.0,
            entry_price=150.0,
            stop_loss=130.0,
            target_1=180.0,
            quantity=1,
            probability_score=0.7,
            confidence_score=80.0,
            risk_reward_ratio=1.5,
            reasoning="Test",
            key_factors=["test"],
        )
        defaults.update(overrides)
        return TradeRecommendation(**defaults)

    def _make_department(self, settings_overrides=None):
        from backend.app.modules.risk.services.department import RiskDepartment
        settings = MagicMock()
        settings.account_balance = 100_000.0
        settings.risk_per_trade_pct = 2.0
        settings.max_daily_loss = 5_000.0
        settings.event_max_retries = 3
        settings.event_retry_base_delay_seconds = 1.0
        settings.event_retry_max_delay_seconds = 60.0
        if settings_overrides:
            for k, v in settings_overrides.items():
                setattr(settings, k, v)

        redis_client = AsyncMock()
        redis_client.get = AsyncMock(return_value="0")
        redis_manager = MagicMock()
        redis_manager.client = redis_client

        department = RiskDepartment(
            rabbitmq_manager=MagicMock(),
            dead_letter_repository=MagicMock(),
            settings=settings,
            redis_manager=redis_manager,
            recommendation_repository=MagicMock(),
            risk_repository=MagicMock(),
            event_publisher=MagicMock(),
        )
        department._recommendation_repository.get = AsyncMock()
        department._recommendation_repository.save = AsyncMock()
        department._risk_repository.save = AsyncMock()
        department._event_publisher.publish = AsyncMock()
        return department

    @pytest.mark.asyncio
    async def test_approved_flow(self) -> None:
        dept = self._make_department()
        rec = self._make_recommendation()
        dept._recommendation_repository.get.return_value = rec

        event = MagicMock()
        event.correlation_id = rec.correlation_id

        await dept.on_decision_completed(event)

        dept._risk_repository.save.assert_called_once()
        saved = dept._risk_repository.save.call_args[0][0]
        assert saved.decision == "APPROVED"
        assert saved.calculated_quantity == 75  # 1 lot of 75 (2025 NSE lot)

    @pytest.mark.asyncio
    async def test_rejected_insufficient_balance(self) -> None:
        dept = self._make_department({"account_balance": 500.0})
        rec = self._make_recommendation()
        dept._recommendation_repository.get.return_value = rec

        event = MagicMock()
        event.correlation_id = rec.correlation_id

        await dept.on_decision_completed(event)

        saved = dept._risk_repository.save.call_args[0][0]
        assert saved.decision == "REJECTED"

    @pytest.mark.asyncio
    async def test_skips_wait_recommendation(self) -> None:
        dept = self._make_department()
        rec = self._make_recommendation(action="WAIT", entry_price=0.0, stop_loss=0.0, target_1=0.0, probability_score=0.0, confidence_score=0.0, risk_reward_ratio=0.0, reasoning="Wait", key_factors=["wait"])
        dept._recommendation_repository.get.return_value = rec

        event = MagicMock()
        event.correlation_id = rec.correlation_id

        await dept.on_decision_completed(event)

        dept._risk_repository.save.assert_not_called()


# ---------------------------------------------------------------------------
# Domain models
# ---------------------------------------------------------------------------


class TestRiskModels:
    def test_risk_check_creation(self) -> None:
        check = RiskCheck(
            name="test", passed=True, calculated_value=100.0, threshold=50.0, message="ok"
        )
        assert check.passed is True

    def test_risk_assessment_creation(self) -> None:
        cid = uuid4()
        assessment = RiskAssessment(
            correlation_id=cid,
            decision="APPROVED",
            calculated_quantity=100,
            position_value=15000.0,
            max_loss_amount=2000.0,
            daily_loss_used_today=0.0,
            daily_loss_remaining=5000.0,
            checks=[],
        )
        assert assessment.decision == "APPROVED"
        assert assessment.correlation_id == cid

    def test_risk_decision_enum(self) -> None:
        assert RiskDecision.APPROVED == "APPROVED"
        assert RiskDecision.REJECTED == "REJECTED"
