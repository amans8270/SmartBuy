"""Strategy engine domain enums."""

from enum import StrEnum


class Operator(StrEnum):
    """Operators for evaluating indicator conditions."""
    GT = "GT"
    LT = "LT"
    GTE = "GTE"
    LTE = "LTE"
    EQ = "EQ"
    CROSSES_ABOVE = "CROSSES_ABOVE"
    CROSSES_BELOW = "CROSSES_BELOW"


class LogicOperator(StrEnum):
    """Logical operators for grouping conditions."""
    AND = "AND"
    OR = "OR"
