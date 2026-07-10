"""Custom exceptions for the Quantitative Indicator Engine."""

class IndicatorException(Exception):
    """Base exception for all indicator engine errors."""


class DependencyException(IndicatorException):
    """Raised when indicator dependencies cannot be resolved or have cycles."""


class CalculationException(IndicatorException):
    """Raised when an error occurs during mathematical calculation of an indicator."""


class ValidationException(IndicatorException):
    """Raised when indicator inputs or outputs fail validation checks."""


class ReplayException(IndicatorException):
    """Raised when an error occurs during replay mode calculations."""
