"""Notification domain enums."""

from enum import StrEnum


class NotificationType(StrEnum):
    """Event types that trigger user alerts."""
    SIGNAL_DETECTED = "SIGNAL_DETECTED"
    RESEARCH_READY = "RESEARCH_READY"
    DECISION_READY = "DECISION_READY"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    USER_APPROVED = "USER_APPROVED"
    USER_REJECTED = "USER_REJECTED"
    ORDER_EXECUTED = "ORDER_EXECUTED"
    POSITION_OPENED = "POSITION_OPENED"
    POSITION_CLOSED = "POSITION_CLOSED"
    STOP_LOSS_MOVED = "STOP_LOSS_MOVED"
    SYSTEM_ALERT = "SYSTEM_ALERT"
    ERROR = "ERROR"


class NotificationPriority(StrEnum):
    """Severity levels of system alerts."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
