"""Risk domain enums."""

from enum import StrEnum


class RiskDecision(StrEnum):
    """Risk assessment outcomes."""
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
