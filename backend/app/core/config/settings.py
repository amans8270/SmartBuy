"""Pydantic settings for the SmartBuy backend."""

from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.app.core.config.environment import Environment

_DEFAULT_JWT_SECRET = "CHANGE-ME-IN-PRODUCTION-USE-LONG-RANDOM-KEY"
_LIVE_BROKER_MODES = frozenset({"LIVE", "UPSTOX"})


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
    # When True (default), API still starts if DB/Redis/Rabbit are down (degraded).
    # Set False only when you want hard fail-fast crash loops.
    startup_allow_degraded: bool = True

    database_url: str = "postgresql+asyncpg://smartbuy:smartbuy@postgres:5432/smartbuy"
    database_pool_size: int = Field(default=10, ge=1)
    database_max_overflow: int = Field(default=20, ge=0)
    # require | verify-full | disable  (Supabase/cloud often need require; local can disable)
    database_ssl_mode: str = "require"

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

    # CORS — comma-separated origins; empty means same-origin only (no wildcard)
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    metrics_enabled: bool = True
    docs_enabled: bool = True

    # Auth rate limits
    auth_rate_limit_requests: int = Field(default=20, ge=1)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=1)

    # Event bus
    event_max_retries: int = Field(default=5, ge=0)
    event_retry_base_delay_seconds: float = Field(default=1.0, gt=0)
    event_retry_max_delay_seconds: float = Field(default=60.0, gt=0)

    # State machine
    state_user_approval_timeout_seconds: float = Field(default=60.0, gt=0)
    state_order_execution_timeout_seconds: float = Field(default=30.0, gt=0)
    state_position_exit_timeout_seconds: float = Field(default=30.0, gt=0)

    # Engine control
    # When True, POST /engine/start rejects with market_closed outside 09:15-15:30 IST Mon-Fri.
    engine_require_market_hours: bool = True

    # Constitution
    constitution_account_mode: str = "PAPER"

    # Risk management
    risk_per_trade_pct: float = Field(default=2.0, gt=0, le=100)
    max_daily_loss: float = Field(default=5000.0, gt=0)
    account_balance: float = Field(default=100000.0, gt=0)
    # Hard floors applied by RiskDepartment before a proposal reaches approval.
    # 1.5 is the expectancy-positive floor for intraday option buying at ~40%
    # win rate (Elder/Van Tharp expectancy math); raise to 2.0 to be stricter.
    risk_min_rr: float = Field(default=1.5, gt=0)
    risk_min_confidence: float = Field(default=55.0, ge=0, le=100)

    # Exchange contract lot sizes (NSE/BSE 2025 F&O lot revisions).
    lot_size_nifty: int = Field(default=75, ge=1)
    lot_size_banknifty: int = Field(default=30, ge=1)
    lot_size_sensex: int = Field(default=20, ge=1)

    # Broker
    broker_mode: str = "MOCK"
    upstox_client_id: str = ""
    upstox_client_secret: str = ""
    upstox_redirect_uri: str = ""
    upstox_access_token: str = ""
    # Long-lived analytics token (1 year) — read-only: market data, streaming, portfolio (with static IP)
    upstox_analytics_token: str = ""
    upstox_base_url: str = "https://api.upstox.com/v2"
    upstox_ws_url: str = "wss://api.upstox.com/v2"
    encryption_key: str = ""
    # Where browser lands after Upstox OAuth callback succeeds/fails (frontend route)
    oauth_frontend_redirect_url: str = "http://localhost:3000/broker/connected"

    # Execution
    execution_monitor_timeout_seconds: float = Field(default=10.0, gt=0)

    # LLM Configuration (Gemini primary, Groq 1st fallback, Vercel AI Gateway 2nd fallback)
    llm_gemini_api_key: str = ""
    llm_gemini_model: str = "gemini-2.0-flash"
    llm_groq_api_key: str = ""
    llm_groq_model: str = "llama-3.3-70b-versatile"
    llm_vercel_api_key: str = ""
    llm_vercel_model: str = "poolside/laguna-s-2.1-free"
    llm_vercel_base_url: str = "https://ai-gateway.vercel.sh/v1"
    llm_temperature: float = Field(default=0.3, ge=0, le=2.0)
    llm_max_tokens: int = Field(default=1024, ge=1)

    # AI Position Department (cognitive overlay)
    ai_position_tick_throttle_seconds: int = Field(default=10, ge=1)
    ai_position_eval_interval_seconds: int = Field(default=30, ge=5)

    # Learning Department
    learning_dataset_export_path: str = "data/learning_datasets"
    learning_metrics_rolling_days: int = Field(default=30, ge=1)

    # JWT Authentication
    jwt_secret_key: str = _DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    admin_email: str = "admin@smartbuy.ai"
    admin_password: str = "Admin@SmartBuy2026!"
    admin_username: str = "admin"

    @property
    def cors_origin_list(self) -> list[str]:
        """Parsed CORS allow-list (never returns ['*'] with credentials)."""
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["http://localhost:3000"]

    @property
    def is_live_trading(self) -> bool:
        """True when both constitution and broker are configured for live money."""
        mode = (self.constitution_account_mode or "").upper()
        broker = (self.broker_mode or "").upper()
        return mode == "LIVE" and broker in _LIVE_BROKER_MODES

    @property
    def allows_broker_orders(self) -> bool:
        """Orders may only go to broker when mode is MOCK/PAPER/LIVE-consistent."""
        broker = (self.broker_mode or "").upper()
        if broker in {"MOCK", "PAPER", "SIM"}:
            return True
        if broker in _LIVE_BROKER_MODES:
            return (self.constitution_account_mode or "").upper() == "LIVE"
        return False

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

    @field_validator("jwt_algorithm")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        allowed = {"HS256", "HS384", "HS512"}
        algo = value.upper()
        if algo not in allowed:
            raise ValueError(f"jwt_algorithm must be one of {sorted(allowed)}")
        return algo

    @field_validator("constitution_account_mode", "broker_mode")
    @classmethod
    def normalize_mode(cls, value: str) -> str:
        return (value or "").strip().upper()

    @model_validator(mode="after")
    def production_guards(self) -> "Settings":
        """Fail closed on unsafe production configuration."""
        if self.environment in {Environment.PRODUCTION, Environment.STAGING}:
            if self.debug:
                raise ValueError("debug must be false in staging/production")
            if self.jwt_secret_key == _DEFAULT_JWT_SECRET or len(self.jwt_secret_key) < 32:
                raise ValueError("jwt_secret_key must be a strong secret (>=32 chars) in staging/production")
            if not self.encryption_key:
                raise ValueError("encryption_key is required in staging/production")
            if "*" in self.cors_origins:
                raise ValueError("cors_origins must not contain '*' in staging/production")
            if self.environment == Environment.PRODUCTION and not self.startup_connect_external:
                raise ValueError("startup_connect_external must be true in production")
            # Prefer cert verification in production when talking to cloud DBs
            if self.environment == Environment.PRODUCTION and self.database_ssl_mode in {
                "disable",
                "false",
                "0",
                "off",
            }:
                raise ValueError("database_ssl_mode must not be disable in production")
        if self.is_live_trading and not self.encryption_key:
            raise ValueError("encryption_key is required when LIVE trading is enabled")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings for the current process."""

    return Settings()
