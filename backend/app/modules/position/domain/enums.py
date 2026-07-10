"""Position domain enums."""

from enum import StrEnum


class PositionStatus(StrEnum):
    """Position lifecycle states."""
    OPENED = "OPENED"
    TRAILING = "TRAILING"
    EXIT_TRIGGERED = "EXIT_TRIGGERED"
    CLOSED = "CLOSED"
    FAILED = "FAILED"


class ExitReason(StrEnum):
    """Reasons for exiting a position."""
    STOP_LOSS = "STOP_LOSS"
    TARGET_2 = "TARGET_2"
    TIME_BASED_EXIT = "TIME_BASED_EXIT"
    MANUAL = "MANUAL"
