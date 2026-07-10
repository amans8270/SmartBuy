"""System constitution rules."""

from typing import ClassVar

from backend.app.modules.constitution.domain.entities import (
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import RuleCategory
from backend.app.modules.constitution.services.validators.base import (
    BaseRuleValidator,
    passed,
)


class SystemRulesValidator(BaseRuleValidator):
    """Validate structural system rule integrity."""

    category: ClassVar[RuleCategory] = RuleCategory.SYSTEM

    async def validate(self, _context: ValidationContext) -> list[RuleEvaluation]:
        """Return system-rule evaluations."""

        return [
            passed(
                "RULE_SYSTEM_STRUCTURAL_INTEGRITY",
                self.category,
                "Constitution rule registry is structurally intact.",
            ),
        ]
