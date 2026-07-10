"""Analytics domain entities."""

from datetime import date
from pydantic import BaseModel, ConfigDict


class PerformanceMetrics(BaseModel):
    """Calculated overall trading performance metrics."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    total_trades: int
    wins: int
    losses: int
    breakevens: int
    win_rate: float
    total_pnl: float
    average_win: float
    average_loss: float
    profit_factor: float
    max_drawdown: float
    max_drawdown_percent: float
    expectancy: float


class EquityPoint(BaseModel):
    """A single point on the equity curve."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    date: date
    equity_value: float


class DailyPerformance(BaseModel):
    """Aggregated daily trading performance metrics."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    date: date
    pnl: float
    trades_taken: int
    win_rate: float
