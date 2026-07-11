"""Publisher for Strategy Intelligence Engine events."""

from uuid import uuid4
from datetime import datetime, timezone
from typing import List
import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.strategy_engine.domain.entities import StrategyEvaluationResult, StrategyRanking
from backend.app.shared.events.strategy import (
    StrategiesEvaluated,
    StrategyEligible,
    StrategyRejected,
    StrategyRankingUpdated,
    EligibleStrategyListCreated,
)

logger = structlog.get_logger(__name__)


class StrategyPublisher:
    """Manages event publication for strategy evaluations, eligibility updates, and rankings updates."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._event_publisher = event_publisher

    async def publish_evaluation_results(
        self,
        symbol: str,
        timeframe: str,
        results: List[StrategyEvaluationResult],
        rankings: List[StrategyRanking],
    ) -> None:
        """Publish all related events for the current evaluation cycle."""
        correlation_id = uuid4()
        timestamp_str = datetime.now(timezone.utc).isoformat()

        # 1. StrategiesEvaluated
        await self._event_publisher.publish(
            StrategiesEvaluated(
                correlation_id=correlation_id,
                symbol=symbol,
                timeframe=timeframe,
                evaluation_count=len(results),
                timestamp=timestamp_str,
            )
        )

        # 2. StrategyEligible / StrategyRejected
        for r in results:
            if r.eligible:
                await self._event_publisher.publish(
                    StrategyEligible(
                        correlation_id=correlation_id,
                        strategy_id=str(r.strategy_id),
                        strategy_name=r.strategy_name,
                        score=r.score,
                        timestamp=timestamp_str,
                    )
                )
            else:
                await self._event_publisher.publish(
                    StrategyRejected(
                        correlation_id=correlation_id,
                        strategy_id=str(r.strategy_id),
                        strategy_name=r.strategy_name,
                        reasons=r.reasons,
                        timestamp=timestamp_str,
                    )
                )

        # 3. StrategyRankingUpdated
        rankings_payload = [{
            "strategy_id": str(rk.strategy_id),
            "strategy_name": rk.strategy,
            "score": rk.score,
            "priority": rk.priority,
        } for rk in rankings]

        await self._event_publisher.publish(
            StrategyRankingUpdated(
                correlation_id=correlation_id,
                symbol=symbol,
                timeframe=timeframe,
                rankings=rankings_payload,
                timestamp=timestamp_str,
            )
        )

        # 4. EligibleStrategyListCreated
        eligible_names = [r.strategy_name for r in results if r.eligible]
        await self._event_publisher.publish(
            EligibleStrategyListCreated(
                correlation_id=correlation_id,
                symbol=symbol,
                timeframe=timeframe,
                strategies=eligible_names,
                timestamp=timestamp_str,
            )
        )
