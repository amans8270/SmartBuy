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
