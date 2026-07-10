"""Position API response schemas."""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class PositionResponse(BaseModel):
    """Serialized position for API responses."""
    position_id: UUID
    correlation_id: UUID
    symbol: str
    option_type: str
    strike_price: float
    entry_price: float
    current_price: float
    quantity: int
    initial_stop_loss: float
    current_stop_loss: float
    target_1: float
    target_2: Optional[float]
    pnl: float
    pnl_percent: float
    status: str
    highest_price_since_entry: float
    lowest_price_since_entry: float
    exit_price: Optional[float]
    exit_reason: Optional[str]
