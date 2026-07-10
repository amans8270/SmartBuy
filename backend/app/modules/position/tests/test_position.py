"""Position department unit tests."""

import pytest
from datetime import UTC, datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import ExitReason, PositionStatus
from backend.app.modules.position.services.stop_loss_manager import StopLossManager
from backend.app.modules.position.services.exit_manager import ExitManager

IST = timezone(timedelta(hours=5, minutes=30))


def _make_position(**overrides) -> ActivePosition:
    defaults = dict(
        correlation_id=uuid4(),
        symbol="NIFTY24500CE",
        option_type="CE",
        strike_price=24500.0,
        entry_price=150.0,
        current_price=155.0,
        quantity=100,
        initial_stop_loss=130.0,
        current_stop_loss=130.0,
        target_1=180.0,
        target_2=200.0,
        status=PositionStatus.OPENED,
        highest_price_since_entry=155.0,
        lowest_price_since_entry=150.0,
    )
    defaults.update(overrides)
    return ActivePosition(**defaults)


# ---------------------------------------------------------------------------
# ActivePosition model tests
# ---------------------------------------------------------------------------


class TestActivePosition:
    def test_pnl_calculation(self) -> None:
        pos = _make_position(entry_price=150.0, current_price=160.0, quantity=100)
        pos.recalculate_pnl()
        assert pos.pnl == 1000.0  # (160-150)*100
        assert abs(pos.pnl_percent - 6.6667) < 0.01

    def test_pnl_loss(self) -> None:
        pos = _make_position(entry_price=150.0, current_price=140.0, quantity=100)
        pos.recalculate_pnl()
        assert pos.pnl == -1000.0

    def test_update_extremes_high(self) -> None:
        pos = _make_position(highest_price_since_entry=155.0, current_price=170.0)
        pos.update_extremes()
        assert pos.highest_price_since_entry == 170.0

    def test_update_extremes_low(self) -> None:
        pos = _make_position(lowest_price_since_entry=150.0, current_price=120.0)
        pos.update_extremes()
        assert pos.lowest_price_since_entry == 120.0

    def test_not_frozen(self) -> None:
        pos = _make_position()
        pos.current_price = 999.0  # Should not raise
        assert pos.current_price == 999.0


# ---------------------------------------------------------------------------
# Stop Loss Manager
# ---------------------------------------------------------------------------


class TestStopLossManager:
    def setup_method(self) -> None:
        self.manager = StopLossManager()

    def test_target_1_moves_sl_to_breakeven(self) -> None:
        pos = _make_position(
            entry_price=150.0,
            current_price=180.0,
            current_stop_loss=130.0,
            target_1=180.0,
            status=PositionStatus.OPENED,
        )
        sl_moved, old_sl, new_sl = self.manager.evaluate_tick(pos)
        assert sl_moved is True
        assert old_sl == 130.0
        assert new_sl == 150.0  # breakeven = entry_price
        assert pos.current_stop_loss == 150.0
        assert pos.status == PositionStatus.TRAILING

    def test_no_trail_below_target_1(self) -> None:
        pos = _make_position(
            current_price=170.0,
            current_stop_loss=130.0,
            target_1=180.0,
        )
        sl_moved, _, _ = self.manager.evaluate_tick(pos)
        assert sl_moved is False
        assert pos.current_stop_loss == 130.0

    def test_no_trail_if_already_trailing(self) -> None:
        pos = _make_position(
            current_price=185.0,
            current_stop_loss=150.0,  # already at BE
            target_1=180.0,
            status=PositionStatus.TRAILING,
        )
        sl_moved, _, _ = self.manager.evaluate_tick(pos)
        assert sl_moved is False


# ---------------------------------------------------------------------------
# Exit Manager
# ---------------------------------------------------------------------------


class TestExitManager:
    def setup_method(self) -> None:
        self.manager = ExitManager()

    def test_sl_hit_triggers_exit_ce(self) -> None:
        pos = _make_position(
            option_type="CE",
            current_price=129.0,
            current_stop_loss=130.0,
        )
        should_exit, reason = self.manager.evaluate_exit(
            pos, datetime(2026, 7, 10, 5, 0, tzinfo=UTC)  # 10:30 IST
        )
        assert should_exit is True
        assert reason == ExitReason.STOP_LOSS

    def test_sl_hit_triggers_exit_pe(self) -> None:
        pos = _make_position(
            option_type="PE",
            current_price=125.0,
            current_stop_loss=130.0,
        )
        should_exit, reason = self.manager.evaluate_exit(
            pos, datetime(2026, 7, 10, 5, 0, tzinfo=UTC)
        )
        assert should_exit is True
        assert reason == ExitReason.STOP_LOSS

    def test_target_2_hit(self) -> None:
        pos = _make_position(
            current_price=201.0,
            target_2=200.0,
        )
        should_exit, reason = self.manager.evaluate_exit(
            pos, datetime(2026, 7, 10, 5, 0, tzinfo=UTC)
        )
        assert should_exit is True
        assert reason == ExitReason.TARGET_2

    def test_time_based_exit_at_1520_ist(self) -> None:
        pos = _make_position(current_price=155.0)
        # 15:21 IST = 09:51 UTC
        utc_time = datetime(2026, 7, 10, 9, 51, tzinfo=UTC)
        should_exit, reason = self.manager.evaluate_exit(pos, utc_time)
        assert should_exit is True
        assert reason == ExitReason.TIME_BASED_EXIT

    def test_no_exit_before_1520_ist(self) -> None:
        pos = _make_position(current_price=155.0)
        # 15:10 IST = 09:40 UTC
        utc_time = datetime(2026, 7, 10, 9, 40, tzinfo=UTC)
        should_exit, reason = self.manager.evaluate_exit(pos, utc_time)
        assert should_exit is False
        assert reason is None

    def test_no_exit_normal_price(self) -> None:
        pos = _make_position(
            current_price=155.0,
            current_stop_loss=130.0,
            target_2=200.0,
        )
        should_exit, reason = self.manager.evaluate_exit(
            pos, datetime(2026, 7, 10, 5, 0, tzinfo=UTC)
        )
        assert should_exit is False


# ---------------------------------------------------------------------------
# Position Manager
# ---------------------------------------------------------------------------


class TestPositionManager:
    def _make_manager(self, clock=None):
        from backend.app.modules.position.services.position_manager import PositionManager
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
            clock=clock,
        )
        manager._position_repository.save = AsyncMock()
        manager._position_repository.update = AsyncMock()
        manager._event_publisher.publish = AsyncMock()
        return manager

    def _make_execution_event(self, **overrides):
        defaults = dict(
            correlation_id=uuid4(),
            symbol="NIFTY24500CE",
            order_id=uuid4(),
            direction="BUY",
            filled_quantity=100,
            filled_price=150.0,
            status="FILLED",
        )
        defaults.update(overrides)
        event = MagicMock()
        for k, v in defaults.items():
            setattr(event, k, v)
        return event

    def _make_tick_event(self, symbol="NIFTY24500CE", price=155.0):
        event = MagicMock()
        event.symbol = symbol
        event.price = price
        event.volume = 1000
        event.timestamp_ns = 0
        return event

    @pytest.mark.asyncio
    async def test_execution_opens_position(self) -> None:
        mgr = self._make_manager()
        event = self._make_execution_event()
        await mgr.on_execution_completed(event)

        assert mgr.active_position is not None
        assert mgr.active_position.entry_price == 150.0
        assert mgr.active_position.status == PositionStatus.OPENED
        mgr._position_repository.save.assert_called_once()
        mgr._event_publisher.publish.assert_called_once()

    @pytest.mark.asyncio
    async def test_rejects_second_position(self) -> None:
        mgr = self._make_manager()
        await mgr.on_execution_completed(self._make_execution_event())
        await mgr.on_execution_completed(self._make_execution_event())

        # Should still have the first position, save called only once
        assert mgr._position_repository.save.call_count == 1

    @pytest.mark.asyncio
    async def test_tick_updates_pnl(self) -> None:
        # Use a clock that returns a safe time (no time exit)
        clock = lambda: datetime(2026, 7, 10, 5, 0, tzinfo=UTC)
        mgr = self._make_manager(clock=clock)
        await mgr.on_execution_completed(self._make_execution_event())

        mgr._event_publisher.publish.reset_mock()
        tick = self._make_tick_event(price=160.0)
        await mgr.on_tick_received(tick)

        assert mgr.active_position.current_price == 160.0
        assert mgr.active_position.pnl == 1000.0  # (160-150)*100

    @pytest.mark.asyncio
    async def test_ignores_ticks_for_wrong_symbol(self) -> None:
        clock = lambda: datetime(2026, 7, 10, 5, 0, tzinfo=UTC)
        mgr = self._make_manager(clock=clock)
        await mgr.on_execution_completed(self._make_execution_event(symbol="NIFTY24500CE"))

        tick = self._make_tick_event(symbol="BANKNIFTY", price=999.0)
        await mgr.on_tick_received(tick)

        assert mgr.active_position.current_price == 150.0  # unchanged

    @pytest.mark.asyncio
    async def test_sl_hit_triggers_exit_event(self) -> None:
        clock = lambda: datetime(2026, 7, 10, 5, 0, tzinfo=UTC)
        mgr = self._make_manager(clock=clock)
        await mgr.on_execution_completed(self._make_execution_event())

        mgr._event_publisher.publish.reset_mock()
        # Send tick below SL
        sl = mgr.active_position.current_stop_loss
        tick = self._make_tick_event(price=sl - 1.0)
        await mgr.on_tick_received(tick)

        assert mgr.active_position.status == PositionStatus.EXIT_TRIGGERED
        # Should have published ExitTriggered
        mgr._event_publisher.publish.assert_called_once()
        published = mgr._event_publisher.publish.call_args[0][0]
        assert published.event_name == "ExitTriggered"
        assert published.trigger_type == "STOP_LOSS"

    @pytest.mark.asyncio
    async def test_time_based_exit(self) -> None:
        # Clock returns 15:21 IST = 09:51 UTC
        clock = lambda: datetime(2026, 7, 10, 9, 51, tzinfo=UTC)
        mgr = self._make_manager(clock=clock)
        await mgr.on_execution_completed(self._make_execution_event())

        mgr._event_publisher.publish.reset_mock()
        tick = self._make_tick_event(price=155.0)
        await mgr.on_tick_received(tick)

        assert mgr.active_position.status == PositionStatus.EXIT_TRIGGERED
        published = mgr._event_publisher.publish.call_args[0][0]
        assert published.event_name == "ExitTriggered"
        assert published.trigger_type == "TIME_BASED_EXIT"

    @pytest.mark.asyncio
    async def test_no_exit_before_1520(self) -> None:
        # Clock returns 15:10 IST = 09:40 UTC
        clock = lambda: datetime(2026, 7, 10, 9, 40, tzinfo=UTC)
        mgr = self._make_manager(clock=clock)
        await mgr.on_execution_completed(self._make_execution_event())

        mgr._event_publisher.publish.reset_mock()
        tick = self._make_tick_event(price=155.0)  # normal price, no exit
        await mgr.on_tick_received(tick)

        # No exit event should be published (only SL/target/time triggers)
        mgr._event_publisher.publish.assert_not_called()
        assert mgr.active_position.status == PositionStatus.OPENED

    @pytest.mark.asyncio
    async def test_target_1_moves_sl_and_publishes(self) -> None:
        clock = lambda: datetime(2026, 7, 10, 5, 0, tzinfo=UTC)
        mgr = self._make_manager(clock=clock)
        await mgr.on_execution_completed(self._make_execution_event())

        # Get target_1 from position
        target_1 = mgr.active_position.target_1
        mgr._event_publisher.publish.reset_mock()

        tick = self._make_tick_event(price=target_1)
        await mgr.on_tick_received(tick)

        assert mgr.active_position.current_stop_loss == 150.0  # entry price (breakeven)
        assert mgr.active_position.status == PositionStatus.TRAILING
        # StopLossMoved should be published
        mgr._event_publisher.publish.assert_called()
        events = [call[0][0] for call in mgr._event_publisher.publish.call_args_list]
        sl_events = [e for e in events if e.event_name == "StopLossMoved"]
        assert len(sl_events) == 1
