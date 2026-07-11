"""Research Department domain enums."""

from enum import StrEnum


class ResearchStatus(StrEnum):
    """Status states of the research session orchestrator lifecycle."""
    IDLE = "IDLE"
    ANALYZING = "ANALYZING"
    ROUTING = "ROUTING"
    AGENTS_EXECUTING = "AGENTS_EXECUTING"
    CONFLICT_RESOLVING = "CONFLICT_RESOLVING"
    REPORT_BUILDING = "REPORT_BUILDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class AgentImportance(StrEnum):
    """Importance weights assigned to specialized agents per strategy."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AgentName(StrEnum):
    """Unique identifiers for the 9 specialized research AI agents."""
    TREND_AI = "Trend AI"
    MOMENTUM_AI = "Momentum AI"
    PRICE_ACTION_AI = "Price Action AI"
    VOLUME_AI = "Volume AI"
    OPTIONS_AI = "Options AI"
    SMART_MONEY_AI = "Smart Money AI"
    LIQUIDITY_AI = "Liquidity AI"
    VOLATILITY_AI = "Volatility AI"
    SENTIMENT_AI = "Sentiment AI"
