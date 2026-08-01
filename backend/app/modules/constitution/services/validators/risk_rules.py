"""Risk constitution rules."""

from typing import ClassVar

from backend.app.modules.constitution.domain.entities import (
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import RuleCategory
from backend.app.modules.constitution.services.validators.base import (
    BaseRuleValidator,
    failed,
    passed,
)


class RiskRulesValidator(BaseRuleValidator):
    """Validate risk-assessment preconditions."""

    category: ClassVar[RuleCategory] = RuleCategory.RISK

    def __init__(self, min_rr: float = 2.0) -> None:
        """R:R floor, unified with RiskDepartment (settings.risk_min_rr)."""
        self._min_rr = float(min_rr) if min_rr and min_rr > 0 else 2.0

    async def validate(self, context: ValidationContext) -> list[RuleEvaluation]:
        """Return risk-rule evaluations."""

        return [
            self._validate_daily_loss_remaining(context),
            self._validate_calculated_quantity(context),
            self._validate_risk_reward_ratio(context),
        ]

    def _validate_daily_loss_remaining(self, context: ValidationContext) -> RuleEvaluation:
        risk_data = context.risk_assessment_data
        if risk_data is None:
            return failed(
                "RULE_RISK_DAILY_LOSS_REMAINING",
                self.category,
                "RISK_ASSESSMENT_REQUIRED",
                "Risk assessment data is required.",
            )
        if risk_data.daily_loss_remaining <= 0:
            return failed(
                "RULE_RISK_DAILY_LOSS_REMAINING",
                self.category,
                "DAILY_LOSS_LIMIT_EXHAUSTED",
                "Daily loss remaining must be positive.",
            )
        return passed(
            "RULE_RISK_DAILY_LOSS_REMAINING",
            self.category,
            "Daily loss remaining is positive.",
        )

    def _validate_calculated_quantity(self, context: ValidationContext) -> RuleEvaluation:
        risk_data = context.risk_assessment_data
        if risk_data is None:
            return failed(
                "RULE_RISK_CALCULATED_QUANTITY",
                self.category,
                "RISK_ASSESSMENT_REQUIRED",
                "Risk assessment data is required.",
            )
        if risk_data.calculated_quantity <= 0:
            return failed(
                "RULE_RISK_CALCULATED_QUANTITY",
                self.category,
                "INVALID_CALCULATED_QUANTITY",
                "Calculated quantity must be positive.",
            )
        return passed(
            "RULE_RISK_CALCULATED_QUANTITY",
            self.category,
            "Calculated quantity is positive.",
        )

    def _validate_risk_reward_ratio(self, context: ValidationContext) -> RuleEvaluation:
        rec_data = getattr(context, "recommendation_data", None)
        if rec_data is None:
            return passed(
                "RULE_RISK_MIN_RR_RATIO",
                self.category,
                "Recommendation data absent, skipping R:R ratio check.",
            )

        entry = getattr(rec_data, "entry_price", 0.0) or 0.0
        stop = getattr(rec_data, "stop_loss", 0.0) or 0.0
        target = getattr(rec_data, "target_1", 0.0) or 0.0

        if entry <= 0 or stop <= 0 or target <= 0 or entry == stop:
            return passed(
                "RULE_RISK_MIN_RR_RATIO",
                self.category,
                "Incomplete price targets, skipping R:R ratio check.",
            )

        risk = abs(entry - stop)
        reward = abs(target - entry)
        rr_ratio = reward / risk if risk > 0 else 0.0

        if rr_ratio < self._min_rr:
            return failed(
                "RULE_RISK_MIN_RR_RATIO",
                self.category,
                "SUBPAR_RISK_REWARD_RATIO",
                f"Risk to reward ratio {rr_ratio:.2f}:1 is below the minimum required {self._min_rr}:1 threshold.",
            )

        return passed(
            "RULE_RISK_MIN_RR_RATIO",
            self.category,
            f"Risk to reward ratio {rr_ratio:.2f}:1 meets minimum {self._min_rr}:1 threshold.",
        )

