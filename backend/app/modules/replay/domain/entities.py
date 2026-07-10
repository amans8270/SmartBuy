"""Replay domain entities."""

from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class ReplaySession(BaseModel):
    """Represents a loaded simulation replay session."""

    model_config = ConfigDict(extra="forbid")

    session_id: UUID = Field(default_factory=uuid4)
    source_type: Literal["TRADE", "CORRELATION_ID", "TIME_RANGE"]
    source_id: str
    events: list[dict] = Field(default_factory=list)
    current_index: int = 0
    status: Literal["LOADED", "PLAYING", "PAUSED", "FINISHED"] = "LOADED"
    speed: float = 1.0
