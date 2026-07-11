"""AI Orchestrator / Research Coordinator."""

import asyncio
from datetime import datetime, UTC
import time
from typing import Any, Dict, List, Optional
from uuid import uuid4, UUID
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.shared.interfaces.llm_client import LLMClient

from backend.app.modules.research.domain.entities import ResearchReport, Evidence, EvidenceGraph
from backend.app.modules.research.domain.enums import ResearchStatus, AgentImportance
from backend.app.modules.research.domain.exceptions import ResearchException
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.research.orchestrator.opportunity_analyzer import OpportunityAnalyzer
from backend.app.modules.research.orchestrator.agent_selection_engine import AgentSelectionEngine
from backend.app.modules.research.scheduler.task_scheduler import AITaskScheduler
from backend.app.modules.research.scheduler.execution_manager import AgentExecutionManager
from backend.app.modules.research.context.context_builder import ContextBuilder
from backend.app.modules.research.aggregator.evidence_aggregator import EvidenceAggregator
from backend.app.modules.research.conflict.conflict_resolution import ConflictResolutionEngine
from backend.app.modules.research.validator.research_validator import ResearchValidator
from backend.app.modules.research.report.report_builder import ResearchReportBuilder
from backend.app.modules.research.events.research_publisher import ResearchPublisher
from backend.app.modules.research.health.health_service import ResearchHealthService
from backend.app.modules.research.cache.research_cache import ResearchCache

from backend.app.shared.events.opportunity import OpportunityCreated
from backend.app.shared.events.market import SnapshotCreated

logger = structlog.get_logger(__name__)


class AIOrchestrator(EventSubscriber):
    """Coordinates the research process across multiple specialized AI agents, resolving conflicts and compiling reports."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        research_repository: ResearchRepository,
        event_publisher: EventPublisher,
        redis_manager: RedisManager,
        llm_client: LLMClient,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="research",
        )
        self._repository = research_repository
        
        # Engines, Managers, Builders
        self._analyzer = OpportunityAnalyzer()
        self._selection_engine = AgentSelectionEngine()
        self._scheduler = AITaskScheduler()
        self._execution_manager = AgentExecutionManager(llm_client)
        self._context_builder = ContextBuilder()
        self._aggregator = EvidenceAggregator()
        self._conflict_engine = ConflictResolutionEngine()
        self._validator = ResearchValidator()
        self._report_builder = ResearchReportBuilder()

        # Cache, Publisher, Health
        self._cache = ResearchCache(redis_manager)
        self._publisher = ResearchPublisher(event_publisher)
        self.health = ResearchHealthService()

    async def execute_research(
        self,
        opportunity_id: UUID,
        instrument: str,
        option: str,
        strategy: str,
        market_regime: str,
        score: float,
        market_snapshot: Dict[str, Any],
    ) -> ResearchReport:
        """Orchestrate the multi-agent research analysis workflow for an opportunity."""
        start_time = time.perf_counter()
        session_id = uuid4()

        try:
            logger.info("executing_multi_agent_research", opportunity_id=opportunity_id, strategy=strategy)
            
            # 1. Create Session
            await self._repository.save_session(session_id, opportunity_id, ResearchStatus.ANALYZING)
            await self._cache.set_session_status(session_id, ResearchStatus.ANALYZING.value)

            # 2. Analyze Strategy Profile
            profile = self._analyzer.analyze_opportunity(strategy, market_regime, score)
            required_domains = profile["required_domains"]
            time_budget = profile["time_budget_seconds"]

            # 3. Retrieve Historical Agent Statistics
            agent_stats = await self._repository.get_agent_stats()

            # 4. Route and Select Optimal Agents
            await self._repository.update_session_status(session_id, ResearchStatus.ROUTING)
            await self._cache.set_session_status(session_id, ResearchStatus.ROUTING.value)
            
            selected_agent_names = self._selection_engine.select_agents(strategy, required_domains, agent_stats)
            selected_agents = []
            for name in selected_agent_names:
                agent = self._execution_manager.get_agent(name)
                if agent:
                    selected_agents.append(agent)

            await self._publisher.publish_started(session_id, opportunity_id, selected_agent_names)

            # 5. Compile Unified Research Context
            context = self._context_builder.build_context(
                instrument=instrument,
                option=option,
                strategy=strategy,
                market_regime=market_regime,
                market_snapshot=market_snapshot,
            )

            # 6. Schedule and Asynchronously Execute Agents
            await self._repository.update_session_status(session_id, ResearchStatus.AGENTS_EXECUTING)
            await self._cache.set_session_status(session_id, ResearchStatus.AGENTS_EXECUTING.value)

            for agent in selected_agents:
                await self._publisher.publish_agent_started(session_id, agent.name)

            agent_start_time = time.perf_counter()
            evidence_list = await self._scheduler.execute_workflow(
                agents=selected_agents,
                context=context,
                timeout_seconds=time_budget,
            )
            agent_duration_ms = (time.perf_counter() - agent_start_time) * 1000.0
            
            # Record individual health latencies
            for ev in evidence_list:
                self.health.record_agent_completion(agent_duration_ms / len(selected_agents), True)
                await self._publisher.publish_agent_completed(session_id, ev.agent, ev.finding, ev.confidence)
                await self._publisher.publish_evidence_created(session_id, ev)
                # Save individual evidence in DB
                await self._repository.save_evidence(session_id, ev)

            # 7. Build Evidence Graph
            graph = self._aggregator.aggregate_evidence(evidence_list)
            await self._publisher.publish_graph_completed(session_id, graph)
            await self._repository.save_graph(session_id, graph)

            # 8. Resolve Contradictions & Conflict Audit
            await self._repository.update_session_status(session_id, ResearchStatus.CONFLICT_RESOLVING)
            await self._cache.set_session_status(session_id, ResearchStatus.CONFLICT_RESOLVING.value)

            resolution = self._conflict_engine.resolve_conflicts(
                evidence_list=evidence_list,
                graph=graph,
                agent_stats=agent_stats,
                required_agents=selected_agent_names,
            )

            # 9. Build and Validate Report
            await self._repository.update_session_status(session_id, ResearchStatus.REPORT_BUILDING)
            await self._cache.set_session_status(session_id, ResearchStatus.REPORT_BUILDING.value)

            report = self._report_builder.build_report(
                opportunity_id=opportunity_id,
                selected_agents=selected_agent_names,
                graph=graph,
                supporting_evidence=evidence_list,
                resolution_results=resolution,
            )

            # Validate structural and non-prescriptive rules
            self._validator.validate_report_payload(report.model_dump(), selected_agent_names)

            # 10. Persist Report & Update Session Completion
            await self._repository.save_report(report)
            await self._repository.update_session_status(session_id, ResearchStatus.COMPLETED)
            await self._cache.set_session_status(session_id, ResearchStatus.COMPLETED.value)

            # Cache agent health stats
            await self._cache.cache_agent_health(self._execution_manager.get_health_stats())

            # 11. Publish completed events downstream
            await self._publisher.publish_research_completed(
                symbol=instrument,
                analyses_completed=selected_agent_names,
                overall_signal="Neutral Consensus" if len(evidence_list) == 0 else evidence_list[0].finding,
                overall_confidence=report.overall_research_confidence,
            )

            duration_ms = (time.perf_counter() - start_time) * 1000.0
            self.health.record_session_duration(duration_ms)

            return report

        except Exception as exc:
            await self._repository.update_session_status(session_id, ResearchStatus.FAILED)
            await self._cache.set_session_status(session_id, ResearchStatus.FAILED.value)
            logger.exception("research_orchestration_failed", opportunity_id=opportunity_id, error=str(exc))
            raise ResearchException(f"Multi-agent research coordination workflow failed: {exc}") from exc

    # ── Event Subscribers ─────────────────────────────────────────────────────

    @handle(OpportunityCreated)
    async def on_opportunity_created(self, event: OpportunityCreated) -> None:
        """Trigger multi-agent research workflow automatically on new opportunities."""
        logger.info("research_orchestrator_on_opportunity_created", opportunity_id=event.opportunity_id)
        
        # Prepare context snapshot
        market_snapshot = {
            "LTP": 100.0,
            "VWAP": 99.5,
            "RSI_14": 55.0,
            "ADX": 36.0,
            "Volume": 1000.0,
            "PCR": 1.2,
        }

        await self.execute_research(
            opportunity_id=UUID(event.opportunity_id),
            instrument=event.instrument,
            option=event.option,
            strategy=event.strategy,
            market_regime=event.market_regime,
            score=event.score,
            market_snapshot=market_snapshot,
        )

    @handle(SnapshotCreated)
    async def on_snapshot_created(self, event: SnapshotCreated) -> None:
        """Trigger research if required by snapshot update context."""
        logger.info("research_orchestrator_on_snapshot_created", symbol=event.symbol)
        # Simply logs context; does not trigger research directly unless an opportunity exists
        pass
