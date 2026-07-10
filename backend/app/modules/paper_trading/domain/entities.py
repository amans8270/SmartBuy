"""Paper trading domain entities."""

from pydantic import BaseModel, ConfigDict


class PaperAccount(BaseModel):
    """Current paper trading account status."""
    model_config = ConfigDict(extra="forbid")
    balance: float = 100000.0
    used_margin: float = 0.0
    available_margin: float = 100000.0
    total_pnl: float = 0.0


class PaperFill(BaseModel):
    """Execution fill record for a paper trade order."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    order_id: str
    simulated_fill_price: float
    slippage: float
    brokerage_charged: float
