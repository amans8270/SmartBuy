"""Constitution test fixtures."""

from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

import pytest

from backend.app.core.state_machine import StateTransitionMatrix, SystemState
from backend.app.modules.constitution.domain.entities import (
    AccountInfo,
    ActivePositionData,
    MarketStatus,
    RiskAssessmentData,
    TradeRequest,
    ValidationContext,
)
from backend.app.modules.constitution.services.audit_service import ConstitutionAuditService
from backend.app.modules.constitution.services.constitution_engine import ConstitutionEngine
from backend.app.modules.constitution.services.validators import (
    ExecutionRulesValidator,
    PositionRulesValidator,
    RiskRulesValidator,
    SystemRulesValidator,
    TradingRulesValidator,
    WorkflowRulesValidator,
)
from backend.app.shared.events.domain_event import DomainEvent


@pytest.fixture
def valid_context() -> ValidationContext:
    """Return a fully valid constitution validation context."""

    return ValidationContext(
        current_system_state=SystemState.CONSTITUTION_VALIDATION,
        trade_request=TradeRequest(
            symbol="NIFTY",
            option_type="CE",
            action="BUY",
            product_type="MIS",
            stop_loss=100.0,
            is_gap_opening=False,
            gap_confirmed=False,
            broker_connected=True,
            quantity=50,
            entry_price=250.0,
            target_price=320.0,
        ),
        active_position=None,
        risk_assessment_data=RiskAssessmentData(
            calculated_quantity=50,
            risk_score=0.2,
            daily_loss_remaining=5000.0,
        ),
        account_info=AccountInfo(balance=100000.0, mode="PAPER"),
        market_status=MarketStatus(
            is_open=True,
            current_time=datetime(2026, 7, 10, 4, 0, tzinfo=UTC),
        ),
        correlation_id=uuid4(),
        request_id="req-1",
    )


@pytest.fixture
def constitution_engine() -> ConstitutionEngine:
    """Return a constitution engine with validators in strict order."""

    return ConstitutionEngine(
        validators=(
            SystemRulesValidator(),
            WorkflowRulesValidator(StateTransitionMatrix()),
            TradingRulesValidator(expected_account_mode="PAPER"),
            PositionRulesValidator(),
            RiskRulesValidator(),
            ExecutionRulesValidator(),
        ),
    )


@pytest.fixture
def context_builder(
    valid_context: ValidationContext,
) -> "ContextBuilder":
    """Return a helper for overriding top-level context fields."""

    def build_context(**updates: object) -> ValidationContext:
        return valid_context.model_copy(update=updates)

    return build_context


@pytest.fixture
def fake_event_publisher() -> "FakeEventPublisher":
    """Return a fake event publisher."""

    return FakeEventPublisher()


@pytest.fixture
def audit_service(fake_event_publisher: "FakeEventPublisher") -> ConstitutionAuditService:
    """Return a constitution audit service backed by a fake publisher."""

    return ConstitutionAuditService(fake_event_publisher)  # type: ignore[arg-type]


class FakeEventPublisher:
    """Fake async event publisher."""

    def __init__(self) -> None:
        self.published_events: list[DomainEvent] = []

    async def publish(self, event: DomainEvent) -> None:
        self.published_events.append(event)


def active_position() -> ActivePositionData:
    """Return an open active position."""

    return ActivePositionData(position_id=uuid4(), status="OPEN", symbol="NIFTY")


class ContextBuilder(Protocol):
    """Build a validation context with keyword overrides."""

    def __call__(self, **updates: object) -> ValidationContext:
        """Return a copied validation context."""

        ...
