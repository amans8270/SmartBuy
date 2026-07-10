"""AI Position domain enums."""

from enum import StrEnum


class ExitAction(StrEnum):
    """Exit recommendation actions."""

    TIGHTEN_SL = "TIGHTEN_SL"
    HOLD = "HOLD"
    EXIT_NOW = "EXIT_NOW"
