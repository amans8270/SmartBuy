"""Agent Selection Engine."""

from typing import Dict, List, Any
import structlog

from backend.app.modules.research.domain.entities import AgentStats

logger = structlog.get_logger(__name__)


class AgentSelectionEngine:
    """Dynamically selects the optimal subset of research agents based on strategy profile and historical stats."""

    def __init__(self, default_mappings: Dict[str, List[str]] = None) -> None:
        self._mappings = default_mappings or {
            "vwap_bounce": ["Trend AI", "Volume AI", "Price Action AI", "Liquidity AI", "Options AI"],
            "liquidity_sweep": ["Smart Money AI", "Volume AI", "Price Action AI", "Liquidity AI"],
            "expiry_momentum": ["Options AI", "Volatility AI", "Momentum AI", "Liquidity AI"],
            "trend_continuation": ["Trend AI", "Momentum AI", "Volume AI"],
            "iv_expansion": ["Volatility AI", "Options AI", "Trend AI"],
        }

    def select_agents(
        self,
        strategy: str,
        required_domains: List[str],
        agent_stats: Dict[str, AgentStats],
    ) -> List[str]:
        """Combine static mapping profiles with historical reliability rankings to return selected agents."""
        strategy_key = strategy.lower().replace(" ", "_")
        
        # 1. Base candidates from mapped strategy or required domains list
        candidates = self._mappings.get(strategy_key, required_domains)
        
        # Ensure we don't have duplicates
        unique_candidates = list(set(candidates))

        # 2. Sort candidates based on historical agent accuracy (or default to 0.8)
        def get_accuracy(agent_name: str) -> float:
            stats = agent_stats.get(agent_name)
            return stats.accuracy if stats else 0.8

        sorted_agents = sorted(unique_candidates, key=get_accuracy, reverse=True)
        
        logger.info(
            "agent_selection_completed",
            strategy=strategy,
            total_available=len(unique_candidates),
            selected=sorted_agents,
        )
        return sorted_agents
