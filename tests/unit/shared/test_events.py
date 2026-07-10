"""Tests for all event category classes (SB-EVT-001)."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from backend.app.shared.events import (
    ApplicationStarted,
    ApplicationStopped,
    ApprovalExpired,
    CandleClosed,
    ConfidenceCalculated,
    ConstitutionApproved,
    ConstitutionRejected,
    DailyLossLimitReached,
    DecisionCompleted,
    EventProcessingFailed,
    ExecutionCompleted,
    IndicatorsCalculated,
    MarketClosed,
    MarketOpened,
    ModuleRegistered,
    MomentumAnalysisCompleted,
    OptionsChainAnalysisCompleted,
    OrderAccepted,
    OrderCancelled,
    OrderFilled,
    OrderRejected,
    OrderSubmitted,
    PositionClosed,
    PositionOpened,
    PositionUpdated,
    QuantityCalculated,
    RecommendationCreated,
    RecommendationRejected,
    ResearchCompleted,
    RiskApproved,
    RiskRejected,
    StateEntered,
    StateExited,
    StateFailed,
    StopLossMoved,
    TickReceived,
    TradeRecorded,
    TransitionRejected,
    TrendAnalysisCompleted,
    UserApprovalRequested,
    UserApproved,
    UserRejected,
    VWAPUpdated,
)
from backend.app.shared.events.approval import ApprovalExpired as ApprovalExpiredDirect
from backend.app.shared.events.approval import (
    UserApprovalRequested as UserApprovalRequestedDirect,
)
from backend.app.shared.events.approval import UserApproved as UserApprovedDirect
from backend.app.shared.events.approval import UserRejected as UserRejectedDirect
from backend.app.shared.events.constitution import (
    ConstitutionRejected as ConstitutionRejectedDirect,
)
from backend.app.shared.events.decision import RecommendationCreated as RecommendationCreatedDirect
from backend.app.shared.events.execution import OrderSubmitted as OrderSubmittedDirect
from backend.app.shared.events.learning import TradeRecorded as TradeRecordedDirect
from backend.app.shared.events.position import PositionClosed as PositionClosedDirect
from backend.app.shared.events.research import TrendAnalysisCompleted as TrendAnalysisCompletedDirect
from backend.app.shared.events.risk import RiskApproved as RiskApprovedDirect
from backend.app.shared.events.system import HealthChanged as HealthChangedDirect
from backend.app.shared.events.system import (
    ModuleRegistered as ModuleRegisteredDirect,
)
from pydantic import ValidationError

_CID = uuid4()


# ------------------------------------------------------------------
# System events
# ------------------------------------------------------------------


class TestApplicationStarted:
    def test_default_event_name(self) -> None:
        event = ApplicationStarted(
            correlation_id=_CID,
            source_module="system",
            app_name="SmartBuy",
            app_version="0.1.0",
            environment="local",
            startup_timestamp=datetime.now(UTC),
        )
        assert event.event_name == "ApplicationStarted"
        assert event.payload["app_name"] == "SmartBuy"


class TestModuleRegistered:
    def test_payload_built(self) -> None:
        event = ModuleRegistered(
            correlation_id=_CID,
            source_module="system",
            module_name="research",
            module_version="1.0",
            dependencies=["indicator", "market"],
        )
        assert event.payload["module_name"] == "research"
        assert event.payload["dependencies"] == ["indicator", "market"]


class TestHealthChangedDirect:
    def test_default_dependencies(self) -> None:
        event = HealthChangedDirect(
            correlation_id=_CID,
            source_module="system",
            component="database",
            previous_status="unhealthy",
            new_status="healthy",
        )
        assert event.payload["details"] == {}


# ------------------------------------------------------------------
# Market events
# ------------------------------------------------------------------


class TestTickReceived:
    def test_payload_and_routing(self) -> None:
        event = TickReceived(
            correlation_id=_CID,
            source_module="market",
            symbol="NIFTY",
            price=24500.50,
            volume=1000,
            timestamp_ns=1752192000000000000,
        )
        assert event.payload["symbol"] == "NIFTY"
        assert event.routing_key == "market.tickreceived"


class TestCandleClosed:
    def test_all_fields(self) -> None:
        event = CandleClosed(
            correlation_id=_CID,
            source_module="market",
            symbol="BANKNIFTY",
            timeframe="5m",
            open=50000.0,
            high=50100.0,
            low=49900.0,
            close=50050.0,
            volume=50000,
            candle_timestamp="2026-07-10T10:05:00Z",
        )
        assert event.payload["high"] == 50100.0
        assert event.payload["volume"] == 50000


# ------------------------------------------------------------------
# Indicator events
# ------------------------------------------------------------------


class TestIndicatorsCalculated:
    def test_batch_indicators(self) -> None:
        event = IndicatorsCalculated(
            correlation_id=_CID,
            source_module="indicator",
            symbol="NIFTY",
            indicators=["EMA_9", "RSI_14", "MACD"],
            timestamp="2026-07-10T10:00:00Z",
        )
        assert len(event.payload["indicators"]) == 3


# ------------------------------------------------------------------
# Research events
# ------------------------------------------------------------------


class TestTrendAnalysisCompleted:
    def test_fields(self) -> None:
        event = TrendAnalysisCompleted(
            correlation_id=_CID,
            source_module="research",
            symbol="NIFTY",
            timeframe="5m",
            trend_direction="bullish",
            strength=0.8,
            confidence=0.75,
        )
        assert event.payload["trend_direction"] == "bullish"


# ------------------------------------------------------------------
# Decision events
# ------------------------------------------------------------------


class TestRecommendationCreated:
    def test_optional_fields(self) -> None:
        event = RecommendationCreated(
            correlation_id=_CID,
            source_module="decision",
            symbol="NIFTY",
            direction="BUY",
            entry_price=24500.0,
            stop_loss=24400.0,
            target_price=24700.0,
            confidence=0.85,
            reason="Trend alignment with momentum",
        )
        assert event.payload["stop_loss"] == 24400.0


class TestRecommendationRejected:
    def test_rejection(self) -> None:
        event = RecommendationRejected(
            correlation_id=_CID,
            source_module="decision",
            symbol="NIFTY",
            direction="BUY",
            rejection_reason="Low confidence",
            confidence=0.3,
        )
        assert event.payload["rejection_reason"] == "Low confidence"


# ------------------------------------------------------------------
# Risk events
# ------------------------------------------------------------------


class TestRiskApproved:
    def test_fields(self) -> None:
        event = RiskApproved(
            correlation_id=_CID,
            source_module="risk",
            symbol="NIFTY",
            direction="BUY",
            risk_score=0.2,
            risk_amount=5000.0,
            max_loss=1000.0,
        )
        assert event.payload["risk_score"] == 0.2


class TestDailyLossLimitReached:
    def test_default_remaining_trades(self) -> None:
        event = DailyLossLimitReached(
            correlation_id=_CID,
            source_module="risk",
            daily_pnl=-15000.0,
            daily_loss_limit=10000.0,
        )
        assert event.payload["remaining_trades_allowed"] == 0


# ------------------------------------------------------------------
# Constitution events
# ------------------------------------------------------------------


class TestConstitutionApproved:
    def test_rules_checked(self) -> None:
        event = ConstitutionApproved(
            correlation_id=_CID,
            source_module="constitution",
            symbol="NIFTY",
            direction="BUY",
            rules_checked=["max_position_size", "trading_window"],
        )
        assert len(event.payload["rules_checked"]) == 2


class TestConstitutionRejectedDirect:
    def test_rejection(self) -> None:
        event = ConstitutionRejectedDirect(
            correlation_id=_CID,
            source_module="constitution",
            symbol="NIFTY",
            direction="BUY",
            violated_rule="trading_window",
            violation_details="Outside allowed trading hours",
        )
        assert event.payload["violated_rule"] == "trading_window"


# ------------------------------------------------------------------
# Approval events
# ------------------------------------------------------------------


class TestUserApprovalRequestedDirect:
    def test_required_uuid_fields(self) -> None:
        approval_id = uuid4()
        event = UserApprovalRequestedDirect(
            correlation_id=_CID,
            source_module="approval",
            approval_request_id=approval_id,
            symbol="NIFTY",
            direction="BUY",
            entry_price=24500.0,
            quantity=50,
            reason="High-value trade",
            expires_at=datetime.now(UTC),
        )
        assert event.payload["approval_request_id"] == approval_id


class TestUserRejectedDirect:
    def test_rejection(self) -> None:
        event = UserRejectedDirect(
            correlation_id=_CID,
            source_module="approval",
            approval_request_id=uuid4(),
            symbol="NIFTY",
            rejected_by=uuid4(),
            rejection_reason="Market too volatile",
            rejected_at=datetime.now(UTC),
        )
        assert event.payload["rejection_reason"] == "Market too volatile"


# ------------------------------------------------------------------
# Execution events
# ------------------------------------------------------------------


class TestOrderSubmittedDirect:
    def test_with_optional_broker_id(self) -> None:
        order_id = uuid4()
        event = OrderSubmittedDirect(
            correlation_id=_CID,
            source_module="execution",
            order_id=order_id,
            symbol="NIFTY",
            direction="BUY",
            order_type="LIMIT",
            quantity=50,
            price=24500.0,
        )
        assert event.payload["order_id"] == order_id
        assert event.payload["broker_order_id"] is None


class TestOrderFilled:
    def test_fill(self) -> None:
        event = OrderFilled(
            correlation_id=_CID,
            source_module="execution",
            order_id=uuid4(),
            symbol="NIFTY",
            filled_quantity=50,
            filled_price=24501.0,
            fill_timestamp="2026-07-10T10:30:00Z",
        )
        assert event.payload["filled_price"] == 24501.0


# ------------------------------------------------------------------
# Position events
# ------------------------------------------------------------------


class TestPositionOpened:
    def test_optional_sl_tp(self) -> None:
        event = PositionOpened(
            correlation_id=_CID,
            source_module="position",
            position_id=uuid4(),
            symbol="NIFTY",
            direction="LONG",
            quantity=50,
            entry_price=24500.0,
            stop_loss=24400.0,
            target_price=24700.0,
        )
        assert event.payload["stop_loss"] == 24400.0


class TestPositionClosedDirect:
    def test_pnl_fields(self) -> None:
        event = PositionClosedDirect(
            correlation_id=_CID,
            source_module="position",
            position_id=uuid4(),
            symbol="NIFTY",
            direction="LONG",
            exit_price=24700.0,
            entry_price=24500.0,
            quantity=50,
            pnl=5000.0,
            pnl_pct=4.08,
        )
        assert event.payload["pnl"] == 5000.0


# ------------------------------------------------------------------
# Learning events
# ------------------------------------------------------------------


class TestTradeRecordedDirect:
    def test_outcome(self) -> None:
        event = TradeRecordedDirect(
            correlation_id=_CID,
            source_module="learning",
            trade_id=uuid4(),
            symbol="NIFTY",
            direction="LONG",
            entry_price=24500.0,
            exit_price=24700.0,
            quantity=50,
            pnl=5000.0,
            outcome="win",
        )
        assert event.payload["outcome"] == "win"


# ------------------------------------------------------------------
# State machine events
# ------------------------------------------------------------------


class TestStateEntered:
    def test_default_context(self) -> None:
        event = StateEntered(
            correlation_id=_CID,
            source_module="state_machine",
            workflow_id="wf-1",
            state_name="analyzing",
        )
        assert event.payload["context"] == {}


class TestStateFailed:
    def test_optional_error_type(self) -> None:
        event = StateFailed(
            correlation_id=_CID,
            source_module="state_machine",
            workflow_id="wf-1",
            state_name="analyzing",
            error_message="Timeout",
        )
        assert event.payload["error_type"] is None


class TestTransitionRejected:
    def test_transition_details(self) -> None:
        event = TransitionRejected(
            correlation_id=_CID,
            source_module="state_machine",
            workflow_id="wf-1",
            from_state="idle",
            to_state="executing",
            reason="Not approved",
        )
        assert event.payload["from_state"] == "idle"


# ------------------------------------------------------------------
# Error / DLQ events
# ------------------------------------------------------------------


class TestEventProcessingFailed:
    def test_default_retry_count(self) -> None:
        event = EventProcessingFailed(
            correlation_id=_CID,
            source_module="error",
            original_event_name="TickReceived",
            original_event_id=str(uuid4()),
            processing_module="indicator",
            failure_reason="Connection timeout",
        )
        assert event.payload["retry_count"] == 0
        assert event.payload["error_type"] is None
