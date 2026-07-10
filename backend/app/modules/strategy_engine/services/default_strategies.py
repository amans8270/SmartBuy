"""Seeded default trading strategies."""

from uuid import UUID

from backend.app.modules.strategy_engine.domain.conditions import (
    IndicatorCondition,
    RegimeCondition,
)
from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.domain.enums import Operator


def seed_default_strategies() -> list[Strategy]:
    """Compile standard built-in trading strategies for Indian Option buying."""
    return [
        Strategy(
            strategy_id=UUID("11111111-1111-1111-1111-111111111111"),
            name="EMA Bullish Momentum",
            description="EMA 9 crosses above EMA 20 with RSI > 50 in uptrends.",
            enabled=True,
            priority=1,
            entry_conditions=[
                IndicatorCondition(
                    indicator="EMA_9",
                    operator=Operator.CROSSES_ABOVE,
                    value="EMA_20",
                ),
                IndicatorCondition(
                    indicator="RSI_14",
                    operator=Operator.GT,
                    value=50.0,
                ),
                RegimeCondition(
                    allowed_regimes=["TRENDING_UP"],
                ),
            ],
        ),
        Strategy(
            strategy_id=UUID("22222222-2222-2222-2222-222222222222"),
            name="VWAP Bounce",
            description="LTP bounces above VWAP with RSI not overbought (< 70).",
            enabled=True,
            priority=2,
            entry_conditions=[
                IndicatorCondition(
                    indicator="LTP",
                    operator=Operator.CROSSES_ABOVE,
                    value="VWAP",
                ),
                IndicatorCondition(
                    indicator="RSI_14",
                    operator=Operator.LT,
                    value=70.0,
                ),
            ],
        ),
    ]
