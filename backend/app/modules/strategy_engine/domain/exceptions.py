"""Exceptions for the Strategy Intelligence Engine."""

class StrategyException(Exception):
    """Base exception for all strategy engine errors."""
    pass


class ConfigurationException(StrategyException):
    """Raised when strategy loader or registry configuration is invalid."""
    pass


class EligibilityException(StrategyException):
    """Raised when prerequisites or filter evaluations fail."""
    pass


class RankingException(StrategyException):
    """Raised when strategy scoring or ranking fails."""
    pass


class ValidationException(StrategyException):
    """Raised when strategy validator constraints are violated."""
    pass
