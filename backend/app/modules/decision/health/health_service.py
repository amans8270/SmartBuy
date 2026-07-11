"""Decision Health Service."""

from typing import Dict, List, Any


class HealthService:
    """Tracks latency metrics, recommendation outcomes, and error ratios for Decision Department."""

    def __init__(self) -> None:
        self._latencies: List[float] = []
        self._failures_count = 0
        self._rejections_count = 0
        self._recommendations_count = 0
        self._confidence_distribution: List[float] = []

    def record_decision_completion(self, duration_ms: float, recommendation: str, confidence: float) -> None:
        """Record diagnostic details for completed decision workflows."""
        self._latencies.append(duration_ms)
        if len(self._latencies) > 200:
            self._latencies.pop(0)

        self._confidence_distribution.append(confidence)
        if len(self._confidence_distribution) > 500:
            self._confidence_distribution.pop(0)

        if recommendation == "REJECT":
            self._rejections_count += 1
        else:
            self._recommendations_count += 1

    def record_decision_failure(self) -> None:
        """Record validation or exception failures."""
        self._failures_count += 1

    def get_health_report(self) -> Dict[str, Any]:
        """Compile decision engine health diagnostics report."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        
        total_runs = self._recommendations_count + self._rejections_count
        rejection_rate = (self._rejections_count / total_runs) if total_runs > 0 else 0.0
        
        # Calculate average confidence
        avg_confidence = sum(self._confidence_distribution) / len(self._confidence_distribution) if self._confidence_distribution else 0.0

        return {
            "status": "HEALTHY" if self._failures_count == 0 else "DEGRADED",
            "average_decision_latency_ms": avg_latency,
            "rejection_rate": rejection_rate,
            "total_recommendations_created": self._recommendations_count,
            "total_rejections_created": self._rejections_count,
            "average_calibrated_confidence": avg_confidence,
            "failed_decisions_count": self._failures_count,
        }
