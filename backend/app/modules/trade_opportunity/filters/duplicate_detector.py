"""Duplicate Opportunity Detector."""

from typing import Dict, Any, Tuple
import structlog

logger = structlog.get_logger(__name__)


class DuplicateDetector:
    """Blocks redundant candidate alerts unless price, regime, or scores shift significantly."""

    def __init__(self) -> None:
        # Cache of active candidates: key -> (price, regime, score)
        self._active_registry: Dict[str, Tuple[float, str, float]] = {}

    def _get_key(self, instrument: str, option: str, strategy: str) -> str:
        return f"{instrument.upper()}:{option.upper()}:{strategy.upper().replace(' ', '')}"

    def check_and_update(
        self,
        instrument: str,
        option: str,
        strategy: str,
        current_price: float,
        current_regime: str,
        new_score: float,
    ) -> bool:
        """Return True if the opportunity is unique/material, False if it is a duplicate."""
        key = self._get_key(instrument, option, strategy)
        
        if key not in self._active_registry:
            # First time seeing this candidate. Record and approve!
            self._active_registry[key] = (current_price, current_regime, new_score)
            return True

        last_price, last_regime, last_score = self._active_registry[key]

        # 1. Price moved significantly (>= 2%)
        price_moved = False
        if last_price > 0.0:
            price_moved = (abs(current_price - last_price) / last_price) >= 0.02

        # 2. Market regime changed
        regime_changed = last_regime.upper() != current_regime.upper()

        # 3. Opportunity score changed materially (>= 5 points)
        score_changed = abs(new_score - last_score) >= 5.0

        if price_moved or regime_changed or score_changed:
            # Opportunity has updated details. Record new stats and approve!
            self._active_registry[key] = (current_price, current_regime, new_score)
            logger.info(
                "duplicate_detector_updates_materialized",
                key=key,
                price_moved=price_moved,
                regime_changed=regime_changed,
                score_changed=score_changed,
            )
            return True

        # Pure duplicate! Block it.
        logger.debug("duplicate_opportunity_blocked", key=key)
        return False

    def clear(self) -> None:
        """Clear cache (e.g. at end of day or new session)."""
        self._active_registry.clear()
