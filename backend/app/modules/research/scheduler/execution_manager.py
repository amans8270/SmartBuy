"""Agent Execution Manager."""

from typing import Dict, List, Any, Optional
import structlog

from backend.app.shared.interfaces.llm_client import LLMClient
from backend.app.modules.research.agents.base import AbstractResearchAgent
from backend.app.modules.research.agents.agents import (
    TrendAgent,
    MomentumAgent,
    PriceActionAgent,
    VolumeAgent,
    OptionsAgent,
    SmartMoneyAgent,
    LiquidityAgent,
    VolatilityAgent,
    SentimentAgent,
)

logger = structlog.get_logger(__name__)


class AgentExecutionManager:
    """Manages the pool lifecycle of specialized research agents."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._agents: Dict[str, AbstractResearchAgent] = {
            "Trend AI": TrendAgent(llm_client),
            "Momentum AI": MomentumAgent(llm_client),
            "Price Action AI": PriceActionAgent(llm_client),
            "Volume AI": VolumeAgent(llm_client),
            "Options AI": OptionsAgent(llm_client),
            "Smart Money AI": SmartMoneyAgent(llm_client),
            "Liquidity AI": LiquidityAgent(llm_client),
            "Volatility AI": VolatilityAgent(llm_client),
            "Sentiment AI": SentimentAgent(llm_client),
        }

    def get_agent(self, name: str) -> Optional[AbstractResearchAgent]:
        """Fetch a registered research agent by its name key."""
        return self._agents.get(name)

    def list_agents(self) -> List[AbstractResearchAgent]:
        """List all active research agents in the pool."""
        return list(self._agents.values())

    def get_health_stats(self) -> List[Dict[str, Any]]:
        """Collect composite health stats across all active agents."""
        return [agent.health() for agent in self._agents.values()]
