"""Exceptions for the Market Regime Engine."""

class RegimeException(Exception):
    """Base exception for all market regime engine errors."""
    pass


class ClassificationException(RegimeException):
    """Raised when an individual classifier fails to run or produce a result."""
    pass


class ConsensusException(RegimeException):
    """Raised when consensus resolution fails."""
    pass


class ValidationException(RegimeException):
    """Raised when validation of regime rules or inputs fails."""
    pass
