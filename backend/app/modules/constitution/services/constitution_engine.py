"""Deterministic Constitution Engine."""

from collections.abc import Sequence

from backend.app.modules.constitution.domain.entities import (
    ConstitutionResult,
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import ConstitutionDecision, RuleCategory
from backend.app.modules.constitution.services.validators.base import BaseRuleValidator


class ConstitutionEngine:
    """Highest governing authority for SmartBuy trade validation."""

    def __init__(self, validators: Sequence[BaseRuleValidator]) -> None:
        self._validators = tuple(validators)

    async def validate(self, context: ValidationContext) -> ConstitutionResult:
        """Validate a context without external dependencies during evaluation."""

        evaluations: list[RuleEvaluation] = []
        decision = ConstitutionDecision.APPROVED

        for validator in self._validators:
            validator_evaluations = await validator.validate(context)
            evaluations.extend(validator_evaluations)
            decision = _promote_decision(decision, validator_evaluations)

        return ConstitutionResult(
            decision=decision,
            evaluations=evaluations,
            correlation_id=context.correlation_id,
        )


def _promote_decision(
    current_decision: ConstitutionDecision,
    evaluations: Sequence[RuleEvaluation],
) -> ConstitutionDecision:
    decision = current_decision
    for evaluation in evaluations:
        if evaluation.passed:
            continue
        if evaluation.category == RuleCategory.SYSTEM:
            return ConstitutionDecision.SYSTEM_FAILURE
        if evaluation.reason_code == "INVALID_STATE":
            decision = _max_decision(decision, ConstitutionDecision.INVALID_STATE)
        elif evaluation.reason_code == "INVALID_WORKFLOW":
            decision = _max_decision(decision, ConstitutionDecision.INVALID_WORKFLOW)
        elif evaluation.reason_code == "BLOCKED":
            decision = _max_decision(decision, ConstitutionDecision.BLOCKED)
        else:
            decision = _max_decision(decision, ConstitutionDecision.REJECTED)
    return decision


def _max_decision(
    left: ConstitutionDecision,
    right: ConstitutionDecision,
) -> ConstitutionDecision:
    priority = {
        ConstitutionDecision.APPROVED: 0,
        ConstitutionDecision.REJECTED: 1,
        ConstitutionDecision.BLOCKED: 2,
        ConstitutionDecision.INVALID_WORKFLOW: 3,
        ConstitutionDecision.INVALID_STATE: 4,
        ConstitutionDecision.SYSTEM_FAILURE: 5,
    }
    return right if priority[right] > priority[left] else left
