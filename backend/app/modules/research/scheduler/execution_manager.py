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
        agent_specs = [
            ("Trend AI", TrendAgent),
            ("Momentum AI", MomentumAgent),
            ("Price Action AI", PriceActionAgent),
            ("Volume AI", VolumeAgent),
            ("Options AI", OptionsAgent),
            ("Smart Money AI", SmartMoneyAgent),
            ("Liquidity AI", LiquidityAgent),
            ("Volatility AI", VolatilityAgent),
            ("Sentiment AI", SentimentAgent),
        ]

        self._agents: Dict[str, AbstractResearchAgent] = {}
        for idx, (name, agent_cls) in enumerate(agent_specs):
            if hasattr(llm_client, "get_scoped_client"):
                scoped_client = llm_client.get_scoped_client(agent_name=name, offset=idx)
            else:
                scoped_client = llm_client
            self._agents[name] = agent_cls(scoped_client)

    def get_agent(self, name: str) -> Optional[AbstractResearchAgent]:
        """Fetch a registered research agent by its name key."""
        return self._agents.get(name)

    def list_agents(self) -> List[AbstractResearchAgent]:
        """List all active research agents in the pool."""
        return list(self._agents.values())

    def get_health_stats(self) -> List[Dict[str, Any]]:
        """Collect composite health stats across all active agents."""
        return [agent.health() for agent in self._agents.values()]
