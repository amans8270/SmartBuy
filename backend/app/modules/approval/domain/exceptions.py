"""Domain-level exceptions for the Approval Workflow Engine."""

from __future__ import annotations

from uuid import UUID


class ApprovalException(Exception):
    """Base exception for all approval workflow errors."""

    def __init__(self, message: str, approval_id: UUID | None = None) -> None:
        super().__init__(message)
        self.approval_id = approval_id
        self.message = message


class ExpiredApprovalException(ApprovalException):
    """Raised when an action is attempted on an already-expired approval session."""

    def __init__(self, approval_id: UUID) -> None:
        super().__init__(
            f"Approval session {approval_id} has expired and cannot be actioned.",
            approval_id=approval_id,
        )


class DuplicateApprovalException(ApprovalException):
    """Raised when a duplicate approval submission is detected."""

    def __init__(self, approval_id: UUID) -> None:
        super().__init__(
            f"Approval session {approval_id} has already been processed (duplicate submission).",
            approval_id=approval_id,
        )


class WorkflowLockedException(ApprovalException):
    """Raised when a workflow lock is already held and cannot be acquired."""

    def __init__(self, correlation_id: UUID) -> None:
        super().__init__(
            f"Workflow lock for correlation ID {correlation_id} is currently held. "
            "Concurrent approval is not permitted.",
            approval_id=None,
        )
        self.correlation_id = correlation_id


class InvalidApprovalException(ApprovalException):
    """Raised when pre-approval validation fails (e.g. market closed, position active)."""

    def __init__(self, reason: str, approval_id: UUID | None = None) -> None:
        super().__init__(reason, approval_id=approval_id)
        self.reason = reason


class ApprovalSessionNotFoundException(ApprovalException):
    """Raised when an approval session cannot be found."""

    def __init__(self, approval_id: UUID) -> None:
        super().__init__(
            f"Approval session {approval_id} not found.",
            approval_id=approval_id,
        )
