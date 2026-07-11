"""Domain exceptions for the Execution Engine."""

from uuid import UUID


class ExecutionException(Exception):
    """Base exception for all Execution Engine errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class OrderRejectedException(ExecutionException):
    """Raised when an order submission is explicitly rejected by the broker/exchange."""

    def __init__(self, broker_order_id: str, reason: str) -> None:
        super().__init__(f"Order {broker_order_id} rejected by broker: {reason}")
        self.broker_order_id = broker_order_id
        self.reason = reason


class SynchronizationException(ExecutionException):
    """Raised when synchronization between local order records and the broker fails."""

    def __init__(self, order_id: UUID, detail: str) -> None:
        super().__init__(f"Synchronization failed for order {order_id}: {detail}")
        self.order_id = order_id
        self.detail = detail


class DuplicateExecutionException(ExecutionException):
    """Raised when a duplicate execution request is detected for the same correlation_id."""

    def __init__(self, correlation_id: UUID) -> None:
        super().__init__(f"Duplicate execution request for correlation_id {correlation_id}.")
        self.correlation_id = correlation_id


class ExecutionTimeoutException(ExecutionException):
    """Raised when an execution session exceeds its maximum permitted processing lifetime."""

    def __init__(self, execution_id: UUID) -> None:
        super().__init__(f"Execution session {execution_id} timed out.")
        self.execution_id = execution_id


class InvalidTransitionException(ExecutionException):
    """Raised when an invalid status transition is requested for an execution session."""

    def __init__(self, current_status: str, target_status: str) -> None:
        super().__init__(f"Invalid status transition from '{current_status}' to '{target_status}'.")
        self.current_status = current_status
        self.target_status = target_status
