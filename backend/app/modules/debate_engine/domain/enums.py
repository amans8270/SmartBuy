"""Debate Engine domain enums."""

from enum import StrEnum


class DebateOutcome(StrEnum):
    """Result status of critical debate review."""
    PASSED = "PASSED"
    WEAK = "WEAK"
    FAILED = "FAILED"


class DebateStance(StrEnum):
    """Perspectives taken by debate agents."""
    BULL = "BULL"
    BEAR = "BEAR"
    RISK = "RISK"


class DebateStatus(StrEnum):
    """Lifecycle states of the debate coordinator session."""
    IDLE = "IDLE"
    DEBATING = "DEBATING"
    CONSENSUS_BUILDING = "CONSENSUS_BUILDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
