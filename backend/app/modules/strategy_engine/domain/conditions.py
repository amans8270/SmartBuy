"""Polymorphic serialized rule condition schemas."""

from __future__ import annotations
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.strategy_engine.domain.enums import LogicOperator, Operator


class BaseCondition(BaseModel):
    """Abstract base class for all strategy trigger rules."""
    model_config = ConfigDict(extra="forbid")
    type: str
    logic: LogicOperator = LogicOperator.AND


class IndicatorCondition(BaseCondition):
    """Rule condition comparing a technical indicator against a value or indicator."""
    type: Literal["indicator"] = "indicator"
    indicator: str
    operator: Operator
    value: Union[float, str]  # Can be a static float or another indicator string (e.g. 'EMA_20')


class RegimeCondition(BaseCondition):
    """Rule condition matching the current market regime structure."""
    type: Literal["regime"] = "regime"
    allowed_regimes: list[str]


class CompositeCondition(BaseCondition):
    """Group of conditions tied by a logical AND/OR operator."""
    type: Literal["composite"] = "composite"
    conditions: list[ConditionType]
    logic: LogicOperator = LogicOperator.AND


# Discriminated Union for polymorphic Pydantic parsing
ConditionType = Annotated[
    Union[IndicatorCondition, RegimeCondition, CompositeCondition],
    Field(discriminator="type"),
]

# Resolve recursive references in Pydantic models
CompositeCondition.model_rebuild()
