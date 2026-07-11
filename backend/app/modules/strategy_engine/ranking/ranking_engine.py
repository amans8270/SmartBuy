"""Ranking Engine for sorting eligible strategies."""

from typing import List
from backend.app.modules.strategy_engine.domain.entities import StrategyEvaluationResult, StrategyRanking


class RankingEngine:
    """Sorts and ranks evaluated strategies based on eligibility status, matching score, and fallback execution priority."""

    def rank(self, results: List[StrategyEvaluationResult]) -> List[StrategyRanking]:
        """Rank eligible strategies. Higher score and lower priority number take precedence."""
        # Filter for eligible ones first
        eligible_results = [r for r in results if r.eligible]
        
        # Sort key: score (descending), priority (ascending, i.e., lower priority number first)
        sorted_results = sorted(
            eligible_results,
            key=lambda r: (-r.score, r.priority)
        )

        return [
            StrategyRanking(
                strategy=r.strategy_name,
                strategy_id=r.strategy_id,
                score=r.score,
                priority=r.priority,
            )
            for r in sorted_results
        ]
