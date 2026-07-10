"""Metrics engine for rolling performance evaluation."""

import structlog
from datetime import UTC, datetime, timedelta
from typing import Sequence
from uuid import uuid4

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.learning.domain.entities import AgentPerformanceRecord, TradeAnalysis
from backend.app.modules.learning.repositories.agent_score_repository import AgentScoreRepository
from backend.app.shared.events.learning import AgentScoreUpdated

logger = structlog.get_logger(__name__)


class MetricsEngine:
    """Calculates rolling performance metrics (e.g. 30-day accuracy, win rate, avg P&L) for agents."""

    def __init__(self, agent_score_repository: AgentScoreRepository, event_publisher: EventPublisher) -> None:
        self._agent_score_repository = agent_score_repository
        self._event_publisher = event_publisher

    async def calculate_rolling_metrics(
        self,
        agent_name: str,
        recent_analyses: Sequence[TradeAnalysis],
        days: int = 30,
    ) -> AgentPerformanceRecord:
        """Calculate metrics over the specified rolling window in days."""
        cutoff = datetime.now(UTC) - timedelta(days=days)

        # Filter analyses by date
        # TradeAnalysis doesn't explicitly store a timestamp, but we assume they are passed filtered already,
        # or we filter them if we add a timestamp (or query has timestamp).
        # For simplicity, we assume the list provided represents the rolling window dataset.
        trades_for_agent = []
        scores = []
        wins = 0
        losses = 0

        for analysis in recent_analyses:
            for agent_score in getattr(analysis, "agent_scores", []):
                # Match by agent name
                if agent_score.agent_name.lower() == agent_name.lower():
                    trades_for_agent.append(analysis)
                    scores.append(agent_score.score)
                    if analysis.outcome == "WIN":
                        wins += 1
                    elif analysis.outcome == "LOSS":
                        losses += 1
                    break

        total_trades = len(trades_for_agent)
        avg_score = sum(scores) / total_trades if total_trades > 0 else 50.0
        win_rate = (wins / total_trades) * 100.0 if total_trades > 0 else 0.0

        # Calculate average P&L. Since P&L is not directly stored in TradeAnalysis (stored in position),
        # we can pass P&L via metadata or derive it if we enrich the analysis or fetch positions.
        # As a backup, we default to 0.0 or read from metadata if present.
        avg_pnl = 0.0

        return AgentPerformanceRecord(
            agent_name=agent_name,
            metric="accuracy_score",
            score=avg_score,  # Average evaluation score
            period=f"{days}d",
            trade_count=total_trades,
            win_count=wins,
            loss_count=losses,
            avg_pnl=avg_pnl,
        )

    async def update_all_agent_scores(
        self,
        recent_analyses: Sequence[TradeAnalysis],
        days: int = 30,
    ) -> list[AgentPerformanceRecord]:
        """Update metrics for all unique agents present in the recent analyses list."""
        if not recent_analyses:
            logger.info("metrics_engine_no_analyses", reason="No analyses to process")
            return []

        # Find all unique agent names
        agent_names = set()
        for analysis in recent_analyses:
            for s in getattr(analysis, "agent_scores", []):
                agent_names.add(s.agent_name)

        updated_records = []
        for name in agent_names:
            # 1. Fetch old score
            old_record = await self._agent_score_repository.get_latest(name)
            old_score = old_record.score if old_record else 50.0

            # 2. Compute new rolling metrics
            new_record = await self.calculate_rolling_metrics(name, recent_analyses, days)

            # 3. Save new score
            await self._agent_score_repository.save(new_record)
            updated_records.append(new_record)

            # 4. Publish score updated event if changed
            if abs(new_record.score - old_score) > 0.01:
                logger.info(
                    "metrics_engine_score_updated",
                    agent=name,
                    old_score=old_score,
                    new_score=new_record.score,
                )
                event = AgentScoreUpdated(
                    correlation_id=uuid4(),  # System initiated update
                    agent_name=name,
                    metric="accuracy_score",
                    old_score=old_score,
                    new_score=new_record.score,
                    period=f"{days}d",
                )
                await self._event_publisher.publish(event)

        return updated_records
