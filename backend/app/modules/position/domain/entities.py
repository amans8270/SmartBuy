"""Position domain entities."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

from backend.app.modules.position.domain.enums import PositionStatus


class PositionTimelineItem(BaseModel):
    timeline_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    correlation_id: UUID
    event_type: str
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class PositionMetrics(BaseModel):
    metrics_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    ltp: float
    bid: float
    ask: float
    spread: float
    delta: float
    gamma: float
    theta: float
    vega: float
    iv: float
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class PnLMetrics(BaseModel):
    pnl_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    pnl_percent: float = 0.0
    r_multiple: float = 0.0
    mfe: float = 0.0
    mae: float = 0.0
    drawdown: float = 0.0
    peak_profit: float = 0.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class StopLossHistoryItem(BaseModel):
    sl_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    old_sl: float
    new_sl: float
    reason: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class TrailingHistoryItem(BaseModel):
    trailing_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    atr: float
    volatility: float
    trend_strength: float
    sl_moved: bool
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class ExitHistoryItem(BaseModel):
    exit_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    exit_trigger: str
    reason: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class ScaleInHistoryItem(BaseModel):
    scale_id: UUID = Field(default_factory=uuid4)
    position_id: UUID
    added_qty: int
    execution_request_id: UUID
    average_price: float
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    class Config:
        frozen = True


class ActivePosition(BaseModel):
    """Represents the active options trade being managed by the PME."""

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
    status: PositionStatus = PositionStatus.CREATED
    highest_price_since_entry: float = 0.0
    lowest_price_since_entry: float = 999999.0
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    exit_reason: Optional[str] = None

    def recalculate_pnl(self) -> None:
        """Recalculate P&L based on current price. Option buying only (multiplier=1)."""
        self.pnl = (self.current_price - self.entry_price) * self.quantity
        if self.entry_price > 0.0:
            self.pnl_percent = ((self.current_price - self.entry_price) / self.entry_price) * 100.0
        else:
            self.pnl_percent = 0.0

    def update_extremes(self) -> None:
        """Track highest and lowest prices since entry in-place."""
        if self.current_price > self.highest_price_since_entry:
            self.highest_price_since_entry = self.current_price
        if self.current_price < self.lowest_price_since_entry or self.lowest_price_since_entry == 999999.0:
            self.lowest_price_since_entry = self.current_price

    def transition_to(self, new_status: PositionStatus) -> ActivePosition:
        """Transition status and return self."""
        # Use object.__setattr__ to bypass Pydantic model assignment rules if any
        self.status = new_status
        return self
