"""Base analyzer class."""

from abc import ABC, abstractmethod
from typing import Any


class BaseAnalyzer(ABC):
    """Abstract base class for all market sub-analyzers."""

    @abstractmethod
    async def analyze(self, data: dict[str, Any]) -> Any:
        """Run analysis on the input dataset."""
        pass
