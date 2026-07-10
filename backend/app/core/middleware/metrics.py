"""Prometheus metrics middleware."""

from time import perf_counter

from prometheus_client import Counter, Gauge, Histogram
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

HTTP_REQUESTS_TOTAL = Counter(
    "smartbuy_http_requests_total",
    "Total HTTP requests.",
    ["method", "endpoint", "status_code"],
)
HTTP_REQUEST_DURATION = Histogram(
    "smartbuy_http_request_duration_seconds",
    "HTTP request duration.",
    ["method", "endpoint"],
)
HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "smartbuy_http_requests_in_progress",
    "HTTP requests currently in progress.",
    ["method", "endpoint"],
)


def route_endpoint(request: Request) -> str:
    """Resolve a stable route label for metrics."""

    route = request.scope.get("route")
    return getattr(route, "path", request.url.path)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Collect Prometheus HTTP metrics."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        method = request.method
        endpoint = route_endpoint(request)
        started_at = perf_counter()
        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).inc()
        try:
            response = await call_next(request)
        except Exception:
            HTTP_REQUESTS_TOTAL.labels(method=method, endpoint=endpoint, status_code="500").inc()
            raise
        finally:
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).dec()
            HTTP_REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(
                perf_counter() - started_at
            )

        HTTP_REQUESTS_TOTAL.labels(
            method=method,
            endpoint=endpoint,
            status_code=str(response.status_code),
        ).inc()
        return response
