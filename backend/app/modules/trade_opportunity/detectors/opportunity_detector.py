"""Abstract base class for all opportunity detectors."""

from abc import ABC, abstractmethod
from typing import Dict, List, Any


class OpportunityDetector(ABC):
    """Abstract interface defining the contract for independent trading pattern detectors."""

    @abstractmethod
    def detect(self, symbol: str, market_data: Dict[str, float]) -> List[Dict[str, Any]]:
        """Scan flat market data metrics to discover candidate strategy setups."""
        pass
