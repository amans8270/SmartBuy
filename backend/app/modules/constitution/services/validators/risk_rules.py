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

    async def validate(self, context: ValidationContext) -> list[RuleEvaluation]:
        """Return risk-rule evaluations."""

        return [
            self._validate_daily_loss_remaining(context),
            self._validate_calculated_quantity(context),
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
