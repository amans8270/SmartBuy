"""Strategy Engine domain enums."""

from enum import StrEnum


class Operator(StrEnum):
    """Operators for evaluating indicator conditions."""
    GT = "GT"
    LT = "LT"
    GTE = "GTE"
    LTE = "LTE"
    EQ = "EQ"
    CROSSES_ABOVE = "CROSSES_ABOVE"
    CROSSES_BELOW = "CROSSES_BELOW"


class LogicOperator(StrEnum):
    """Logical operators for grouping conditions."""
    AND = "AND"
    OR = "OR"


class TradingSession(StrEnum):
    """NSE trading sessions based on IST."""
    OPENING = "OPENING"
    MORNING_TREND = "MORNING_TREND"
    MID_SESSION = "MID_SESSION"
    LUNCH = "LUNCH"
    AFTERNOON = "AFTERNOON"
    CLOSING = "CLOSING"
    POST_MARKET = "POST_MARKET"
    EXPIRY_SESSION = "EXPIRY_SESSION"


class StrategyStatus(StrEnum):
    """Trading strategy operational status."""
    ENABLED = "ENABLED"
    DISABLED = "DISABLED"
    TESTING = "TESTING"
