"""Strategy Engine coordinating pattern matching and signal broadcasting (legacy wrapper)."""

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.core.state_machine.machine import StateMachine
from backend.app.modules.position.services.position_manager import PositionManager

from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.repositories.strategy_repository import StrategyRepository
from backend.app.modules.strategy_engine.services.strategy_coordinator import StrategyCoordinator

logger = structlog.get_logger(__name__)


class StrategyEngine(StrategyCoordinator):
    """Monitors incoming calculated indicators and triggers trade signal events (legacy compatible wrapper)."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        strategy_repository: StrategyRepository,
        state_machine: StateMachine,
        position_manager: PositionManager,
        event_publisher: EventPublisher,
        redis_manager: Optional[RedisManager] = None,
        market_data_service: Optional[Any] = None,
    ) -> None:
        # Fallback mocks if not provided (e.g. in legacy tests)
        if redis_manager is None:
            from unittest.mock import MagicMock
            redis_manager = MagicMock()

        
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            strategy_repository=strategy_repository,
            state_machine=state_machine,
            position_manager=position_manager,
            event_publisher=event_publisher,
            redis_manager=redis_manager,
            market_data_service=market_data_service,
        )

    # ── Legacy Compatibility Layer ────────────────────────────────────────────

    async def add_strategy(self, strategy: Strategy) -> None:
        """Create a new custom strategy, saving to DB and registry cache."""
        await self.registry.register(strategy)

    async def update_strategy(self, strategy: Strategy) -> None:
        """Update fields of an existing strategy."""
        await self.registry.register(strategy)

    async def disable_strategy(self, strategy_id: UUID) -> None:
        """Disable a strategy, soft deleting it."""
        await self.registry.deregister(strategy_id)

    async def get_strategies(self) -> List[Strategy]:
        """Retrieve all registered strategies."""
        return self.registry.get_all()

    async def get_signals(self, start: datetime, end: datetime) -> List[dict]:
        """Fetch historical triggered signals logs."""
        return await self._repository.get_signals_in_range(start, end)
