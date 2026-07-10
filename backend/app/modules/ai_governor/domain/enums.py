"""AI Governor domain enums."""

from enum import StrEnum


class AIOperationalState(StrEnum):
    """Workflow states managed by the AI Governor orchestrator."""

    IDLE = "IDLE"
    ANALYZING = "ANALYZING"
    WAITING_FOR_RESEARCH = "WAITING_FOR_RESEARCH"
    DECISION_READY = "DECISION_READY"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    EXECUTING = "EXECUTING"
    POSITION_MANAGEMENT = "POSITION_MANAGEMENT"
    LEARNING = "LEARNING"
