"""AI Governor orchestrator service."""

import json
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import SystemState
from backend.app.core.services.engine_control import EngineControlService
from backend.app.modules.ai_governor.domain.context import WorkflowContext
from backend.app.modules.ai_governor.domain.enums import AIOperationalState
from backend.app.modules.decision.repositories.recommendation_repository import (
    RecommendationRepository,
)
from backend.app.modules.market_data.repositories.candle_repository import CandleRepository
from backend.app.modules.market_regime.repositories.regime_repository import RegimeRepository
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.shared.events.decision import DecisionCompleted
from backend.app.shared.events.research import ResearchCompleted, ResearchRequested
from backend.app.shared.events.strategy import SignalDetected

logger = structlog.get_logger(__name__)


class Governor(EventSubscriber):
    """Orchestrates trade workflows, drives the state machine, and stores execution context."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        redis_manager: RedisManager,
        state_machine: StateMachine,
        research_repository: ResearchRepository,
        recommendation_repository: RecommendationRepository,
        regime_repository: RegimeRepository,
        event_publisher: EventPublisher,
        engine_control_service: EngineControlService | None = None,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="ai_governor",
        )
        self._redis_manager = redis_manager
        self._state_machine = state_machine
        self._research_repository = research_repository
        self._recommendation_repository = recommendation_repository
        self._regime_repository = regime_repository
        self._event_publisher = event_publisher
        self._engine_control_service = engine_control_service

        # Active workflows dictionary: workflow_id -> WorkflowContext
        self._active_workflows: dict[UUID, WorkflowContext] = {}

    def get_active_workflow(self) -> WorkflowContext | None:
        """Return the latest active workflow context."""
        if not self._active_workflows:
            return None
        sorted_contexts = sorted(
            self._active_workflows.values(),
            key=lambda c: c.created_at,
            reverse=True,
        )
        return sorted_contexts[0]

    def get_workflow(self, workflow_id: UUID) -> WorkflowContext | None:
        """Return the workflow context for a specific ID."""
        return self._active_workflows.get(workflow_id)

    @handle(SignalDetected)
    async def on_signal_detected(self, event: SignalDetected) -> None:
        """Create active workflow, load indicators/regime, drive state transitions, and request research."""
        if self._engine_control_service and not await self._engine_control_service.can_scan_new_trades():
            logger.info(
                "new_trades_paused_ignoring_signal",
                symbol=event.symbol,
                is_market_hours=self._engine_control_service.is_indian_market_hours(),
            )
            return

        workflow_id = uuid4()

        correlation_id = event.correlation_id
        symbol = event.symbol
        timeframe = event.timeframe

        logger.info(
            "signal_detected_received_by_governor",
            symbol=symbol,
            timeframe=timeframe,
            correlation_id=str(correlation_id),
            workflow_id=str(workflow_id),
        )

        try:
            # 1. Fetch indicators from Redis
            indicators: dict[str, Any] = {}
            redis_client = self._redis_manager.client
            for name in ["EMA_9", "EMA_20", "EMA_50", "RSI", "MACD", "ATR"]:
                key = f"indicator:{symbol.upper()}:{timeframe.upper()}:{name}"
                cached = await redis_client.get(key)
                if cached:
                    try:
                        indicators[name] = json.loads(cached)
                    except Exception:
                        pass

            # Fetch regime
            regime_val = ""
            reg_record = await self._regime_repository.get_latest(symbol, timeframe)
            if reg_record:
                regime_val = reg_record.regime

            # 2. Build context
            context = WorkflowContext(
                workflow_id=workflow_id,
                correlation_id=correlation_id,
                ai_state=AIOperationalState.ANALYZING,
                market_snapshot={
                    "symbol": symbol,
                    "ltp": event.ltp,
                    "timestamp": event.timestamp,
                },
                indicators=indicators,
                regime=regime_val,
            )
            self._active_workflows[workflow_id] = context

            # 3. Transition system state machine
            await self._state_machine.initialize(workflow_id)
            self._state_machine.set_correlation_id(correlation_id)
            await self._state_machine.transition_to(SystemState.PRE_MARKET, "PreMarketStart", "governor")
            await self._state_machine.transition_to(SystemState.MARKET_ANALYSIS, "MarketAnalysisStart", "governor")
            await self._state_machine.transition_to(SystemState.SIGNAL_CANDIDATE, "SignalDetected", "governor")

            # 4. Update operational state
            context.ai_state = AIOperationalState.WAITING_FOR_RESEARCH

            # 5. Request Research Department
            req_event = ResearchRequested(
                correlation_id=correlation_id,
                symbol=symbol,
                timeframe=timeframe,
            )
            await self._event_publisher.publish(req_event)

            logger.info(
                "research_requested_by_governor",
                workflow_id=str(workflow_id),
                correlation_id=str(correlation_id),
            )

        except Exception as exc:
            logger.error("governor_on_signal_detected_failed", correlation_id=str(correlation_id), error=str(exc))
            raise

    @handle(ResearchCompleted)
    async def on_research_completed(self, event: ResearchCompleted) -> None:
        """Attach research report to context and transition the state machine."""
        correlation_id = event.correlation_id

        # Find matching context
        context = None
        for ctx in self._active_workflows.values():
            if ctx.correlation_id == correlation_id:
                context = ctx
                break

        if not context:
            logger.warn("research_completed_context_not_found", correlation_id=str(correlation_id))
            return

        logger.info(
            "research_completed_received_by_governor",
            workflow_id=str(context.workflow_id),
            correlation_id=str(correlation_id),
        )

        try:
            # Fetch report
            report = await self._research_repository.get(correlation_id)
            if not report:
                logger.warn("governor_failed_to_fetch_report", correlation_id=str(correlation_id))
                return

            context.research_report = report
            context.ai_state = AIOperationalState.DECISION_READY

            # Transition system state machine
            self._state_machine.set_correlation_id(correlation_id)
            # Make sure we use the correct workflow ID on the state machine
            # We can re-init state machine correlation but workflow ID is already set during initialize
            await self._state_machine.transition_to(SystemState.RESEARCH_COMPLETE, "ResearchCompleted", "governor")

        except Exception as exc:
            logger.error("governor_on_research_completed_failed", correlation_id=str(correlation_id), error=str(exc))
            raise

    @handle(DecisionCompleted)
    async def on_decision_completed(self, event: DecisionCompleted) -> None:
        """Attach recommendation to context and transition the state machine to wait for approval."""
        correlation_id = event.correlation_id

        # Find matching context
        context = None
        for ctx in self._active_workflows.values():
            if ctx.correlation_id == correlation_id:
                context = ctx
                break

        if not context:
            logger.warn("decision_completed_context_not_found", correlation_id=str(correlation_id))
            return

        logger.info(
            "decision_completed_received_by_governor",
            workflow_id=str(context.workflow_id),
            correlation_id=str(correlation_id),
        )

        try:
            # Fetch recommendation
            recommendation = await self._recommendation_repository.get(correlation_id)
            if not recommendation:
                logger.warn("governor_failed_to_fetch_recommendation", correlation_id=str(correlation_id))
                return

            context.recommendation = recommendation
            context.ai_state = AIOperationalState.WAITING_FOR_APPROVAL

            # Transition system state machine
            self._state_machine.set_correlation_id(correlation_id)
            await self._state_machine.transition_to(SystemState.DECISION_PENDING, "DecisionCompleted", "governor")

        except Exception as exc:
            logger.error("governor_on_decision_completed_failed", correlation_id=str(correlation_id), error=str(exc))
            raise
