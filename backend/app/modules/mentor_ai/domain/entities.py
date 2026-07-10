"""Mentor AI domain entities."""

from datetime import UTC, date, datetime
from typing import Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

TradingBias = Literal["BULLISH", "BEARISH", "NEUTRAL"]


class MentorContext(BaseModel):
    """The structured daily context extracted by Mentor AI."""
    model_config = ConfigDict(extra="forbid")

    context_id: UUID = Field(default_factory=uuid4)
    date: date
    bias: TradingBias
    focus: str
    avoid: str
    watch_levels: list[float] = Field(default_factory=list)
    context_confidence: float = 0.0
    raw_notes: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ChatSession(BaseModel):
    """A chat session with Mentor AI."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    session_id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ChatMessage(BaseModel):
    """A single chat message in a session."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    message_id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    role: Literal["user", "system"]
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
