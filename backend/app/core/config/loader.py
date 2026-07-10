"""Configuration loader service."""

from backend.app.core.config.environment import EnvironmentManager
from backend.app.core.config.settings import Settings


class ConfigurationLoader:
    """Loads and exposes immutable runtime configuration."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._environment_manager = EnvironmentManager(settings.environment)

    @property
    def settings(self) -> Settings:
        """Return runtime settings."""

        return self._settings

    @property
    def environment(self) -> EnvironmentManager:
        """Return environment policy helper."""

        return self._environment_manager
