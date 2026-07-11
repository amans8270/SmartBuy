"""State machine managing execution session transitions."""

from __future__ import annotations

from backend.app.modules.execution.domain.entities import ExecutionStatus
from backend.app.modules.execution.domain.exceptions import InvalidTransitionException


class OrderStateMachine:
    """Validates and governs execution session state transitions."""

    # Map of valid next states for each source state
    _VALID_TRANSITIONS: dict[ExecutionStatus, set[ExecutionStatus]] = {
        ExecutionStatus.CREATED: {
            ExecutionStatus.VALIDATED,
            ExecutionStatus.FAILED,
        },
        ExecutionStatus.VALIDATED: {
            ExecutionStatus.SUBMITTED,
            ExecutionStatus.FAILED,
        },
        ExecutionStatus.SUBMITTED: {
            ExecutionStatus.PENDING,
            ExecutionStatus.PARTIALLY_FILLED,
            ExecutionStatus.FILLED,
            ExecutionStatus.REJECTED,
            ExecutionStatus.FAILED,
        },
        ExecutionStatus.PENDING: {
            ExecutionStatus.PARTIALLY_FILLED,
            ExecutionStatus.FILLED,
            ExecutionStatus.CANCELLED,
            ExecutionStatus.REJECTED,
            ExecutionStatus.FAILED,
        },
        ExecutionStatus.PARTIALLY_FILLED: {
            ExecutionStatus.PARTIALLY_FILLED,
            ExecutionStatus.FILLED,
            ExecutionStatus.CANCELLED,
            ExecutionStatus.FAILED,
        },
        # Terminal states have no valid outgoing transitions
        ExecutionStatus.FILLED: set(),
        ExecutionStatus.CANCELLED: set(),
        ExecutionStatus.REJECTED: set(),
        ExecutionStatus.FAILED: set(),
    }

    @classmethod
    def validate_transition(cls, current: ExecutionStatus, target: ExecutionStatus) -> None:
        """Validate if the transition is allowed. Raises InvalidTransitionException if not."""
        if current == target:
            return  # Transitioning to the same state is a no-op

        valid_targets = cls._VALID_TRANSITIONS.get(current, set())
        if target not in valid_targets:
            raise InvalidTransitionException(current.value, target.value)

    @classmethod
    def is_terminal(cls, status: ExecutionStatus) -> bool:
        """Check if the status is a terminal state."""
        return status in (
            ExecutionStatus.FILLED,
            ExecutionStatus.CANCELLED,
            ExecutionStatus.REJECTED,
            ExecutionStatus.FAILED,
        )
