"""Learning domain enums."""

from enum import StrEnum


class PostMortemOutcome(StrEnum):
    """Outcomes for post-mortem evaluations."""

    WIN = "WIN"
    LOSS = "LOSS"
    BREAKEVEN = "BREAKEVEN"


class DatasetFormat(StrEnum):
    """Export formats for training datasets."""

    JSONL = "jsonl"
    CSV = "csv"
