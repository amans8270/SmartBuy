"""Version service."""

from backend.app.core.config.settings import Settings
from backend.app.shared.schemas.version import VersionRead


class VersionService:
    """Provides immutable application version metadata."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def get_version(self) -> VersionRead:
        """Return application version metadata."""

        return VersionRead(
            app_name=self._settings.app_name,
            service=self._settings.service_name,
            version=self._settings.app_version,
            environment=self._settings.environment,
            api_prefix=self._settings.api_v1_prefix,
        )
