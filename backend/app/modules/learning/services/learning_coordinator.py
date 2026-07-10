"""Orchestrates post-trade learning evaluations and updates."""

from datetime import UTC, datetime
from uuid import UUID
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.decision.repositories.recommendation_repository import RecommendationRepository
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.learning.domain.entities import TradeAnalysis, AgentScore
from backend.app.modules.learning.repositories.learning_repository import LearningRepository
from backend.app.modules.learning.repositories.agent_score_repository import AgentScoreRepository
from backend.app.modules.learning.repositories.dataset_repository import DatasetRepository
from backend.app.modules.learning.repositories.post_mortem_repository import PostMortemRepository
from backend.app.modules.learning.services.agent_evaluator import AgentEvaluator
from backend.app.modules.learning.services.trade_analyzer import TradeAnalyzer
from backend.app.modules.learning.services.dataset_builder import DatasetBuilder
from backend.app.modules.learning.services.metrics_engine import MetricsEngine
from backend.app.shared.events.position import PositionClosed
from backend.app.shared.events.learning import DatasetUpdated, PostTradeAnalysisCompleted
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class LearningCoordinator(EventSubscriber):
    """Coordinates post-trade analysis, LLM post-mortems, fine-tuning exports, and rolling metric updates."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        research_repository: ResearchRepository,
        recommendation_repository: RecommendationRepository,
        position_repository: PositionRepository,
        learning_repository: LearningRepository,
        agent_score_repository: AgentScoreRepository,
        dataset_repository: DatasetRepository,
        post_mortem_repository: PostMortemRepository,
        llm_client: LLMClient,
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
        self._post_mortem_repository = post_mortem_repository
        self._event_publisher = event_publisher

        # Sub-services
        self._evaluator = AgentEvaluator()
        self._trade_analyzer = TradeAnalyzer(llm_client)
        self._dataset_builder = DatasetBuilder(dataset_repository, settings.learning_dataset_export_path)
        self._metrics_engine = MetricsEngine(agent_score_repository, event_publisher)

    @handle(PositionClosed)
    async def on_position_closed(self, event: PositionClosed) -> None:
        """Spawn background task to evaluate closed trade, perform post-mortem, and update rolling scores."""
        import asyncio

        logger.info(
            "learning_coordinator_spawning_background_analysis",
            position_id=str(event.position_id),
            correlation_id=str(event.correlation_id),
        )
        asyncio.create_task(self._process_post_trade_analysis(event))

    async def _process_post_trade_analysis(self, event: PositionClosed) -> None:
        """Evaluate closed trade, perform post-mortem, and update rolling scores in background."""
        correlation_id = event.correlation_id
        position_id = event.position_id

        try:
            # 1. Fetch closed position
            position = await self._position_repository.get(position_id)
            if not position:
                logger.warning("learning_coordinator_position_not_found", position_id=str(position_id))
                return

            # 2. Fetch original recommendation and research report
            recommendation = await self._recommendation_repository.get(correlation_id)
            research_report = await self._research_repository.get(correlation_id)

            # 3. Perform rule-based evaluation (existing logic)
            outcome, research_score, decision_score, execution_score, agent_scores_list = (
                self._evaluator.evaluate(position, recommendation, research_report)
            )

            # 4. Generate lessons learned
            lessons = []
            if outcome == "WIN":
                lessons.append("Strategy setup succeeded. Profit target reached or trailed successfully.")
            elif outcome == "LOSS":
                lessons.append("Position hit stop loss. Re-evaluate support/resistance levels and market regime.")
            else:
                lessons.append("Trade exited at breakeven. Capital preserved.")

            if position.exit_reason == "TIME_BASED_EXIT":
                lessons.append("Trade exited due to end-of-day time limit (15:20 IST) to avoid decay.")

            bias = getattr(research_report, "overall_bias", "UNKNOWN")
            lessons.append(f"Research Bias was {bias}. Option type was {position.option_type}.")

            # 5. Save TradeAnalysis
            analysis = TradeAnalysis(
                position_id=position_id,
                correlation_id=correlation_id,
                outcome=outcome,
                research_quality_score=research_score,
                decision_quality_score=decision_score,
                execution_quality_score=execution_score,
                agent_scores=[AgentScore(**s.model_dump()) for s in agent_scores_list],
                lessons_learned=lessons,
            )
            await self._learning_repository.save(analysis)

            # 6. Run LLM Post-Mortem Analysis
            post_mortem = await self._trade_analyzer.analyze(position, recommendation, research_report)
            await self._post_mortem_repository.save(post_mortem)

            # 7. Generate local dataset training entry
            dataset_entry = await self._dataset_builder.build_entry(
                position, recommendation, research_report, post_mortem
            )

            # 8. Compute and update rolling performance metrics
            recent_analyses = await self._learning_repository.get_recent(limit=100)
            await self._metrics_engine.update_all_agent_scores(recent_analyses)

            # 9. Publish completion events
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

            # Get total record count for DatasetUpdated
            total_records = await self._dataset_builder._dataset_repository.get_count("post_mortem")
            dataset_event = DatasetUpdated(
                correlation_id=correlation_id,
                dataset_name="post_mortem",
                records_added=1,
                total_records=total_records,
                last_updated=datetime.now(UTC).isoformat(),
            )
            await self._event_publisher.publish(dataset_event)

            logger.info(
                "learning_coordinator_completed",
                position_id=str(position_id),
                outcome=outcome,
                post_mortem_reasons=post_mortem.failure_reasons,
            )

        except Exception as exc:
            logger.exception("learning_coordinator_background_failed", position_id=str(position_id), error=str(exc))
