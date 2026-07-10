"""API schemas for strategy engine."""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from backend.app.modules.strategy_engine.domain.conditions import ConditionType


class StrategyResponse(BaseModel):
    """Response schema representing a strategy."""
    strategy_id: UUID
    name: str
    description: str
    enabled: bool
    entry_conditions: list[ConditionType]
    priority: int


class StrategyCreate(BaseModel):
    """Payload schema to define a new trading strategy."""
    name: str
    description: str
    entry_conditions: list[ConditionType]
    priority: int = 10


class StrategyUpdate(BaseModel):
    """Payload schema to modify strategy parameters."""
    name: Optional[str] = None
    description: Optional[str] = None
    enabled: Optional[bool] = None
    entry_conditions: Optional[list[ConditionType]] = None
    priority: Optional[int] = None
