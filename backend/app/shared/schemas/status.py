"""Status endpoint schemas."""

from pydantic import BaseModel, Field

from backend.app.core.config.environment import Environment
from backend.app.core.constants.app import RuntimeStatus


class StatusRead(BaseModel):
    """Status endpoint response."""

    status: RuntimeStatus
    service: str
    environment: Environment
    uptime: float = Field(ge=0)


class EngineStatusRead(BaseModel):
    """Engine status endpoint response."""

    is_started: bool
    engine_state: str
    is_market_hours: bool = False
    has_active_trade: bool = False
    can_scan_new_trades: bool = False
    active_symbol: str | None = None
    started_at: str | None = None
    started_by: str | None = None


