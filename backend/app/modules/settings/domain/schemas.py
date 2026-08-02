"""Settings validation schemas."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class TradingSettings(BaseModel):
    """Validation schema for core trading rules settings."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    allowed_windows: list[dict[str, str]] = Field(
        default_factory=lambda: [{"start": "09:25", "end": "15:00"}]
    )
    supported_symbols: list[str] = Field(
        default_factory=lambda: ["NIFTY", "BANKNIFTY", "SENSEX"]
    )
    option_type: Literal["BUY_ONLY"] = "BUY_ONLY"


class RiskSettings(BaseModel):
    """Validation schema for risk department guidelines."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    max_daily_loss_percent: float = Field(default=5.0, ge=0.1, le=100.0)
    risk_per_trade_percent: float = Field(default=2.0, ge=0.1, le=100.0)
    max_exposure_percent: float = Field(default=20.0, ge=0.1, le=100.0)


class AISettings(BaseModel):
    """Validation schema for artificial intelligence scoring constraints and LLM provider settings."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    min_confidence_to_trade: float = Field(default=60.0, ge=0.0, le=100.0)
    trailing_sl_enabled: bool = True
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.0-flash")
    groq_api_key: str = Field(default="")
    groq_model: str = Field(default="llama-3.3-70b-versatile")
    vercel_api_key: str = Field(default="")
    vercel_model: str = Field(default="poolside/laguna-s-2.1-free")
    vercel_base_url: str = Field(default="https://ai-gateway.vercel.sh/v1")
