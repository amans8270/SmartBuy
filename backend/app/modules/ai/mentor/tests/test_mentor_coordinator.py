"""Unit tests for the MentorCoordinator matching strict testing specifications."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, UTC

from backend.app.core.redis.manager import RedisManager
from backend.app.modules.ai.mentor.coordinator import MentorCoordinator
from backend.app.shared.interfaces.llm_client import MockLLMClient


@pytest.fixture
def mock_redis() -> MagicMock:
    redis = MagicMock(spec=RedisManager)
    redis.client = MagicMock()
    redis.client.set = AsyncMock()
    return redis


@pytest.mark.asyncio
async def test_context_extraction(mock_redis: MagicMock) -> None:
    """Mock user input. Mock LLM to return correct JSON. Assert bias and watch levels."""
    canned_response = (
        '{"bias": "BEARISH", "focus": "VWAP Bounce", "avoid": "Range trades", '
        '"watch_levels": [25000.0], "emotional_state": "ANXIOUS"}'
    )
    client = MockLLMClient(default_response=canned_response)
    coordinator = MentorCoordinator(client, mock_redis)

    acknowledgment, context = await coordinator.handle_message(
        "I'm feeling anxious about today, looks bearish, watch 25000"
    )

    assert context.bias == "BEARISH"
    assert context.watch_levels == [25000.0]
    assert context.emotional_state == "ANXIOUS"


@pytest.mark.asyncio
async def test_redis_storage(mock_redis: MagicMock) -> None:
    """Verify the coordinator calls SessionMemory/Redis set() with the extracted context."""
    canned_response = (
        '{"bias": "BEARISH", "focus": "VWAP Bounce", "avoid": "Range trades", '
        '"watch_levels": [25000.0], "emotional_state": "CALM"}'
    )
    client = MockLLMClient(default_response=canned_response)
    coordinator = MentorCoordinator(client, mock_redis)

    _, context = await coordinator.handle_message(
        "looks bearish, watch 25000"
    )

    # Verify Redis client set was called with the serialized context
    mock_redis.client.set.assert_called()
    called_args = mock_redis.client.set.call_args_list

    # Ensure key "mentor:context:latest" was set with JSON matching ExtractedMentorContext
    set_keys = [args[0][0] for args in called_args]
    assert "mentor:context:latest" in set_keys

    set_values = [args[0][1] for args in called_args]
    # Check that the JSON content saved matches the Pydantic serialization
    assert context.model_dump_json() in set_values
