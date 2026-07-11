"""Domain-level exceptions for the Trade Review Workspace."""

from __future__ import annotations

from uuid import UUID


class ReviewException(Exception):
    """Base exception for all review workflow errors."""

    def __init__(self, message: str, review_id: UUID | None = None) -> None:
        super().__init__(message)
        self.review_id = review_id
        self.message = message


class ApprovalException(ReviewException):
    """Raised when approval condition validation fails (e.g. market closed)."""

    def __init__(self, reason: str, review_id: UUID | None = None) -> None:
        super().__init__(reason, review_id=review_id)
        self.reason = reason


class WorkflowLockedException(ReviewException):
    """Raised when a concurrent action is blocked by a distributed lock."""

    def __init__(self, correlation_id: UUID) -> None:
        super().__init__(
            f"Review session lock for correlation ID {correlation_id} is currently held. "
            "Concurrent modification not permitted.",
            review_id=None,
        )
        self.correlation_id = correlation_id


class TimeoutException(ReviewException):
    """Raised when trying to perform actions on an expired review session."""

    def __init__(self, review_id: UUID) -> None:
        super().__init__(
            f"Review session {review_id} has expired and cannot be actioned.",
            review_id=review_id,
        )


class DuplicateActionException(ReviewException):
    """Raised when a redundant or duplicate trader action is submitted."""

    def __init__(self, review_id: UUID, action: str) -> None:
        super().__init__(
            f"Action '{action}' has already been processed for review session {review_id}.",
            review_id=review_id,
        )
        self.action = action


class ReviewSessionNotFoundException(ReviewException):
    """Raised when a review session cannot be found."""

    def __init__(self, review_id: UUID) -> None:
        super().__init__(
            f"Review session {review_id} not found.",
            review_id=review_id,
        )
