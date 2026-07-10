"""Base constitution validator contract."""

from abc import ABC, abstractmethod
from typing import ClassVar

from backend.app.modules.constitution.domain.entities import (
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import RuleCategory


class BaseRuleValidator(ABC):
    """Strategy contract for a constitution rule validator."""

    category: ClassVar[RuleCategory]

    @abstractmethod
    async def validate(self, context: ValidationContext) -> list[RuleEvaluation]:
        """Return evaluations for the rules owned by this validator."""


def passed(rule_id: str, category: RuleCategory, message: str) -> RuleEvaluation:
    """Create a passing evaluation."""

    return RuleEvaluation(
        rule_id=rule_id,
        category=category,
        passed=True,
        message=message,
    )


def failed(
    rule_id: str,
    category: RuleCategory,
    reason_code: str,
    message: str,
) -> RuleEvaluation:
    """Create a failing evaluation."""

    return RuleEvaluation(
        rule_id=rule_id,
        category=category,
        passed=False,
        reason_code=reason_code,
        message=message,
    )
