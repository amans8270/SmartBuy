"""Small result type used by state transition validation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Result[ValueT, ErrorT]:
    """Validation result with a value and optional error."""

    value: ValueT
    error: ErrorT | None = None

    @property
    def is_ok(self) -> bool:
        """Return whether the operation succeeded."""

        return self.error is None

    @property
    def is_err(self) -> bool:
        """Return whether the operation failed."""

        return self.error is not None

    @classmethod
    def ok(cls, value: ValueT) -> "Result[ValueT, ErrorT]":
        """Create a successful result."""

        return cls(value=value)

    @classmethod
    def fail(cls, value: ValueT, error: ErrorT) -> "Result[ValueT, ErrorT]":
        """Create a failed result."""

        return cls(value=value, error=error)
