"""Debate Engine domain entities."""

from datetime import datetime
from uuid import UUID, uuid4
from typing import List, Dict, Any
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.debate_engine.domain.enums import DebateStance, DebateOutcome


class BullCase(BaseModel):
    """Immutable Bull argument perspective."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    stance: DebateStance = DebateStance.BULL
    confidence: float = Field(ge=0.0, le=100.0)
    arguments: List[str] = Field(default_factory=list)


class BearCase(BaseModel):
    """Immutable Bear counter-argument perspective."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    stance: DebateStance = DebateStance.BEAR
    confidence: float = Field(ge=0.0, le=100.0)
    arguments: List[str] = Field(default_factory=list)


class RiskCase(BaseModel):
    """Immutable Risk vulnerability audit perspective."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    stance: DebateStance = DebateStance.RISK
    confidence: float = Field(ge=0.0, le=100.0)
    risks: List[str] = Field(default_factory=list)


class CounterEvidence(BaseModel):
    """Immutable finding detailing a direct contradiction to core indicators."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    source_dimension: str
    original_finding: str
    counter_finding: str
    contradiction_level: float = Field(ge=0.0, le=100.0)


class DebateConsensus(BaseModel):
    """Consolidated outcome scoring computed from the debate constituent cases."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    debate_outcome: DebateOutcome
    debate_strength: float = Field(ge=0.0, le=100.0)
    contradictions: int = Field(ge=0)
    remaining_uncertainty: float = Field(ge=0.0, le=100.0)


class DebateReport(BaseModel):
    """Immutable final debate report detailing the adversarial audit output."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    debate_id: UUID = Field(default_factory=uuid4)
    bull_case: BullCase
    bear_case: BearCase
    risk_case: RiskCase
    counter_evidence: List[CounterEvidence] = Field(default_factory=list)
    consensus: DebateConsensus
    timestamp: datetime
