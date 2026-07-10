"""Broker integration layer exceptions."""


class BrokerException(Exception):
    """Base broker exception."""

    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class AuthenticationException(BrokerException):
    """Raised when authentication credentials or token exchanges fail."""


class TokenExpiredException(AuthenticationException):
    """Raised when the session access token has expired and cannot be refreshed."""


class ConnectionException(BrokerException):
    """Raised when REST API or WebSocket connections fail to establish."""


class RateLimitException(BrokerException):
    """Raised when Upstox rate limits are exceeded (429)."""


class NetworkException(BrokerException):
    """Raised on socket timeouts, DNS resolution failures, or transient network issues."""


class OrderRejectedException(BrokerException):
    """Raised when an order placed via Upstox is explicitly rejected by the broker/exchange."""
