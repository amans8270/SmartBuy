"""Position domain enums."""

from enum import StrEnum


class PositionStatus(StrEnum):
    """Position lifecycle states."""
    CREATED = "CREATED"
    OPENING = "OPENING"
    ACTIVE = "ACTIVE"
    PROTECTED = "PROTECTED"
    TRAILING = "TRAILING"
    SCALING = "SCALING"
    EXIT_PENDING = "EXIT_PENDING"
    EXITING = "EXITING"
    CLOSED = "CLOSED"
    ARCHIVED = "ARCHIVED"

    # Legacy / Compatibility states
    OPENED = "OPENED"
    EXIT_TRIGGERED = "EXIT_TRIGGERED"
    FAILED = "FAILED"


class ExitReason(StrEnum):
    """Reasons for exiting a position."""
    STOP_LOSS = "STOP_LOSS"
    TARGET_REACHED = "TARGET_REACHED"
    TREND_REVERSAL = "TREND_REVERSAL"
    REGIME_SHIFT = "REGIME_SHIFT"
    LIQUIDITY_COLLAPSE = "LIQUIDITY_COLLAPSE"
    TIME_DECAY = "TIME_DECAY"
    MARKET_CLOSED = "MARKET_CLOSED"
    MANUAL = "MANUAL"
    RISK_TRIGGER = "RISK_TRIGGER"

    # Legacy Compatibility reasons
    TARGET_2 = "TARGET_2"
    TIME_BASED_EXIT = "TIME_BASED_EXIT"
