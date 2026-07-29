"""Exception handler tests."""

import pytest
from backend.app.core.config.environment import Environment
from backend.app.core.config.settings import Settings
from backend.app.core.exceptions.errors import (
    ConfigurationException,
    DependencyUnavailableException,
    SmartBuyException,
)
from backend.app.core.exceptions.handlers import (
    smartbuy_exception_handler,
    unhandled_exception_handler_factory,
    validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError


def test_exception_types_expose_standard_fields() -> None:
    base = SmartBuyException("failed", code="FAILED", details={"field": "value"})
    config = ConfigurationException("bad config")
    dependency = DependencyUnavailableException("redis unavailable")

    assert base.message == "failed"
    assert config.code == "CONFIGURATION_ERROR"
    assert dependency.status_code == 503


async def test_smartbuy_exception_handler_returns_error_response() -> None:
    response = await smartbuy_exception_handler(
        None,  # type: ignore[arg-type]
        SmartBuyException("failed", code="FAILED", details={"field": "value"}),
    )

    assert response.status_code == 500
    assert b"FAILED" in response.body


async def test_smartbuy_exception_handler_rethrows_unknown_exception() -> None:
    with pytest.raises(RuntimeError):
        await smartbuy_exception_handler(None, RuntimeError("boom"))  # type: ignore[arg-type]


async def test_validation_exception_handler_returns_error_response() -> None:
    response = await validation_exception_handler(
        None,  # type: ignore[arg-type]
        RequestValidationError([{"loc": ("query", "value"), "msg": "required", "type": "missing"}]),
    )

    assert response.status_code == 422
    assert b"VALIDATION_ERROR" in response.body


async def test_validation_exception_handler_rethrows_unknown_exception() -> None:
    with pytest.raises(RuntimeError):
        await validation_exception_handler(None, RuntimeError("boom"))  # type: ignore[arg-type]


async def test_unhandled_exception_handler_hides_details_in_production() -> None:
    handler = unhandled_exception_handler_factory(
        Settings(environment=Environment.PRODUCTION, startup_connect_external=True)
    )

    response = await handler(None, RuntimeError("secret"))  # type: ignore[arg-type]

    assert response.status_code == 500
    assert b"secret" not in response.body


async def test_unhandled_exception_handler_includes_debug_details() -> None:
    handler = unhandled_exception_handler_factory(
        Settings(environment=Environment.LOCAL, debug=True)
    )

    response = await handler(None, RuntimeError("debug detail"))  # type: ignore[arg-type]

    assert response.status_code == 500
    assert b"debug detail" in response.body
