"""Version endpoint schemas."""

from pydantic import BaseModel

from backend.app.core.config.environment import Environment


class VersionRead(BaseModel):
    """Version endpoint response."""

    app_name: str
    service: str
    version: str
    environment: Environment
    api_prefix: str
