"""Shared event package — re-exports all events for convenient imports (SB-EVT-001)."""

from backend.app.shared.events.approval import (
    ApprovalExpired,
    UserApprovalRequested,
    UserApproved,
    UserRejected,
    ApprovalCreated,
    ApprovalPending,
    TradeApproved,
    TradeRejected,
    TradeExpired,
    ApprovalArchived,
)
from backend.app.shared.events.trade_review import (
    ReviewCreated,
    ReviewUpdated,
    WatchSelected,
    PaperTradeSelected,
    ReviewExpired,
)
from backend.app.shared.events.constitution import (
    ConstitutionApproved,
    ConstitutionRejected,
    PositionViolationDetected,
    RuleViolationDetected,
    TradingWindowViolationDetected,
    WorkflowViolationDetected,
)
from backend.app.shared.events.decision import (
    ConfidenceCalculated,
    DecisionCompleted,
    RecommendationCreated,
    RecommendationRejected,
)
from backend.app.shared.events.domain_event import DomainEvent
from backend.app.shared.events.error import EventProcessingFailed
from backend.app.shared.events.execution import (
    ExecutionCompleted,
    ExecutionFailed,
    ExecutionRequested,
    OrderAccepted,
    OrderCancelled,
    OrderFilled,
    OrderRejected,
    OrderSubmitted,
)
from backend.app.shared.events.indicator import (
    ATRUpdated,
    EMAUpdated,
    IndicatorsCalculated,
    MACDUpdated,
    RSIUpdated,
    SuperTrendUpdated,
    GreeksCalculated,
    MarketQualityUpdated,
)
from backend.app.shared.events.learning import (
    AgentScoreUpdated,
    DatasetUpdated,
    PostTradeAnalysisCompleted,
    ReplayGenerated,
    TradeRecorded,
)
from backend.app.shared.events.market import (
    CandleClosed,
    MarketClosed,
    MarketOpened,
    OptionChainUpdated,
    TickReceived,
    VWAPUpdated,
    TickProcessed,
    TickStored,
    CandleStarted,
    CandleUpdated,
    SnapshotCreated,
    ReplayStarted,
    ReplayFinished,
    TradingWindowStarted,
    TradingWindowEnded,
    OptionChainReceived,
    HistoricalDataReceived,
    MarketStatusUpdated,
    InstrumentUpdated,
)
from backend.app.shared.events.position import (
    ExitTriggered,
    PositionClosed,
    PositionOpened,
    PositionUpdated,
    StopLossMoved,
)
from backend.app.shared.events.position import ExitRecommended

from backend.app.shared.events.research import (
    MomentumAnalysisCompleted,
    OptionsChainAnalysisCompleted,
    PriceActionAnalysisCompleted,
    ResearchCompleted,
    ResearchRequested,
    TrendAnalysisCompleted,
    VolumeAnalysisCompleted,
)
from backend.app.shared.events.strategy import SignalDetected
from backend.app.shared.events.risk import (
    DailyLossLimitReached,
    QuantityCalculated,
    RiskApproved,
    RiskRejected,
    RiskValidationCompleted,
)
from backend.app.shared.events.state_machine import (
    StateEntered,
    StateExited,
    StateFailed,
    TransitionRejected,
)
from backend.app.shared.events.system import (
    ApplicationStarted,
    ApplicationStopped,
    ConfigurationReloaded,
    HealthChanged,
    ModuleRegistered,
)

__all__ = [
    # Base
    "DomainEvent",
    # System
    "ApplicationStarted",
    "ApplicationStopped",
    "ModuleRegistered",
    "HealthChanged",
    "ConfigurationReloaded",
    # Market
    "TickReceived",
    "CandleClosed",
    "OptionChainUpdated",
    "VWAPUpdated",
    "MarketOpened",
    "MarketClosed",
    "TickProcessed",
    "TickStored",
    "CandleStarted",
    "CandleUpdated",
    "SnapshotCreated",
    "ReplayStarted",
    "ReplayFinished",
    "TradingWindowStarted",
    "TradingWindowEnded",
    "OptionChainReceived",
    "HistoricalDataReceived",
    "MarketStatusUpdated",
    "InstrumentUpdated",
    # Indicator
    "EMAUpdated",
    "RSIUpdated",
    "MACDUpdated",
    "ATRUpdated",
    "SuperTrendUpdated",
    "IndicatorsCalculated",
    # Research
    "TrendAnalysisCompleted",
    "MomentumAnalysisCompleted",
    "VolumeAnalysisCompleted",
    "PriceActionAnalysisCompleted",
    "OptionsChainAnalysisCompleted",
    "ResearchCompleted",
    "ResearchRequested",
    # Strategy
    "SignalDetected",
    # Decision
    "RecommendationCreated",
    "RecommendationRejected",
    "ConfidenceCalculated",
    "DecisionCompleted",
    # Risk
    "RiskApproved",
    "RiskRejected",
    "QuantityCalculated",
    "DailyLossLimitReached",
    "RiskValidationCompleted",
    # Constitution
    "ConstitutionApproved",
    "ConstitutionRejected",
    "RuleViolationDetected",
    "WorkflowViolationDetected",
    "PositionViolationDetected",
    "TradingWindowViolationDetected",
    # Approval
    "UserApprovalRequested",
    "UserApproved",
    "UserRejected",
    "ApprovalExpired",
    # Execution
    "OrderSubmitted",
    "OrderAccepted",
    "OrderRejected",
    "OrderFilled",
    "OrderCancelled",
    "ExecutionCompleted",
    "ExecutionRequested",
    "ExecutionFailed",
    # Position
    "PositionOpened",
    "StopLossMoved",
    "ExitTriggered",
    "PositionClosed",
    "PositionUpdated",
    "ExitRecommended",
    # Learning
    "TradeRecorded",
    "DatasetUpdated",
    "AgentScoreUpdated",
    "ReplayGenerated",
    "PostTradeAnalysisCompleted",
    # State Machine
    "StateEntered",
    "StateExited",
    "TransitionRejected",
    "StateFailed",
    # Error / DLQ
    "EventProcessingFailed",
]
