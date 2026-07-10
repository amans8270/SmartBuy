"""Strategy Engine coordinating pattern matching and signal broadcasting."""

from datetime import UTC, datetime
from typing import Optional
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.state_machine.machine import StateMachine
from backend.app.core.state_machine.models import SystemState
from backend.app.modules.position.services.position_manager import PositionManager
from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.repositories.strategy_repository import StrategyRepository
from backend.app.modules.strategy_engine.services.condition_evaluator import ConditionEvaluator
from backend.app.modules.strategy_engine.services.default_strategies import seed_default_strategies
from backend.app.shared.events.indicator import IndicatorsCalculated
from backend.app.shared.events.strategy import SignalDetected

logger = structlog.get_logger(__name__)


class StrategyEngine(EventSubscriber):
    """Monitors incoming calculated indicators and triggers trade signal events."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        strategy_repository: StrategyRepository,
        state_machine: StateMachine,
        position_manager: PositionManager,
        event_publisher: EventPublisher,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="strategy_engine",
        )
        self._repository = strategy_repository
        self._state_machine = state_machine
        self._position_manager = position_manager
        self._event_publisher = event_publisher
        self._evaluator = ConditionEvaluator()

        # In-memory strategy cache
        self.strategies: dict[UUID, Strategy] = {}

    async def initialize_strategies(self) -> None:
        """Seed default strategies and populate local memory cache from database."""
        db_strategies = await self._repository.list_all()
        if not db_strategies:
            logger.info("no_strategies_found_seeding_defaults")
            defaults = seed_default_strategies()
            for s in defaults:
                await self._repository.save(s)
            db_strategies = await self._repository.list_all()

        self.strategies = {s.strategy_id: s for s in db_strategies}
        logger.info("strategy_engine_initialized", count=len(self.strategies))

    @handle(IndicatorsCalculated)
    async def on_indicators_calculated(self, event: IndicatorsCalculated) -> None:
        """Evaluate strategy rules against calculated indicators tick."""
        correlation_id = event.correlation_id
        symbol = event.symbol

        # 1. Guard Clause: Verify system state is MARKET_ANALYSIS
        current_state = self._state_machine.get_current_state()
        if current_state != SystemState.MARKET_ANALYSIS:
            logger.debug(
                "strategy_engine_skipped_wrong_state",
                current_state=current_state.value,
                correlation_id=str(correlation_id),
            )
            return

        # 2. Guard Clause: Verify no active position is open
        active_position = self._position_manager.get_active_position()
        if active_position is not None:
            logger.debug(
                "strategy_engine_skipped_active_position_exists",
                position_id=str(active_position.position_id),
                correlation_id=str(correlation_id),
            )
            return

        # 3. Extract inputs from event
        indicator_set = getattr(event, "indicator_set", {}) or {}
        regime = getattr(event, "regime", "TRENDING_UP")
        previous_indicators = getattr(event, "previous_indicators", {}) or {}

        # Format into a flat market_data structure
        market_data = {}
        for k, v in indicator_set.items():
            market_data[k] = v
        for k, v in previous_indicators.items():
            market_data[f"{k}_prev"] = v

        # Default fallback for LTP if not present
        if "LTP" not in market_data:
            market_data["LTP"] = market_data.get("Close", 0.0)
        if "LTP_prev" not in market_data:
            market_data["LTP_prev"] = market_data.get("Close_prev", 0.0)

        # 4. Evaluation Loop sorted by priority (lowest number = highest priority)
        enabled_strategies = sorted(
            [s for s in self.strategies.values() if s.enabled],
            key=lambda s: s.priority,
        )

        for strategy in enabled_strategies:
            is_matched = self._evaluator.evaluate_group(
                strategy.entry_conditions, market_data, regime
            )

            if is_matched:
                signal_id = uuid4()
                triggered_at = datetime.now(UTC)

                logger.info(
                    "strategy_signal_triggered",
                    strategy_name=strategy.name,
                    symbol=symbol,
                    signal_id=str(signal_id),
                )

                # Save signal audit log
                await self._repository.save_signal(
                    signal_id=signal_id,
                    strategy_id=strategy.strategy_id,
                    symbol=symbol,
                    timeframe="1M",  # Default timeframe
                    snapshot=market_data,
                    triggered_at=triggered_at,
                )

                # Publish SignalDetected event
                sig_event = SignalDetected(
                    correlation_id=correlation_id,
                    symbol=symbol,
                    timeframe="1M",
                    signal_type=strategy.name,
                    ltp=float(market_data.get("LTP", 0.0)),
                    timestamp=triggered_at.isoformat(),
                )
                await self._event_publisher.publish(sig_event)

                # CRITICAL: Break on first matching strategy to prevent multiple signals per tick
                break

    async def add_strategy(self, strategy: Strategy) -> None:
        """Create a new custom strategy, saving to DB and cache."""
        await self._repository.save(strategy)
        self.strategies[strategy.strategy_id] = strategy

    async def update_strategy(self, strategy: Strategy) -> None:
        """Update fields of an existing strategy."""
        await self._repository.save(strategy)
        self.strategies[strategy.strategy_id] = strategy

    async def disable_strategy(self, strategy_id: UUID) -> None:
        """Disable a strategy, soft deleting it."""
        await self._repository.delete(strategy_id)
        if strategy_id in self.strategies:
            self.strategies[strategy_id].enabled = False

    async def get_strategies(self) -> list[Strategy]:
        """Retrieve all cached strategies."""
        return sorted(self.strategies.values(), key=lambda s: s.priority)

    async def get_signals(self, start: datetime, end: datetime) -> list[dict]:
        """Fetch historical triggered signals logs."""
        return await self._repository.get_signals_in_range(start, end)
