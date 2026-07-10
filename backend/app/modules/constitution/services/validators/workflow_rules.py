"""Workflow constitution rules."""

from typing import ClassVar

from backend.app.core.state_machine import StateTransitionMatrix, SystemState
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


class WorkflowRulesValidator(BaseRuleValidator):
    """Validate state-machine workflow preconditions."""

    category: ClassVar[RuleCategory] = RuleCategory.WORKFLOW

    def __init__(self, transition_matrix: StateTransitionMatrix | None = None) -> None:
        self._transition_matrix = transition_matrix or StateTransitionMatrix()

    async def validate(self, context: ValidationContext) -> list[RuleEvaluation]:
        """Return workflow-rule evaluations."""

        if context.current_system_state != SystemState.CONSTITUTION_VALIDATION:
            return [
                failed(
                    "RULE_WORKFLOW_CONSTITUTION_VALIDATION",
                    self.category,
                    "INVALID_WORKFLOW",
                    "Constitution validation may only run in CONSTITUTION_VALIDATION state.",
                ),
            ]
        allowed_next_states = self._transition_matrix.get_allowed_transitions(
            SystemState.CONSTITUTION_VALIDATION,
        )
        allowed_names = ", ".join(state.value for state in allowed_next_states)
        return [
            passed(
                "RULE_WORKFLOW_CONSTITUTION_VALIDATION",
                self.category,
                f"Workflow is in CONSTITUTION_VALIDATION. Allowed next states: {allowed_names}.",
            ),
        ]
