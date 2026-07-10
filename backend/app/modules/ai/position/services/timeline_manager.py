"""Timeline manager for tracking active position duration and tick price action."""

from datetime import datetime, UTC
from typing import Sequence


class TimelineManager:
    """Tracks elapsed duration and maintains a tick price buffer to summarize recent market action."""

    def __init__(self, max_ticks: int = 60) -> None:
        self._max_ticks = max_ticks
        self._tick_buffer: list[tuple[datetime, float]] = []

    def record_tick(self, timestamp: datetime, price: float) -> None:
        """Record a new tick and keep the buffer size within limit."""
        self._tick_buffer.append((timestamp, price))
        if len(self._tick_buffer) > self._max_ticks:
            self._tick_buffer.pop(0)

    def get_elapsed_minutes(self, entry_time: datetime, now: datetime) -> float:
        """Calculate elapsed minutes since the position was opened."""
        delta = now - entry_time
        return max(0.0, delta.total_seconds() / 60.0)

    def get_market_action_summary(self) -> str:
        """Analyze tick history to describe recent price action."""
        if len(self._tick_buffer) < 5:
            return "Consolidating in range (insufficient tick history)"

        prices = [p for _, p in self._tick_buffer]
        recent_prices = prices[-10:]  # Last 10 ticks
        first_p = recent_prices[0]
        last_p = recent_prices[-1]
        max_p = max(recent_prices)
        min_p = min(recent_prices)

        # Basic movement analysis
        pct_change = ((last_p - first_p) / first_p) * 100.0 if first_p > 0 else 0.0

        # Check stalling at high
        if last_p < max_p and abs(last_p - max_p) / max_p < 0.001 and pct_change < 0.05:
            # High was reached but price is stalling
            return "Stalling near local resistance"

        # Check decline
        if pct_change < -0.2:
            return f"Under pressure, price declining ({pct_change:.2f}%)"

        # Check rising
        if pct_change > 0.2:
            return f"Bullish momentum, price rising ({pct_change:.2f}%)"

        # Check consolidation
        price_range = ((max_p - min_p) / min_p) * 100.0 if min_p > 0 else 0.0
        if price_range < 0.15:
            return "Consolidating in tight range"

        return "Consolidating in neutral range"

    def clear(self) -> None:
        """Reset the tick buffer."""
        self._tick_buffer.clear()
