"""Strategy engine domain entities."""

from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.strategy_engine.domain.conditions import ConditionType


class Strategy(BaseModel):
    """Trading strategy definition containing rule conditions and priority metadata."""
    model_config = ConfigDict(extra="forbid")

    strategy_id: UUID = Field(default_factory=uuid4)
    name: str
    description: str
    enabled: bool = True
    entry_conditions: list[ConditionType] = Field(default_factory=list)
    priority: int = 10
