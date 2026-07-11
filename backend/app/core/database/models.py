"""Infrastructure database models for the event system."""

from datetime import UTC, date, datetime
from typing import Any, Optional

from uuid import UUID

from sqlalchemy import Boolean, Date, DateTime, Float, Index, Integer, JSON, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.types import TypeDecorator
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class JSONB(TypeDecorator):
    """Dialect-aware JSON column: uses PostgreSQL JSONB in production; falls back to JSON for SQLite in tests."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB
            return dialect.type_descriptor(PG_JSONB())
        return dialect.type_descriptor(JSON())



class Base(DeclarativeBase):
    """Base SQLAlchemy model."""


class EventStoreRecord(Base):
    """Append-only event store record for SB-EVT-001."""

    __tablename__ = "event_store"
    __table_args__ = (
        Index("ix_event_store_event_name", "event_name"),
        Index("ix_event_store_timestamp", "timestamp"),
        Index("ix_event_store_correlation_id", "correlation_id"),
        Index("ix_event_store_causation_id", "causation_id"),
        Index("ix_event_store_source_module", "source_module"),
        Index("ix_event_store_aggregate_id", "aggregate_id"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_name: Mapped[str] = mapped_column(String(256), nullable=False)
    event_version: Mapped[str] = mapped_column(String(32), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    causation_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    source_module: Mapped[str] = mapped_column(String(128), nullable=False)
    source_service: Mapped[str | None] = mapped_column(String(128), nullable=True)
    aggregate_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class StateTransitionRecord(Base):
    """State machine transition record for SB-STATE-001."""

    __tablename__ = "state_transitions"
    __table_args__ = (
        Index("ix_state_transitions_workflow_id", "workflow_id"),
        Index("ix_state_transitions_correlation_id", "correlation_id"),
    )

    transition_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    workflow_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    previous_state: Mapped[str | None] = mapped_column(String(128), nullable=True)
    next_state: Mapped[str] = mapped_column(String(128), nullable=False)
    trigger_event: Mapped[str] = mapped_column(String(256), nullable=False)
    initiating_module: Mapped[str] = mapped_column(String(128), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class AuditLogRecord(Base):
    """Append-only audit log for compliance and debugging."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_timestamp", "timestamp"),
        Index("ix_audit_logs_module", "module"),
        Index("ix_audit_logs_correlation_id", "correlation_id"),
    )

    audit_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    module: Mapped[str] = mapped_column(String(128), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(128), nullable=False)
    entity_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    user_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    correlation_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    old_state: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    new_state: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class DeadLetterQueueRecord(Base):
    """Failed event record for retry and dead-letter processing."""

    __tablename__ = "dead_letter_queue"

    dlq_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    original_event: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    failure_reason: Mapped[str] = mapped_column(Text, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    processing_module: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


class CandleRecord(Base):
    """OHLCV market candle."""

    __tablename__ = "candles"
    __table_args__ = (
        UniqueConstraint("symbol", "timeframe", "timestamp", name="uq_candles_symbol_tf_ts"),
        Index("ix_candles_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    candle_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False)
    oi: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class TickRecord(Base):
    """Append-only market tick."""

    __tablename__ = "ticks"
    __table_args__ = (
        Index("ix_ticks_symbol_timestamp", "symbol", "timestamp"),
        {"postgresql_partition_by": "RANGE (timestamp)"},
    )

    tick_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False)
    oi: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bid: Mapped[float | None] = mapped_column(Float, nullable=True)
    ask: Mapped[float | None] = mapped_column(Float, nullable=True)
    bid_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ask_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    atp: Mapped[float | None] = mapped_column(Float, nullable=True)
    exchange: Mapped[str | None] = mapped_column(String(16), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        primary_key=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class OptionChainRecord(Base):
    """Option-chain snapshot."""

    __tablename__ = "option_chains"
    __table_args__ = (
        Index("ix_option_chains_symbol_snapshot", "symbol", "snapshot_timestamp"),
    )

    option_chain_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    snapshot_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class MarketSessionRecord(Base):
    """Stored market session state."""

    __tablename__ = "market_sessions"

    session_date: Mapped[date] = mapped_column(Date, primary_key=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    open_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    close_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class InstrumentRecord(Base):
    """Financial instrument metadata."""

    __tablename__ = "instruments"

    instrument_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    expiry: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    strike: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    option_type: Mapped[str | None] = mapped_column(String(8), nullable=True)
    lot_size: Mapped[int] = mapped_column(Integer, nullable=False)
    exchange: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    segment: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class MarketSnapshotRecord(Base):
    """Unified consolidated market snapshot."""

    __tablename__ = "market_snapshots"
    __table_args__ = (
        Index("ix_market_snapshots_symbol_timestamp", "symbol", "snapshot_timestamp"),
    )

    market_snapshot_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    snapshot_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    replay_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class MarketEventRecord(Base):
    """Auditable market event record."""

    __tablename__ = "market_events"

    market_event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class MarketRegimeRecord(Base):
    """Market regime history."""

    __tablename__ = "market_regimes"
    __table_args__ = (
        Index("ix_market_regimes_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    regime_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    regime: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True, default=100.0)
    quality: Mapped[str | None] = mapped_column(String(8), nullable=True, default="B")
    risk: Mapped[str | None] = mapped_column(String(32), nullable=True, default="MEDIUM")
    trend_strength: Mapped[str | None] = mapped_column(String(32), nullable=True, default="NONE")
    momentum: Mapped[str | None] = mapped_column(String(32), nullable=True, default="NONE")
    liquidity: Mapped[str | None] = mapped_column(String(32), nullable=True, default="GOOD")
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
    )


class RegimeHistoryRecord(Base):
    """Historical trace of all regime transitions."""

    __tablename__ = "regime_history"
    __table_args__ = (
        Index("ix_regime_history_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    history_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    old_regime: Mapped[str] = mapped_column(String(64), nullable=False)
    new_regime: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RegimeConfidenceRecord(Base):
    """Historical trace of regime classification confidence scores."""

    __tablename__ = "regime_confidence"
    __table_args__ = (
        Index("ix_regime_confidence_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    confidence_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RegimeEventRecord(Base):
    """Regime transition/event auditing log."""

    __tablename__ = "regime_events"
    __table_args__ = (
        Index("ix_regime_events_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class MarketQualityHistoryRecord(Base):
    """Historical log of composite market quality metrics."""

    __tablename__ = "market_quality_history"
    __table_args__ = (
        Index("ix_market_quality_history_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    quality_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    grade: Mapped[str] = mapped_column(String(8), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)



class ResearchReportRecord(Base):
    """Stored research report."""

    __tablename__ = "research_reports"
    __table_args__ = (
        Index("ix_research_reports_correlation_id", "correlation_id"),
    )

    report_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    overall_bias: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    trend_analysis: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    momentum_analysis: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    options_analysis: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    price_action_analysis: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    supporting_evidence: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    conflicting_evidence: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class TradeRecommendationRecord(Base):
    """Stored trade recommendation."""

    __tablename__ = "trade_recommendations"
    __table_args__ = (
        Index("ix_trade_recommendations_correlation_id", "correlation_id"),
    )

    recommendation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    option_type: Mapped[str] = mapped_column(String(8), nullable=False)
    strike_price: Mapped[float] = mapped_column(Float, nullable=False)
    entry_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    stop_loss: Mapped[float] = mapped_column(Float, nullable=False)
    target_1: Mapped[float] = mapped_column(Float, nullable=False)
    target_2: Mapped[float | None] = mapped_column(Float, nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    probability_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_reward_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    key_factors: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class RiskAssessmentRecord(Base):
    """Stored risk assessment for a trade."""

    __tablename__ = "risk_assessments"
    __table_args__ = (
        Index("ix_risk_assessments_correlation_id", "correlation_id"),
    )

    assessment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    calculated_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    position_value: Mapped[float] = mapped_column(Float, nullable=False)
    max_loss_amount: Mapped[float] = mapped_column(Float, nullable=False)
    daily_loss_used_today: Mapped[float] = mapped_column(Float, nullable=False)
    daily_loss_remaining: Mapped[float] = mapped_column(Float, nullable=False)
    checks: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class OrderRecord(Base):
    """Stored broker order."""

    __tablename__ = "orders"
    __table_args__ = (
        Index("ix_orders_correlation_id", "correlation_id"),
        Index("ix_orders_broker_order_id", "broker_order_id"),
    )

    order_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    order_type: Mapped[str] = mapped_column(String(16), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    trigger_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    broker_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    filled_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    filled_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tag: Mapped[str] = mapped_column(String(64), nullable=False, default="SmartBuy")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class PositionRecord(Base):
    """Active/historical position record."""

    __tablename__ = "positions"
    __table_args__ = (
        Index("ix_positions_correlation_id", "correlation_id"),
        Index("ix_positions_status", "status"),
    )

    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    option_type: Mapped[str] = mapped_column(String(8), nullable=False)
    strike_price: Mapped[float] = mapped_column(Float, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    current_price: Mapped[float] = mapped_column(Float, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    initial_stop_loss: Mapped[float] = mapped_column(Float, nullable=False)
    current_stop_loss: Mapped[float] = mapped_column(Float, nullable=False)
    target_1: Mapped[float] = mapped_column(Float, nullable=False)
    target_2: Mapped[float | None] = mapped_column(Float, nullable=True)
    pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    pnl_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    highest_price_since_entry: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    lowest_price_since_entry: Mapped[float] = mapped_column(Float, nullable=False, default=999999.0)
    entry_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    exit_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    exit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    exit_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class StopLossHistoryRecord(Base):
    """Audit trail for stop-loss movements."""

    __tablename__ = "stop_loss_history"
    __table_args__ = (
        Index("ix_stop_loss_history_position_id", "position_id"),
    )

    history_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    old_sl: Mapped[float] = mapped_column(Float, nullable=False)
    new_sl: Mapped[float] = mapped_column(Float, nullable=False)
    trigger_price_at_change: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(String(256), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class TradeAnalysisRecord(Base):
    """Stored trade feedback loop analysis from the Learning Department."""

    __tablename__ = "trade_analyses"
    __table_args__ = (
        Index("ix_trade_analyses_correlation_id", "correlation_id"),
        Index("ix_trade_analyses_position_id", "position_id"),
    )

    analysis_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    research_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    decision_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    execution_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    agent_scores: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    lessons_learned: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class JournalEntryRecord(Base):
    """Structured trade journal diary entries."""

    __tablename__ = "journal_entries"
    __table_args__ = (
        UniqueConstraint("position_id", name="uq_journal_entries_position_id"),
        Index("ix_journal_entries_position_id", "position_id"),
        Index("ix_journal_entries_trade_date", "trade_date"),
    )

    entry_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    option_type: Mapped[str] = mapped_column(String(8), nullable=False)
    strike: Mapped[float] = mapped_column(Float, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    exit_price: Mapped[float] = mapped_column(Float, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    pnl: Mapped[float] = mapped_column(Float, nullable=False)
    setup_description: Mapped[str] = mapped_column(Text, nullable=False)
    entry_reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    exit_reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    lessons_learned: Mapped[str] = mapped_column(Text, nullable=False)
    emotional_state: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tags: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    user_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class PaperAccountRecord(Base):
    """Stores current paper trading account state."""

    __tablename__ = "paper_accounts"

    account_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    balance: Mapped[float] = mapped_column(Float, nullable=False, default=100000.0)
    used_margin: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    available_margin: Mapped[float] = mapped_column(Float, nullable=False, default=100000.0)
    total_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class PaperTradeRecord(Base):
    """Logs of simulated paper trade order fills."""

    __tablename__ = "paper_trades"
    __table_args__ = (
        Index("ix_paper_trades_position_id", "position_id"),
    )

    trade_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    order_id: Mapped[str] = mapped_column(String(128), nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    requested_price: Mapped[float] = mapped_column(Float, nullable=False)
    simulated_fill_price: Mapped[float] = mapped_column(Float, nullable=False)
    slippage: Mapped[float] = mapped_column(Float, nullable=False)
    brokerage_charged: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class MentorContextRecord(Base):
    """Stores the daily user context extracted by Mentor AI."""

    __tablename__ = "mentor_contexts"
    __table_args__ = (
        UniqueConstraint("date", name="uq_mentor_contexts_date"),
        Index("ix_mentor_contexts_date", "date"),
    )

    context_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    bias: Mapped[str] = mapped_column(String(32), nullable=False)
    focus: Mapped[str] = mapped_column(String(256), nullable=False)
    avoid: Mapped[str] = mapped_column(String(256), nullable=False)
    watch_levels: Mapped[list[float]] = mapped_column(JSONB, nullable=False)
    context_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    raw_notes: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class ChatSessionRecord(Base):
    """Stores chat sessions with Mentor AI."""

    __tablename__ = "chat_sessions"

    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class ChatMessageRecord(Base):
    """Stores message history with Mentor AI."""

    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_session_id", "session_id"),
    )

    message_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class SettingsRecord(Base):
    """Stores system configuration values dynamically."""

    __tablename__ = "settings"

    category: Mapped[str] = mapped_column(String(64), primary_key=True)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class SettingsAuditLogRecord(Base):
    """Append-only audit trail of all settings updates."""

    __tablename__ = "settings_audit_log"
    __table_args__ = (
        Index("ix_settings_audit_log_category", "category"),
    )

    audit_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    key: Mapped[str] = mapped_column(String(64), nullable=False)
    old_value: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    new_value: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class StrategyRecord(Base):
    """Stores the configured trading strategies and rules."""

    __tablename__ = "strategies"

    strategy_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    entry_conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class StrategySignalRecord(Base):
    """Logs triggered signals for strategy evaluation audit."""

    __tablename__ = "strategy_signals"
    __table_args__ = (
        Index("ix_strategy_signals_strategy_id", "strategy_id"),
        Index("ix_strategy_signals_triggered_at", "triggered_at"),
    )

    signal_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    strategy_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class StrategyRegistryRecord(Base):
    """Trading strategy definition repository database."""

    __tablename__ = "strategy_registry"
    __table_args__ = (
        Index("ix_strategy_registry_name", "name"),
    )

    strategy_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    supported_instruments: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    supported_timeframes: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    supported_market_regimes: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    entry_conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    exit_conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    min_market_quality: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    min_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    min_liquidity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    min_trend_strength: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    allowed_sessions: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    risk_profile: Mapped[str] = mapped_column(String(32), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ENABLED")
    configuration_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class StrategyVersionRecord(Base):
    """Historical versioning database for strategy rule revisions."""

    __tablename__ = "strategy_versions"
    __table_args__ = (
        Index("ix_strategy_versions_strategy_id_version", "strategy_id", "version"),
    )

    version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    strategy_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    rules_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class StrategyConfigurationRecord(Base):
    """Runtime strategy overrides and parameters configuration."""

    __tablename__ = "strategy_configuration"

    config_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    strategy_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, unique=True)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class StrategyEvaluationRecord(Base):
    """Telemetry log of all strategy eligibility evaluations."""

    __tablename__ = "strategy_evaluations"
    __table_args__ = (
        Index("ix_strategy_evaluations_strategy_id_timestamp", "strategy_id", "timestamp"),
    )

    evaluation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    strategy_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    strategy_name: Mapped[str] = mapped_column(String(128), nullable=False)
    eligible: Mapped[bool] = mapped_column(Boolean, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasons: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StrategyRankingRecord(Base):
    """Snapshots of ranked eligible strategy lists."""

    __tablename__ = "strategy_rankings"
    __table_args__ = (
        Index("ix_strategy_rankings_timestamp", "timestamp"),
    )

    ranking_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    rankings: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)  # List of {strategy_id, score, priority}
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StrategyEventRecord(Base):
    """Audit events log generated by Strategy Intelligence Engine."""

    __tablename__ = "strategy_events"
    __table_args__ = (
        Index("ix_strategy_events_event_type_timestamp", "event_type", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TradeOpportunityRecord(Base):
    """Stores candidate trade opportunities identified for AI analysis."""

    __tablename__ = "trade_opportunities"
    __table_args__ = (
        Index("ix_trade_opportunities_instrument", "instrument"),
        Index("ix_trade_opportunities_created_at", "created_at"),
    )

    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    instrument: Mapped[str] = mapped_column(String(64), nullable=False)
    option: Mapped[str] = mapped_column(String(64), nullable=False)
    strategy: Mapped[str] = mapped_column(String(128), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="NEW")
    market_regime: Mapped[str] = mapped_column(String(128), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OpportunityHistoryRecord(Base):
    """Tracks state and lifecycle transition logs for opportunities."""

    __tablename__ = "opportunity_history"
    __table_args__ = (
        Index("ix_opportunity_history_opportunity_id_timestamp", "opportunity_id", "timestamp"),
    )

    history_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    old_status: Mapped[str] = mapped_column(String(64), nullable=False)
    new_status: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OpportunityEventRecord(Base):
    """Logs system events generated by Trade Opportunity Engine."""

    __tablename__ = "opportunity_events"
    __table_args__ = (
        Index("ix_opportunity_events_event_type_timestamp", "event_type", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OpportunityScoreRecord(Base):
    """Stores granular breakdown of computed scoring factors."""

    __tablename__ = "opportunity_scores"

    score_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, unique=True)
    strategy_alignment: Mapped[float] = mapped_column(Float, nullable=False)
    market_quality: Mapped[float] = mapped_column(Float, nullable=False)
    trend_strength: Mapped[float] = mapped_column(Float, nullable=False)
    liquidity: Mapped[float] = mapped_column(Float, nullable=False)
    option_flow: Mapped[float] = mapped_column(Float, nullable=False)
    volatility: Mapped[float] = mapped_column(Float, nullable=False)
    volume_confirmation: Mapped[float] = mapped_column(Float, nullable=False)
    structural_confirmation: Mapped[float] = mapped_column(Float, nullable=False)


class OpportunityArchiveRecord(Base):
    """Stores archived trade opportunities for historical research."""

    __tablename__ = "opportunity_archive"
    __table_args__ = (
        Index("ix_opportunity_archive_archived_at", "archived_at"),
    )

    archive_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    archived_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ResearchSessionRecord(Base):
    """Tracks active and completed multi-agent research coordination sessions."""

    __tablename__ = "research_sessions"
    __table_args__ = (
        Index("ix_research_sessions_opportunity_id", "opportunity_id"),
        Index("ix_research_sessions_status", "status"),
    )

    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="IDLE")
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class EvidenceRecord(Base):
    """Stores individual agent research outputs and justifications."""

    __tablename__ = "evidence_records"
    __table_args__ = (
        Index("ix_evidence_records_session_id", "session_id"),
    )

    evidence_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False)
    finding: Mapped[str] = mapped_column(String(256), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    importance: Mapped[str] = mapped_column(String(32), nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class EvidenceGraphRecord(Base):
    """Stores generated agreements and contradictions relationship graph for audit."""

    __tablename__ = "evidence_graphs"

    graph_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, unique=True)
    nodes: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    edges: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class AgentStatisticsRecord(Base):
    """Tracks precision, accuracy, and profitability contribution rates for research agents."""

    __tablename__ = "agent_statistics"

    stat_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    precision: Mapped[float] = mapped_column(Float, nullable=False, default=0.85)
    recall: Mapped[float] = mapped_column(Float, nullable=False, default=0.80)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False, default=0.82)
    profitable_contribution: Mapped[float] = mapped_column(Float, nullable=False, default=0.50)
    false_positive_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    false_negative_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.12)


class AgentResearchReportRecord(Base):
    """Stores finalized research reports detailing evidence and conflicts."""

    __tablename__ = "agent_research_reports"
    __table_args__ = (
        Index("ix_agent_research_reports_opportunity_id", "opportunity_id"),
    )

    report_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, unique=True)
    selected_agents: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    overall_research_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    contradictions: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    missing_evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DebateSessionRecord(Base):
    """Tracks active and completed adversarial debate coordination sessions."""

    __tablename__ = "debate_sessions"
    __table_args__ = (
        Index("ix_debate_sessions_opportunity_id", "opportunity_id"),
        Index("ix_debate_sessions_status", "status"),
    )

    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="IDLE")
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class BullCaseRecord(Base):
    """Stores the compiled arguments and confidence score for the Bull stance."""

    __tablename__ = "bull_cases"
    __table_args__ = (
        Index("ix_bull_cases_session_id", "session_id"),
    )

    case_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class BearCaseRecord(Base):
    """Stores the compiled arguments and confidence score for the Bear stance."""

    __tablename__ = "bear_cases"
    __table_args__ = (
        Index("ix_bear_cases_session_id", "session_id"),
    )

    case_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class RiskCaseRecord(Base):
    """Stores the compiled vulnerability warnings and confidence score for the Risk stance."""

    __tablename__ = "risk_cases"
    __table_args__ = (
        Index("ix_risk_cases_session_id", "session_id"),
    )

    case_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    risks: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class DebateReportRecord(Base):
    """Stores finalized debate reports detailing stances, counter-evidence, and consensus outcome."""

    __tablename__ = "debate_reports"
    __table_args__ = (
        Index("ix_debate_reports_opportunity_id", "opportunity_id"),
    )

    debate_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, unique=True)
    bull_case: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    bear_case: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    risk_case: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    counter_evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    consensus: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DecisionSessionRecord(Base):
    """Tracks active and completed decision department evaluation sessions."""

    __tablename__ = "decision_sessions"
    __table_args__ = (
        Index("ix_decision_sessions_opportunity_id", "opportunity_id"),
        Index("ix_decision_sessions_status", "status"),
    )

    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="IDLE")
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class DecisionReportRecord(Base):
    """Stores finalized decision reports detailing recommendation, quality, and reasoning."""

    __tablename__ = "decision_reports"
    __table_args__ = (
        Index("ix_decision_reports_opportunity_id", "opportunity_id"),
    )

    decision_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, unique=True)
    recommendation: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    quality: Mapped[str] = mapped_column(String(32), nullable=False)
    probability: Mapped[float] = mapped_column(Float, nullable=False)
    expected_rr: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    # Suggestion variables
    direction: Mapped[str] = mapped_column(String(32), nullable=False)
    expected_holding_time: Mapped[str] = mapped_column(String(64), nullable=False)
    expiry: Mapped[str] = mapped_column(String(64), nullable=False)
    strike: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_zone: Mapped[str] = mapped_column(String(128), nullable=False)
    stop_loss_suggestion: Mapped[float] = mapped_column(Float, nullable=False)
    target_suggestion: Mapped[float] = mapped_column(Float, nullable=False)


class DecisionStatisticsRecord(Base):
    """Tracks historical decision counts, success logs, and metrics."""

    __tablename__ = "decision_statistics"

    stat_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    total_decisions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    buy_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sell_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wait_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reject_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class RecommendationHistoryRecord(Base):
    """Stores a log of all recommendations generated for auditing."""

    __tablename__ = "recommendation_history"
    __table_args__ = (
        Index("ix_recommendation_history_opportunity_id", "opportunity_id"),
    )

    history_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    recommendation: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DecisionEventRecord(Base):
    """Logs triggers and completed events for decision workflows."""

    __tablename__ = "decision_events"

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    opportunity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class NotificationRecord(Base):
    """Stores human-readable notifications for in-app alert systems."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_type", "type"),
        Index("ix_notifications_is_read", "is_read"),
        Index("ix_notifications_created_at", "created_at", postgresql_using="btree", postgresql_ops={}),
    )

    notification_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(32), nullable=False)
    data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class AgentScoreRecord(Base):
    """Rolling agent performance scores for the Learning Department."""

    __tablename__ = "agent_scores"
    __table_args__ = (
        Index("ix_agent_scores_agent_name", "agent_name"),
        Index("ix_agent_scores_period", "period"),
        Index("ix_agent_scores_recorded_at", "recorded_at"),
    )

    score_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    agent_name: Mapped[str] = mapped_column(String(128), nullable=False)
    metric: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    period: Mapped[str] = mapped_column(String(32), nullable=False)
    trade_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    win_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    loss_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class LearningDatasetRecord(Base):
    """JSONL training dataset entries for LLM fine-tuning."""

    __tablename__ = "learning_datasets"
    __table_args__ = (
        Index("ix_learning_datasets_dataset_name", "dataset_name"),
        Index("ix_learning_datasets_created_at", "created_at"),
    )

    entry_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    dataset_name: Mapped[str] = mapped_column(String(128), nullable=False)
    trade_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    entry_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    format: Mapped[str] = mapped_column(String(16), nullable=False, default="jsonl")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class ExitRecommendationRecord(Base):
    """AI-generated exit recommendations from the Position AI overlay."""

    __tablename__ = "exit_recommendations"
    __table_args__ = (
        Index("ix_exit_recommendations_position_id", "position_id"),
        Index("ix_exit_recommendations_created_at", "created_at"),
    )

    recommendation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    pnl_at_evaluation: Mapped[float] = mapped_column(Float, nullable=False)
    elapsed_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    llm_raw_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class PostMortemRecord(Base):
    """LLM-generated post-mortem analysis of completed trades."""

    __tablename__ = "post_mortems"
    __table_args__ = (
        Index("ix_post_mortems_position_id", "position_id"),
        Index("ix_post_mortems_correlation_id", "correlation_id"),
    )

    post_mortem_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    analysis_text: Mapped[str] = mapped_column(Text, nullable=False)
    failure_reasons: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    indicator_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    research_bias: Mapped[str | None] = mapped_column(String(32), nullable=True)
    trade_direction: Mapped[str | None] = mapped_column(String(8), nullable=True)
    entry_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    exit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    pnl: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )


class BrokerTokenRecord(Base):
    """Stored encrypted OAuth tokens."""

    __tablename__ = "broker_tokens"

    client_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    access_token: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class BrokerOrderRecord(Base):
    """Orders submitted to Upstox API."""

    __tablename__ = "broker_orders"
    __table_args__ = (
        Index("ix_broker_orders_correlation_id", "correlation_id"),
        Index("ix_broker_orders_broker_order_id", "broker_order_id"),
    )

    order_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    order_type: Mapped[str] = mapped_column(String(16), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    trigger_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    broker_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    filled_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    filled_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tag: Mapped[str] = mapped_column(String(64), nullable=False, default="SmartBuy")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class BrokerPositionRecord(Base):
    """Cached net positions from broker."""

    __tablename__ = "broker_positions"

    position_key: Mapped[str] = mapped_column(String(128), primary_key=True)  # symbol:option_type
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    option_type: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    current_price: Mapped[float] = mapped_column(Float, nullable=False)
    pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    realized_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unrealized_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class BrokerHoldingRecord(Base):
    """Cached holdings from broker."""

    __tablename__ = "broker_holdings"

    holding_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    average_price: Mapped[float] = mapped_column(Float, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    current_value: Mapped[float] = mapped_column(Float, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class BrokerSessionRecord(Base):
    """Stores broker auth and session information."""

    __tablename__ = "broker_sessions"

    session_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    active_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class BrokerHealthRecord(Base):
    """Stores status of various API services and WebSockets."""

    __tablename__ = "broker_health"

    service_name: Mapped[str] = mapped_column(String(128), primary_key=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class BrokerSyncLogRecord(Base):
    """Stores synchronization log audits."""

    __tablename__ = "broker_sync_log"

    sync_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    records_synced: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    sync_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class IndicatorValueRecord(Base):
    """Stores calculated technical indicator values."""

    __tablename__ = "indicator_values"
    __table_args__ = (
        Index("ix_indicator_values_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
        Index("ix_indicator_values_name_version", "indicator_name", "version"),
    )

    indicator_value_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    indicator_name: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    metadata_: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class IndicatorVersionRecord(Base):
    """Stores registrations of indicator versions and their dependencies."""

    __tablename__ = "indicator_versions"

    version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    indicator_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    dependencies: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class MarketQualityRecord(Base):
    """Stores composite market quality scores."""

    __tablename__ = "market_quality"
    __table_args__ = (
        Index("ix_market_quality_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    quality_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    trend_strength: Mapped[float] = mapped_column(Float, nullable=False)
    momentum_strength: Mapped[float] = mapped_column(Float, nullable=False)
    volatility_score: Mapped[float] = mapped_column(Float, nullable=False)
    liquidity_score: Mapped[float] = mapped_column(Float, nullable=False)
    participation_score: Mapped[float] = mapped_column(Float, nullable=False)
    market_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class OptionIndicatorRecord(Base):
    """Stores calculated options chain indicators (PCR, Pain, Writing)."""

    __tablename__ = "option_indicators"
    __table_args__ = (
        Index("ix_option_indicators_symbol_timestamp", "symbol", "timestamp"),
    )

    option_indicator_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pcr: Mapped[float | None] = mapped_column(Float, nullable=True)
    oi_change: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_pain: Mapped[float | None] = mapped_column(Float, nullable=True)
    call_writing: Mapped[float | None] = mapped_column(Float, nullable=True)
    put_writing: Mapped[float | None] = mapped_column(Float, nullable=True)
    iv_rank: Mapped[float | None] = mapped_column(Float, nullable=True)
    iv_percentile: Mapped[float | None] = mapped_column(Float, nullable=True)
    oi_build_up: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class GreeksRecord(Base):
    """Stores calculated option Greeks for each strike and type."""

    __tablename__ = "greeks"
    __table_args__ = (
        Index("ix_greeks_symbol_timestamp_strike", "symbol", "timestamp", "strike_price"),
    )

    greek_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    strike_price: Mapped[float] = mapped_column(Float, nullable=False)
    option_type: Mapped[str] = mapped_column(String(8), nullable=False)  # "CALL", "PUT"
    delta: Mapped[float] = mapped_column(Float, nullable=False)
    gamma: Mapped[float] = mapped_column(Float, nullable=False)
    theta: Mapped[float] = mapped_column(Float, nullable=False)
    vega: Mapped[float] = mapped_column(Float, nullable=False)
    rho: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class IndicatorEventRecord(Base):
    """Stores audit trail of indicator calculation execution events."""

    __tablename__ = "indicator_events"
    __table_args__ = (
        Index("ix_indicator_events_symbol_timeframe_timestamp", "symbol", "timeframe", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


class ApprovalSessionRecord(Base):
    """Stores trade manual approval sessions."""

    __tablename__ = "approval_sessions"
    __table_args__ = (
        Index("ix_approval_sessions_correlation_id", "correlation_id"),
        Index("ix_approval_sessions_status", "status"),
    )

    approval_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    expires_in: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    rejected_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    trade_card_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    risk_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    trader_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)


class ApprovalHistoryRecord(Base):
    """Stores historical status transitions of approval sessions."""

    __tablename__ = "approval_history"
    __table_args__ = (
        Index("ix_approval_history_approval_id", "approval_id"),
    )

    history_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    approval_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    old_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    transitioned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ApprovalAuditRecord(Base):
    """Stores immutable audit logs for approval actions."""

    __tablename__ = "approval_audit"
    __table_args__ = (
        Index("ix_approval_audit_approval_id", "approval_id"),
    )

    audit_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    approval_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    trader_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    risk_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class ApprovalEventRecord(Base):
    """Logs generated and published approval events."""

    __tablename__ = "approval_events"

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_name: Mapped[str] = mapped_column(String(128), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class WorkflowLockRecord(Base):
    """Stores currently active approval workflow locks."""

    __tablename__ = "workflow_locks"
    __table_args__ = (
        Index("ix_workflow_locks_correlation_id", "correlation_id"),
    )

    lock_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    approval_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    acquired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    holder: Mapped[str] = mapped_column(String(64), nullable=False)


class ReviewSessionRecord(Base):
    """Stores trade review workflow sessions."""

    __tablename__ = "review_sessions"
    __table_args__ = (
        Index("ix_review_sessions_correlation_id", "correlation_id"),
        Index("ix_review_sessions_status", "status"),
    )

    review_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    expires_in: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    actioned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    actioned_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    risk_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    trader_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)


class ReviewWorkspaceRecord(Base):
    """Stores serialized JSON review workspaces."""

    __tablename__ = "review_workspace"

    review_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    workspace_json: Mapped[str] = mapped_column(Text, nullable=False)


class ReviewActionRecord(Base):
    """Stores manual trader action records."""

    __tablename__ = "review_actions"
    __table_args__ = (
        Index("ix_review_actions_review_id", "review_id"),
    )

    action_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    review_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    trader_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ReviewAuditRecord(Base):
    """Stores immutable audit logs for review sessions."""

    __tablename__ = "review_audit"
    __table_args__ = (
        Index("ix_review_audit_review_id", "review_id"),
    )

    audit_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    review_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    trader_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class ReviewEventRecord(Base):
    """Logs published review workspace lifecycle events."""

    __tablename__ = "review_events"

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_name: Mapped[str] = mapped_column(String(128), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ExecutionSessionRecord(Base):
    """Stores execution sessions mapping to trade approvals."""

    __tablename__ = "execution_sessions"
    __table_args__ = (
        Index("ix_execution_sessions_correlation_id", "correlation_id"),
        Index("ix_execution_sessions_status", "status"),
    )

    execution_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    trade_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    order_type: Mapped[str] = mapped_column(String(32), nullable=False)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    trigger_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ExecutionHistoryRecord(Base):
    """Stores status transition history for execution sessions."""

    __tablename__ = "execution_history"
    __table_args__ = (
        Index("ix_execution_history_execution_id", "execution_id"),
    )

    history_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    execution_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    old_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    transitioned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))





class OrderFillRecord(Base):
    """Stores individual order fill histories."""

    __tablename__ = "order_fills"
    __table_args__ = (
        Index("ix_order_fills_order_id", "order_id"),
    )

    fill_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    order_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    execution_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    broker_order_id: Mapped[str] = mapped_column(String(64), nullable=False)
    fill_price: Mapped[float] = mapped_column(Float, nullable=False)
    fill_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    filled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ExecutionEventRecord(Base):
    """Logs published execution events."""

    __tablename__ = "execution_events"

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_name: Mapped[str] = mapped_column(String(128), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ExecutionLockRecord(Base):
    """Stores execution workflow locks for idempotency check."""

    __tablename__ = "execution_locks"
    __table_args__ = (
        Index("ix_execution_locks_correlation_id", "correlation_id"),
    )

    lock_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    execution_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, unique=True)
    acquired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PositionEventRecord(Base):
    """Logs published position events."""

    __tablename__ = "position_events"

    event_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    event_name: Mapped[str] = mapped_column(String(128), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class PositionTimelineRecord(Base):
    """Immutable log of position events."""

    __tablename__ = "position_timeline"
    __table_args__ = (
        Index("ix_position_timeline_position_id", "position_id"),
    )

    timeline_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    correlation_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(String(256), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class PositionMetricsRecord(Base):
    """Option metrics and Greeks snapshots."""

    __tablename__ = "position_metrics"
    __table_args__ = (
        Index("ix_position_metrics_position_id", "position_id"),
    )

    metrics_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    ltp: Mapped[float] = mapped_column(Float, nullable=False)
    bid: Mapped[float] = mapped_column(Float, nullable=False)
    ask: Mapped[float] = mapped_column(Float, nullable=False)
    spread: Mapped[float] = mapped_column(Float, nullable=False)
    delta: Mapped[float] = mapped_column(Float, nullable=False)
    gamma: Mapped[float] = mapped_column(Float, nullable=False)
    theta: Mapped[float] = mapped_column(Float, nullable=False)
    vega: Mapped[float] = mapped_column(Float, nullable=False)
    iv: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class PnLHistoryRecord(Base):
    """Historical record of P&L updates."""

    __tablename__ = "pnl_history"
    __table_args__ = (
        Index("ix_pnl_history_position_id", "position_id"),
    )

    pnl_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    realized_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unrealized_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    pnl_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    r_multiple: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    mfe: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    mae: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    drawdown: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    peak_profit: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class StopLossHistoryRecord(Base):
    """History of stop-loss changes."""

    __tablename__ = "stoploss_history"
    __table_args__ = (
        Index("ix_stoploss_history_position_id", "position_id"),
    )

    sl_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    old_sl: Mapped[float] = mapped_column(Float, nullable=False)
    new_sl: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(String(256), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class TrailingHistoryRecord(Base):
    """Parameters of adaptive trailing evaluations."""

    __tablename__ = "trailing_history"
    __table_args__ = (
        Index("ix_trailing_history_position_id", "position_id"),
    )

    trailing_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    atr: Mapped[float] = mapped_column(Float, nullable=False)
    volatility: Mapped[float] = mapped_column(Float, nullable=False)
    trend_strength: Mapped[float] = mapped_column(Float, nullable=False)
    sl_moved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ExitHistoryRecord(Base):
    """Exit evaluations log."""

    __tablename__ = "exit_history"
    __table_args__ = (
        Index("ix_exit_history_position_id", "position_id"),
    )

    exit_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    exit_trigger: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(String(256), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class ScaleInHistoryRecord(Base):
    """History of scale-in entries."""

    __tablename__ = "scale_in_history"
    __table_args__ = (
        Index("ix_scale_in_history_position_id", "position_id"),
    )

    scale_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    position_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    added_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    execution_request_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    average_price: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))


class UserRecord(Base):
    """User accounts for JWT authentication."""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="trader")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

