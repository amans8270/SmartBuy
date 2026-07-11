"""Application factory for the SmartBuy backend foundation."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from backend.app.api.v1 import api_router, auth_api_router
from backend.app.api.v1.websocket import ws_router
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
            import asyncio
            asyncio.create_task(container.event_bus.start_consuming())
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
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(application, resolved_settings)
    # Public auth routes (no JWT required)
    application.include_router(auth_api_router, prefix=resolved_settings.api_v1_prefix)
    # Protected routes (JWT required)
    application.include_router(api_router, prefix=resolved_settings.api_v1_prefix)

    # Register WebSocket router
    application.include_router(ws_router)

    if resolved_settings.otel_enabled:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(application)

    @application.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        """Expose Prometheus metrics."""

        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return application


app = create_application()
