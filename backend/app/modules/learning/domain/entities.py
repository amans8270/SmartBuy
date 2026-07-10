"""Learning domain entities."""

from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class AgentScore(BaseModel):
    """Evaluation score for a specific AI agent in the trade."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    agent_name: str
    score: float
    contribution_summary: str


class TradeAnalysis(BaseModel):
    """The final analytical summary of a completed trade."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    analysis_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    correlation_id: UUID
    outcome: Literal["WIN", "LOSS", "BREAKEVEN"]
    research_quality_score: float
    decision_quality_score: float
    execution_quality_score: float
    agent_scores: list[AgentScore]
    lessons_learned: list[str]


class PostMortem(BaseModel):
    """LLM post-mortem analysis of a completed trade."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    post_mortem_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    correlation_id: UUID
    outcome: str
    analysis_text: str
    failure_reasons: list[str]
    indicator_snapshot: dict[str, Any]
    research_bias: str | None = None
    trade_direction: str | None = None
    entry_price: float | None = None
    exit_price: float | None = None
    pnl: float | None = None


class AgentPerformanceRecord(BaseModel):
    """Rolling performance record of a trading agent/strategy."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    agent_name: str
    metric: str
    score: float
    period: str
    trade_count: int
    win_count: int
    loss_count: int
    avg_pnl: float


class LearningDatasetEntry(BaseModel):
    """Entry formatted for local LLM fine-tuning datasets."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    entry_id: UUID = Field(default_factory=uuid4)
    dataset_name: str
    trade_id: UUID
    correlation_id: UUID
    entry_data: dict[str, Any]
    format: str = "jsonl"

