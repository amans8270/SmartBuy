"""Centralized exception handlers."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status
from structlog.stdlib import get_logger

from backend.app.core.config.settings import Settings
from backend.app.core.exceptions.errors import SmartBuyException
from backend.app.core.middleware.request_context import get_correlation_id, get_request_id
from backend.app.shared.responses.api_response import ErrorResponse

logger = get_logger(__name__)


def _error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, object] | None = None,
) -> JSONResponse:
    response = ErrorResponse(
        success=False,
        code=code,
        message=message,
        request_id=get_request_id(),
        correlation_id=get_correlation_id(),
        details=details or {},
    )
    return JSONResponse(status_code=status_code, content=response.model_dump(mode="json"))


async def smartbuy_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    """Handle expected SmartBuy exceptions."""

    if not isinstance(exc, SmartBuyException):
        raise exc
    logger.warning("handled_application_exception", code=exc.code, details=exc.details)
    return _error_response(
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def validation_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    """Handle request validation errors."""

    if not isinstance(exc, RequestValidationError):
        raise exc
    return _error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details={"errors": exc.errors()},
    )


def unhandled_exception_handler_factory(
    settings: Settings,
) -> Callable[[Request, Exception], Awaitable[JSONResponse]]:
    """Create an unhandled exception handler with environment-aware output."""

    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", error=str(exc))
        details: dict[str, object] = {}
        if settings.debug and settings.environment != "production":
            details["error"] = str(exc)
        return _error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred",
            details=details,
        )

    return unhandled_exception_handler


def register_exception_handlers(app: FastAPI, settings: Settings) -> None:
    """Register centralized exception handlers."""

    app.add_exception_handler(SmartBuyException, smartbuy_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler_factory(settings))
