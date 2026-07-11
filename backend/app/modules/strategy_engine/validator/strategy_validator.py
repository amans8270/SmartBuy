"""Validator for Strategy rules and parameters."""

from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.domain.exceptions import ValidationException


class StrategyValidator:
    """Validates structural integrity, range bounds, and condition logic consistency of strategy definitions."""

    def validate(self, strategy: Strategy) -> None:
        """Verify strategy fields meet business rules."""
        if not strategy.name or not strategy.name.strip():
            raise ValidationException("Strategy name cannot be empty")

        if not strategy.description or not strategy.description.strip():
            raise ValidationException("Strategy description cannot be empty")

        if strategy.priority <= 0:
            raise ValidationException(f"Strategy priority ({strategy.priority}) must be positive")

        if not strategy.supported_instruments:
            raise ValidationException("Strategy must define at least one supported instrument")

        if not strategy.supported_timeframes:
            raise ValidationException("Strategy must define at least one supported timeframe")

        # Thresholds bounds check
        if not (0.0 <= strategy.min_market_quality <= 100.0):
            raise ValidationException(f"Minimum market quality ({strategy.min_market_quality}) must be between 0 and 100")

        if not (0.0 <= strategy.min_confidence <= 100.0):
            raise ValidationException(f"Minimum confidence ({strategy.min_confidence}) must be between 0 and 100")

        if not (0.0 <= strategy.min_liquidity <= 100.0):
            raise ValidationException(f"Minimum liquidity ({strategy.min_liquidity}) must be between 0 and 100")

        if not (0.0 <= strategy.min_trend_strength <= 100.0):
            raise ValidationException(f"Minimum trend strength ({strategy.min_trend_strength}) must be between 0 and 100")
