"""Event metadata helpers."""

from backend.app.core.middleware.request_context import get_correlation_id


def current_event_metadata() -> dict[str, str]:
    """Return metadata propagated from the current request context."""

    correlation_id = get_correlation_id()
    return {"correlation_id": correlation_id} if correlation_id else {}
