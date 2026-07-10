"""Constitution engine tests."""

from collections.abc import Sequence
from datetime import UTC, datetime

from backend.app.core.state_machine import SystemState
from backend.app.modules.constitution.domain.entities import (
    MarketStatus,
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import ConstitutionDecision
from backend.app.modules.constitution.services.audit_service import ConstitutionAuditService
from backend.app.modules.constitution.services.constitution_engine import ConstitutionEngine

from .conftest import ContextBuilder, FakeEventPublisher, active_position


async def test_valid_request_passes_all_rules(
    constitution_engine: ConstitutionEngine,
    valid_context: ValidationContext,
) -> None:
    """A perfectly valid context is approved."""

    result = await constitution_engine.validate(valid_context)

    assert result.decision == ConstitutionDecision.APPROVED
    assert result.correlation_id == valid_context.correlation_id
    assert all(evaluation.passed for evaluation in result.evaluations)


async def test_reject_outside_trading_window(
    constitution_engine: ConstitutionEngine,
    context_builder: ContextBuilder,
) -> None:
    """The engine rejects 11:00 AM IST validation attempts."""

    context = context_builder(
        market_status=MarketStatus(
            is_open=True,
            current_time=datetime(2026, 7, 10, 5, 30, tzinfo=UTC),
        ),
    )

    result = await constitution_engine.validate(context)

    assert result.decision == ConstitutionDecision.REJECTED
    assert _has_reason_code(result.evaluations, "RULE_7_TRADING_WINDOW")


async def test_reject_active_position_exists(
    constitution_engine: ConstitutionEngine,
    context_builder: ContextBuilder,
) -> None:
    """The engine rejects if an active position exists."""

    result = await constitution_engine.validate(
        context_builder(active_position=active_position()),
    )

    assert result.decision == ConstitutionDecision.REJECTED
    assert _has_reason_code(result.evaluations, "RULE_1_ONE_ACTIVE_POSITION")


async def test_reject_missing_stop_loss(
    constitution_engine: ConstitutionEngine,
    valid_context: ValidationContext,
) -> None:
    """The engine rejects requests without stop-loss."""

    trade_request = valid_context.trade_request
    assert trade_request is not None
    context = valid_context.model_copy(
        update={"trade_request": trade_request.model_copy(update={"stop_loss": None})},
    )

    result = await constitution_engine.validate(context)

    assert result.decision == ConstitutionDecision.REJECTED
    assert _has_reason_code(result.evaluations, "RULE_6_STOP_LOSS_MANDATORY")


async def test_reject_unsupported_symbol(
    constitution_engine: ConstitutionEngine,
    valid_context: ValidationContext,
) -> None:
    """The engine rejects unsupported symbols."""

    trade_request = valid_context.trade_request
    assert trade_request is not None
    context = valid_context.model_copy(
        update={"trade_request": trade_request.model_copy(update={"symbol": "RELIANCE"})},
    )

    result = await constitution_engine.validate(context)

    assert result.decision == ConstitutionDecision.REJECTED
    assert _has_reason_code(result.evaluations, "RULE_2_SUPPORTED_MARKET")


async def test_reject_invalid_workflow_state(
    constitution_engine: ConstitutionEngine,
    context_builder: ContextBuilder,
) -> None:
    """Constitution validation is only legal in CONSTITUTION_VALIDATION state."""

    context = context_builder(current_system_state=SystemState.MARKET_ANALYSIS)

    result = await constitution_engine.validate(context)

    assert result.decision == ConstitutionDecision.INVALID_WORKFLOW
    assert _has_reason_code(result.evaluations, "INVALID_WORKFLOW")


async def test_events_published_on_rejection(
    constitution_engine: ConstitutionEngine,
    valid_context: ValidationContext,
    audit_service: ConstitutionAuditService,
    fake_event_publisher: FakeEventPublisher,
) -> None:
    """A rejection publishes ConstitutionRejected."""

    trade_request = valid_context.trade_request
    assert trade_request is not None
    context = valid_context.model_copy(
        update={"trade_request": trade_request.model_copy(update={"stop_loss": None})},
    )
    result = await constitution_engine.validate(context)

    await audit_service.record_result(context, result)

    assert result.decision == ConstitutionDecision.REJECTED
    assert any(
        event.event_name == "ConstitutionRejected"
        for event in fake_event_publisher.published_events
    )


def _has_reason_code(evaluations: Sequence[RuleEvaluation], reason_code: str) -> bool:
    return any(
        not evaluation.passed and evaluation.reason_code == reason_code
        for evaluation in evaluations
    )
