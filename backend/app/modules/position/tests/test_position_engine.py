"""Unit tests for the Position Management Engine (PME) core services and coordinator."""

import pytest
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import ExitReason, PositionStatus
from backend.app.modules.position.domain.exceptions import PositionException, StopLossException, ScalingException
from backend.app.modules.position.services.position_state_machine import PositionStateMachine
from backend.app.modules.position.services.pnl_engine import PnLEngine
from backend.app.modules.position.services.stop_loss_engine import StopLossEngine
from backend.app.modules.position.services.trailing_stop_engine import TrailingStopEngine
from backend.app.modules.position.services.time_decay_engine import TimeDecayEngine
from backend.app.modules.position.services.option_behaviour_engine import OptionBehaviourEngine
from backend.app.modules.position.services.exit_analysis_engine import ExitAnalysisEngine, ExitSignal
from backend.app.modules.position.services.scale_in_engine import ScaleInEngine
from backend.app.modules.position.services.position_manager import PositionManager
from backend.app.shared.events.execution import OrderFilled
from backend.app.shared.events.market import TickReceived


def _create_test_position(**kwargs) -> ActivePosition:
    defaults = {
        "correlation_id": uuid4(),
        "symbol": "NIFTY26000CE",
        "option_type": "CE",
        "strike_price": 26000.0,
        "entry_price": 100.0,
        "current_price": 100.0,
        "quantity": 50,
        "initial_stop_loss": 85.0,
        "current_stop_loss": 85.0,
        "target_1": 120.0,
        "highest_price_since_entry": 100.0,
        "lowest_price_since_entry": 100.0,
        "status": PositionStatus.ACTIVE,
    }
    defaults.update(kwargs)
    return ActivePosition(**defaults)


class TestPositionStateMachine:
    def test_valid_transitions(self) -> None:
        sm = PositionStateMachine()
        # validate_transition raises error if invalid, returns None if valid
        sm.validate_transition(PositionStatus.CREATED, PositionStatus.OPENING)
        sm.validate_transition(PositionStatus.OPENING, PositionStatus.ACTIVE)
        sm.validate_transition(PositionStatus.ACTIVE, PositionStatus.TRAILING)
        sm.validate_transition(PositionStatus.ACTIVE, PositionStatus.EXIT_PENDING)
        sm.validate_transition(PositionStatus.EXITING, PositionStatus.CLOSED)

    def test_invalid_transitions(self) -> None:
        sm = PositionStateMachine()
        with pytest.raises(PositionException):
            sm.validate_transition(PositionStatus.CREATED, PositionStatus.ACTIVE)
        with pytest.raises(PositionException):
            sm.validate_transition(PositionStatus.CLOSED, PositionStatus.ACTIVE)
        with pytest.raises(PositionException):
            sm.validate_transition(PositionStatus.FAILED, PositionStatus.CREATED)


class TestPnLEngine:
    def test_calculate_metrics_profit(self) -> None:
        pos = _create_test_position(entry_price=100.0, current_price=110.0, highest_price_since_entry=115.0)
        metrics = PnLEngine.calculate_metrics(pos)
        assert metrics.unrealized_pnl == 500.0  # (110 - 100) * 50
        assert metrics.pnl_percent == 10.0
        assert metrics.r_multiple == 10.0 / 15.0  # risk is 15.0 (100 - 85)
        assert metrics.mfe == 15.0  # highest was 115.0
        assert metrics.mae == 0.0
        assert metrics.peak_profit == 750.0  # (115 - 100) * 50
        assert abs(metrics.drawdown - 4.3478) < 0.01  # ((115 - 110) / 115) * 100

    def test_calculate_metrics_loss(self) -> None:
        pos = _create_test_position(entry_price=100.0, current_price=90.0, lowest_price_since_entry=88.0)
        metrics = PnLEngine.calculate_metrics(pos)
        assert metrics.unrealized_pnl == -500.0
        assert metrics.pnl_percent == -10.0
        assert metrics.mae == -12.0  # ((88 - 100) / 100) * 100
        assert metrics.drawdown == 10.0  # ((100 - 90) / 100) * 100


class TestStopLossEngine:
    def test_evaluate_breakeven_not_hit(self) -> None:
        engine = StopLossEngine()
        pos = _create_test_position(current_price=115.0, target_1=120.0)
        should_move, new_sl = engine.evaluate_breakeven(pos)
        assert should_move is False

    def test_evaluate_breakeven_hit(self) -> None:
        engine = StopLossEngine()
        pos = _create_test_position(current_price=122.0, target_1=120.0, current_stop_loss=85.0)
        should_move, new_sl = engine.evaluate_breakeven(pos)
        assert should_move is True
        assert new_sl == 100.0  # entry price

    def test_validate_modification_loosening_raises(self) -> None:
        engine = StopLossEngine()
        pos = _create_test_position(current_stop_loss=90.0)
        with pytest.raises(StopLossException):
            engine.validate_modification(pos, 85.0)

    def test_validate_modification_tightening_valid(self) -> None:
        engine = StopLossEngine()
        pos = _create_test_position(current_stop_loss=90.0)
        # Should not raise
        engine.validate_modification(pos, 95.0)


class TestTrailingStopEngine:
    def test_calculate_trailing_stop_no_move(self) -> None:
        engine = TrailingStopEngine(default_multiplier=2.0)
        pos = _create_test_position(highest_price_since_entry=110.0, current_stop_loss=105.0)
        # atr=5.0 -> trailing_sl = 110 - (5 * 2) = 100.0. Since 100 <= 105, it shouldn't move.
        should_move, new_sl = engine.calculate_trailing_stop(pos, atr=5.0, volatility=20.0, trend_strength=25.0, time_to_expiry_days=5.0)
        assert should_move is False

    def test_calculate_trailing_stop_move(self) -> None:
        engine = TrailingStopEngine(default_multiplier=1.5)
        pos = _create_test_position(highest_price_since_entry=120.0, current_stop_loss=100.0)
        # atr=2.0 -> trailing_sl = 120 - (2 * 1.5) = 117.0. Since 117 > 100, should move.
        should_move, new_sl = engine.calculate_trailing_stop(pos, atr=2.0, volatility=20.0, trend_strength=25.0, time_to_expiry_days=5.0)
        assert should_move is True
        assert new_sl == 117.0

    def test_calculate_trailing_stop_strong_trend_tightening(self) -> None:
        engine = TrailingStopEngine(default_multiplier=2.0, tighten_on_high_trend=True)
        pos = _create_test_position(highest_price_since_entry=120.0, current_stop_loss=100.0)
        # ADX trend strength = 45 (> 40), multiplier should be tightened by * 0.75 (from 2.0 to 1.5)
        # atr=4.0 -> trailing_sl = 120 - (4 * 1.5) = 114.0.
        should_move, new_sl = engine.calculate_trailing_stop(pos, atr=4.0, volatility=20.0, trend_strength=45.0, time_to_expiry_days=5.0)
        assert should_move is True
        assert new_sl == 114.0


class TestTimeDecayEngine:
    def test_no_decay_risk(self) -> None:
        engine = TimeDecayEngine(max_decay_ratio=0.15)
        pos = _create_test_position(entry_price=100.0)
        # theta = -2.0, which is 2% of entry price, way below 15% threshold
        should_exit, reason = engine.evaluate_decay_risk(pos, theta=-2.0, time_to_expiry_days=5.0)
        assert should_exit is False

    def test_high_decay_risk_theta(self) -> None:
        engine = TimeDecayEngine(max_decay_ratio=0.10)
        pos = _create_test_position(entry_price=100.0)
        # theta = -12.0 (12% daily decay, above 10% threshold)
        should_exit, reason = engine.evaluate_decay_risk(pos, theta=-12.0, time_to_expiry_days=5.0)
        assert should_exit is True
        assert "High daily time decay" in reason

    def test_high_decay_risk_expiry(self) -> None:
        engine = TimeDecayEngine(expiry_threshold_days=0.5)
        pos = _create_test_position()
        # time to expiry 0.4 days (< 0.5 days threshold)
        should_exit, reason = engine.evaluate_decay_risk(pos, theta=-1.0, time_to_expiry_days=0.4)
        assert should_exit is True
        assert "Approaching expiry" in reason


class TestOptionBehaviourEngine:
    def test_generate_observations_normal(self) -> None:
        engine = OptionBehaviourEngine()
        pos = _create_test_position(current_price=100.0)
        obs = engine.generate_observations(pos, delta=0.5, gamma=0.05, theta=-1.0, vega=2.0, iv=25.0, oi=1000.0, bid=99.0, ask=101.0, initial_iv=25.0)
        assert obs["should_exit"] is False

    def test_generate_observations_spread_widening(self) -> None:
        engine = OptionBehaviourEngine(max_spread_pct=0.05)
        pos = _create_test_position(current_price=100.0)
        # spread is 8.0, which is 8% of current price, above 5% threshold
        obs = engine.generate_observations(pos, delta=0.5, gamma=0.05, theta=-1.0, vega=2.0, iv=25.0, oi=1000.0, bid=96.0, ask=104.0, initial_iv=25.0)
        assert obs["should_exit"] is True
        assert "Liquidity collapse" in obs["reason"]

    def test_generate_observations_iv_crush(self) -> None:
        engine = OptionBehaviourEngine()
        pos = _create_test_position(current_price=100.0)
        # IV fell from 40 to 20 (crush of 20 IV points, above 15 points threshold)
        obs = engine.generate_observations(pos, delta=0.5, gamma=0.05, theta=-1.0, vega=2.0, iv=20.0, oi=1000.0, bid=99.0, ask=101.0, initial_iv=40.0)
        assert obs["should_exit"] is True
        assert "Volatility crush" in obs["reason"]


class TestExitAnalysisEngine:
    def test_evaluate_manual(self) -> None:
        engine = ExitAnalysisEngine()
        pos = _create_test_position()
        signal, reason, desc = engine.evaluate(pos, current_time="10:30", manual_exit_requested=True)
        assert signal == ExitSignal.EXIT
        assert reason == ExitReason.MANUAL

    def test_evaluate_stop_loss(self) -> None:
        engine = ExitAnalysisEngine()
        pos = _create_test_position(current_price=84.0, current_stop_loss=85.0)
        signal, reason, desc = engine.evaluate(pos, current_time="10:30")
        assert signal == ExitSignal.EXIT
        assert reason == ExitReason.STOP_LOSS

    def test_evaluate_market_closed(self) -> None:
        engine = ExitAnalysisEngine()
        pos = _create_test_position()
        signal, reason, desc = engine.evaluate(pos, current_time="15:22")
        assert signal == ExitSignal.EXIT
        assert reason == ExitReason.TIME_BASED_EXIT


class TestScaleInEngine:
    def test_validate_scale_in_success(self) -> None:
        engine = ScaleInEngine(allow_losing_additions=False)
        pos = _create_test_position(entry_price=100.0, current_price=110.0)
        # Should succeed without raising
        engine.validate_scale_in(
            pos,
            setup_valid=True,
            risk_approved=True,
            available_funds=50000.0,
            required_funds=10000.0,
            daily_loss_limit_ok=True,
            broker_margin_ok=True,
        )

    def test_validate_scale_in_not_profitable(self) -> None:
        engine = ScaleInEngine(allow_losing_additions=False)
        pos = _create_test_position(entry_price=100.0, current_price=95.0)
        with pytest.raises(ScalingException):
            engine.validate_scale_in(
                pos,
                setup_valid=True,
                risk_approved=True,
                available_funds=50000.0,
                required_funds=10000.0,
                daily_loss_limit_ok=True,
                broker_margin_ok=True,
            )

    def test_validate_scale_in_insufficient_funds(self) -> None:
        engine = ScaleInEngine(allow_losing_additions=True)
        pos = _create_test_position(entry_price=100.0, current_price=95.0)
        with pytest.raises(ScalingException):
            engine.validate_scale_in(
                pos,
                setup_valid=True,
                risk_approved=True,
                available_funds=5000.0,
                required_funds=10000.0,
                daily_loss_limit_ok=True,
                broker_margin_ok=True,
            )


@pytest.mark.asyncio
class TestPositionCoordinatorWorkflow:
    def _make_manager(self) -> PositionManager:
        settings = MagicMock()
        settings.event_max_retries = 3
        settings.event_retry_base_delay_seconds = 1.0
        settings.event_retry_max_delay_seconds = 60.0
        
        manager = PositionManager(
            rabbitmq_manager=MagicMock(),
            dead_letter_repository=MagicMock(),
            settings=settings,
            position_repository=MagicMock(),
            event_publisher=MagicMock(),
        )
        manager._position_repository.save = AsyncMock()
        manager._position_repository.update = AsyncMock()
        manager._event_publisher.publish = AsyncMock()
        return manager

    async def test_order_filled_starts_position(self) -> None:
        mgr = self._make_manager()
        event = OrderFilled(
            correlation_id=uuid4(),
            symbol="NIFTY26000CE",
            order_id=uuid4(),
            filled_quantity=50,
            filled_price=100.0,
            fill_timestamp=datetime.now(UTC).isoformat(),
        )
        await mgr.on_order_filled(event)
        
        assert mgr.active_position is not None
        assert mgr.active_position.symbol == "NIFTY26000CE"
        assert mgr.active_position.entry_price == 100.0
        assert mgr.active_position.quantity == 50
        
        mgr._position_repository.save.assert_called_once()
        # Verify the opened event was published
        events = [call[0][0] for call in mgr._event_publisher.publish.call_args_list]
        opened_events = [e for e in events if e.event_name == "PositionOpened"]
        assert len(opened_events) == 1

    async def test_ticks_update_monitoring_extremes(self) -> None:
        mgr = self._make_manager()
        # Pre-populate active position
        pos = _create_test_position(status=PositionStatus.OPENED)
        mgr.active_position = pos
        
        tick = TickReceived(
            correlation_id=uuid4(),
            symbol="NIFTY26000CE",
            price=110.0,
            volume=500,
            timestamp_ns=0,
        )
        await mgr.on_tick_received(tick)
        
        assert mgr.active_position.current_price == 110.0
        assert mgr.active_position.highest_price_since_entry == 110.0
        mgr._position_repository.update.assert_called_once()
