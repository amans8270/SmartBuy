"""Market data validation logic."""

from datetime import UTC, datetime
from typing import Any

import structlog
from backend.app.modules.market_data.domain.entities import Tick
from backend.app.modules.market_data.exceptions import InvalidTickException

logger = structlog.get_logger(__name__)


class MarketValidator:
    """Validates data packets, formats, out-of-order timestamps, and duplicates."""

    def __init__(self) -> None:
        # Maps instrument symbol -> last processed tick details
        self._last_ticks: dict[str, dict[str, Any]] = {}

    def validate_tick(self, tick: Tick) -> bool:
        """Validate tick data packet. Throws InvalidTickException on failure."""
        symbol = tick.instrument.upper()

        # 1. Basic formatting checks
        if not symbol:
            raise InvalidTickException("Tick instrument symbol cannot be empty")
        if not tick.exchange:
            raise InvalidTickException("Tick exchange identifier cannot be empty")
        if tick.ltp <= 0:
            raise InvalidTickException(f"Tick price must be positive. Got {tick.ltp}")
        if tick.volume < 0:
            raise InvalidTickException(f"Tick volume must be non-negative. Got {tick.volume}")

        # 2. Timestamp sanity check (not in future beyond a reasonable network threshold, e.g. 5 minutes)
        now_utc = datetime.now(UTC)
        if tick.timestamp > now_utc and (tick.timestamp - now_utc).total_seconds() > 300:
            raise InvalidTickException(
                f"Tick timestamp {tick.timestamp} is in the future relative to {now_utc}"
            )

        last = self._last_ticks.get(symbol)
        if last:
            last_timestamp = last["timestamp"]
            # 3. Out of order detection
            if tick.timestamp < last_timestamp:
                raise InvalidTickException(
                    f"Out of order tick received. Current timestamp {tick.timestamp} "
                    f"is older than last processed timestamp {last_timestamp}"
                )
            # 4. Duplicate tick detection
            if (
                tick.timestamp == last_timestamp
                and tick.ltp == last["ltp"]
                and tick.volume == last["volume"]
                and tick.oi == last["oi"]
            ):
                raise InvalidTickException(
                    f"Duplicate tick detected for {symbol} at {tick.timestamp}"
                )

        # Update last processed state
        self._last_ticks[symbol] = {
            "timestamp": tick.timestamp,
            "ltp": tick.ltp,
            "volume": tick.volume,
            "oi": tick.oi,
        }
        return True

    def reset(self) -> None:
        """Clear validator sequence memory."""
        self._last_ticks.clear()
