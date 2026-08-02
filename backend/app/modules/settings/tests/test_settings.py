"""Settings service unit tests."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.settings.services.settings_service import SettingsService
from backend.app.modules.settings.domain.schemas import RiskSettings


class TestSettingsService:
    def _make_mocks(self, db_values: dict = None):
        redis_client = AsyncMock()
        redis_client.get = AsyncMock(return_value=None)
        redis_client.set = AsyncMock()
        redis_client.delete = AsyncMock()

        redis_manager = MagicMock()
        redis_manager.client = redis_client

        db_dict = db_values if db_values is not None else {}
        async def fake_save_setting(cat, key, wrapped):
            db_dict[key] = wrapped

        repo = MagicMock()
        repo.get_settings_by_category = AsyncMock(side_effect=lambda cat: db_dict)
        repo.save_setting = AsyncMock(side_effect=fake_save_setting)
        repo.save_audit_log = AsyncMock()

        service = SettingsService(redis_manager, repo)
        return service, repo, redis_client

    @pytest.mark.asyncio
    async def test_reject_invalid_data_type(self) -> None:
        service, repo, redis_client = self._make_mocks()

        # Try to put invalid value (e.g., string for float)
        # Should raise ValueError (which API catches and raises HTTP 422)
        with pytest.raises(ValueError, match="Validation failed"):
            await service.update_category("RISK", {"max_daily_loss_percent": "abc"})

    @pytest.mark.asyncio
    async def test_audit_log_created(self) -> None:
        # Start with default risk settings
        db_vals = {
            "max_daily_loss_percent": {"value": 5.0},
            "risk_per_trade_percent": {"value": 2.0},
            "max_exposure_percent": {"value": 20.0},
        }
        service, repo, redis_client = self._make_mocks(db_vals)

        # Update risk_per_trade_percent to 3.0
        await service.update_category("RISK", {"risk_per_trade_percent": 3.0})

        # Assert audit log is saved with correct old and new values
        repo.save_audit_log.assert_called_once()
        audit = repo.save_audit_log.call_args[0][0]
        assert audit.category == "RISK"
        assert audit.key == "risk_per_trade_percent"
        assert audit.old_value == {"value": 2.0}
        assert audit.new_value == {"value": 3.0}

    @pytest.mark.asyncio
    async def test_partial_update(self) -> None:
        db_vals = {
            "max_daily_loss_percent": {"value": 5.0},
            "risk_per_trade_percent": {"value": 2.0},
            "max_exposure_percent": {"value": 20.0},
        }
        service, repo, redis_client = self._make_mocks(db_vals)

        # Update only risk_per_trade_percent
        await service.update_category("RISK", {"risk_per_trade_percent": 3.0})

        # Verify database save was called only for risk_per_trade_percent
        repo.save_setting.assert_called_once_with("RISK", "risk_per_trade_percent", {"value": 3.0})
        # If we fetch risk settings again, max_daily_loss_percent must remain 5.0
        risk_settings = await service.get_risk_settings()
        assert risk_settings.risk_per_trade_percent == 3.0
        assert risk_settings.max_daily_loss_percent == 5.0  # unchanged

    @pytest.mark.asyncio
    async def test_update_ai_settings_hot_reloads_llm_client(self) -> None:
        db_vals = {}
        service, repo, redis_client = self._make_mocks(db_vals)
        mock_llm = MagicMock()
        mock_llm.update_provider_credentials = MagicMock()
        service._llm_client = mock_llm

        async def fake_save_setting(cat, key, wrapped):
            db_vals[key] = wrapped

        repo.save_setting.side_effect = fake_save_setting

        await service.update_category(
            "AI",
            {
                "gemini_api_key": "new_gemini_key",
                "gemini_model": "gemini-2.0-flash",
                "groq_api_key": "new_groq_key",
            },
        )

        mock_llm.update_provider_credentials.assert_called_once()
        call_kwargs = mock_llm.update_provider_credentials.call_args[1]
        assert call_kwargs["gemini_api_key"] == "new_gemini_key"
        assert call_kwargs["groq_api_key"] == "new_groq_key"
