"""Request context and structured request logging middleware."""

from contextvars import ContextVar
from time import perf_counter
from uuid import uuid4

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
_correlation_id: ContextVar[str | None] = ContextVar("correlation_id", default=None)

logger = structlog.get_logger(__name__)


def get_request_id() -> str | None:
    """Return the active request ID."""

    return _request_id.get()


def get_correlation_id() -> str | None:
    """Return the active correlation ID."""

    return _correlation_id.get()


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach request context and emit structured request logs."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        request_id_header: str,
        correlation_id_header: str,
    ) -> None:
        super().__init__(app)
        self._request_id_header = request_id_header
        self._correlation_id_header = correlation_id_header

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get(self._request_id_header) or str(uuid4())
        correlation_id = request.headers.get(self._correlation_id_header) or request_id
        request.state.request_id = request_id
        request.state.correlation_id = correlation_id

        request_token = _request_id.set(request_id)
        correlation_token = _correlation_id.set(correlation_id)
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            correlation_id=correlation_id,
        )

        started_at = perf_counter()
        status_code = 500
        response: Response | None = None
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = (perf_counter() - started_at) * 1000
            route = request.scope.get("route")
            endpoint = getattr(route, "path", request.url.path)
            client_ip = request.client.host if request.client else None
            logger.info(
                "http_request",
                method=request.method,
                endpoint=endpoint,
                path=request.url.path,
                status_code=status_code,
                duration_ms=round(duration_ms, 3),
                ip=client_ip,
            )
            if response is not None:
                response.headers[self._request_id_header] = request_id
                response.headers[self._correlation_id_header] = correlation_id
                response.headers["X-Response-Time-Ms"] = f"{duration_ms:.3f}"
            structlog.contextvars.clear_contextvars()
            _request_id.reset(request_token)
            _correlation_id.reset(correlation_token)
