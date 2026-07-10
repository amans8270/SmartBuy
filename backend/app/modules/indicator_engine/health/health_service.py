"""Indicator health service implementation."""

import time


class IndicatorHealthService:
    """Monitors performance and calculation metrics of the Indicator Engine."""

    def __init__(self) -> None:
        self.latency_ms: float = 0.0
        self.indicators_per_sec: float = 0.0
        self.queue_size: int = 0
        self.replay_speed: float = 1.0
        self.dependency_failures: int = 0
        self.calculation_failures: int = 0
        self.total_calculations: int = 0

    def record_calculation(self, duration_ms: float, count: int) -> None:
        """Record a successful execution batch."""
        self.latency_ms = duration_ms
        self.total_calculations += count
        if duration_ms > 0:
            self.indicators_per_sec = count / (duration_ms / 1000.0)
        else:
            self.indicators_per_sec = 0.0

    def record_dependency_failure(self) -> None:
        """Increment dependency failure counter."""
        self.dependency_failures += 1

    def record_calculation_failure(self) -> None:
        """Increment calculation failure counter."""
        self.calculation_failures += 1

    def set_queue_size(self, size: int) -> None:
        """Update queue size state."""
        self.queue_size = size

    def set_replay_speed(self, speed: float) -> None:
        """Update replay speed multiplier."""
        self.replay_speed = speed

    def get_health_report(self) -> dict:
        """Returns indicators performance status metrics."""
        return {
            "status": "HEALTHY" if self.calculation_failures < 5 else "DEGRADED",
            "calculation_latency_ms": self.latency_ms,
            "indicators_per_second": self.indicators_per_sec,
            "queue_size": self.queue_size,
            "replay_speed": self.replay_speed,
            "dependency_failures": self.dependency_failures,
            "calculation_failures": self.calculation_failures,
            "total_calculations": self.total_calculations,
        }
