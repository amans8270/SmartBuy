"""Pydantic settings for the SmartBuy backend."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.app.core.config.environment import Environment


class Settings(BaseSettings):
    """Strongly typed runtime settings."""

    model_config = SettingsConfigDict(
        env_prefix="SMARTBUY_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "SmartBuy"
    app_version: str = "0.1.0"
    environment: Environment = Environment.LOCAL
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    startup_connect_external: bool = False

    database_url: str = "postgresql+asyncpg://smartbuy:smartbuy@postgres:5432/smartbuy"
    database_pool_size: int = Field(default=10, ge=1)
    database_max_overflow: int = Field(default=20, ge=0)

    redis_url: str = "redis://redis:6379/0"
    rabbitmq_url: str = "amqp://smartbuy:smartbuy@rabbitmq:5672/"
    rabbitmq_exchange_name: str = "smartbuy.events"
    rabbitmq_exchange_type: str = "topic"

    log_level: str = "INFO"
    service_name: str = "smartbuy-backend"
    prometheus_namespace: str = "smartbuy"
    otel_enabled: bool = False
    otel_exporter_otlp_endpoint: str = "http://otel-collector:4317"

    request_id_header: str = "X-Request-ID"
    correlation_id_header: str = "X-Correlation-ID"
    health_check_timeout_seconds: float = Field(default=3.0, gt=0)

    # Event bus
    event_max_retries: int = Field(default=5, ge=0)
    event_retry_base_delay_seconds: float = Field(default=1.0, gt=0)
    event_retry_max_delay_seconds: float = Field(default=60.0, gt=0)

    # State machine
    state_user_approval_timeout_seconds: float = Field(default=60.0, gt=0)
    state_order_execution_timeout_seconds: float = Field(default=30.0, gt=0)
    state_position_exit_timeout_seconds: float = Field(default=30.0, gt=0)

    # Constitution
    constitution_account_mode: str = "PAPER"

    # Risk management
    risk_per_trade_pct: float = Field(default=2.0, gt=0, le=100)
    max_daily_loss: float = Field(default=5000.0, gt=0)
    account_balance: float = Field(default=100000.0, gt=0)

    # Broker
    broker_mode: str = "MOCK"

    # Execution
    execution_monitor_timeout_seconds: float = Field(default=10.0, gt=0)

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        """Ensure API prefixes are absolute paths."""

        if not value.startswith("/"):
            raise ValueError("api_v1_prefix must start with '/'")
        return value.rstrip("/") or "/"

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        """Normalize logging level names."""

        return value.upper()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings for the current process."""

    return Settings()
