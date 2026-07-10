"""Training dataset builder for fine-tuning local LLMs."""

import os
import json
import uuid
import structlog
from typing import Any, Optional

from backend.app.modules.learning.domain.entities import LearningDatasetEntry, PostMortem
from backend.app.modules.learning.repositories.dataset_repository import DatasetRepository

logger = structlog.get_logger(__name__)


class DatasetBuilder:
    """Formats post-mortem analysis into standard JSONL structure for local LLM fine-tuning."""

    def __init__(self, dataset_repository: DatasetRepository, export_path: str = "data/learning_datasets") -> None:
        self._dataset_repository = dataset_repository
        self._export_path = export_path

    async def build_entry(
        self,
        position: Any,
        recommendation: Optional[Any],
        research_report: Optional[Any],
        post_mortem: PostMortem,
    ) -> LearningDatasetEntry:
        """Construct a fine-tuning dataset entry and persist it to DB and file storage."""
        bias = getattr(research_report, "overall_bias", "NEUTRAL")
        opt_type = getattr(position, "option_type", "CE")
        entry_price = getattr(position, "entry_price", 0.0)
        exit_price = getattr(position, "exit_price", 0.0)
        pnl = getattr(position, "pnl", 0.0)
        outcome = "WIN" if pnl > 0 else ("LOSS" if pnl < 0 else "BREAKEVEN")

        # Define system and user message contents
        system_content = (
            "You are a trading analysis AI. You evaluate completed options trades and "
            "provide deep post-mortem insights explaining why the thesis succeeded or failed."
        )

        user_content = (
            f"Please analyze this completed trade:\n"
            f"- Research Thesis: {bias}\n"
            f"- Option Type: {opt_type}\n"
            f"- Entry Price: {entry_price:.2f}, Exit Price: {exit_price:.2f}\n"
            f"- Trade P&L: {pnl:.2f} ({outcome})\n"
            f"- Indicators at entry: {post_mortem.indicator_snapshot}\n"
            f"- Failure reasons: {', '.join(post_mortem.failure_reasons)}"
        )

        assistant_content = f"Post-Mortem Analysis:\n{post_mortem.analysis_text}"

        # JSONL format for OpenAI / local fine-tuning
        entry_data = {
            "messages": [
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_content},
                {"role": "assistant", "content": assistant_content},
            ]
        }

        # Create entity
        dataset_entry = LearningDatasetEntry(
            entry_id=uuid.uuid4(),
            dataset_name="post_mortem",
            trade_id=position.position_id,
            correlation_id=position.correlation_id,
            entry_data=entry_data,
            format="jsonl",
        )

        # 1. Save to DB
        await self._dataset_repository.save(dataset_entry)

        # 2. Export to local JSONL file
        try:
            self._export_to_file(entry_data)
        except Exception as exc:
            logger.exception("dataset_builder_file_export_failed", path=self._export_path, error=str(exc))

        return dataset_entry

    def _export_to_file(self, entry_data: dict[str, Any]) -> None:
        """Append the JSONL entry to the export file."""
        os.makedirs(self._export_path, exist_ok=True)
        file_path = os.path.join(self._export_path, "post_mortem_training.jsonl")

        with open(file_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry_data) + "\n")

        logger.info("dataset_builder_exported_to_file", file_path=file_path)
