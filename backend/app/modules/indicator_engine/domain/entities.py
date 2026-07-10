"""Indicator Engine domain entities."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class IndicatorValue(BaseModel):
    """A calculated technical indicator value at a point in time."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1)
    value: float
    timestamp: datetime
    symbol: str = Field(min_length=1)
    timeframe: str = Field(min_length=1)
    metadata: dict[str, str | float | int | bool] = Field(default_factory=dict)


class IndicatorSet(BaseModel):
    """A collection of indicators for a symbol and timeframe at a specific bar."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(min_length=1)
    timeframe: str = Field(min_length=1)
    timestamp: datetime
    indicators: dict[str, IndicatorValue]
