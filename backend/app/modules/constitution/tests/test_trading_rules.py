"""Trading rule validator tests."""

from collections.abc import Sequence
from datetime import UTC, datetime

from backend.app.modules.constitution.domain.entities import (
    MarketStatus,
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.services.validators.trading_rules import (
    TradingRulesValidator,
)

from .conftest import ContextBuilder, active_position


async def test_reject_outside_trading_window(
    context_builder: ContextBuilder,
) -> None:
    """11:00 IST is outside all immutable trading windows."""

    context = context_builder(
        market_status=MarketStatus(
            is_open=True,
            current_time=datetime(2026, 7, 10, 5, 30, tzinfo=UTC),
        ),
    )
    evaluations = await TradingRulesValidator().validate(context)

    assert _failed_reason_codes(evaluations) == ["RULE_7_TRADING_WINDOW"]


async def test_reject_active_position_exists(
    context_builder: ContextBuilder,
) -> None:
    """Open active positions block new trades."""

    context = context_builder(active_position=active_position())
    evaluations = await TradingRulesValidator().validate(context)

    assert "RULE_1_ONE_ACTIVE_POSITION" in _failed_reason_codes(evaluations)


async def test_reject_missing_stop_loss(valid_context: ValidationContext) -> None:
    """Missing stop-loss violates immutable rule 6."""

    trade_request = valid_context.trade_request
    assert trade_request is not None
    context = valid_context.model_copy(
        update={"trade_request": trade_request.model_copy(update={"stop_loss": None})},
    )
    evaluations = await TradingRulesValidator().validate(context)

    assert "RULE_6_STOP_LOSS_MANDATORY" in _failed_reason_codes(evaluations)


async def test_reject_unsupported_symbol(valid_context: ValidationContext) -> None:
    """Only index-option symbols are supported."""

    trade_request = valid_context.trade_request
    assert trade_request is not None
    context = valid_context.model_copy(
        update={"trade_request": trade_request.model_copy(update={"symbol": "RELIANCE"})},
    )
    evaluations = await TradingRulesValidator().validate(context)

    assert "RULE_2_SUPPORTED_MARKET" in _failed_reason_codes(evaluations)


def _failed_reason_codes(evaluations: Sequence[RuleEvaluation]) -> list[str]:
    return [
        evaluation.reason_code
        for evaluation in evaluations
        if not evaluation.passed and evaluation.reason_code is not None
    ]
