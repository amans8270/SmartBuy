"""Position domain entities."""

from datetime import UTC, datetime
from typing import Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.position.domain.enums import PositionStatus


class ActivePosition(BaseModel):
    """Represents the single active trade being managed."""

    model_config = ConfigDict(extra="forbid")

    position_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    symbol: str
    option_type: Literal["CE", "PE"]
    strike_price: float
    entry_price: float
    current_price: float
    quantity: int
    entry_time: datetime = Field(default_factory=lambda: datetime.now(UTC))
    initial_stop_loss: float
    current_stop_loss: float
    target_1: float
    target_2: Optional[float] = None
    pnl: float = 0.0
    pnl_percent: float = 0.0
    status: PositionStatus = PositionStatus.OPENED
    highest_price_since_entry: float = 0.0
    lowest_price_since_entry: float = 999999.0
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    exit_reason: Optional[str] = None

    def recalculate_pnl(self) -> None:
        """Recalculate P&L based on current price. Option buying only (multiplier=1)."""
        self.pnl = (self.current_price - self.entry_price) * self.quantity
        if self.entry_price > 0:
            self.pnl_percent = ((self.current_price - self.entry_price) / self.entry_price) * 100.0
        else:
            self.pnl_percent = 0.0

    def update_extremes(self) -> None:
        """Track highest and lowest prices since entry."""
        if self.current_price > self.highest_price_since_entry:
            self.highest_price_since_entry = self.current_price
        if self.current_price < self.lowest_price_since_entry:
            self.lowest_price_since_entry = self.current_price
