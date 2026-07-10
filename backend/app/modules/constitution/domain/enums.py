"""Constitution enums."""

from enum import StrEnum


class RuleCategory(StrEnum):
    """Immutable rule categories."""

    TRADING = "TRADING"
    RISK = "RISK"
    POSITION = "POSITION"
    EXECUTION = "EXECUTION"
    WORKFLOW = "WORKFLOW"
    SYSTEM = "SYSTEM"


class ConstitutionDecision(StrEnum):
    """Final constitution validation decision."""

    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    BLOCKED = "BLOCKED"
    INVALID_STATE = "INVALID_STATE"
    INVALID_WORKFLOW = "INVALID_WORKFLOW"
    SYSTEM_FAILURE = "SYSTEM_FAILURE"
