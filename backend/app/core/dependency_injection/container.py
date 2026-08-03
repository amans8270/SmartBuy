"""Dependency injection container."""

from datetime import UTC, datetime

from fastapi import Request

from backend.app.core.config.loader import ConfigurationLoader
from backend.app.core.config.settings import Settings
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.events.event_bus import EventBus
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import (
    DeadLetterQueueRepository,
    EventStoreRepository,
)
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.services.engine_control import EngineControlService
from backend.app.core.services.health import HealthService
from backend.app.core.services.status import StatusService
from backend.app.core.services.version import VersionService
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.recovery import StateRecoveryService
from backend.app.core.state_machine.repository import StateRepository
from backend.app.core.state_machine.transitions import StateTransitionMatrix
from backend.app.modules.constitution.services.audit_service import ConstitutionAuditService
from backend.app.modules.constitution.services.constitution_engine import ConstitutionEngine
from backend.app.modules.constitution.services.validators import (
    ExecutionRulesValidator,
    PositionRulesValidator,
    RiskRulesValidator,
    SystemRulesValidator,
    TradingRulesValidator,
    WorkflowRulesValidator,
)


# Imports for the new engines
from backend.app.modules.market_data.repositories import (
    CandleRepository,
    OptionChainRepository,
    TickRepository,
)
from backend.app.modules.market_data.services import (
    CandleBuilder,
    MarketDataService,
    MarketSessionService,
    OptionChainProcessor,
    TickProcessor,
)
from backend.app.modules.market_data.integrations.mock_feed import MockMarketFeed
from backend.app.modules.indicator_engine.services import IndicatorEngineService
from backend.app.modules.market_regime.repositories import RegimeRepository
from backend.app.modules.market_regime.services import RegimeDetector, RegimeCoordinator



# AI Organization Foundation imports
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.research.services.department import ResearchDepartment
from backend.app.modules.decision.repositories.recommendation_repository import (
    RecommendationRepository,
)
from backend.app.modules.decision.services.department import DecisionDepartment
from backend.app.modules.decision.services.prompt_registry import PromptRegistry
from backend.app.modules.decision.services.decision_coordinator import DecisionCoordinator
from backend.app.modules.ai_governor.services.governor import Governor

# Phase 6: Risk, Broker, Execution imports
from backend.app.modules.risk.repositories.risk_repository import RiskRepository
from backend.app.modules.risk.services.department import RiskDepartment
from backend.app.modules.broker.connections.mock_broker import MockBrokerConnection
from backend.app.modules.broker.domain.order_repository import OrderRepository
# Execution Engine imports
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.cache.execution_cache import ExecutionCache
from backend.app.modules.execution.services.execution_publisher import ExecutionPublisher
from backend.app.modules.execution.services.order_audit_service import OrderAuditService
from backend.app.modules.execution.services.workflow_lock_manager import WorkflowLockManager as ExecutionLockManager
from backend.app.modules.execution.validators.order_validator import OrderValidator
from backend.app.modules.execution.order_manager.manager import OrderManager
from backend.app.modules.execution.services.execution_queue import ExecutionQueue
from backend.app.modules.execution.execution_manager.manager import ExecutionManager
from backend.app.modules.execution.synchronization.sync_service import BrokerSynchronizationService
from backend.app.modules.execution.health.health_service import HealthService as ExecutionHealthService
from backend.app.modules.execution.services.replay_processor import ReplayProcessor as ExecutionReplayProcessor
from backend.app.modules.execution.services.execution_coordinator import ExecutionCoordinator

# Phase 7: Position imports
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.modules.position.websocket.position_ws import position_ws_manager
from backend.app.modules.position.cache.position_cache import PositionCache
from backend.app.modules.position.services.position_manager import PositionManager, PositionCoordinator as PMEPositionCoordinator
from backend.app.modules.position.services.replay_processor import ReplayProcessor as PositionReplayProcessor
from backend.app.modules.position.health.health_service import HealthService as PositionHealthService

# Phase 8: Learning, Analytics, Journal imports
from backend.app.modules.learning.repositories.learning_repository import LearningRepository
from backend.app.modules.learning.services.department import LearningDepartment
from backend.app.modules.analytics.repositories.analytics_repository import AnalyticsRepository
from backend.app.modules.analytics.services.analytics_service import AnalyticsService
from backend.app.modules.trade_journal.repositories.journal_repository import JournalRepository
from backend.app.modules.trade_journal.services.journal_service import JournalService
from backend.app.modules.ai.risk.engines.trade_memory import TradeMemory
from backend.app.modules.ai.risk.coordinator import AICoordinator
from backend.app.modules.ai.mentor.coordinator import MentorCoordinator
from backend.app.shared.department_registry import DepartmentRegistry

# AI Position Overlay imports
from backend.app.modules.ai.position.repositories.exit_recommendation_repository import ExitRecommendationRepository
from backend.app.modules.ai.position.services.exit_engine import ExitEngine
from backend.app.modules.ai.position.services.position_coordinator import PositionCoordinator

# Enhanced Learning imports
from backend.app.modules.learning.repositories.agent_score_repository import AgentScoreRepository
from backend.app.modules.learning.repositories.dataset_repository import DatasetRepository
from backend.app.modules.learning.repositories.post_mortem_repository import PostMortemRepository
from backend.app.modules.learning.services.learning_coordinator import LearningCoordinator

# Phase 9: Paper Trading & Replay imports
from backend.app.modules.paper_trading.repositories.paper_repository import PaperRepository
from backend.app.modules.paper_trading.services.paper_account_manager import PaperAccountManager
from backend.app.modules.replay.repositories.replay_repository import ReplayRepository
from backend.app.modules.replay.services.replay_service import ReplayService

# Phase 10: Mentor AI & Settings imports
from backend.app.modules.mentor_ai.repositories.mentor_repository import MentorRepository
from backend.app.modules.mentor_ai.services.mentor_service import MentorService
from backend.app.modules.settings.repositories.settings_repository import SettingsRepository
from backend.app.modules.settings.services.settings_service import SettingsService

# Phase 11: Strategy Engine imports
from backend.app.modules.strategy_engine.repositories.strategy_repository import StrategyRepository
from backend.app.modules.strategy_engine.services.engine import StrategyEngine

# Phase 11.5: Trade Opportunity Engine imports
from backend.app.modules.trade_opportunity.repositories.opportunity_repository import OpportunityRepository
from backend.app.modules.trade_opportunity.services.opportunity_coordinator import OpportunityCoordinator

# Phase 11.75: AI Orchestrator & Research Department imports
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.modules.research.services.research_coordinator import AIOrchestrator

# Phase 11.85: AI Debate Engine imports
from backend.app.modules.debate_engine.repositories.debate_repository import DebateRepository
from backend.app.modules.debate_engine.services.debate_coordinator import DebateCoordinator

# Phase 11.95: Decision Department imports
from backend.app.modules.decision.repositories.decision_repository import DecisionRepository
from backend.app.modules.decision.services.decision_coordinator import DecisionCoordinator





# Phase 12: Notification Module imports
from backend.app.modules.notification.repositories.notification_repository import NotificationRepository
from backend.app.modules.notification.services.notification_service import NotificationService
from backend.app.modules.notification.services.ws_manager import ConnectionManager

# Trading Approval Workflow Engine imports
from backend.app.modules.approval.repositories.approval_repository import ApprovalRepository
from backend.app.modules.approval.cache.approval_cache import ApprovalCache
from backend.app.modules.approval.services.approval_publisher import ApprovalPublisher
from backend.app.modules.approval.services.approval_audit_service import ApprovalAuditService
from backend.app.modules.approval.services.workflow_lock_manager import WorkflowLockManager
from backend.app.modules.approval.validators.approval_validator import ApprovalValidator as CoreApprovalValidator
from backend.app.modules.approval.workflow.trade_card_builder import TradeCardBuilder
from backend.app.modules.approval.services.approval_session_manager import ApprovalSessionManager
from backend.app.modules.approval.services.approval_timeout_service import ApprovalTimeoutService
from backend.app.modules.approval.services.replay_processor import ReplayProcessor
from backend.app.modules.approval.services.health_service import ApprovalHealthService
from backend.app.modules.approval.services.approval_coordinator import ApprovalCoordinator
from backend.app.modules.approval.services.ws_broadcaster import approval_ws_manager

# Trade Review Workspace & Approval Center imports
from backend.app.modules.trade_review.repositories.review_repository import ReviewRepository
from backend.app.modules.trade_review.cache.review_cache import ReviewCache
from backend.app.modules.trade_review.services.workspace_publisher import WorkspacePublisher
from backend.app.modules.trade_review.audit.audit_service import AuditService
from backend.app.modules.trade_review.services.workflow_lock_manager import WorkflowLockManager as ReviewLockManager
from backend.app.modules.trade_review.validators.approval_validator import ApprovalValidator as ReviewApprovalValidator
from backend.app.modules.trade_review.workspace.renderers import RecommendationRenderer, EvidenceRenderer
from backend.app.modules.trade_review.workspace.workspace_builder import WorkspaceBuilder
from backend.app.modules.trade_review.services.historical_comparison_service import HistoricalComparisonService
from backend.app.modules.trade_review.services.review_session_manager import ReviewSessionManager
from backend.app.modules.trade_review.services.trader_action_service import TraderActionService
from backend.app.modules.trade_review.services.approval_timeout_service import ApprovalTimeoutService as ReviewTimeoutService
from backend.app.modules.trade_review.services.replay_processor import ReplayProcessor as ReviewReplayProcessor
from backend.app.modules.trade_review.health.health_service import HealthService as ReviewHealthService
from backend.app.modules.trade_review.services.trade_review_coordinator import TradeReviewCoordinator




class Container:
    """Application-level dependency injection container."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.started_at = datetime.now(UTC)
        self.configuration_loader = ConfigurationLoader(settings)
        self.database_manager = DatabaseManager(settings)
        self.redis_manager = RedisManager(settings)
        self.rabbitmq_manager = RabbitMQManager(settings)
        self.event_store_repository = EventStoreRepository(self.database_manager)
        self.dead_letter_queue_repository = DeadLetterQueueRepository(self.database_manager)
        self.event_publisher = EventPublisher(
            event_store_repository=self.event_store_repository,
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
        )
        self.event_bus = EventBus(
            publisher=self.event_publisher,
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
        )
        # Wire LLM Client (Google Gemini primary, Groq 1st fallback, Vercel AI Gateway 2nd fallback)
        def _on_llm_failover(
            scope_name: str,
            failed_provider: str,
            failed_model: str,
            error_reason: str,
            new_provider: str,
            new_model: str,
        ) -> None:
            import asyncio
            from backend.app.shared.events.llm import LLMFailoverOccurred

            event = LLMFailoverOccurred(
                scope_name=scope_name,
                failed_provider=failed_provider,
                failed_model=failed_model,
                error_reason=error_reason,
                new_provider=new_provider,
                new_model=new_model,
            )
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self.event_publisher.publish(event))
            except Exception:
                pass

        if settings.llm_gemini_api_key or settings.llm_groq_api_key or settings.llm_vercel_api_key:
            from backend.app.shared.interfaces.llm_client import MultiProviderLLMClient
            self.llm_client = MultiProviderLLMClient(
                gemini_api_key=settings.llm_gemini_api_key,
                gemini_model=settings.llm_gemini_model,
                groq_api_key=settings.llm_groq_api_key,
                groq_model=settings.llm_groq_model,
                vercel_api_key=settings.llm_vercel_api_key,
                vercel_model=settings.llm_vercel_model,
                vercel_base_url=settings.llm_vercel_base_url,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_tokens,
                on_failover=_on_llm_failover,
            )
        else:
            from backend.app.shared.interfaces.llm_client import MockLLMClient
            self.llm_client = MockLLMClient()
        self.state_repository = StateRepository(self.database_manager)
        self.state_transition_matrix = StateTransitionMatrix()
        self.state_machine = StateMachine(
            state_repository=self.state_repository,
            event_publisher=self.event_publisher,
            transition_matrix=self.state_transition_matrix,
            settings=settings,
        )
        self.state_recovery_service = StateRecoveryService(
            state_repository=self.state_repository,
            event_store_repository=self.event_store_repository,
        )
        self.constitution_validators = (
            SystemRulesValidator(),
            WorkflowRulesValidator(self.state_transition_matrix),
            TradingRulesValidator(expected_account_mode=settings.constitution_account_mode),
            PositionRulesValidator(),
            RiskRulesValidator(min_rr=settings.risk_min_rr),
            ExecutionRulesValidator(),
        )
        self.constitution_engine = ConstitutionEngine(self.constitution_validators)
        self.constitution_audit_service = ConstitutionAuditService(self.event_publisher)
        self.version_service = VersionService(settings)
        self.status_service = StatusService(settings=settings, started_at=self.started_at)
        self.engine_control_service = EngineControlService(
            redis_manager=self.redis_manager,
            require_market_hours=settings.engine_require_market_hours,
        )
        self.health_service = HealthService(
            settings=settings,
            started_at=self.started_at,
            database_manager=self.database_manager,
            redis_manager=self.redis_manager,
            rabbitmq_manager=self.rabbitmq_manager,
        )

        # Market Data Module
        from backend.app.modules.market_data.storage.persistence_service import PersistenceService
        from backend.app.modules.market_data.cache.cache_manager import CacheManager
        from backend.app.modules.market_data.validators.market_validator import MarketValidator
        from backend.app.modules.market_data.publishers.market_publisher import MarketPublisher
        from backend.app.modules.market_data.services.instrument_manager import InstrumentManager
        from backend.app.modules.market_data.builders.market_snapshot_builder import MarketSnapshotBuilder
        from backend.app.modules.market_data.services.market_coordinator import MarketDataCoordinator
        from backend.app.modules.market_data.consumers.broker_consumer import BrokerConsumer
        from backend.app.modules.market_data.services.replay_manager import ReplayManager

        self.persistence_service = PersistenceService(self.database_manager)
        self.cache_manager = CacheManager(self.redis_manager)
        self.market_validator = MarketValidator()
        self.market_publisher = MarketPublisher(self.event_publisher)
        self.replay_manager = ReplayManager(self.database_manager, self.market_publisher)
        self.instrument_manager = InstrumentManager(self.persistence_service, self.cache_manager)

        self.candle_repository = CandleRepository(self.database_manager)
        self.tick_repository = TickRepository(self.database_manager)
        self.option_chain_repository = OptionChainRepository(self.database_manager)

        self.candle_builder = CandleBuilder(
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            publisher=self.market_publisher,
        )
        self.tick_processor = TickProcessor(
            validator=self.market_validator,
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            publisher=self.market_publisher,
            candle_builder=self.candle_builder,
        )
        self.option_chain_processor = OptionChainProcessor(
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            publisher=self.market_publisher,
        )
        self.market_session_service = MarketSessionService(
            database_manager=self.database_manager,
            event_publisher=self.event_publisher,
        )
        self.snapshot_builder = MarketSnapshotBuilder(
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            candle_builder=self.candle_builder,
        )
        self.market_coordinator = MarketDataCoordinator(
            tick_processor=self.tick_processor,
            option_chain_processor=self.option_chain_processor,
            market_session_service=self.market_session_service,
            instrument_manager=self.instrument_manager,
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            snapshot_builder=self.snapshot_builder,
            publisher=self.market_publisher,
        )
        self.broker_consumer = BrokerConsumer(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            coordinator=self.market_coordinator,
        )
        self.event_bus.register_subscriber("broker_market_data", self.broker_consumer)

        self.market_feed = MockMarketFeed()
        self.market_data_service = MarketDataService(
            feed=self.market_feed,
            tick_processor=self.tick_processor,
            option_chain_processor=self.option_chain_processor,
            market_session_service=self.market_session_service,
            candle_repository=self.candle_repository,
            option_chain_repository=self.option_chain_repository,
            tick_repository=self.tick_repository,
            candle_builder=self.candle_builder,
        )

        # Indicator Engine Module
        self.indicator_engine_service = IndicatorEngineService(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            redis_manager=self.redis_manager,
            candle_repository=self.candle_repository,
            event_publisher=self.event_publisher,
            database_manager=self.database_manager,
            market_data_service=self.market_data_service,
        )
        self.event_bus.register_subscriber("indicator_engine", self.indicator_engine_service)

        # Market Regime Engine Module
        self.regime_repository = RegimeRepository(self.database_manager)
        self.regime_detector = RegimeDetector(
            candle_repository=self.candle_repository,
            regime_repository=self.regime_repository,
            redis_manager=self.redis_manager,
            event_publisher=self.event_publisher,
        )
        self.regime_coordinator = RegimeCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            candle_repository=self.candle_repository,
            regime_repository=self.regime_repository,
            redis_manager=self.redis_manager,
            event_publisher=self.event_publisher,
            market_data_service=self.market_data_service,
            indicator_engine_service=self.indicator_engine_service,
        )
        self.event_bus.register_subscriber("market_regime", self.regime_coordinator)


        # Research repository shared by ResearchDepartment + AIOrchestrator
        self.research_repository = ResearchRepository(self.database_manager)
        self.health_service = HealthService(
            settings=settings,
            started_at=self.started_at,
            database_manager=self.database_manager,
            redis_manager=self.redis_manager,
            rabbitmq_manager=self.rabbitmq_manager,
        )

        from backend.app.modules.market_data.publishers.market_publisher import MarketPublisher
        from backend.app.modules.market_data.services.instrument_manager import InstrumentManager
        from backend.app.modules.market_data.builders.market_snapshot_builder import MarketSnapshotBuilder
        from backend.app.modules.market_data.services.market_coordinator import MarketDataCoordinator
        from backend.app.modules.market_data.consumers.broker_consumer import BrokerConsumer
        from backend.app.modules.market_data.services.replay_manager import ReplayManager

        self.persistence_service = PersistenceService(self.database_manager)
        self.cache_manager = CacheManager(self.redis_manager)
        self.market_validator = MarketValidator()
        self.market_publisher = MarketPublisher(self.event_publisher)
        self.replay_manager = ReplayManager(self.database_manager, self.market_publisher)
        self.instrument_manager = InstrumentManager(self.persistence_service, self.cache_manager)

        self.candle_repository = CandleRepository(self.database_manager)
        self.tick_repository = TickRepository(self.database_manager)
        self.option_chain_repository = OptionChainRepository(self.database_manager)

        self.candle_builder = CandleBuilder(
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            publisher=self.market_publisher,
        )
        self.tick_processor = TickProcessor(
            validator=self.market_validator,
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            publisher=self.market_publisher,
            candle_builder=self.candle_builder,
        )
        self.option_chain_processor = OptionChainProcessor(
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            publisher=self.market_publisher,
        )
        self.market_session_service = MarketSessionService(
            database_manager=self.database_manager,
            event_publisher=self.event_publisher,
        )
        self.snapshot_builder = MarketSnapshotBuilder(
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            candle_builder=self.candle_builder,
        )
        self.market_coordinator = MarketDataCoordinator(
            tick_processor=self.tick_processor,
            option_chain_processor=self.option_chain_processor,
            market_session_service=self.market_session_service,
            instrument_manager=self.instrument_manager,
            persistence_service=self.persistence_service,
            cache_manager=self.cache_manager,
            snapshot_builder=self.snapshot_builder,
            publisher=self.market_publisher,
        )
        self.broker_consumer = BrokerConsumer(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            coordinator=self.market_coordinator,
        )
        self.event_bus.register_subscriber("broker_market_data", self.broker_consumer)

        self.market_feed = MockMarketFeed()
        self.market_data_service = MarketDataService(
            feed=self.market_feed,
            tick_processor=self.tick_processor,
            option_chain_processor=self.option_chain_processor,
            market_session_service=self.market_session_service,
            candle_repository=self.candle_repository,
            option_chain_repository=self.option_chain_repository,
            tick_repository=self.tick_repository,
            candle_builder=self.candle_builder,
        )

        # Indicator Engine Module
        self.indicator_engine_service = IndicatorEngineService(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            redis_manager=self.redis_manager,
            candle_repository=self.candle_repository,
            event_publisher=self.event_publisher,
            database_manager=self.database_manager,
            market_data_service=self.market_data_service,
        )
        self.event_bus.register_subscriber("indicator_engine", self.indicator_engine_service)

        # Market Regime Engine Module
        self.regime_repository = RegimeRepository(self.database_manager)
        self.regime_detector = RegimeDetector(
            candle_repository=self.candle_repository,
            regime_repository=self.regime_repository,
            redis_manager=self.redis_manager,
            event_publisher=self.event_publisher,
        )
        self.regime_coordinator = RegimeCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            candle_repository=self.candle_repository,
            regime_repository=self.regime_repository,
            redis_manager=self.redis_manager,
            event_publisher=self.event_publisher,
            market_data_service=self.market_data_service,
            indicator_engine_service=self.indicator_engine_service,
        )
        self.event_bus.register_subscriber("market_regime", self.regime_coordinator)


        # Research repository shared by ResearchDepartment + AIOrchestrator
        self.research_repository = ResearchRepository(self.database_manager)
        self.recommendation_repository = RecommendationRepository(self.database_manager)
        self.agent_score_repository = AgentScoreRepository(self.database_manager)
        self.prompt_registry = PromptRegistry(self.agent_score_repository)

        # Keep legacy ResearchDepartment available for direct ResearchRequested flows,
        # but do NOT register it on the bus — AIOrchestrator owns the "research" queue.
        # AI Organization Foundation: AI Governor orchestrator
        self.governor_service = Governor(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            redis_manager=self.redis_manager,
            state_machine=self.state_machine,
            research_repository=self.research_repository,
            recommendation_repository=self.recommendation_repository,
            regime_repository=self.regime_repository,
            event_publisher=self.event_publisher,
            engine_control_service=self.engine_control_service,
        )
        self.event_bus.register_subscriber("ai_governor", self.governor_service)
        self.risk_repository = RiskRepository(self.database_manager)
        self.risk_department = RiskDepartment(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            redis_manager=self.redis_manager,
            recommendation_repository=self.recommendation_repository,
            risk_repository=self.risk_repository,
            event_publisher=self.event_publisher,
        )
        self.event_bus.register_subscriber("risk", self.risk_department)

        # Phase 7: Position Department
        self.position_repository = PositionRepository(self.database_manager)
        self.position_cache = PositionCache(self.redis_manager)
        self.position_manager = PositionManager(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            position_repository=self.position_repository,
            event_publisher=self.event_publisher,
            cache=self.position_cache,
        )
        self.event_bus.register_subscriber("position", self.position_manager)

        self.exit_rec_repository = ExitRecommendationRepository(self.database_manager)
        self.exit_engine = ExitEngine(llm_client=self.llm_client)
        self.position_coordinator = PositionCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            position_manager=self.position_manager,
            exit_engine=self.exit_engine,
            exit_rec_repository=self.exit_rec_repository,
            event_publisher=self.event_publisher,
        )
        self.event_bus.register_subscriber("ai_position", self.position_coordinator)

        # Phase 9: Paper Trading dependencies
        self.paper_repository = PaperRepository(self.database_manager)
        self.paper_account_manager = PaperAccountManager(self.paper_repository)
        from backend.app.modules.broker.repositories.token_repository import TokenRepository as BrokerTokenRepository
        from backend.app.modules.broker.repositories.order_repository import OrderRepository as BrokerOrderRepository
        from backend.app.modules.broker.repositories.position_repository import PositionRepository as BrokerPositionRepository
        from backend.app.modules.broker.repositories.holding_repository import HoldingRepository as BrokerHoldingRepository
        from backend.app.modules.broker.repositories.broker_repository import BrokerRepository as BrokerGenericRepository
        
        from backend.app.modules.broker.services.token_manager import TokenManager
        from backend.app.modules.broker.services.oauth_service import OAuthService
        from backend.app.modules.broker.services.profile_service import ProfileService
        from backend.app.modules.broker.services.funds_service import FundsService
        from backend.app.modules.broker.services.position_service import PositionService
        from backend.app.modules.broker.services.holding_service import HoldingService
        from backend.app.modules.broker.services.order_service import OrderService as BrokerOrderService
        from backend.app.modules.broker.services.market_data_service import MarketDataService as BrokerMarketDataService
        from backend.app.modules.broker.websocket.market_ws_client import MarketWebSocketClient
        from backend.app.modules.broker.websocket.portfolio_ws_client import PortfolioWebSocketClient
        from backend.app.modules.broker.health.health_service import BrokerHealthService
        from backend.app.modules.broker.adapters.upstox_adapter import UpstoxBrokerAdapter
        from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient

        self.broker_token_repository = BrokerTokenRepository(self.database_manager)
        self.broker_order_repository = BrokerOrderRepository(self.database_manager)
        self.broker_position_repository = BrokerPositionRepository(self.database_manager)
        self.broker_holding_repository = BrokerHoldingRepository(self.database_manager)
        self.broker_generic_repository = BrokerGenericRepository(self.database_manager)

        self.broker_token_manager = TokenManager(self.settings)
        self.broker_oauth_service = OAuthService(
            self.settings, self.broker_token_repository, self.broker_token_manager
        )
        self.upstox_rest_client = UpstoxRestClient(
            self.settings, self.broker_token_repository, self.broker_token_manager
        )
        self.broker_profile_service = ProfileService(
            self.upstox_rest_client, self.settings.upstox_client_id
        )
        self.broker_funds_service = FundsService(self.upstox_rest_client)
        self.broker_position_service = PositionService(
            self.upstox_rest_client, self.broker_position_repository
        )
        self.broker_holding_service = HoldingService(
            self.upstox_rest_client, self.broker_holding_repository
        )
        self.broker_order_service = BrokerOrderService(
            self.upstox_rest_client, self.broker_order_repository
        )
        self.broker_market_data_service = BrokerMarketDataService(self.upstox_rest_client)
        
        self.broker_market_ws = MarketWebSocketClient(self.settings, self.upstox_rest_client)
        self.broker_portfolio_ws = PortfolioWebSocketClient(self.settings, self.upstox_rest_client)

        from backend.app.modules.market_data.integrations.upstox_feed import UpstoxMarketFeed
        self.upstox_market_feed = UpstoxMarketFeed(
            market_ws=self.broker_market_ws,
            rest_client=self.upstox_rest_client,
        )
        # Use Upstox live feed for paper trading & AI recommendations
        self.market_feed = self.upstox_market_feed
        self.market_data_service._feed = self.upstox_market_feed
        self.upstox_market_feed.register_tick_handler(self.market_data_service._on_tick)
        self.upstox_market_feed.register_option_chain_handler(self.market_data_service._on_option_chain)

        self.broker_health_service = BrokerHealthService(
            self.upstox_rest_client,
            self.broker_oauth_service,
            self.broker_market_ws,
            self.broker_portfolio_ws,
            self.broker_generic_repository,
        )

        from backend.app.modules.paper_trading.services.paper_broker_connection import PaperBrokerConnection
        self.paper_broker_connection = PaperBrokerConnection(
            redis_manager=self.redis_manager,
            paper_repository=self.paper_repository,
            paper_account_manager=self.paper_account_manager,
            position_repository=self.position_repository,
            settings=self.settings,
        )

        mode = str(self.settings.broker_mode).upper()
        if mode == "PAPER":
            self.broker_connection = self.paper_broker_connection
        elif mode in ("LIVE", "UPSTOX"):
            self.broker_connection = UpstoxBrokerAdapter(
                rest_client=self.upstox_rest_client,
                oauth_service=self.broker_oauth_service,
                profile_service=self.broker_profile_service,
                funds_service=self.broker_funds_service,
                position_service=self.broker_position_service,
                holding_service=self.broker_holding_service,
                order_service=self.broker_order_service,
                market_data_service=self.broker_market_data_service,
                market_ws=self.broker_market_ws,
                portfolio_ws=self.broker_portfolio_ws,
                health_service=self.broker_health_service,
            )
        else:
            self.broker_connection = MockBrokerConnection(
                initial_balance=self.settings.account_balance,
            )
        # Risk sizing uses live equity (paper/mock/upstox funds), falling back
        # to settings.account_balance only when funds are unreachable.
        self.risk_department.attach_broker_connection(self.broker_connection)
        self.order_repository = OrderRepository(self.database_manager)

        # Phase 6: Execution Engine
        self.execution_repository = ExecutionRepository(self.database_manager)
        self.execution_cache = ExecutionCache(self.redis_manager)
        self.execution_publisher = ExecutionPublisher(self.event_publisher)
        self.execution_audit_service = OrderAuditService(self.database_manager)
        self.execution_lock_manager = ExecutionLockManager(self.execution_cache, self.execution_repository)
        self.execution_order_validator = OrderValidator()
        self.execution_order_manager = OrderManager(
            self.execution_repository,
            self.broker_connection,
            settings=self.settings,
        )
        self.execution_queue = ExecutionQueue()
        self.execution_manager = ExecutionManager(
            settings=self.settings,
            repository=self.execution_repository,
            cache=self.execution_cache,
            lock_manager=self.execution_lock_manager,
            validator=self.execution_order_validator,
            order_manager=self.execution_order_manager,
            publisher=self.execution_publisher,
            audit=self.execution_audit_service,
            queue=self.execution_queue,
        )
        self.execution_sync_service = BrokerSynchronizationService(
            repository=self.execution_repository,
            cache=self.execution_cache,
            broker_connection=self.broker_connection,
            order_manager=self.execution_order_manager,
            lock_manager=self.execution_lock_manager,
            publisher=self.execution_publisher,
        )
        self.execution_health_service = ExecutionHealthService(
            repository=self.execution_repository,
            queue=self.execution_queue,
        )
        self.execution_replay_processor = ExecutionReplayProcessor(self.execution_repository)
        self.execution_coordinator = ExecutionCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            execution_manager=self.execution_manager,
            sync_service=self.execution_sync_service,
            order_manager=self.execution_order_manager,
            repository=self.execution_repository,
        )
        self.event_bus.register_subscriber("execution", self.execution_coordinator)

        # Phase 8: Learning Department
        self.learning_repository = LearningRepository(self.database_manager)
        self.learning_department = LearningDepartment(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            research_repository=self.research_repository,
            recommendation_repository=self.recommendation_repository,
            position_repository=self.position_repository,
            learning_repository=self.learning_repository,
            event_publisher=self.event_publisher,
        )
        
        # Enhanced Learning Department repositories and coordinators
        self.dataset_repository = DatasetRepository(self.database_manager)
        self.post_mortem_repository = PostMortemRepository(self.database_manager)
        self.learning_coordinator = LearningCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            research_repository=self.research_repository,
            recommendation_repository=self.recommendation_repository,
            position_repository=self.position_repository,
            learning_repository=self.learning_repository,
            agent_score_repository=self.agent_score_repository,
            dataset_repository=self.dataset_repository,
            post_mortem_repository=self.post_mortem_repository,
            llm_client=self.llm_client,
            event_publisher=self.event_publisher,
        )
        self.event_bus.register_subscriber("learning", self.learning_coordinator)

        # Phase 8: Analytics Engine
        self.analytics_repository = AnalyticsRepository(self.database_manager)
        self.analytics_service = AnalyticsService(
            settings=self.settings,
            analytics_repository=self.analytics_repository,
        )

        # Phase 8: Trade Journal
        self.journal_repository = JournalRepository(self.database_manager)
        self.journal_service = JournalService(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            position_repository=self.position_repository,
            recommendation_repository=self.recommendation_repository,
            learning_repository=self.learning_repository,
            journal_repository=self.journal_repository,
            event_publisher=self.event_publisher,
        )
        self.event_bus.register_subscriber("trade_journal", self.journal_service)

        # Phase 9: Replay Engine
        self.replay_repository = ReplayRepository(self.database_manager)
        self.replay_service = ReplayService(self.replay_repository)

        # Phase 10: Mentor AI
        self.mentor_repository = MentorRepository(self.database_manager)
        self.mentor_service = MentorService(
            redis_manager=self.redis_manager,
            mentor_repository=self.mentor_repository,
        )

        # Phase 10: Settings Module
        self.settings_repository = SettingsRepository(self.database_manager)
        self.settings_service = SettingsService(
            redis_manager=self.redis_manager,
            settings_repository=self.settings_repository,
            llm_client=self.llm_client,
        )

        # Phase 11: Strategy Engine
        self.strategy_repository = StrategyRepository(self.database_manager)
        self.strategy_engine = StrategyEngine(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            strategy_repository=self.strategy_repository,
            state_machine=self.state_machine,
            position_manager=self.position_manager,
            event_publisher=self.event_publisher,
            redis_manager=self.redis_manager,
            market_data_service=self.market_data_service,
        )
        self.strategy_coordinator = self.strategy_engine
        self.event_bus.register_subscriber("strategy_engine", self.strategy_engine)

        # Phase 11.5: Trade Opportunity Engine
        self.opportunity_repository = OpportunityRepository(self.database_manager)
        self.opportunity_coordinator = OpportunityCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            opportunity_repository=self.opportunity_repository,
            event_publisher=self.event_publisher,
            redis_manager=self.redis_manager,
            market_data_service=self.market_data_service,
            engine_control_service=self.engine_control_service,
        )
        self.event_bus.register_subscriber("trade_opportunity", self.opportunity_coordinator)

        # Phase 11.75: AI Orchestrator owns the research event queue
        self.ai_orchestrator = AIOrchestrator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            research_repository=self.research_repository,
            event_publisher=self.event_publisher,
            redis_manager=self.redis_manager,
            llm_client=self.llm_client,
        )
        self.event_bus.register_subscriber("research", self.ai_orchestrator)

        # Phase 11.85: AI Debate Engine
        self.debate_repository = DebateRepository(self.database_manager)
        self.debate_coordinator = DebateCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            debate_repository=self.debate_repository,
            event_publisher=self.event_publisher,
            redis_manager=self.redis_manager,
            llm_client=self.llm_client,
        )
        self.event_bus.register_subscriber("debate_engine", self.debate_coordinator)

        # Phase 11.95: Single DecisionCoordinator (no dual registration overwrite)
        self.decision_repository = DecisionRepository(self.database_manager)
        self.decision_coordinator = DecisionCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            decision_repository=self.decision_repository,
            event_publisher=self.event_publisher,
            redis_manager=self.redis_manager,
            option_chain_repository=self.option_chain_repository,
            research_repository=self.research_repository,
            recommendation_repository=self.recommendation_repository,
            llm_client=self.llm_client,
            prompt_registry=self.prompt_registry,
            debate_repository=self.debate_repository,
        )
        self.event_bus.register_subscriber("decision", self.decision_coordinator)






        # Phase 12: Notification Module
        self.notification_ws_manager = ConnectionManager()
        self.notification_repository = NotificationRepository(self.database_manager)
        self.notification_service = NotificationService(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            notification_repository=self.notification_repository,
            ws_manager=self.notification_ws_manager,
        )
        self.event_bus.register_subscriber("notification", self.notification_service)

        # AI Layer Coordinators & Registry
        self.trade_memory = TradeMemory(self.database_manager)
        self.ai_risk_coordinator = AICoordinator(self.llm_client, self.trade_memory)
        self.mentor_coordinator = MentorCoordinator(self.llm_client, self.redis_manager)
        self.department_registry = DepartmentRegistry(
            decision_coordinator=self.decision_coordinator,
            ai_coordinator=self.ai_risk_coordinator,
            mentor_coordinator=self.mentor_coordinator,
        )

        # Trading Approval Workflow Engine
        self.approval_repository = ApprovalRepository(self.database_manager)
        self.approval_cache = ApprovalCache(self.redis_manager)
        self.approval_publisher = ApprovalPublisher(self.event_publisher)
        self.approval_audit_service = ApprovalAuditService(self.approval_repository)
        self.workflow_lock_manager = WorkflowLockManager(self.approval_cache)
        self.approval_validator = CoreApprovalValidator()
        self.trade_card_builder = TradeCardBuilder()
        self.approval_session_manager = ApprovalSessionManager(
            settings=self.settings,
            repository=self.approval_repository,
            cache=self.approval_cache,
            publisher=self.approval_publisher,
            audit_service=self.approval_audit_service,
            lock_manager=self.workflow_lock_manager,
            validator=self.approval_validator,
            card_builder=self.trade_card_builder,
            position_manager=self.position_manager,
            broker_connection=self.broker_connection,
        )
        self.approval_timeout_service = ApprovalTimeoutService(
            repository=self.approval_repository,
            cache=self.approval_cache,
            publisher=self.approval_publisher,
            audit_service=self.approval_audit_service,
        )
        self.replay_processor = ReplayProcessor(self.approval_repository)
        self.approval_health_service = ApprovalHealthService(
            self.approval_repository, self.approval_cache
        )
        self.approval_coordinator = ApprovalCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            session_manager=self.approval_session_manager,
            recommendation_repository=self.recommendation_repository,
            research_repository=self.research_repository,
            debate_repository=self.debate_repository,
            regime_repository=self.regime_repository,
        )
        self.event_bus.register_subscriber("approval", self.approval_coordinator)

        # Trade Review Workspace & Approval Center
        self.trade_review_repository = ReviewRepository(self.database_manager)
        self.trade_review_cache = ReviewCache(self.redis_manager)
        self.trade_review_publisher = WorkspacePublisher(self.event_publisher)
        self.trade_review_audit_service = AuditService(self.trade_review_repository)
        self.trade_review_lock_manager = ReviewLockManager(self.trade_review_cache)
        self.trade_review_validator = ReviewApprovalValidator(settings=self.settings)
        self.trade_review_rec_renderer = RecommendationRenderer()
        self.trade_review_evidence_renderer = EvidenceRenderer()
        self.trade_review_workspace_builder = WorkspaceBuilder(
            rec_renderer=self.trade_review_rec_renderer,
            evidence_renderer=self.trade_review_evidence_renderer,
        )
        self.trade_review_history_service = HistoricalComparisonService(self.learning_repository)
        self.trade_review_session_manager = ReviewSessionManager(
            settings=self.settings,
            repository=self.trade_review_repository,
            cache=self.trade_review_cache,
            publisher=self.trade_review_publisher,
            audit_service=self.trade_review_audit_service,
            workspace_builder=self.trade_review_workspace_builder,
            position_manager=self.position_manager,
        )
        self.trade_review_action_service = TraderActionService(
            settings=self.settings,
            repository=self.trade_review_repository,
            cache=self.trade_review_cache,
            publisher=self.trade_review_publisher,
            audit_service=self.trade_review_audit_service,
            lock_manager=self.trade_review_lock_manager,
            validator=self.trade_review_validator,
            live_broker=self.broker_connection,
            paper_broker=self.paper_broker_connection,
            event_publisher=self.event_publisher,
            engine_control_service=self.engine_control_service,
        )
        self.trade_review_timeout_service = ReviewTimeoutService(
            repository=self.trade_review_repository,
            cache=self.trade_review_cache,
            publisher=self.trade_review_publisher,
            audit_service=self.trade_review_audit_service,
        )
        self.trade_review_replay_processor = ReviewReplayProcessor()
        self.trade_review_health_service = ReviewHealthService(
            self.database_manager, self.trade_review_cache
        )
        self.trade_review_coordinator = TradeReviewCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            session_manager=self.trade_review_session_manager,
            recommendation_repo=self.recommendation_repository,
            research_repo=self.research_repository,
            debate_repo=self.debate_repository,
            mentor_service=self.mentor_service,
        )
        self.event_bus.register_subscriber("trade_review", self.trade_review_coordinator)

        # Auth Module
        from backend.app.modules.auth.repositories.user_repository import UserRepository
        from backend.app.modules.auth.services.token_service import TokenService
        from backend.app.modules.auth.services.auth_service import AuthService

        self.user_repository = UserRepository(self.database_manager)
        self.token_service = TokenService(self.settings)
        self.auth_service = AuthService(
            user_repository=self.user_repository,
            token_service=self.token_service,
            settings=self.settings,
        )

    @property
    def uptime_seconds(self) -> float:
        """Return process uptime in seconds."""

        return (datetime.now(UTC) - self.started_at).total_seconds()

    @property
    def governor(self) -> Governor:
        """Alias used by workflow/approval API routes."""

        return self.governor_service

    async def startup(self) -> None:
        """Start infrastructure managers.

        Order matters: connect DB/Redis/Rabbit before any service that queries them.
        Position/timeout init is best-effort so a transient DB outage does not
        crash-loop the entire process (liveness stays up; readiness reflects deps).
        """
        import structlog

        log = structlog.get_logger(__name__)
        external_errors: list[str] = []

        if self.settings.startup_connect_external:
            connectors = (
                ("database", self.database_manager.connect),
                ("redis", self.redis_manager.connect),
                ("rabbitmq", self.rabbitmq_manager.connect),
            )
            for name, connect_fn in connectors:
                try:
                    await connect_fn()
                except Exception as exc:
                    msg = f"{name}: {exc}"
                    external_errors.append(msg)
                    log.error("startup_external_connect_failed", dependency=name, error=str(exc))

            if "sqlite" in self.settings.database_url:
                try:
                    from backend.app.core.database.models import Base
                    async with self.database_manager.engine.begin() as conn:
                        await conn.run_sync(Base.metadata.create_all)
                    log.info("sqlite_tables_created_successfully")
                except Exception as exc:
                    log.error("sqlite_table_creation_failed", error=str(exc))

            if external_errors and not getattr(self.settings, "startup_allow_degraded", True):
                raise RuntimeError(
                    "Startup aborted — external dependencies unavailable: "
                    + "; ".join(external_errors)
                )

            if not external_errors:
                try:
                    await self.market_data_service.start()
                except Exception as exc:
                    log.error("market_data_start_failed", error=str(exc))
                try:
                    await self.strategy_engine.initialize_strategies()
                except Exception as exc:
                    log.error("strategy_engine_init_failed", error=str(exc))

        # Always start timeout loops (they handle their own DB errors)
        self.approval_timeout_service.start()
        await self.trade_review_timeout_service.start()

        # Never hard-crash the process if positions table / DB is unreachable
        try:
            await self.position_manager.initialize()
        except Exception as exc:
            log.error("position_manager_initialize_failed", error=str(exc))

        if external_errors:
            log.warning(
                "startup_degraded_mode",
                errors=external_errors,
                hint=(
                    "If database error mentions IPv6, set SMARTBUY_DATABASE_URL to the "
                    "Supabase pooler (port 6543, host *.pooler.supabase.com)."
                ),
            )

    async def shutdown(self) -> None:
        """Close infrastructure resources in reverse dependency order."""

        self.approval_timeout_service.stop()
        await self.trade_review_timeout_service.stop()
        if hasattr(self, "upstox_rest_client"):
            await self.broker_market_ws.disconnect()
            await self.broker_portfolio_ws.disconnect()
            await self.upstox_rest_client.close()

        await self.market_data_service.stop()
        await self.rabbitmq_manager.close()
        await self.redis_manager.close()
        await self.database_manager.close()



def get_container(request: Request) -> Container:
    """Resolve the request container from FastAPI application state."""

    container = getattr(request.app.state, "container", None)
    if not isinstance(container, Container):
        raise RuntimeError("Application container is not initialized")
    return container
