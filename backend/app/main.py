"""Application factory for the SmartBuy backend foundation."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from backend.app.api.v1 import api_router, auth_api_router
from backend.app.api.v1.websocket import ws_router
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings, get_settings
from backend.app.core.dependency_injection.container import Container  # noqa: TC001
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
        if resolved_settings.startup_connect_external:
            import asyncio

            asyncio.create_task(container.event_bus.start_consuming())
        try:
            yield
        finally:
            if resolved_settings.startup_connect_external:
                await container.event_bus.stop_consuming()
            await container.shutdown()

    is_prod = resolved_settings.environment == Environment.PRODUCTION
    docs_enabled = resolved_settings.docs_enabled and not is_prod

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        debug=resolved_settings.debug,
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    application.add_middleware(MetricsMiddleware)
    application.add_middleware(
        RequestContextMiddleware,
        request_id_header=resolved_settings.request_id_header,
        correlation_id_header=resolved_settings.correlation_id_header,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origin_list,
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Accept",
            resolved_settings.request_id_header,
            resolved_settings.correlation_id_header,
        ],
    )
    register_exception_handlers(application, resolved_settings)
    application.include_router(auth_api_router, prefix=resolved_settings.api_v1_prefix)
    application.include_router(api_router, prefix=resolved_settings.api_v1_prefix)
    application.include_router(ws_router)

    if resolved_settings.otel_enabled:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(application)

    @application.get("/healthz", include_in_schema=False)
    async def healthz() -> JSONResponse:
        """Unauthenticated liveness probe for orchestrators and Docker healthchecks."""
        return JSONResponse({"status": "ok"})

    @application.get("/readyz", include_in_schema=False)
    async def readyz() -> JSONResponse:
        """Readiness probe — degraded if DB cannot be reached."""
        container: Container | None = getattr(application.state, "container", None)
        if container is None:
            return JSONResponse({"status": "starting"}, status_code=503)
        db_ok = True
        db_error = None
        try:
            health = await container.database_manager.health()
            db_ok = health.status.value == "healthy" if hasattr(health.status, "value") else str(health.status) == "healthy"
            if not db_ok and health.details:
                db_error = health.details.get("error") or health.details.get("hint")
        except Exception as exc:
            db_ok = False
            db_error = str(exc)
        payload = {
            "status": "ready" if db_ok else "degraded",
            "environment": resolved_settings.environment.value,
            "database": "up" if db_ok else "down",
        }
        if db_error:
            payload["database_error"] = db_error
        return JSONResponse(payload, status_code=200 if db_ok else 503)

    if resolved_settings.metrics_enabled:

        @application.get("/metrics", include_in_schema=False)
        async def metrics() -> Response:
            """Prometheus scrape endpoint — restrict via network policy in production."""
            return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return application


app = create_application()
