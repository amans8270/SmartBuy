"""Application factory for the SmartBuy backend foundation."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from backend.app.api.v1.router import api_v1_router
from backend.app.core.config.settings import Settings, get_settings
from backend.app.core.dependency_injection.container import Container
from backend.app.core.exceptions.handlers import register_exception_handlers
from backend.app.core.logging.config import configure_logging
from backend.app.core.middleware.metrics import MetricsMiddleware
from backend.app.core.middleware.request_context import RequestContextMiddleware


def create_application(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""

    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        container = Container(settings=resolved_settings)
        application.state.container = container
        await container.startup()
        # Start background event consumers if configured
        if resolved_settings.startup_connect_external:
            await container.event_bus.start_consuming()
        try:
            yield
        finally:
            # Stop background event consumers if configured
            if resolved_settings.startup_connect_external:
                await container.event_bus.stop_consuming()
            await container.shutdown()

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        debug=resolved_settings.debug,
        lifespan=lifespan,
    )
    application.add_middleware(MetricsMiddleware)
    application.add_middleware(
        RequestContextMiddleware,
        request_id_header=resolved_settings.request_id_header,
        correlation_id_header=resolved_settings.correlation_id_header,
    )
    register_exception_handlers(application, resolved_settings)
    application.include_router(api_v1_router, prefix=resolved_settings.api_v1_prefix)

    # Register WebSocket router
    from backend.app.modules.market_data.websocket.market_ws import router as market_ws_router
    application.include_router(market_ws_router)

    if resolved_settings.otel_enabled:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(application)

    @application.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        """Expose Prometheus metrics."""

        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return application


app = create_application()
