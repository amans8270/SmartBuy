"""Dynamic Registry for trading strategies."""

from uuid import UUID
from typing import Dict, List, Optional
import structlog

from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.domain.exceptions import ConfigurationException
from backend.app.modules.strategy_engine.registry.strategy_loader import StrategyLoader
from backend.app.modules.strategy_engine.services.default_strategies import seed_default_strategies

logger = structlog.get_logger(__name__)


class StrategyRegistry:
    """Dynamic, hot-reloadable repository of all trading strategies currently registered in the system."""

    def __init__(self, loader: StrategyLoader) -> None:
        self._loader = loader
        self._strategies: Dict[UUID, Strategy] = {}

    async def initialize(self) -> None:
        """Load strategies from DB. If database registry is empty, seed defaults."""
        try:
            db_strategies = await self._loader.load_all()
            if not db_strategies:
                logger.info("strategy_registry_empty_seeding_defaults")
                defaults = seed_default_strategies()
                for s in defaults:
                    await self._loader._repository.save(s)
                db_strategies = await self._loader.load_all()

            self._strategies = {s.strategy_id: s for s in db_strategies}
            logger.info("strategy_registry_loaded", count=len(self._strategies))
        except Exception as exc:
            raise ConfigurationException(f"Failed to initialize StrategyRegistry: {exc}") from exc

    async def hot_reload(self) -> None:
        """Trigger an instant reload of all strategy rules from storage without restarting."""
        logger.info("strategy_registry_hot_reloading")
        await self.initialize()

    def get_all(self) -> List[Strategy]:
        """Get list of all registered strategies, sorted by priority."""
        return sorted(self._strategies.values(), key=lambda s: s.priority)

    def get(self, strategy_id: UUID) -> Optional[Strategy]:
        """Fetch a specific strategy from registry cache."""
        return self._strategies.get(strategy_id)

    async def register(self, strategy: Strategy) -> None:
        """Register a new strategy, persisting to repository database."""
        await self._loader._repository.save(strategy)
        self._strategies[strategy.strategy_id] = strategy
        logger.info("strategy_registered", strategy_id=str(strategy.strategy_id), name=strategy.name)

    async def deregister(self, strategy_id: UUID) -> None:
        """Disable a strategy, soft deleting it in database."""
        await self._loader._repository.delete(strategy_id)
        if strategy_id in self._strategies:
            # Re-read or mark as disabled in memory
            self._strategies[strategy_id] = self._strategies[strategy_id].model_copy(update={"status": "DISABLED"})
        logger.info("strategy_deregistered", strategy_id=str(strategy_id))
