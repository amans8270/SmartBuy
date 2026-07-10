"""Analytics engine unit tests."""

import pytest
from datetime import date, datetime, UTC
from unittest.mock import AsyncMock, MagicMock

from backend.app.core.database.models import PositionRecord
from backend.app.modules.analytics.services.analytics_service import AnalyticsService


class TestAnalyticsService:
    def _make_mock_record(self, pnl: float, exit_time: datetime) -> PositionRecord:
        record = MagicMock(spec=PositionRecord)
        record.pnl = pnl
        record.exit_time = exit_time
        record.status = "CLOSED"
        return record

    @pytest.mark.asyncio
    async def test_profit_factor_no_losses(self) -> None:
        settings = MagicMock()
        settings.account_balance = 100000.0

        repo = MagicMock()
        repo.get_closed_positions = AsyncMock(return_value=[
            self._make_mock_record(5000.0, datetime(2026, 7, 10, 10, 0, tzinfo=UTC))
        ])

        service = AnalyticsService(settings, repo)
        metrics = await service.calculate_performance_metrics(date(2026, 7, 1), date(2026, 7, 31))

        assert metrics.total_trades == 1
        assert metrics.wins == 1
        assert metrics.losses == 0
        assert metrics.profit_factor == 999.99

    @pytest.mark.asyncio
    async def test_max_drawdown_calculation(self) -> None:
        settings = MagicMock()
        settings.account_balance = 10000.0  # Starting Balance: 10,000

        # Trade 1: +100  -> Equity 10100
        # Trade 2: -400  -> Equity 9700 (drawdown = 400 from peak 10100)
        # Trade 3: +200  -> Equity 9900 (drawdown = 200 from peak 10100)
        repo = MagicMock()
        repo.get_closed_positions = AsyncMock(return_value=[
            self._make_mock_record(100.0, datetime(2026, 7, 10, 10, 0, tzinfo=UTC)),
            self._make_mock_record(-400.0, datetime(2026, 7, 10, 11, 0, tzinfo=UTC)),
            self._make_mock_record(200.0, datetime(2026, 7, 10, 12, 0, tzinfo=UTC)),
        ])

        service = AnalyticsService(settings, repo)
        metrics = await service.calculate_performance_metrics(date(2026, 7, 1), date(2026, 7, 31))

        assert metrics.max_drawdown == 400.0
        # Peak was 10100. Trough was 9700. DD pct = (400 / 10100) * 100
        assert abs(metrics.max_drawdown_percent - ((400.0 / 10100.0) * 100.0)) < 0.0001
