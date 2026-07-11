"""Research Department domain entities."""

from datetime import datetime
from uuid import UUID, uuid4
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.research.domain.enums import AgentImportance, AgentName


class Evidence(BaseModel):
    """Immutable evidence produced by a single research agent."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    agent: str
    finding: str
    confidence: float = Field(ge=0.0, le=100.0)
    weight: float = Field(ge=0.0, le=1.0)
    importance: AgentImportance
    supporting_data: List[Any] = Field(default_factory=list)
    reasoning: str


class EvidenceGraph(BaseModel):
    """Immutable graph network mapping relations (agreements/contradictions) between agent findings."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    nodes: List[Dict[str, Any]] = Field(default_factory=list)
    edges: List[Dict[str, Any]] = Field(default_factory=list)


class ResearchReport(BaseModel):
    """Immutable research report consolidating the multi-agent findings for an opportunity."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    report_id: UUID = Field(default_factory=uuid4)
    opportunity_id: UUID
    selected_agents: List[str]
    evidence_graph: EvidenceGraph
    supporting_evidence: List[Evidence]
    contradictions: List[str] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    overall_research_confidence: float = Field(ge=0.0, le=100.0)
    summary: str
    created_at: datetime


class AgentStats(BaseModel):
    """Immutable historical agent effectiveness and tracking metrics."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    agent_name: str
    precision: float = Field(default=0.85, ge=0.0, le=1.0)
    recall: float = Field(default=0.80, ge=0.0, le=1.0)
    accuracy: float = Field(default=0.82, ge=0.0, le=1.0)
    profitable_contribution: float = Field(default=0.50, ge=0.0, le=1.0)
    false_positive_rate: float = Field(default=0.10, ge=0.0, le=1.0)
    false_negative_rate: float = Field(default=0.12, ge=0.0, le=1.0)


# ── Legacy Result Classes for Backward Compatibility ────────────────────────

class MomentumResult(BaseModel):
    rsi_value: float
    macd_signal: float
    overbought_oversold: str


class OptionsResult(BaseModel):
    pcr_value: float
    max_pain: float
    oi_concentration: str


class PriceActionResult(BaseModel):
    structure: str
    nearest_support: float
    nearest_resistance: float


class TrendResult(BaseModel):
    direction: str
    strength: float
    ema_alignment: str

