"""Constitution API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.constitution.api.schemas import (
    AuditPlaceholderRead,
    ConstitutionResult,
    ImmutableRuleRead,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import RuleCategory

router = APIRouter(prefix="/constitution", tags=["constitution"])
ContainerDep = Annotated[Container, Depends(get_container)]

IMMUTABLE_RULES: tuple[ImmutableRuleRead, ...] = (
    ImmutableRuleRead(
        rule_id="RULE_1_ONE_ACTIVE_POSITION",
        category=RuleCategory.TRADING,
        description="Reject trades while an OPEN or ACTIVE position exists.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_2_SUPPORTED_MARKET",
        category=RuleCategory.TRADING,
        description="Allow only NIFTY, BANKNIFTY, or SENSEX.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_3_OPTION_BUYING_ONLY",
        category=RuleCategory.TRADING,
        description="Allow only buying CE or PE options.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_4_INTRADAY_ONLY",
        category=RuleCategory.TRADING,
        description="Allow only MIS intraday trades.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_5_MANUAL_APPROVAL_REQUIRED",
        category=RuleCategory.TRADING,
        description="Require manual approval gate after constitutional validation.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_6_STOP_LOSS_MANDATORY",
        category=RuleCategory.TRADING,
        description="Require a positive stop-loss.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_7_TRADING_WINDOW",
        category=RuleCategory.TRADING,
        description="Allow entries only during 09:25-10:00, 12:30-13:30, or 14:50-15:15 IST.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_8_GAP_OPENING_CONFIRMATION",
        category=RuleCategory.TRADING,
        description="Require confirmation for gap-opening trades.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_9_PAPER_LIVE_MUTUAL_EXCLUSION",
        category=RuleCategory.TRADING,
        description="Reject invalid account mode or mode mismatch with constitution configuration.",
    ),
    ImmutableRuleRead(
        rule_id="RULE_10_DECISION_LOGGING",
        category=RuleCategory.TRADING,
        description="Require a request id so every decision can be audited.",
    ),
)


@router.post("/validate", response_model=ConstitutionResult)
async def validate_constitution(
    context: ValidationContext,
    container: ContainerDep,
) -> ConstitutionResult:
    """Validate a context through the Constitution Engine."""

    result = await container.constitution_engine.validate(context)
    await container.constitution_audit_service.record_result(context, result)
    return result


@router.get("/rules", response_model=list[ImmutableRuleRead])
async def get_rules() -> list[ImmutableRuleRead]:
    """Return the immutable constitution rules."""

    return list(IMMUTABLE_RULES)


@router.get("/audit", response_model=AuditPlaceholderRead)
async def get_audit_placeholder() -> AuditPlaceholderRead:
    """Return an audit placeholder until query-backed history is implemented."""

    return AuditPlaceholderRead(
        status="not_implemented",
        message="Constitution audit query history will be added in a later phase.",
    )
