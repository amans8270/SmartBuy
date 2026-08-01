"""Unit tests for the Indian F&O round-trip cost model."""

from backend.app.modules.paper_trading.services.indian_cost_model import (
    indian_option_round_trip_cost,
)


def test_round_trip_golden_values() -> None:
    """1 lot NIFTY (75 qty) @ ₹150 → exit @ ₹175."""
    costs = indian_option_round_trip_cost(
        buy_turnover=150.0 * 75,   # ₹11,250
        sell_turnover=175.0 * 75,  # ₹13,125
    )
    assert costs.brokerage == 40.0
    assert costs.stt == round(0.0010 * 13_125, 2)          # 13.13
    assert costs.exchange_txn == round(0.00035 * 24_375, 2)  # 8.53
    assert costs.sebi == round(10.0 * 24_375 / 10_000_000, 2)  # 0.02
    assert costs.stamp == round(15.0 * 11_250 / 10_000_000, 2)  # 0.02
    assert costs.gst == round(0.18 * (40.0 + costs.exchange_txn + costs.sebi), 2)
    assert costs.total == round(
        costs.brokerage + costs.stt + costs.exchange_txn
        + costs.sebi + costs.stamp + costs.gst,
        2,
    )
    # Sanity: real cost drag is ~3.5x the old single-₹20 model
    assert 65.0 < costs.total < 75.0


def test_single_leg_buy_only() -> None:
    costs = indian_option_round_trip_cost(buy_turnover=10_000.0, sell_turnover=0.0)
    assert costs.stt == 0.0
    assert costs.brokerage == 20.0


def test_zero_turnover_is_free() -> None:
    costs = indian_option_round_trip_cost(0.0, 0.0)
    assert costs.total == 0.0


def test_stt_only_on_sell_leg() -> None:
    buy_only = indian_option_round_trip_cost(buy_turnover=100_000.0, sell_turnover=0.0)
    both = indian_option_round_trip_cost(buy_turnover=100_000.0, sell_turnover=100_000.0)
    assert buy_only.stt == 0.0
    assert both.stt == 100.0
