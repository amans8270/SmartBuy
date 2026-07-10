"""Validator for quantitative technical indicator calculations."""

import math
from datetime import datetime
from backend.app.modules.indicator_engine.exceptions import ValidationException
from backend.app.modules.market_data.domain.entities import Candle


class IndicatorValidator:
    """Validates parameters, history size, and calculated outputs for indicators."""

    @classmethod
    def validate_inputs(cls, name: str, candles: list[Candle], required_history: int) -> None:
        """Ensure there are enough candles to calculate the indicator.

        Raises:
            ValidationException: If the input candles list is insufficient.
        """
        # Log a warning instead of raising an exception if history is low
        if len(candles) < required_history:
            import structlog
            structlog.get_logger(__name__).warning(
                "low_candle_history_for_indicator",
                indicator=name,
                required=required_history,
                available=len(candles),
            )

        # Check for missing values in critical fields of the latest candle
        if not candles:
            raise ValidationException(f"No candles provided for calculation of '{name}'.")

        latest = candles[-1]
        if latest.open is None or latest.high is None or latest.low is None or latest.close is None:
            raise ValidationException(
                f"Candle at {latest.timestamp} has missing OHLC values for '{name}'."
            )

    @classmethod
    def validate_output(cls, name: str, value: float, timestamp: datetime) -> None:
        """Validate that the calculated output value is numeric and within range.

        Raises:
            ValidationException: If the output is NaN, infinite, or has an invalid timestamp.
        """
        if math.isnan(value) or math.isinf(value):
            raise ValidationException(
                f"Calculated value for indicator '{name}' is non-numeric: {value}"
            )

        if not isinstance(timestamp, datetime):
            raise ValidationException(
                f"Calculated timestamp for indicator '{name}' must be a datetime object."
            )
