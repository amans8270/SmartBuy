"""Unit tests for the DatasetBuilder."""

import json
import os
import shutil
import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.learning.domain.entities import PostMortem
from backend.app.modules.learning.services.dataset_builder import DatasetBuilder


@pytest.fixture
def mock_dataset_repo() -> MagicMock:
    repo = MagicMock()
    repo.save = AsyncMock()
    return repo


@pytest.fixture
def temp_export_dir(tmp_path) -> str:
    return str(tmp_path / "learning_datasets")


@pytest.fixture
def post_mortem() -> PostMortem:
    return PostMortem(
        position_id=uuid4(),
        correlation_id=uuid4(),
        outcome="LOSS",
        analysis_text="Thesis failed due to oversold options dynamics.",
        failure_reasons=["OVERSOLD_OPTIONS"],
        indicator_snapshot={"RSI": 15.0},
        research_bias="BEARISH",
        trade_direction="PE",
        entry_price=100.0,
        exit_price=80.0,
        pnl=-1000.0,
    )


@pytest.mark.asyncio
async def test_build_entry_saves_and_exports(mock_dataset_repo: MagicMock, temp_export_dir: str, post_mortem: PostMortem) -> None:
    builder = DatasetBuilder(mock_dataset_repo, temp_export_dir)

    position = MagicMock()
    position.position_id = post_mortem.position_id
    position.correlation_id = post_mortem.correlation_id
    position.option_type = "PE"
    position.entry_price = 100.0
    position.exit_price = 80.0
    position.pnl = -1000.0

    entry = await builder.build_entry(position, None, None, post_mortem)

    # 1. Verify DB Save
    mock_dataset_repo.save.assert_called_once()
    saved_entry = mock_dataset_repo.save.call_args[0][0]
    assert saved_entry.trade_id == post_mortem.position_id
    assert "messages" in saved_entry.entry_data

    # 2. Verify File Export
    export_file = os.path.join(temp_export_dir, "post_mortem_training.jsonl")
    assert os.path.exists(export_file)

    with open(export_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
        assert len(lines) == 1
        exported_data = json.loads(lines[0])
        assert len(exported_data["messages"]) == 3
        assert exported_data["messages"][0]["role"] == "system"
        assert "OVERSOLD_OPTIONS" in exported_data["messages"][1]["content"]
        assert "oversold options dynamics" in exported_data["messages"][2]["content"]

