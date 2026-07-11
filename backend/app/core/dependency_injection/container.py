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
from backend.app.modules.execution.services.department import ExecutionDepartment

# Phase 7: Position imports
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.modules.position.services.position_manager import PositionManager
from backend.app.modules.position.websocket.position_ws import position_ws_manager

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

# Phase 12: Notification Module imports
from backend.app.modules.notification.repositories.notification_repository import NotificationRepository
from backend.app.modules.notification.services.notification_service import NotificationService
from backend.app.modules.notification.services.ws_manager import ConnectionManager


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
        # Wire LLM Client (Google Gemini / Groq fallback or Mock)
        if settings.llm_gemini_api_key or settings.llm_groq_api_key:
            from backend.app.shared.interfaces.llm_client import GeminiGroqLLMClient
            self.llm_client = GeminiGroqLLMClient(
                gemini_api_key=settings.llm_gemini_api_key,
                gemini_model=settings.llm_gemini_model,
                groq_api_key=settings.llm_groq_api_key,
                groq_model=settings.llm_groq_model,
                temperature=settings.llm_temperature,
                max_tokens=settings.llm_max_tokens,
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
            RiskRulesValidator(),
            ExecutionRulesValidator(),
        )
        self.constitution_engine = ConstitutionEngine(self.constitution_validators)
        self.constitution_audit_service = ConstitutionAuditService(self.event_publisher)
        self.version_service = VersionService(settings)
        self.status_service = StatusService(settings=settings, started_at=self.started_at)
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


        # AI Organization Foundation: Research Department
        self.research_repository = ResearchRepository(self.database_manager)
        self.research_department = ResearchDepartment(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            redis_manager=self.redis_manager,
            candle_repository=self.candle_repository,
            option_chain_repository=self.option_chain_repository,
            research_repository=self.research_repository,
            event_publisher=self.event_publisher,
        )
        self.event_bus.register_subscriber("research", self.research_department)

        # AI Organization Foundation: Decision Department
        self.recommendation_repository = RecommendationRepository(self.database_manager)
        self.agent_score_repository = AgentScoreRepository(self.database_manager)
        self.prompt_registry = PromptRegistry(self.agent_score_repository)
        self.decision_coordinator = DecisionCoordinator(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            redis_manager=self.redis_manager,
            option_chain_repository=self.option_chain_repository,
            research_repository=self.research_repository,
            recommendation_repository=self.recommendation_repository,
            event_publisher=self.event_publisher,
            llm_client=self.llm_client,
            prompt_registry=self.prompt_registry,
        )
        self.event_bus.register_subscriber("decision", self.decision_coordinator)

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
        )
        self.event_bus.register_subscriber("ai_governor", self.governor_service)

        # Phase 6: Risk Department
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

        # Phase 7: Position Department (Instantiate repo early for PaperBrokerConnection)
        self.position_repository = PositionRepository(self.database_manager)

        # Phase 9: Paper Trading dependencies
        self.paper_repository = PaperRepository(self.database_manager)
        self.paper_account_manager = PaperAccountManager(self.paper_repository)

        # Phase 6: Broker Engine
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
        
        self.broker_health_service = BrokerHealthService(
            self.upstox_rest_client,
            self.broker_oauth_service,
            self.broker_market_ws,
            self.broker_portfolio_ws,
            self.broker_generic_repository,
        )

        mode = str(self.settings.broker_mode).upper()
        if mode == "PAPER":
            from backend.app.modules.paper_trading.services.paper_broker_connection import PaperBrokerConnection
            self.broker_connection = PaperBrokerConnection(
                redis_manager=self.redis_manager,
                paper_repository=self.paper_repository,
                paper_account_manager=self.paper_account_manager,
                position_repository=self.position_repository,
            )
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
        self.order_repository = OrderRepository(self.database_manager)

        # Phase 6: Execution Department
        self.execution_department = ExecutionDepartment(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            broker_connection=self.broker_connection,
            order_repository=self.order_repository,
            event_publisher=self.event_publisher,
        )
        self.event_bus.register_subscriber("execution", self.execution_department)

        # Phase 7: Position Department
        self.position_manager = PositionManager(
            rabbitmq_manager=self.rabbitmq_manager,
            dead_letter_repository=self.dead_letter_queue_repository,
            settings=self.settings,
            position_repository=self.position_repository,
            event_publisher=self.event_publisher,
            ws_broadcaster=position_ws_manager,
        )
        self.event_bus.register_subscriber("position", self.position_manager)

        # AI Position Department (cognitive overlay)
        self.exit_rec_repository = ExitRecommendationRepository(self.database_manager)
        self.exit_engine = ExitEngine(self.llm_client)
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

    @property
    def uptime_seconds(self) -> float:
        """Return process uptime in seconds."""

        return (datetime.now(UTC) - self.started_at).total_seconds()

    async def startup(self) -> None:
        """Start infrastructure managers and mock feeds when configured to fail fast."""

        if self.settings.startup_connect_external:
            await self.database_manager.connect()
            await self.redis_manager.connect()
            await self.rabbitmq_manager.connect()
            await self.market_data_service.start()
            await self.strategy_engine.initialize_strategies()

    async def shutdown(self) -> None:
        """Close infrastructure resources in reverse dependency order."""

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
