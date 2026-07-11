"""Decision Department domain enums."""

from enum import StrEnum


class DecisionRecommendation(StrEnum):
    """Calibrated action recommendation outputs."""
    BUY = "BUY"
    SELL = "SELL"
    WAIT = "WAIT"
    REJECT = "REJECT"


class TradeQuality(StrEnum):
    """Quality tier grades assigned to opportunities."""
    A_PLUS = "A+"
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    REJECT = "REJECT"


class ConfidenceTier(StrEnum):
    """Calibrated confidence ranges categorizations."""
    REJECT = "Reject"
    WEAK = "Weak"
    MEDIUM = "Medium"
    HIGH = "High"
    EXCEPTIONAL = "Exceptional"


class DecisionStatus(StrEnum):
    """Lifecycle states of a decision session evaluation loop."""
    IDLE = "IDLE"
    VALIDATING = "VALIDATING"
    SCORING = "SCORING"
    RECOMMENDING = "RECOMMENDING"
    EXPLAINING = "EXPLAINING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
