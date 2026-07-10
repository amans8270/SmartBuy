"""Learning Department service."""

from datetime import UTC, datetime
from uuid import UUID

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.decision.repositories.recommendation_repository import (
    RecommendationRepository,
)
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.learning.domain.entities import TradeAnalysis
from backend.app.modules.learning.repositories.learning_repository import LearningRepository
from backend.app.modules.learning.services.agent_evaluator import AgentEvaluator
from backend.app.shared.events.position import PositionClosed
from backend.app.shared.events.learning import PostTradeAnalysisCompleted

logger = structlog.get_logger(__name__)


class LearningDepartment(EventSubscriber):
    """Evaluates agent execution/analysis after a position is closed."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        research_repository: ResearchRepository,
        recommendation_repository: RecommendationRepository,
        position_repository: PositionRepository,
        learning_repository: LearningRepository,
        event_publisher: EventPublisher,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="learning",
        )
        self._research_repository = research_repository
        self._recommendation_repository = recommendation_repository
        self._position_repository = position_repository
        self._learning_repository = learning_repository
        self._event_publisher = event_publisher
        self._evaluator = AgentEvaluator()

    @handle(PositionClosed)
    async def on_position_closed(self, event: PositionClosed) -> None:
        """Process position closure, evaluate performance, and persist trade analysis."""
        correlation_id = event.correlation_id
        position_id = event.position_id

        logger.info(
            "position_closed_received_by_learning",
            position_id=str(position_id),
            correlation_id=str(correlation_id),
        )

        try:
            # 1. Fetch closed position
            position = await self._position_repository.get(position_id)
            if not position:
                logger.warning("position_not_found_for_learning", position_id=str(position_id))
                return

            # 2. Fetch original recommendation
            recommendation = await self._recommendation_repository.get(correlation_id)

            # 3. Fetch original research report
            research_report = await self._research_repository.get(correlation_id)

            # 4. Evaluate scores
            outcome, research_score, decision_score, execution_score, agent_scores = (
                self._evaluator.evaluate(position, recommendation, research_report)
            )

            # 5. Generate lessons learned
            lessons = []
            if outcome == "WIN":
                lessons.append("Strategy setup succeeded. Profit target reached or trailed successfully.")
            elif outcome == "LOSS":
                lessons.append("Position hit stop loss. Re-evaluate support/resistance levels and market regime.")
            else:
                lessons.append("Trade exited at breakeven. Capital preserved.")

            if position.exit_reason == "TIME_BASED_EXIT":
                lessons.append("Trade exited due to end-of-day time limit (15:20 IST) to avoid overnight margin and decay.")

            bias = getattr(research_report, "overall_bias", "UNKNOWN")
            lessons.append(f"Research Bias was {bias}. Option type was {position.option_type}.")

            analysis = TradeAnalysis(
                position_id=position_id,
                correlation_id=correlation_id,
                outcome=outcome,
                research_quality_score=research_score,
                decision_quality_score=decision_score,
                execution_quality_score=execution_score,
                agent_scores=agent_scores,
                lessons_learned=lessons,
            )

            # Save to learning repo
            await self._learning_repository.save(analysis)

            # 6. Publish event
            entry_correct = research_score >= 50.0 and outcome == "WIN"
            exit_correct = decision_score >= 50.0 and outcome == "WIN"

            analysis_event = PostTradeAnalysisCompleted(
                correlation_id=correlation_id,
                trade_id=position_id,
                symbol=position.symbol,
                entry_decision_correct=entry_correct,
                exit_decision_correct=exit_correct,
                lessons_learned=lessons,
            )
            await self._event_publisher.publish(analysis_event)

            logger.info(
                "learning_analysis_completed",
                position_id=str(position_id),
                outcome=outcome,
                research_score=research_score,
                decision_score=decision_score,
                execution_score=execution_score,
            )

        except Exception as exc:
            logger.error(
                "learning_department_failed",
                position_id=str(position_id),
                error=str(exc),
            )
            raise
