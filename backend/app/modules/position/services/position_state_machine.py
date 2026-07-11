"""State machine governing position lifecycle transitions."""

from backend.app.modules.position.domain.enums import PositionStatus
from backend.app.modules.position.domain.exceptions import PositionException


class PositionStateMachine:
    """Validates and enforces strict transitions for position lifecycle states."""

    _VALID_TRANSITIONS: dict[PositionStatus, set[PositionStatus]] = {
        PositionStatus.CREATED: {
            PositionStatus.OPENING,
            PositionStatus.FAILED,
        },
        PositionStatus.OPENING: {
            PositionStatus.ACTIVE,
            PositionStatus.FAILED,
        },
        PositionStatus.ACTIVE: {
            PositionStatus.PROTECTED,
            PositionStatus.TRAILING,
            PositionStatus.SCALING,
            PositionStatus.EXIT_PENDING,
            PositionStatus.EXITING,
            PositionStatus.FAILED,
        },
        PositionStatus.PROTECTED: {
            PositionStatus.TRAILING,
            PositionStatus.SCALING,
            PositionStatus.EXIT_PENDING,
            PositionStatus.EXITING,
            PositionStatus.FAILED,
        },
        PositionStatus.TRAILING: {
            PositionStatus.TRAILING,  # Can keep updating trailing stop
            PositionStatus.SCALING,
            PositionStatus.EXIT_PENDING,
            PositionStatus.EXITING,
            PositionStatus.FAILED,
        },
        PositionStatus.SCALING: {
            PositionStatus.ACTIVE,
            PositionStatus.PROTECTED,
            PositionStatus.TRAILING,
            PositionStatus.EXIT_PENDING,
            PositionStatus.EXITING,
            PositionStatus.FAILED,
        },
        PositionStatus.EXIT_PENDING: {
            PositionStatus.EXITING,
            PositionStatus.FAILED,
        },
        PositionStatus.EXITING: {
            PositionStatus.CLOSED,
            PositionStatus.FAILED,
        },
        PositionStatus.CLOSED: {
            PositionStatus.ARCHIVED,
        },
        PositionStatus.ARCHIVED: set(),
        PositionStatus.FAILED: set(),
    }

    @classmethod
    def validate_transition(cls, current: PositionStatus, target: PositionStatus) -> None:
        """Validate transition from current state to target state.

        Raises PositionException if the transition is invalid.
        """
        if current == target:
            return  # No-op

        valid_targets = cls._VALID_TRANSITIONS.get(current, set())
        if target not in valid_targets:
            raise PositionException(
                f"Invalid position state transition from '{current}' to '{target}'"
            )

    @classmethod
    def is_terminal(cls, status: PositionStatus) -> bool:
        """Return True if status is a terminal state."""
        return status in (PositionStatus.ARCHIVED, PositionStatus.FAILED)
