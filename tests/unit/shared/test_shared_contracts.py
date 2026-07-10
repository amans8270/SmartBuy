"""Shared contract and utility tests."""

from uuid import UUID

from backend.app.shared.base_models.base import EntityModel, SmartBuyModel, TimestampedModel
from backend.app.shared.base_repository.repository import AsyncRepository
from backend.app.shared.base_service.service import AsyncService
from backend.app.shared.responses.api_response import ApiResponse, ErrorResponse
from backend.app.shared.utils.clock import utc_now
from backend.app.shared.utils.identifiers import new_uuid_string


def test_base_models_construct() -> None:
    base = SmartBuyModel()
    timestamped = TimestampedModel()
    entity = EntityModel()

    assert base.model_dump() == {}
    assert timestamped.created_at.tzinfo is not None
    assert entity.version == 1


def test_response_envelopes_construct() -> None:
    success = ApiResponse[dict[str, str]](data={"status": "ok"})
    error = ErrorResponse(code="ERROR", message="failed")

    assert success.success is True
    assert error.success is False


def test_utilities_return_expected_types() -> None:
    assert utc_now().tzinfo is not None
    assert isinstance(UUID(new_uuid_string()), UUID)


def test_protocols_are_importable() -> None:
    assert AsyncRepository is not None
    assert AsyncService is not None
