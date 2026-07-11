"""Strategy Health Service."""

from typing import Dict, List, Any


class StrategyHealthService:
    """Tracks latency, calculation errors, eligible strategy counts, and config validation failures."""

    def __init__(self) -> None:
        self._latencies: List[float] = []
        self._config_errors = 0
        self._eligible_count = 0
        self._rejected_count = 0
        self._scores: List[float] = []
        self._replay_count = 0

    def record_evaluation(self, duration_ms: float, eligible_cnt: int, rejected_cnt: int, scores: List[float]) -> None:
        """Track statistics of a single evaluation cycle."""
        self._latencies.append(duration_ms)
        if len(self._latencies) > 1000:
            self._latencies.pop(0)
            
        self._eligible_count = eligible_cnt
        self._rejected_count = rejected_cnt
        self._scores.extend(scores)
        if len(self._scores) > 2000:
            self._scores = self._scores[-2000:]

    def record_config_error(self) -> None:
        """Track configuration reloading errors count."""
        self._config_errors += 1

    def record_replay(self) -> None:
        """Track replay ticks count."""
        self._replay_count += 1

    def get_health_report(self) -> Dict[str, Any]:
        """Return composite system statistics."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        max_latency = max(self._latencies) if self._latencies else 0.0
        avg_score = sum(self._scores) / len(self._scores) if self._scores else 0.0

        return {
            "status": "HEALTHY" if self._config_errors == 0 else "DEGRADED",
            "average_evaluation_latency_ms": avg_latency,
            "max_evaluation_latency_ms": max_latency,
            "latest_eligible_count": self._eligible_count,
            "latest_rejected_count": self._rejected_count,
            "average_strategy_score": avg_score,
            "configuration_errors": self._config_errors,
            "historical_replays_processed": self._replay_count,
        }
