"""Debate Coordinator."""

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

from backend.app.modules.debate_engine.domain.entities import (
    DebateReport, BullCase, BearCase, RiskCase, CounterEvidence, DebateConsensus
)
from backend.app.modules.debate_engine.domain.enums import DebateStatus, DebateOutcome
from backend.app.modules.debate_engine.domain.exceptions import DebateException
from backend.app.modules.debate_engine.repositories.debate_repository import DebateRepository
from backend.app.modules.debate_engine.agents.agents import BullCaseAgent, BearCaseAgent, RiskCaseAgent
from backend.app.modules.debate_engine.evidence.counter_evidence_engine import CounterEvidenceEngine
from backend.app.modules.debate_engine.consensus.consensus_engine import ConsensusEngine
from backend.app.modules.debate_engine.validators.debate_validator import DebateValidator
from backend.app.modules.debate_engine.validators.report_builder import DebateReportBuilder
from backend.app.modules.debate_engine.events.debate_publisher import DebatePublisher
from backend.app.modules.debate_engine.health.health_service import HealthService
from backend.app.modules.debate_engine.cache.debate_cache import DebateCache

from backend.app.shared.events.research import ResearchCompleted

logger = structlog.get_logger(__name__)


class DebateCoordinator(EventSubscriber):
    """Coordinates adversarial debate review loops on quantitative research inputs before downstream decisions."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        debate_repository: DebateRepository,
        event_publisher: EventPublisher,
        redis_manager: RedisManager,
        llm_client: LLMClient,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="debate_engine",
        )
        self._repository = debate_repository
        
        # Stance Agents with load-balanced provider starting offsets
        bull_client = llm_client.get_scoped_client("Bull Case Agent", offset=0) if hasattr(llm_client, "get_scoped_client") else llm_client
        bear_client = llm_client.get_scoped_client("Bear Case Agent", offset=1) if hasattr(llm_client, "get_scoped_client") else llm_client
        risk_client = llm_client.get_scoped_client("Risk Case Agent", offset=2) if hasattr(llm_client, "get_scoped_client") else llm_client

        self._bull_agent = BullCaseAgent(bull_client)
        self._bear_agent = BearCaseAgent(bear_client)
        self._risk_agent = RiskCaseAgent(risk_client)

        # Engines & Validators
        self._counter_evidence_engine = CounterEvidenceEngine()
        self._consensus_engine = ConsensusEngine()
        self._validator = DebateValidator()
        self._report_builder = DebateReportBuilder()

        # Cache, Publisher, Health
        self._cache = DebateCache(redis_manager)
        self._publisher = DebatePublisher(event_publisher)
        self.health = HealthService()

    async def execute_debate(
        self,
        opportunity_id: UUID,
        research_report: Dict[str, Any],
        evidence_graph: Dict[str, Any],
        market_snapshot: Dict[str, Any],
        market_regime: str,
        strategy: str,
        opportunity: Dict[str, Any],
        historical_setups: List[Dict[str, Any]] = None,
    ) -> DebateReport:
        """Adversarially challenge the Research Report using concurrent debate agents and resolve consensus."""
        start_time = time.perf_counter()
        session_id = uuid4()

        try:
            logger.info("executing_debate_evaluation", opportunity_id=opportunity_id, strategy=strategy)
            self.health.record_debate_started()

            # Compile context dictionary
            inputs = {
                "research_report": research_report,
                "evidence_graph": evidence_graph,
                "market_snapshot": market_snapshot,
                "market_regime": market_regime,
                "strategy": strategy,
                "opportunity": opportunity,
                "historical_setups": historical_setups or [],
            }

            # 1. Validate Inputs
            self._validator.validate_debate_inputs(inputs)

            # 2. Save Session Status (DEBATING)
            await self._repository.save_session(session_id, opportunity_id, DebateStatus.DEBATING)
            await self._cache.set_session_status(session_id, DebateStatus.DEBATING.value)
            await self._publisher.publish_started(session_id, opportunity_id)

            # 3. Concurrent Debate Stance Analysis
            agent_start_time = time.perf_counter()
            bull_task = self._bull_agent.build_bull_case(inputs)
            bear_task = self._bear_agent.build_bear_case(inputs)
            risk_task = self._risk_agent.build_risk_case(inputs)

            bull_case, bear_case, risk_case = await asyncio.gather(bull_task, bear_task, risk_task)
            agent_duration_ms = (time.perf_counter() - agent_start_time) * 1000.0

            # Record agent performance latency
            self.health.record_agent_time(agent_duration_ms / 3.0)

            # 4. Save and Publish Stance Completes
            await self._repository.save_bull_case(session_id, bull_case)
            await self._publisher.publish_bull_case_completed(session_id, bull_case.confidence)

            await self._repository.save_bear_case(session_id, bear_case)
            await self._publisher.publish_bear_case_completed(session_id, bear_case.confidence)

            await self._repository.save_risk_case(session_id, risk_case)
            await self._publisher.publish_risk_case_completed(session_id, risk_case.confidence)

            # 5. Extract Counter Evidence
            supporting_list = research_report.get("supporting_evidence", [])
            counter_evidence = self._counter_evidence_engine.compile_counter_evidence(
                supporting_list, evidence_graph
            )

            # 6. Consensus Building
            await self._repository.update_session_status(session_id, DebateStatus.CONSENSUS_BUILDING)
            await self._cache.set_session_status(session_id, DebateStatus.CONSENSUS_BUILDING.value)

            consensus = self._consensus_engine.evaluate_consensus(
                bull=bull_case,
                bear=bear_case,
                risk=risk_case,
                counter_evidence=counter_evidence,
            )

            # 7. Compile Report & Validate Stance Integrity
            report = self._report_builder.build_report(
                bull_case=bull_case,
                bear_case=bear_case,
                risk_case=risk_case,
                counter_evidence=counter_evidence,
                consensus=consensus,
            )

            self._validator.validate_debate_cases(bull_case, bear_case, risk_case)

            # 8. Database Persistence & Redis Caching
            await self._repository.save_debate_report(opportunity_id, report)
            await self._repository.update_session_status(session_id, DebateStatus.COMPLETED)
            await self._cache.set_session_status(session_id, DebateStatus.COMPLETED.value)

            # Cache debate summary
            summary = {
                "opportunity_id": str(opportunity_id),
                "outcome": consensus.debate_outcome.value,
                "strength": consensus.debate_strength,
                "contradictions": consensus.contradictions,
                "remaining_uncertainty": consensus.remaining_uncertainty,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            await self._cache.cache_summary(opportunity_id, summary)

            # 9. Publish Completed Event
            await self._publisher.publish_debate_completed(
                session_id=session_id,
                opportunity_id=opportunity_id,
                outcome=consensus.debate_outcome.value,
                strength=consensus.debate_strength,
            )

            duration_ms = (time.perf_counter() - start_time) * 1000.0
            self.health.record_debate_completion(duration_ms, consensus.debate_outcome.value)

            return report

        except Exception as exc:
            await self._repository.update_session_status(session_id, DebateStatus.FAILED)
            await self._cache.set_session_status(session_id, DebateStatus.FAILED.value)
            logger.exception("debate_coordination_failed", opportunity_id=opportunity_id, error=str(exc))
            raise DebateException(f"Debate coordination loop failed: {exc}") from exc

    # ── Event Subscriber ──────────────────────────────────────────────────────

    @handle(ResearchCompleted)
    async def on_research_completed(self, event: ResearchCompleted) -> None:
        """Trigger debate critical examination loop automatically on completed research reports."""
        logger.info("debate_coordinator_on_research_completed", symbol=event.symbol)
        
        # We fetch or mock mock opportunity ID for matching session trigger
        opportunity_id = uuid4()
        research_report = {
            "summary": "Mock research findings.",
            "supporting_evidence": [{"agent": "Trend AI", "finding": "Bullish", "reasoning": "Higher high indicators"}],
        }
        evidence_graph = {
            "nodes": [{"id": "Trend AI", "finding": "Bullish", "confidence": 90.0}],
            "edges": [],
        }
        market_snapshot = {"LTP": 24000.0, "VWAP": 23990.0, "PCR": 1.2}
        opportunity = {"instrument": event.symbol, "strategy": "VWAP Bounce"}

        await self.execute_debate(
            opportunity_id=opportunity_id,
            research_report=research_report,
            evidence_graph=evidence_graph,
            market_snapshot=market_snapshot,
            market_regime="TRENDING_BULLISH",
            strategy="VWAP Bounce",
            opportunity=opportunity,
        )
