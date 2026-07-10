"""Environment management for SmartBuy."""

from enum import StrEnum


class Environment(StrEnum):
    """Supported deployment environments."""

    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class EnvironmentManager:
    """Centralized environment policy checks."""

    def __init__(self, environment: Environment) -> None:
        self.environment = environment

    @property
    def is_local(self) -> bool:
        """Return whether the application is running locally."""

        return self.environment == Environment.LOCAL

    @property
    def is_test(self) -> bool:
        """Return whether the application is running in tests."""

        return self.environment == Environment.TEST

    @property
    def is_production(self) -> bool:
        """Return whether production safety rules apply."""

        return self.environment == Environment.PRODUCTION
