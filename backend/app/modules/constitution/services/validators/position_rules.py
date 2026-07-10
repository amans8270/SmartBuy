"""Position constitution rules."""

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


class PositionRulesValidator(BaseRuleValidator):
    """Validate position lifecycle edge cases."""

    category: ClassVar[RuleCategory] = RuleCategory.POSITION
    allowed_position_statuses: ClassVar[frozenset[str]] = frozenset(
        {"OPEN", "ACTIVE", "PENDING", "EXITING", "CLOSED"},
    )

    async def validate(self, context: ValidationContext) -> list[RuleEvaluation]:
        """Return position-rule evaluations."""

        position = context.active_position
        if position is None:
            return [
                passed(
                    "RULE_POSITION_LIFECYCLE",
                    self.category,
                    "No position lifecycle edge case is present.",
                ),
            ]
        if position.status not in self.allowed_position_statuses:
            return [
                failed(
                    "RULE_POSITION_LIFECYCLE",
                    self.category,
                    "INVALID_POSITION_STATUS",
                    f"Unsupported active position status {position.status}.",
                ),
            ]
        return [
            passed(
                "RULE_POSITION_LIFECYCLE",
                self.category,
                "Position lifecycle data is structurally valid.",
            ),
        ]
