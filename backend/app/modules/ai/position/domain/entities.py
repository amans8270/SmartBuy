"""AI Position domain entities."""

from uuid import UUID
from pydantic import BaseModel, ConfigDict
from backend.app.modules.ai.position.domain.enums import ExitAction


class PositionSnapshot(BaseModel):
    """Immutable snapshot of the active position state for AI evaluation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    symbol: str
    entry_price: float
    current_price: float
    pnl: float
    pnl_percent: float
    elapsed_minutes: float
    highest_price_since_entry: float
    lowest_price_since_entry: float
    current_stop_loss: float
    target_1: float
    market_action_summary: str


class ExitEvaluation(BaseModel):
    """Result of an AI evaluation on whether to exit a position."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    action: ExitAction
    reasoning: str
    confidence: float
    raw_response: str | None = None
