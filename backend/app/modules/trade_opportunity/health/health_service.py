"""Opportunity Health Service."""

from typing import Dict, List, Any


class OpportunityHealthService:
    """Tracks latency metrics, candidate volume, duplicate rates, and processing queues."""

    def __init__(self) -> None:
        self._latencies: List[float] = []
        self._duplicate_count = 0
        self._total_scans = 0
        self._scores: List[float] = []
        self._queue_depth = 0

    def record_scan(self, duration_ms: float, is_duplicate: bool, scores: List[float]) -> None:
        """Track statistics of a scanning cycle."""
        self._latencies.append(duration_ms)
        if len(self._latencies) > 1000:
            self._latencies.pop(0)

        self._total_scans += 1
        if is_duplicate:
            self._duplicate_count += 1
            
        self._scores.extend(scores)
        if len(self._scores) > 2000:
            self._scores = self._scores[-2000:]

    def update_queue_depth(self, depth: int) -> None:
        """Update active queue depth."""
        self._queue_depth = depth

    def get_health_report(self) -> Dict[str, Any]:
        """Return composite system statistics."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        max_latency = max(self._latencies) if self._latencies else 0.0
        avg_score = sum(self._scores) / len(self._scores) if self._scores else 0.0
        dup_rate = (self._duplicate_count / self._total_scans) if self._total_scans > 0 else 0.0

        return {
            "status": "HEALTHY",
            "average_detection_latency_ms": avg_latency,
            "max_detection_latency_ms": max_latency,
            "duplicate_rate": dup_rate,
            "average_opportunity_score": avg_score,
            "active_queue_depth": self._queue_depth,
            "total_scans_processed": self._total_scans,
        }
