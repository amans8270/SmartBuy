"""Market data exceptions."""

class MarketDataException(Exception):
    """Base exception for all market data errors."""
    pass


class InvalidTickException(MarketDataException):
    """Raised when tick validation fails."""
    pass


class InstrumentException(MarketDataException):
    """Raised when instrument lookup or updating fails."""
    pass


class ReplayException(MarketDataException):
    """Raised when replay execution or speed modifiers are invalid."""
    pass


class StorageException(MarketDataException):
    """Raised when database persistent saves fail."""
    pass


class FeedException(MarketDataException):
    """Raised when broker feed connectivity or packets drop."""
    pass


class CacheException(MarketDataException):
    """Raised when Redis caching operations fail."""
    pass
