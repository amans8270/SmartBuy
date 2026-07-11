"""Custom exceptions for the Position Management Engine (PME)."""

class PositionException(Exception):
    """Base exception for position errors."""
    pass


class PnLException(PositionException):
    """Fired on failures calculating metrics/history updates."""
    pass


class StopLossException(PositionException):
    """Fired on invalid stop-loss adjustments."""
    pass


class ExitException(PositionException):
    """Fired on exit evaluation errors."""
    pass


class ScalingException(PositionException):
    """Fired when scaling triggers fail validations."""
    pass


class SynchronizationException(PositionException):
    """Fired on synchronizing states with broker connection."""
    pass
