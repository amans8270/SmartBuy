"""Research Health Service."""

from typing import Dict, List, Any


class ResearchHealthService:
    """Tracks latency metrics, error frequencies, and execution times for multi-agent workflows."""

    def __init__(self) -> None:
        self._latencies: List[float] = []
        self._durations: List[float] = []
        self._agent_failure_count = 0
        self._agent_success_count = 0
        self._session_count = 0
        self._queue_depth = 0

    def record_agent_completion(self, latency_ms: float, success: bool) -> None:
        """Record diagnostic stats for single agent run."""
        self._latencies.append(latency_ms)
        if len(self._latencies) > 500:
            self._latencies.pop(0)

        if success:
            self._agent_success_count += 1
        else:
            self._agent_failure_count += 1

    def record_session_duration(self, duration_ms: float) -> None:
        """Record session compilation duration."""
        self._durations.append(duration_ms)
        if len(self._durations) > 200:
            self._durations.pop(0)
        self._session_count += 1

    def update_queue_depth(self, depth: int) -> None:
        """Update active session execution count."""
        self._queue_depth = depth

    def get_health_report(self) -> Dict[str, Any]:
        """Compile final research diagnostics report."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        max_latency = max(self._latencies) if self._latencies else 0.0
        avg_duration = sum(self._durations) / len(self._durations) if self._durations else 0.0
        
        total_runs = self._agent_success_count + self._agent_failure_count
        failure_rate = (self._agent_failure_count / total_runs) if total_runs > 0 else 0.0

        return {
            "status": "HEALTHY",
            "average_agent_latency_ms": avg_latency,
            "max_agent_latency_ms": max_latency,
            "average_research_duration_ms": avg_duration,
            "agent_failure_rate": failure_rate,
            "active_session_queue_depth": self._queue_depth,
            "total_sessions_executed": self._session_count,
        }
