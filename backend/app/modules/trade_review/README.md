# Trade Review Workspace & Approval Center

This module serves as the final manual approval gateway before any AI-generated recommendation can proceed to the Execution Department for live trading.

## Purpose & Core Philosophy
The Trade Review Workspace is designed as an interactive decision-support interface. It presents traders with complete transparency into recommendations, ensuring that:
1. No order reaches live market routing without explicit trader authorization.
2. The trader retains absolute authority to:
   - **Approve**: Route the order to the live broker connection.
   - **Reject**: Archive the session with a detailed reason, preventing execution.
   - **Watch Only**: Do not execute live, but track the virtual performance using simulated trailing stop-losses/targets.
   - **Paper Trade**: Route the execution to the virtual broker connection to simulate fill events.
3. If an active position is already open, incoming trade recommendations are automatically rejected to enforce a single active position limit.

---

## Directory Structure

```
backend/app/modules/trade_review/
├── api/
│   ├── router.py             # FastAPI routes for current workspace, actions, and history
│   └── websocket.py          # WebSocket streams for countdown telemetry
├── audit/
│   └── audit_service.py      # Append-only database audit logger
├── cache/
│   └── review_cache.py       # Redis state management and distributed action locking
├── domain/
│   ├── entities.py           # Domain models: ReviewSession, ReviewWorkspace, Actions, Locks
│   └── exceptions.py         # Module-specific exceptions (Timeout, Locked, etc.)
├── health/
│   └── health_service.py     # Check state database connectivity and Redis status
├── repositories/
│   └── review_repository.py  # SQLAlchemy database persistence for review sessions
├── schemas/
│   └── schemas.py            # Pydantic v2 validation DTOs and WebSocket messages
├── services/
│   ├── trader_action_service.py  # Approve, Reject, Watch, and Paper action processors
│   ├── review_session_manager.py # Creation and retrieval of review workspaces
│   ├── workflow_lock_manager.py  # Distributed cache action locks
│   ├── workspace_publisher.py    # RabbitMQ event publishers
│   ├── approval_timeout_service.py # Background timeout monitor
│   ├── replay_processor.py       # Session transition replay
│   ├── historical_comparison_service.py # AI history queries
│   └── trade_review_coordinator.py      # RiskApproved & PositionClosed event consumer
├── validators/
│   └── approval_validator.py # Pre-authorization rule enforcement
├── tests/
│   ├── conftest.py           # Isolation fixtures (SQLite, Redis, MockRabbitMQ)
│   └── test_trade_review.py  # Happy paths, rejections, locks, paper trades, and APIs
└── README.md                 # Documentation
```

---

## Architecture Flow

```mermaid
sequenceDiagram
    autonumber
    Event Bus->>TradeReviewCoordinator: RiskApproved Event
    TradeReviewCoordinator->>ReviewSessionManager: Create Workspace Session
    ReviewSessionManager->>WorkspaceBuilder: Build 10-Section Layout
    ReviewSessionManager->>ReviewRepository: Save Session (PENDING)
    ReviewSessionManager->>WorkspacePublisher: Publish ReviewCreated Event
    
    Trader UI->>FastAPI Router: GET /current
    FastAPI Router-->>Trader UI: 10-Section Workspace Layout & Telemetry
    
    Trader UI->>FastAPI Router: POST /approve (or Reject/Watch/Paper)
    FastAPI Router->>TraderActionService: Process Trader Action
    TraderActionService->>WorkflowLockManager: Acquire Distributed Lock
    TraderActionService->>ApprovalValidator: Validate Action Rules
    alt Action == APPROVE
        TraderActionService->>BrokerConnection: Route Order to Live Broker
        TraderActionService-->>Event Bus: Publish ExecutionRequested Event
    else Action == PAPER
        TraderActionService->>PaperBrokerConnection: Route Order to Simulated Broker
        TraderActionService-->>Event Bus: Publish ExecutionCompleted Event (Paper)
    end
    TraderActionService->>ReviewRepository: Update Session Status (ARCHIVED)
    TraderActionService->>WorkflowLockManager: Release Lock
```

---

## Domain Entity (10-Section Workspace Layout)
Every pending session constructs a premium 10-section structured workspace with full fallback safety defaults if auxiliary dependencies (like Debate or Research data) are missing:
1. **Recommendation**: Symbology, direction, option type, target strike, duration.
2. **AI Recommendation Evidence**: Key metrics supporting the recommendation.
3. **Conflicting Evidence**: Conflicting indicators or trend factors to warn the trader.
4. **Historical Statistics**: Historical win rate, average return, and max drawdown.
5. **Market Context**: Option chain greeks, implied volatility skew, volume.
6. **Risk Metrics**: Capital required, max loss, position sizing, risk score.
7. **Alternative Scenarios**: Performance profiles under varying market shifts.
8. **Trader Rules Alignment**: Compliance checks against trader rules.
9. **Execution Plan**: Order type, fill parameters, slip limit.
10. **Rejection Shortcuts**: Pre-configured rapid-rejection reasons.

---

## Action Rules & Validation
The `ApprovalValidator` enforces the following pre-authorization rules:
- **Trading Window**: Enforces standard Indian Standard Time (IST) market hours (09:15 to 15:30) for live approvals.
- **Single Trade Limit**: Automatically rejects any new recommendation review if there is an active position currently open.
- **Expiry/Timeout**: Workspace reviews expire after 60 seconds (monitored by the background loop). Actions on expired sessions are blocked.
- **Workflow Locks**: Prevent concurrent actions (double approval) using a Redis distributed lock.

---

## Verification
Run tests with:
```bash
.venv\Scripts\python.exe -m pytest backend/app/modules/trade_review/tests/test_trade_review.py -o addopts=""
```
All tests verify domain transitions, lock mechanisms, virtual performance tracking initialization in Redis, and FastAPI endpoint payloads.
