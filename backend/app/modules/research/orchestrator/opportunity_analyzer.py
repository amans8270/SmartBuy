"""Opportunity Analyzer."""

from typing import Dict, Any, List
import structlog

logger = structlog.get_logger(__name__)


class OpportunityAnalyzer:
    """Classifies opportunities and determines analysis domains, priorities, and budgets."""

    def analyze_opportunity(
        self,
        strategy: str,
        market_regime: str,
        score: float,
    ) -> Dict[str, Any]:
        """Classify opportunity attributes to select optimal research dimensions."""
        strategy_clean = strategy.lower().replace(" ", "")
        
        # 1. Categories and required domains mapping
        if "vwap" in strategy_clean:
            category = "REVERSION"
            domains = ["Trend AI", "Volume AI", "Price Action AI", "Liquidity AI", "Options AI"]
            time_budget_sec = 8.0
        elif "liquidity" in strategy_clean or "sweep" in strategy_clean:
            category = "LIQUIDITY_CAPTURE"
            domains = ["Smart Money AI", "Volume AI", "Price Action AI", "Liquidity AI"]
            time_budget_sec = 6.0
        elif "expiry" in strategy_clean or "momentum" in strategy_clean or "breakout" in strategy_clean:
            category = "MOMENTUM_EXPANSION"
            domains = ["Options AI", "Volatility AI", "Momentum AI", "Liquidity AI"]
            time_budget_sec = 10.0
        else:
            category = "GENERAL_STRATEGY"
            domains = ["Trend AI", "Momentum AI", "Price Action AI"]
            time_budget_sec = 5.0

        # 2. Priority assignment
        if score >= 95.0:
            priority = "URGENT"
        elif score >= 90.0:
            priority = "HIGH"
        else:
            priority = "NORMAL"

        logger.info(
            "opportunity_analyzed",
            category=category,
            domains=domains,
            priority=priority,
            time_budget=time_budget_sec,
        )

        return {
            "category": category,
            "required_domains": domains,
            "priority": priority,
            "time_budget_seconds": time_budget_sec,
        }
