"""Regime Health Service."""

from datetime import datetime
import time
from typing import Dict, List, Any


class RegimeHealthService:
    """Tracks latency, calculation errors, stability, and replay execution metrics."""

    def __init__(self) -> None:
        self._latencies: List[float] = []
        self._errors = 0
        self._changes = 0
        self._replays = 0
        self._last_change_at: datetime | None = None
        self._recent_regimes: List[str] = []

    def record_calculation(self, duration_ms: float) -> None:
        """Track calculation duration."""
        self._latencies.append(duration_ms)
        if len(self._latencies) > 1000:
            self._latencies.pop(0)

    def record_error(self) -> None:
        """Track execution error count."""
        self._errors += 1

    def record_change(self, new_regime: str) -> None:
        """Track transition events."""
        self._changes += 1
        self._last_change_at = datetime.now()
        self._recent_regimes.append(new_regime)
        if len(self._recent_regimes) > 10:
            self._recent_regimes.pop(0)

    def record_replay(self) -> None:
        """Track total historical replays."""
        self._replays += 1

    def get_health_report(self) -> Dict[str, Any]:
        """Return composite system statistics."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        max_latency = max(self._latencies) if self._latencies else 0.0

        # Confidence stability is checked by examining standard deviation of recent latencies or changes
        stability = "STABLE"
        if len(self._recent_regimes) >= 5:
            # If regime is changing rapidly, mark as volatile
            unique = len(set(self._recent_regimes[-5:]))
            if unique >= 3:
                stability = "VOLATILE_TRANSITIONS"

        return {
            "status": "HEALTHY" if self._errors == 0 else "DEGRADED",
            "average_latency_ms": avg_latency,
            "max_latency_ms": max_latency,
            "total_errors": self._errors,
            "regime_changes_detected": self._changes,
            "historical_replays_executed": self._replays,
            "last_regime_change_timestamp": self._last_change_at.isoformat() if self._last_change_at else None,
            "confidence_stability": stability,
            "recent_regimes_path": self._recent_regimes,
        }
