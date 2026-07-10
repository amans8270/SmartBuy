"""Constitution audit and event publication."""

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.constitution.domain.entities import (
    ConstitutionResult,
    RuleEvaluation,
    ValidationContext,
)
from backend.app.modules.constitution.domain.enums import ConstitutionDecision
from backend.app.shared.events.constitution import (
    ConstitutionApproved,
    ConstitutionRejected,
    PositionViolationDetected,
    RuleViolationDetected,
    TradingWindowViolationDetected,
    WorkflowViolationDetected,
)
from backend.app.shared.events.domain_event import DomainEvent

logger = structlog.get_logger(__name__)


class ConstitutionAuditService:
    """Publish and log constitution validation outcomes."""

    def __init__(self, event_publisher: EventPublisher) -> None:
        self._event_publisher = event_publisher

    async def record_result(
        self,
        context: ValidationContext,
        result: ConstitutionResult,
    ) -> None:
        """Publish audit events for a validation result."""

        result_metadata: dict[str, object] = {
            "constitution_result": result.model_dump(mode="json"),
        }
        logger.info(
            "constitution_validation_result",
            **result.model_dump(mode="json"),
        )

        events = self._build_outcome_events(context, result, result_metadata)
        events.extend(self._build_violation_events(context, result, result_metadata))

        for event in events:
            try:
                await self._event_publisher.publish(event)
            except Exception as exc:
                logger.exception(
                    "constitution_audit_publish_failed",
                    event_name=event.event_name,
                    event_id=str(event.event_id),
                    correlation_id=str(result.correlation_id),
                    error=str(exc),
                )

    def _build_outcome_events(
        self,
        context: ValidationContext,
        result: ConstitutionResult,
        result_metadata: dict[str, object],
    ) -> list[DomainEvent]:
        symbol = _symbol(context)
        direction = _direction(context)
        if result.decision == ConstitutionDecision.APPROVED:
            return [
                ConstitutionApproved(
                    correlation_id=result.correlation_id,
                    symbol=symbol,
                    direction=direction,
                    rules_checked=[evaluation.rule_id for evaluation in result.evaluations],
                    metadata=result_metadata,
                ),
            ]

        failed_evaluations = [
            evaluation for evaluation in result.evaluations if not evaluation.passed
        ]
        first_failure = failed_evaluations[0] if failed_evaluations else None
        reason_codes = [
            evaluation.reason_code or evaluation.rule_id for evaluation in failed_evaluations
        ]
        return [
            ConstitutionRejected(
                correlation_id=result.correlation_id,
                symbol=symbol,
                direction=direction,
                violated_rule=(
                    first_failure.reason_code or first_failure.rule_id
                    if first_failure is not None
                    else result.decision.value
                ),
                violation_details=", ".join(reason_codes) or result.decision.value,
                metadata=result_metadata,
            ),
        ]

    def _build_violation_events(
        self,
        context: ValidationContext,
        result: ConstitutionResult,
        result_metadata: dict[str, object],
    ) -> list[DomainEvent]:
        events: list[DomainEvent] = []
        for evaluation in result.evaluations:
            if evaluation.passed:
                continue
            events.append(
                self._build_rule_violation_event(context, result, evaluation, result_metadata),
            )
            specific_event = self._build_specific_violation_event(
                context,
                result,
                evaluation,
                result_metadata,
            )
            if specific_event is not None:
                events.append(specific_event)
        return events

    def _build_rule_violation_event(
        self,
        context: ValidationContext,
        result: ConstitutionResult,
        evaluation: RuleEvaluation,
        result_metadata: dict[str, object],
    ) -> RuleViolationDetected:
        return RuleViolationDetected(
            correlation_id=result.correlation_id,
            rule_name=evaluation.rule_id,
            symbol=_symbol(context),
            details=evaluation.message,
            severity=_severity(evaluation),
            metadata=result_metadata,
        )

    def _build_specific_violation_event(
        self,
        context: ValidationContext,
        result: ConstitutionResult,
        evaluation: RuleEvaluation,
        result_metadata: dict[str, object],
    ) -> DomainEvent | None:
        reason_code = evaluation.reason_code or evaluation.rule_id
        if reason_code == "RULE_7_TRADING_WINDOW":
            return TradingWindowViolationDetected(
                correlation_id=result.correlation_id,
                window_name="ALLOWED_INTRADAY_WINDOWS",
                action_attempted=_direction(context),
                reason=evaluation.message,
                metadata=result_metadata,
            )
        if reason_code == "INVALID_WORKFLOW":
            return WorkflowViolationDetected(
                correlation_id=result.correlation_id,
                workflow_id=str(context.correlation_id),
                current_state=context.current_system_state.value,
                expected_state="CONSTITUTION_VALIDATION",
                details=evaluation.message,
                metadata=result_metadata,
            )
        if reason_code in {"RULE_1_ONE_ACTIVE_POSITION", "INVALID_POSITION_STATUS"}:
            return PositionViolationDetected(
                correlation_id=result.correlation_id,
                symbol=_symbol(context),
                violation_type=reason_code,
                current_value=1,
                allowed_value=0,
                details=evaluation.message,
                metadata=result_metadata,
            )
        return None


def _symbol(context: ValidationContext) -> str:
    return context.trade_request.symbol if context.trade_request is not None else "UNKNOWN"


def _direction(context: ValidationContext) -> str:
    return context.trade_request.action if context.trade_request is not None else "UNKNOWN"


def _severity(evaluation: RuleEvaluation) -> str:
    if evaluation.reason_code in {
        "INVALID_WORKFLOW",
        "RULE_1_ONE_ACTIVE_POSITION",
        "RULE_7_TRADING_WINDOW",
    }:
        return "HIGH"
    return "MEDIUM"
