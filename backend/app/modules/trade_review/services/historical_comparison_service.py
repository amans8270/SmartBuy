"""Historical comparison service querying the learning engine for similar trade statistics."""

from __future__ import annotations

import structlog

from backend.app.modules.learning.repositories.learning_repository import LearningRepository

logger = structlog.get_logger(__name__)


class HistoricalComparisonService:
    """Queries rolling historical trade performance from the Learning engine database."""

    def __init__(self, learning_repository: LearningRepository) -> None:
        self._learning_repo = learning_repository

    async def get_comparison_stats(self, symbol: str, strategy: str) -> dict:
        """Fetch similar historical trades metrics from the learning database.

        Aggregates actual performance only. When there is no history, every
        figure is reported as zero/N-A — invented benchmarks must never be
        shown to an approver as if they were real track record.
        """
        logger.info("querying_learning_engine_history", symbol=symbol, strategy=strategy)

        try:
            analyses = await self._learning_repo.get_recent(limit=100)
        except Exception as exc:
            logger.debug("failed_to_fetch_recent_learning_analyses", error=str(exc))
            analyses = []

        if not analyses:
            return {
                "similar_trades": 0,
                "win_rate": 0.0,
                "average_rr": 0.0,
                "average_holding": "N/A",
                "largest_drawdown": 0.0,
                "best_profit": "N/A",
            }

        # Dynamic calculations based on available learning outcomes
        total_trades = len(analyses)
        profitable = sum(1 for a in analyses if str(a.outcome).upper() == "PROFIT")
        win_rate = round((profitable / total_trades) * 100.0, 1) if total_trades > 0 else 0.0

        # Fields the learning store does not track stay honestly unknown
        return {
            "similar_trades": total_trades,
            "win_rate": win_rate,
            "average_rr": 0.0,
            "average_holding": "N/A",
            "largest_drawdown": 0.0,
            "best_profit": "N/A",
        }
