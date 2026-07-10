"""Status service."""

from datetime import UTC, datetime

from backend.app.core.config.settings import Settings
from backend.app.core.constants.app import RuntimeStatus
from backend.app.shared.schemas.status import StatusRead


class StatusService:
    """Provides process status."""

    def __init__(self, *, settings: Settings, started_at: datetime) -> None:
        self._settings = settings
        self._started_at = started_at

    async def get_status(self) -> StatusRead:
        """Return process readiness status."""

        return StatusRead(
            status=RuntimeStatus.READY,
            service=self._settings.service_name,
            environment=self._settings.environment,
            uptime=(datetime.now(UTC) - self._started_at).total_seconds(),
        )
