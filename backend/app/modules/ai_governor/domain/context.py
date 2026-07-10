"""AI Governor domain context."""

from datetime import UTC, datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.ai_governor.domain.enums import AIOperationalState
from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.research.domain.entities import ResearchReport


class WorkflowContext(BaseModel):
    """Workflow state context containing execution context for a trade setup workflow."""

    model_config = ConfigDict(frozen=False, extra="ignore")

    workflow_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    ai_state: AIOperationalState = AIOperationalState.IDLE
    market_snapshot: dict[str, Any] = Field(default_factory=dict)
    indicators: dict[str, Any] = Field(default_factory=dict)
    regime: str = ""
    research_report: Optional[ResearchReport] = None
    recommendation: Optional[TradeRecommendation] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
