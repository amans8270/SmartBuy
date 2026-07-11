"""Priority Engine."""

from typing import Tuple
from backend.app.modules.trade_opportunity.domain.enums import OpportunityPriority
from backend.app.modules.trade_opportunity.domain.exceptions import PriorityException


class PriorityEngine:
    """Assigns priority rankings to opportunity candidates based on quality score tiers."""

    def assign(self, score: float) -> Tuple[int, OpportunityPriority]:
        """Categorize score into priority integer (1-3) or Discard status."""
        if not (0.0 <= score <= 100.0):
            raise PriorityException(f"Score ({score}) is out of bounds [0.0, 100.0]")

        if score >= 95.0:
            return 1, OpportunityPriority.PRIORITY_1
        elif score >= 90.0:
            return 2, OpportunityPriority.PRIORITY_2
        elif score >= 80.0:
            return 3, OpportunityPriority.PRIORITY_3
        else:
            return 4, OpportunityPriority.DISCARDED
