"""Risk rule validator tests."""

from backend.app.modules.constitution.domain.entities import (
    RiskAssessmentData,
    ValidationContext,
)
from backend.app.modules.constitution.services.validators.risk_rules import RiskRulesValidator


async def test_risk_rules_pass_for_positive_loss_remaining_and_quantity(
    valid_context: ValidationContext,
) -> None:
    """Valid risk data passes all risk rules."""

    evaluations = await RiskRulesValidator().validate(valid_context)

    assert all(evaluation.passed for evaluation in evaluations)


async def test_risk_rules_reject_exhausted_daily_loss(
    valid_context: ValidationContext,
) -> None:
    """Daily loss remaining must stay positive."""

    context = valid_context.model_copy(
        update={
            "risk_assessment_data": RiskAssessmentData(
                calculated_quantity=50,
                risk_score=0.2,
                daily_loss_remaining=0,
            ),
        },
    )
    evaluations = await RiskRulesValidator().validate(context)

    assert [evaluation.reason_code for evaluation in evaluations if not evaluation.passed] == [
        "DAILY_LOSS_LIMIT_EXHAUSTED",
    ]


async def test_risk_rules_reject_non_positive_quantity(
    valid_context: ValidationContext,
) -> None:
    """Calculated quantity must be positive."""

    context = valid_context.model_copy(
        update={
            "risk_assessment_data": RiskAssessmentData(
                calculated_quantity=0,
                risk_score=0.2,
                daily_loss_remaining=5000,
            ),
        },
    )
    evaluations = await RiskRulesValidator().validate(context)

    assert [evaluation.reason_code for evaluation in evaluations if not evaluation.passed] == [
        "INVALID_CALCULATED_QUANTITY",
    ]
