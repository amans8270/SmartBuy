"""Constitution-specific exceptions."""

from backend.app.core.exceptions.errors import SmartBuyException


class ConstitutionException(SmartBuyException):
    """Raised for constitution engine infrastructure failures."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="CONSTITUTION_ERROR")
