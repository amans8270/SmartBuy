"""Trade Opportunity Engine domain enums."""

from enum import StrEnum


class OpportunityStatus(StrEnum):
    """Lifecycle states of a trade opportunity candidate."""
    NEW = "NEW"
    VALIDATED = "VALIDATED"
    SCORED = "SCORED"
    PRIORITIZED = "PRIORITIZED"
    PUBLISHED = "PUBLISHED"
    RESEARCH_STARTED = "RESEARCH_STARTED"
    ARCHIVED = "ARCHIVED"


class OpportunityPriority(StrEnum):
    """Opportunity priorities based on score tiers."""
    PRIORITY_1 = "PRIORITY_1"  # Score > 95 (Immediate AI review)
    PRIORITY_2 = "PRIORITY_2"  # Score 90-95 (High priority)
    PRIORITY_3 = "PRIORITY_3"  # Score 80-89 (Normal priority)
    DISCARDED = "DISCARDED"    # Score < 80 (Discarded)


class OpportunityType(StrEnum):
    """The type/pattern classifications of detected opportunities."""
    VWAP_BOUNCE = "VWAP_BOUNCE"
    BREAKOUT = "BREAKOUT"
    BREAKDOWN = "BREAKDOWN"
    RETEST = "RETEST"
    TREND_CONTINUATION = "TREND_CONTINUATION"
    MOMENTUM_EXPANSION = "MOMENTUM_EXPANSION"
    RANGE_REVERSAL = "RANGE_REVERSAL"
    LIQUIDITY_SWEEP = "LIQUIDITY_SWEEP"
    ORDER_BLOCK_TEST = "ORDER_BLOCK_TEST"
    EXPIRY_MOMENTUM = "EXPIRY_MOMENTUM"
    GAP_CONTINUATION = "GAP_CONTINUATION"
    GAP_REVERSAL = "GAP_REVERSAL"
    SMART_MONEY_ENTRY = "SMART_MONEY_ENTRY"
    OI_SHIFT = "OI_SHIFT"
    IV_EXPANSION = "IV_EXPANSION"
