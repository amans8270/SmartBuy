"""Settings management service."""

import json
from typing import Any

from pydantic import ValidationError
import structlog

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.settings.domain.entities import SettingsAudit
from backend.app.modules.settings.domain.schemas import AISettings, RiskSettings, TradingSettings
from backend.app.modules.settings.repositories.settings_repository import SettingsRepository

logger = structlog.get_logger(__name__)


class SettingsService:
    """Manages typing, validation, auditing, and Redis caching of system settings."""

    def __init__(
        self,
        redis_manager: RedisManager,
        settings_repository: SettingsRepository,
        llm_client: Any | None = None,
    ) -> None:
        self._redis_manager = redis_manager
        self._repository = settings_repository
        self._llm_client = llm_client

    def _get_schema_class(self, category: str):
        cat_upper = category.upper()
        if cat_upper == "TRADING":
            return TradingSettings
        elif cat_upper == "RISK":
            return RiskSettings
        elif cat_upper == "AI":
            return AISettings
        else:
            raise ValueError(f"Unknown settings category: {category}")

    async def get_trading_settings(self) -> TradingSettings:
        """Retrieve core trading rules, serving from Redis if cached."""
        redis_client = self._redis_manager.client
        cached = await redis_client.get("settings:category:TRADING")
        if cached:
            try:
                return TradingSettings.model_validate_json(cached)
            except Exception:
                pass

        db_values = await self._repository.get_settings_by_category("TRADING")
        # Unwrap values from {"value": ...} dicts
        unwrapped = {k: v.get("value") for k, v in db_values.items() if isinstance(v, dict)}

        defaults = TradingSettings().model_dump()
        merged = {**defaults, **unwrapped}
        settings_obj = TradingSettings(**merged)

        # Cache in Redis
        await redis_client.set("settings:category:TRADING", settings_obj.model_dump_json())
        return settings_obj

    async def get_risk_settings(self) -> RiskSettings:
        """Retrieve risk department parameters."""
        redis_client = self._redis_manager.client
        cached = await redis_client.get("settings:category:RISK")
        if cached:
            try:
                return RiskSettings.model_validate_json(cached)
            except Exception:
                pass

        db_values = await self._repository.get_settings_by_category("RISK")
        unwrapped = {k: v.get("value") for k, v in db_values.items() if isinstance(v, dict)}

        defaults = RiskSettings().model_dump()
        merged = {**defaults, **unwrapped}
        settings_obj = RiskSettings(**merged)

        await redis_client.set("settings:category:RISK", settings_obj.model_dump_json())
        return settings_obj

    async def get_ai_settings(self) -> AISettings:
        """Retrieve AI configuration constraints."""
        redis_client = self._redis_manager.client
        cached = await redis_client.get("settings:category:AI")
        if cached:
            try:
                return AISettings.model_validate_json(cached)
            except Exception:
                pass

        db_values = await self._repository.get_settings_by_category("AI")
        unwrapped = {k: v.get("value") for k, v in db_values.items() if isinstance(v, dict)}

        defaults = AISettings().model_dump()
        merged = {**defaults, **unwrapped}
        settings_obj = AISettings(**merged)

        await redis_client.set("settings:category:AI", settings_obj.model_dump_json())
        return settings_obj

    async def get_all_settings_grouped(self) -> dict[str, dict[str, Any]]:
        """Retrieve all configuration keys grouped by category."""
        trading = await self.get_trading_settings()
        risk = await self.get_risk_settings()
        ai = await self.get_ai_settings()

        return {
            "TRADING": trading.model_dump(),
            "RISK": risk.model_dump(),
            "AI": ai.model_dump(),
        }

    async def update_category(self, category: str, new_values: dict[str, Any]) -> None:
        """Validate a partial config update, save to DB, write audit logs, and invalidate cache."""
        schema_cls = self._get_schema_class(category)
        cat_upper = category.upper()

        # Load existing config
        db_values = await self._repository.get_settings_by_category(cat_upper)
        existing = {k: v.get("value") for k, v in db_values.items() if isinstance(v, dict)}

        # If no DB values, start with defaults
        if not existing:
            existing = schema_cls().model_dump()

        # Merge updates and validate the entire set
        merged = {**existing, **new_values}
        try:
            # This triggers standard Pydantic type coercion/checks
            # Type mismatch throws ValidationError
            validated = schema_cls(**merged)
        except ValidationError as exc:
            # Standardize error message for frontend validation
            raise ValueError(f"Validation failed: {str(exc)}")

        # Loop through modified fields to audit and save
        redis_client = self._redis_manager.client
        for key, val_new in new_values.items():
            val_old = existing.get(key)
            if val_old != val_new:
                wrapped_old = {"value": val_old} if val_old is not None else None
                wrapped_new = {"value": val_new}

                audit = SettingsAudit(
                    category=cat_upper,
                    key=key,
                    old_value=wrapped_old,
                    new_value=wrapped_new,
                )
                await self._repository.save_audit_log(audit)
                await self._repository.save_setting(cat_upper, key, wrapped_new)

        # Invalidate Redis cache
        await redis_client.delete(f"settings:category:{cat_upper}")
        logger.info("settings_updated", category=cat_upper, updated_keys=list(new_values.keys()))

        if cat_upper == "AI" and self._llm_client and hasattr(self._llm_client, "update_provider_credentials"):
            ai_settings = await self.get_ai_settings()
            self._llm_client.update_provider_credentials(
                gemini_api_key=ai_settings.gemini_api_key or None,
                gemini_model=ai_settings.gemini_model,
                groq_api_key=ai_settings.groq_api_key or None,
                groq_model=ai_settings.groq_model,
                vercel_api_key=ai_settings.vercel_api_key or None,
                vercel_model=ai_settings.vercel_model,
                vercel_base_url=ai_settings.vercel_base_url,
            )
