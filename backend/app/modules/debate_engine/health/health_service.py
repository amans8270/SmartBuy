"""Debate Health Service."""

from typing import Dict, List, Any


class HealthService:
    """Tracks latency metrics, error frequencies, and consensus outcomes for debate workflows."""

    def __init__(self) -> None:
        self._latencies: List[float] = []
        self._agent_times: List[float] = []
        self._completed_debates = 0
        self._total_debates = 0
        self._consensus_outcomes: List[str] = []

    def record_agent_time(self, time_ms: float) -> None:
        """Record diagnostic stats for single debate agent execution."""
        self._agent_times.append(time_ms)
        if len(self._agent_times) > 300:
            self._agent_times.pop(0)

    def record_debate_completion(self, duration_ms: float, outcome: str) -> None:
        """Record session compilation duration and consensus outcome."""
        self._latencies.append(duration_ms)
        if len(self._latencies) > 100:
            self._latencies.pop(0)
        self._consensus_outcomes.append(outcome)
        if len(self._consensus_outcomes) > 100:
            self._consensus_outcomes.pop(0)
        self._completed_debates += 1

    def record_debate_started(self) -> None:
        """Record when a debate session starts."""
        self._total_debates += 1

    def get_health_report(self) -> Dict[str, Any]:
        """Compile final debate health diagnostics report."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        avg_agent_time = sum(self._agent_times) / len(self._agent_times) if self._agent_times else 0.0
        
        completion_rate = (self._completed_debates / self._total_debates) if self._total_debates > 0 else 0.0
        
        # consensus quality: ratio of PASSED results in the last 100 sessions
        passed_count = sum(1 for o in self._consensus_outcomes if o == "PASSED")
        consensus_quality = (passed_count / len(self._consensus_outcomes)) if self._consensus_outcomes else 1.0

        return {
            "status": "HEALTHY",
            "average_debate_latency_ms": avg_latency,
            "average_agent_execution_time_ms": avg_agent_time,
            "debate_completion_rate": completion_rate,
            "consensus_quality_ratio": consensus_quality,
            "total_debates_started": self._total_debates,
            "total_debates_completed": self._completed_debates,
        }
