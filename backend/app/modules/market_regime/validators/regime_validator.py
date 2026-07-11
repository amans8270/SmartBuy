"""Regime Validator."""

from datetime import datetime
from backend.app.modules.market_regime.domain.entities import MarketRegimeResult, RegimeContext
from backend.app.modules.market_regime.domain.exceptions import ValidationException


class RegimeValidator:
    """Validates the inputs, outputs, and consistency of the regime classification process."""

    def validate_context(self, context: RegimeContext) -> None:
        """Verify context has all necessary data to calculate a regime classification."""
        if not context.symbol:
            raise ValidationException("Symbol is missing from classification context")
        if not context.timeframe:
            raise ValidationException("Timeframe is missing from classification context")
        if not context.candles:
            raise ValidationException("No candle history found in context")
        if not context.indicator_set:
            raise ValidationException("Indicator set is missing from context")

        # Check timestamp consistency
        latest_candle_time = context.candles[-1].timestamp
        if abs((context.timestamp - latest_candle_time).total_seconds()) > 86400:
            raise ValidationException(
                f"Context timestamp ({context.timestamp}) is out of sync with latest candle ({latest_candle_time})"
            )

        # Check instrument consistency in candles
        for i, c in enumerate(context.candles):
            if c.instrument.upper() != context.symbol.upper():
                raise ValidationException(
                    f"Candle index {i} instrument ({c.instrument}) does not match context symbol ({context.symbol})"
                )

    def validate_result(self, result: MarketRegimeResult) -> None:
        """Verify the resolved classification output matches core business constraints."""
        if not result.regime:
            raise ValidationException("No primary regime determined in result")
        
        if not (0.0 <= result.confidence <= 100.0):
            raise ValidationException(f"Confidence score {result.confidence} is out of bounds (0-100)")
        
        if not result.quality:
            raise ValidationException("Composite quality grade is missing from result")

        if not result.risk:
            raise ValidationException("Overall risk level is missing from result")
