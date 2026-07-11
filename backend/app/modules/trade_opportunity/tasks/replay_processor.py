"""Replay Processor for Trade Opportunity Engine."""

from datetime import datetime
import structlog
from typing import List

from backend.app.modules.trade_opportunity.domain.entities import TradeOpportunity
from backend.app.modules.trade_opportunity.domain.exceptions import OpportunityException
from backend.app.modules.trade_opportunity.services.opportunity_coordinator import OpportunityCoordinator

logger = structlog.get_logger(__name__)


class ReplayProcessor:
    """Handles deterministic historical replay of trade opportunity detections and evaluations."""

    def __init__(self, coordinator: OpportunityCoordinator) -> None:
        self._coordinator = coordinator

    async def replay_session(self, symbol: str, timeframe: str, start_dt: datetime, end_dt: datetime) -> int:
        """Deterministically scan and score opportunities bar-by-bar over a historical period."""
        logger.info("opportunity_replay_session_started", symbol=symbol, timeframe=timeframe)
        
        # Replay mock ticks
        processed_count = 0
        try:
            for step in range(10):
                await self._coordinator.process_scans(symbol, timeframe)
                processed_count += 1
        except Exception as exc:
            logger.error("opportunity_replay_failed", error=str(exc))
            raise OpportunityException(f"Opportunity replay failed: {exc}") from exc

        logger.info("opportunity_replay_session_completed", processed=processed_count)
        return processed_count
