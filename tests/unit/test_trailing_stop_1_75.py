"""Unit tests for +1.75% Return Stop-Loss Lock & Trailing Stop Engine."""

import pytest
from uuid import uuid4
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import PositionStatus
from backend.app.modules.position.services.trailing_stop_engine import TrailingStopEngine


def test_calculate_1_75_trailing_stop_lock():
    engine = TrailingStopEngine()

    # Entry = 100.0, initial SL = 85.0
    pos = ActivePosition(
        correlation_id=uuid4(),
        symbol="NIFTY26JUL24500CE",
        option_type="CE",
        strike_price=24500.0,
        entry_price=100.0,
        current_price=100.0,
        quantity=50,
        initial_stop_loss=85.0,
        current_stop_loss=85.0,
        target_1=120.0,
        highest_price_since_entry=100.0,
    )

    # 1. Price moves to 101.0 (+1.0% return) -> No lock yet (threshold is +1.75%)
    pos.current_price = 101.0
    pos.update_extremes()
    should_move, new_sl, reason = engine.calculate_1_75_trailing_stop(pos, atr=1.0)
    assert should_move is False

    # 2. Price moves to 102.0 (+2.0% return) -> Triggers +1.75% lock!
    # Lock level = 100.0 * 1.0175 = 101.75
    pos.current_price = 102.0
    pos.update_extremes()
    should_move, new_sl, reason = engine.calculate_1_75_trailing_stop(pos, atr=1.0)
    assert should_move is True
    assert new_sl >= 101.75
    assert reason == "LOCKED_1_75_PCT_AND_TRAILING"

    # 3. Price advances to 110.0 (+10% return) -> Trailing ATR moves SL higher than 101.75
    pos.current_price = 110.0
    pos.update_extremes()
    pos.current_stop_loss = 101.75
    should_move_higher, trail_sl, _ = engine.calculate_1_75_trailing_stop(pos, atr=1.0)
    assert should_move_higher is True
    assert trail_sl > 101.75
