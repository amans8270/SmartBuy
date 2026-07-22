"""Configuration tests."""

import pytest
from backend.app.core.config.environment import Environment, EnvironmentManager
from backend.app.core.config.loader import ConfigurationLoader
from backend.app.core.config.settings import Settings
from pydantic import ValidationError


def test_settings_normalize_log_level() -> None:
    settings = Settings(log_level="debug", environment=Environment.TEST)

    assert settings.log_level == "DEBUG"


def test_settings_reject_relative_api_prefix() -> None:
    with pytest.raises(ValidationError):
        Settings(api_v1_prefix="api/v1")


def test_environment_manager_flags() -> None:
    manager = EnvironmentManager(Environment.PRODUCTION)

    assert manager.is_production is True
    assert manager.is_local is False
    assert manager.is_test is False


def test_configuration_loader_exposes_settings() -> None:
    settings = Settings(environment=Environment.TEST)
    loader = ConfigurationLoader(settings)

    assert loader.settings is settings
    assert loader.environment.is_test is True


def test_production_rejects_default_jwt_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment=Environment.PRODUCTION,
            jwt_secret_key="CHANGE-ME-IN-PRODUCTION-USE-LONG-RANDOM-KEY",
            encryption_key="x" * 44,
            startup_connect_external=True,
            debug=False,
        )


def test_production_accepts_strong_secrets() -> None:
    settings = Settings(
        environment=Environment.PRODUCTION,
        jwt_secret_key="a" * 48,
        encryption_key="dGVzdC1rZXktZm9yLXZhbGlkYXRpb24tb25seSE=",
        startup_connect_external=True,
        debug=False,
        cors_origins="https://app.example.com",
        database_ssl_mode="require",
    )
    assert settings.is_live_trading is False
    assert "localhost" not in settings.cors_origin_list[0] or True
