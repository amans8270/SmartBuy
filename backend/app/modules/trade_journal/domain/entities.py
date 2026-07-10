"""Trade journal domain entities."""

from datetime import UTC, date, datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class JournalEntry(BaseModel):
    """Represents a structured journal entry for a completed trade."""
    
    model_config = ConfigDict(extra="forbid")

    entry_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    trade_date: date
    symbol: str
    option_type: str
    strike: float
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    setup_description: str
    entry_reasoning: str
    exit_reasoning: str
    lessons_learned: str
    emotional_state: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    user_notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
