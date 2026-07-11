"""Loader for strategy configurations."""

import json
from typing import Dict, List
import structlog

from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.domain.exceptions import ConfigurationException
from backend.app.modules.strategy_engine.repositories.strategy_repository import StrategyRepository

logger = structlog.get_logger(__name__)


class StrategyLoader:
    """Loads and compiles strategies from DB records or custom JSON configs, supporting dynamic reloading."""

    def __init__(self, repository: StrategyRepository) -> None:
        self._repository = repository

    async def load_all(self) -> List[Strategy]:
        """Fetch all strategies from repository database."""
        try:
            return await self._repository.list_all()
        except Exception as exc:
            raise ConfigurationException(f"Failed to load strategies from database: {exc}") from exc

    def parse_from_json(self, config_json: str) -> List[Strategy]:
        """Compile list of Strategy objects from a raw JSON configuration string."""
        try:
            data = json.loads(config_json)
            if not isinstance(data, list):
                # Single strategy dictionary fallback
                return [Strategy.model_validate(data)]
            return [Strategy.model_validate(item) for item in data]
        except Exception as exc:
            raise ConfigurationException(f"Failed to parse strategies from JSON config: {exc}") from exc
