"""Market regime domain enums — extended with 12 primary regimes."""

from enum import StrEnum


class MarketRegime(StrEnum):
    """Primary market regime classification.

    Canonical values (used by RegimeCoordinator):
        TRENDING_BULLISH, TRENDING_BEARISH, RANGE_BOUND, BREAKOUT, BREAKDOWN,
        REVERSAL, HIGH_VOLATILITY, LOW_VOLATILITY, EXPIRY_DAY, NEWS_DRIVEN,
        LUNCH_SESSION, CLOSING_SESSION

    Legacy aliases (used by RegimeDetector — preserved for backward compatibility):
        TRENDING_UP → "TRENDING_UP"
        TRENDING_DOWN → "TRENDING_DOWN"
        RANGE → "RANGE"

    Note: Legacy values intentionally preserve their original string values so that
    existing DB records, integration tests, and API consumers are unaffected.
    """

    # ── Canonical regimes (used by the new RegimeCoordinator) ─────────────────
    TRENDING_BULLISH = "TRENDING_BULLISH"
    TRENDING_BEARISH = "TRENDING_BEARISH"
    RANGE_BOUND = "RANGE_BOUND"
    BREAKOUT = "BREAKOUT"
    BREAKDOWN = "BREAKDOWN"
    REVERSAL = "REVERSAL"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"
    LOW_VOLATILITY = "LOW_VOLATILITY"
    EXPIRY_DAY = "EXPIRY_DAY"
    NEWS_DRIVEN = "NEWS_DRIVEN"
    LUNCH_SESSION = "LUNCH_SESSION"
    CLOSING_SESSION = "CLOSING_SESSION"

    # ── Legacy values (used by the old RegimeDetector — do NOT remove) ────────
    TRENDING_UP = "TRENDING_UP"
    TRENDING_DOWN = "TRENDING_DOWN"
    RANGE = "RANGE"


class TrendStrength(StrEnum):
    """Qualitative trend strength level."""

    STRONG = "STRONG"
    MODERATE = "MODERATE"
    WEAK = "WEAK"
    NONE = "NONE"


class VolatilityLevel(StrEnum):
    """Quantitative volatility tier."""

    VERY_HIGH = "VERY_HIGH"
    HIGH = "HIGH"
    NORMAL = "NORMAL"
    LOW = "LOW"
    VERY_LOW = "VERY_LOW"


class LiquidityGrade(StrEnum):
    """Market liquidity quality grade."""

    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    AVERAGE = "AVERAGE"
    POOR = "POOR"


class OptionFlowBias(StrEnum):
    """Inferred option-market participant bias."""

    LONG_BUILDUP = "LONG_BUILDUP"
    SHORT_BUILDUP = "SHORT_BUILDUP"
    LONG_UNWINDING = "LONG_UNWINDING"
    SHORT_COVERING = "SHORT_COVERING"
    AGGRESSIVE_CALL_WRITING = "AGGRESSIVE_CALL_WRITING"
    AGGRESSIVE_PUT_WRITING = "AGGRESSIVE_PUT_WRITING"
    NEUTRAL = "NEUTRAL"


class TradingSession(StrEnum):
    """NSE intraday trading session windows (IST)."""

    OPENING = "OPENING"              # 09:15–09:30
    MORNING_TREND = "MORNING_TREND"  # 09:30–11:30
    MID_SESSION = "MID_SESSION"      # 11:30–13:00
    LUNCH = "LUNCH"                  # 13:00–13:45
    AFTERNOON = "AFTERNOON"          # 13:45–15:00
    CLOSING = "CLOSING"              # 15:00–15:30
    POST_MARKET = "POST_MARKET"      # 15:30+


class MarketQualityGrade(StrEnum):
    """Composite market quality grade (A = best, F = worst)."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


class RiskGrade(StrEnum):
    """Overall trading risk level for the current regime."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


class MarketStructure(StrEnum):
    """Market microstructure pattern."""

    HIGHER_HIGH = "HIGHER_HIGH"
    HIGHER_LOW = "HIGHER_LOW"
    LOWER_HIGH = "LOWER_HIGH"
    LOWER_LOW = "LOWER_LOW"
    BREAK_OF_STRUCTURE = "BREAK_OF_STRUCTURE"
    CHANGE_OF_CHARACTER = "CHANGE_OF_CHARACTER"
    COMPRESSION = "COMPRESSION"
    EXPANSION = "EXPANSION"
    IMPULSE = "IMPULSE"
    CORRECTION = "CORRECTION"
