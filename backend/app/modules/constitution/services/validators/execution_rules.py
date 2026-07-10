"""Execution constitution rules."""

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


class ExecutionRulesValidator(BaseRuleValidator):
    """Validate execution readiness."""

    category: ClassVar[RuleCategory] = RuleCategory.EXECUTION

    async def validate(self, context: ValidationContext) -> list[RuleEvaluation]:
        """Return execution-rule evaluations."""

        trade_request = context.trade_request
        if trade_request is None:
            return [
                failed(
                    "RULE_EXECUTION_BROKER_CONNECTED",
                    self.category,
                    "TRADE_REQUEST_REQUIRED",
                    "Trade request is required to validate broker connectivity.",
                ),
            ]
        if not trade_request.broker_connected:
            return [
                failed(
                    "RULE_EXECUTION_BROKER_CONNECTED",
                    self.category,
                    "BROKER_NOT_CONNECTED",
                    "Broker connection must be active before execution.",
                ),
            ]
        return [
            passed(
                "RULE_EXECUTION_BROKER_CONNECTED",
                self.category,
                "Broker connection flag is active.",
            ),
        ]
