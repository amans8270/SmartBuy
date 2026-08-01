"""Analytics calculations engine."""

from datetime import date, datetime, timezone, timedelta
from typing import Optional

from backend.app.core.config.settings import Settings
from backend.app.modules.analytics.domain.entities import (
    PerformanceMetrics,
    EquityPoint,
    DailyPerformance,
)
from backend.app.modules.analytics.repositories.analytics_repository import AnalyticsRepository

# IST = UTC + 5:30
IST = timezone(timedelta(hours=5, minutes=30))


class AnalyticsService:
    """Computes trading metrics and performance curves."""

    def __init__(
        self,
        settings: Settings,
        analytics_repository: AnalyticsRepository,
    ) -> None:
        self._settings = settings
        self._repository = analytics_repository

    async def calculate_performance_metrics(
        self, start_date: date, end_date: date
    ) -> PerformanceMetrics:
        """Calculate overall performance metrics for trades closed in the date range."""
        positions = await self._repository.get_closed_positions()
        
        # Filter by IST exit date in range
        filtered = []
        for pos in positions:
            if pos.exit_time:
                exit_date = pos.exit_time.astimezone(IST).date()
                if start_date <= exit_date <= end_date:
                    filtered.append(pos)

        total_trades = len(filtered)
        wins = len([p for p in filtered if p.pnl > 0])
        losses = len([p for p in filtered if p.pnl < 0])
        breakevens = len([p for p in filtered if p.pnl == 0])

        win_rate = (wins / total_trades * 100.0) if total_trades > 0 else 0.0
        total_pnl = sum(p.pnl for p in filtered)

        win_pnls = [p.pnl for p in filtered if p.pnl > 0]
        loss_pnls = [p.pnl for p in filtered if p.pnl < 0]

        average_win = (sum(win_pnls) / wins) if wins > 0 else 0.0
        average_loss = (abs(sum(loss_pnls)) / losses) if losses > 0 else 0.0

        # Profit Factor
        gross_profit = sum(win_pnls)
        gross_loss = abs(sum(loss_pnls))
        if gross_loss == 0:
            profit_factor = 999.99 if gross_profit > 0 else 0.0
        else:
            profit_factor = gross_profit / gross_loss

        # Expectancy
        loss_rate = (losses / total_trades * 100.0) if total_trades > 0 else 0.0
        expectancy = ((win_rate / 100.0) * average_win) - ((loss_rate / 100.0) * average_loss)

        # Drawdown calculation
        # Drawdowns must be computed on the chronological equity curve (starting capital + cumulative PnL)
        starting_capital = self._settings.account_balance
        equity = starting_capital
        peak = starting_capital
        max_dd = 0.0
        max_dd_pct = 0.0

        # Sort all positions historically to get proper running equity drawdowns
        all_closed = await self._repository.get_closed_positions()
        all_sorted = sorted(all_closed, key=lambda x: x.exit_time or datetime.min)

        for pos in all_sorted:
            equity += pos.pnl
            if equity > peak:
                peak = equity
            dd = peak - equity
            if dd > max_dd:
                max_dd = dd
            if peak > 0:
                dd_pct = (dd / peak) * 100.0
                if dd_pct > max_dd_pct:
                    max_dd_pct = dd_pct

        return PerformanceMetrics(
            total_trades=total_trades,
            wins=wins,
            losses=losses,
            breakevens=breakevens,
            win_rate=win_rate,
            total_pnl=total_pnl,
            average_win=average_win,
            average_loss=average_loss,
            profit_factor=profit_factor,
            max_drawdown=max_dd,
            max_drawdown_percent=max_dd_pct,
            expectancy=expectancy,
        )

    async def get_equity_curve(
        self, start_date: date, end_date: date
    ) -> list[EquityPoint]:
        """Generate chronologically sorted equity curve data points."""
        positions = await self._repository.get_closed_positions()
        
        # Group by exit date in IST across all history to compute running equity accurately
        daily_pnls = {}
        for pos in positions:
            if pos.exit_time:
                d = pos.exit_time.astimezone(IST).date()
                daily_pnls.setdefault(d, 0.0)
                daily_pnls[d] += pos.pnl

        equity = self._settings.account_balance
        points = []
        for d in sorted(daily_pnls.keys()):
            equity += daily_pnls[d]
            if start_date <= d <= end_date:
                points.append(EquityPoint(date=d, equity_value=equity))

        return points

    async def get_daily_performance(
        self, start_date: date, end_date: date
    ) -> list[DailyPerformance]:
        """Aggregate trade performance by day for the requested range."""
        positions = await self._repository.get_closed_positions()

        # Group by IST date
        daily_trades = {}
        for pos in positions:
            if pos.exit_time:
                d = pos.exit_time.astimezone(IST).date()
                if start_date <= d <= end_date:
                    daily_trades.setdefault(d, []).append(pos)

        results = []
        for d in sorted(daily_trades.keys()):
            day_trades = daily_trades[d]
            pnl = sum(t.pnl for t in day_trades)
            count = len(day_trades)
            wins = len([t for t in day_trades if t.pnl > 0])
            win_rate = (wins / count * 100.0) if count > 0 else 0.0

            results.append(
                DailyPerformance(
                    date=d,
                    pnl=pnl,
                    trades_taken=count,
                    win_rate=win_rate,
                )
            )

        return results
