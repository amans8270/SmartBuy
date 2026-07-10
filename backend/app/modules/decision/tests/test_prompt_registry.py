"""Unit tests for the PromptRegistry."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from backend.app.modules.decision.services.prompt_registry import PromptRegistry


@pytest.mark.asyncio
async def test_prompt_registry_injects_default_accuracy() -> None:
    # 1. No repository configured
    registry = PromptRegistry(None)
    prompt = await registry.get_system_prompt("decision")

    assert "TrendAI agent currently has a 35% accuracy" in prompt
    assert "heavily discount its bullish bias" in prompt


@pytest.mark.asyncio
async def test_prompt_registry_injects_dynamic_accuracy() -> None:
    # 2. Mock repository returns a custom score (e.g. 40.0)
    repo = MagicMock()
    mock_score = MagicMock()
    mock_score.score = 40.0
    repo.get_latest = AsyncMock(return_value=mock_score)

    registry = PromptRegistry(repo)
    prompt = await registry.get_system_prompt("decision")

    assert "TrendAI agent currently has a 40% accuracy" in prompt
    assert "heavily discount its bullish bias" in prompt
    repo.get_latest.assert_called_with("Research Department")
