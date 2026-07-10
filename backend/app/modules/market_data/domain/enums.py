"""Market data enums."""

from enum import StrEnum


class MarketStatus(StrEnum):
    """Market session status."""

    OPEN = "OPEN"
    CLOSED = "CLOSED"
    PRE_OPEN = "PRE_OPEN"
    POST_CLOSE = "POST_CLOSE"


class TradingSessionType(StrEnum):
    """Trading session window type."""

    OPENING = "OPENING"
    MIDDAY = "MIDDAY"
    CLOSING = "CLOSING"
