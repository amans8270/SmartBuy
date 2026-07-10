"""Stateless condition evaluator checking static indicator snaps against rules."""

from typing import Union

import structlog

from backend.app.modules.strategy_engine.domain.conditions import (
    BaseCondition,
    CompositeCondition,
    IndicatorCondition,
    RegimeCondition,
)
from backend.app.modules.strategy_engine.domain.enums import LogicOperator, Operator

logger = structlog.get_logger(__name__)


class ConditionEvaluator:
    """Stateless engine to verify technical snaps and regimes against strategy rules."""

    def evaluate(self, condition: IndicatorCondition, market_data: dict) -> bool:
        """Compare a technical indicator snap against a target value or another indicator."""
        curr_x = market_data.get(condition.indicator)
        if curr_x is None:
            return False

        # Determine target threshold
        if isinstance(condition.value, str):
            curr_y = market_data.get(condition.value)
            if curr_y is None:
                return False
        else:
            curr_y = condition.value

        op = condition.operator

        if op == Operator.GT:
            return float(curr_x) > float(curr_y)
        elif op == Operator.LT:
            return float(curr_x) < float(curr_y)
        elif op == Operator.GTE:
            return float(curr_x) >= float(curr_y)
        elif op == Operator.LTE:
            return float(curr_x) <= float(curr_y)
        elif op == Operator.EQ:
            return float(curr_x) == float(curr_y)

        # Crossovers require historical reference
        elif op == Operator.CROSSES_ABOVE:
            prev_x = market_data.get(f"{condition.indicator}_prev")
            if prev_x is None:
                return False
            if isinstance(condition.value, str):
                prev_y = market_data.get(f"{condition.value}_prev")
                if prev_y is None:
                    return False
            else:
                prev_y = condition.value
            return float(curr_x) > float(curr_y) and float(prev_x) <= float(prev_y)

        elif op == Operator.CROSSES_BELOW:
            prev_x = market_data.get(f"{condition.indicator}_prev")
            if prev_x is None:
                return False
            if isinstance(condition.value, str):
                prev_y = market_data.get(f"{condition.value}_prev")
                if prev_y is None:
                    return False
            else:
                prev_y = condition.value
            return float(curr_x) < float(curr_y) and float(prev_x) >= float(prev_y)

        return False

    def evaluate_regime(self, condition: RegimeCondition, current_regime: str) -> bool:
        """Verify if current regime falls under allowed regimes."""
        if not current_regime:
            return False
        return current_regime.upper() in [r.upper() for r in condition.allowed_regimes]

    def evaluate_group(
        self,
        conditions: list[BaseCondition],
        market_data: dict,
        current_regime: str,
        logic: LogicOperator = LogicOperator.AND,
    ) -> bool:
        """Evaluate a list of rules recursively under logical AND/OR operations."""
        if not conditions:
            return True if logic == LogicOperator.AND else False

        for cond in conditions:
            # Polymorphic check based on type field
            if cond.type == "indicator":
                res = self.evaluate(cond, market_data)  # type: ignore[arg-type]
            elif cond.type == "regime":
                res = self.evaluate_regime(cond, current_regime)  # type: ignore[arg-type]
            elif cond.type == "composite":
                res = self.evaluate_group(
                    cond.conditions, market_data, current_regime, cond.logic  # type: ignore[attr-defined]
                )
            else:
                res = False

            if logic == LogicOperator.AND and not res:
                return False
            if logic == LogicOperator.OR and res:
                return True

        return True if logic == LogicOperator.AND else False
