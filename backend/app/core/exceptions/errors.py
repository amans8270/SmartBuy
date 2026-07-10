"""SmartBuy exception hierarchy."""

from typing import Any

from starlette import status


class SmartBuyException(Exception):
    """Base class for expected application exceptions."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class ConfigurationException(SmartBuyException):
    """Raised when configuration is invalid."""

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="CONFIGURATION_ERROR", details=details)


class DependencyUnavailableException(SmartBuyException):
    """Raised when an infrastructure dependency is unavailable."""

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message,
            code="DEPENDENCY_UNAVAILABLE",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details=details,
        )
