# SmartBuy Trading OS — Session Summary & Handover Document

This document summarizes the current architecture, implemented phases, and verified execution results for the **SmartBuy Trading OS** (a low-latency, single-user option trading system for the Indian market). This is designed for subsequent coding agents to understand the system state and continue development or add new features.

---

## 1. System Architecture Overview

SmartBuy is built on an **Event-Driven Architecture (EDA)** with a strictly enforced, persisted **State Machine** governing the workflow.

```mermaid
graph TD
    subgraph Market Data
        T[TickReceived] --> PM[Position Manager]
    end
    
    subgraph Workflow Engine
        S[SignalDetected] --> RG[Research Engine]
        RG --> DG[AI Governor/Decision]
        DG --> RK[Risk Department]
        RK --> CT[Constitution Department]
        CT --> UA[User Approval]
        UA --> EX[Execution Department]
        EX --> PM
    end
    
    subgraph Execution
        EX --> BK[Broker Interface]
    end
```

### Key Architectural Boundaries:
1. **The State Machine** (`backend/app/core/state_machine/`): Enforces state transition rules (e.g., must validate risk/constitution before user approval; cannot execute without approval).
2. **Event Bus** (`backend/app/core/events/`): Subscribes departments to events. For production, RabbitMQ is used. For tests, a lightweight `InMemoryEventBus` is utilized.
3. **DI Container** (`backend/app/core/dependency_injection/container.py`): Injects repositories, managers, and connection interfaces across all modules.
4. **Position Department Rule**: The Position Department *never* places orders directly with the broker. It only evaluates tick data and publishes `ExitTriggered` events. The Execution Department listens to these and calls the broker.

---

## 2. Implemented Phases Summary

Below is the summary of the phases built, including Phase 14 which was completed in the current session.

### Phase 1 to 5: Core & Workflow Foundation
- **Phase 1: Project Setup & State Machine**: Set up directory structure, FastAPI app, base state machine, and database configuration.
- **Phase 2: Event Bus**: RabbitMQ manager, publishers, subscribers, and dead-letter queue (DLQ) support.
- **Phase 3: DI Container**: Centralized dependency injection using SQLAlchemy-based session managers.
- **Phase 4: Indicator Engine**: Real-time technical indicators (EMA, RSI, MACD, Bollinger Bands) computation using sliding-window pandas/numpy arrays.
- **Phase 5: AI Governor & Decision Department**: State-driven workflow governor managing the transition from a trade recommendation to order placement.

### Phase 6 to 10: execution & Risk Layer
- **Phase 6: Risk, Broker Connection & Execution**: Implemented position sizing, daily loss limit tracking, and broker abstraction (mock connection + execution monitor).
- **Phase 7: Position Department**: Manages active trade lifecycle, P&L calculations, stop-losses, and mandatory 15:20 IST time-based exits for Indian options.
- **Phase 8: Learning, Analytics & Journal**: Post-trade analysis, evaluating AI Organization decisions, calculating performance metrics, and creating journal entries.
- **Phase 9: Paper Trading & Replay Engine**: Drop-in paper trading broker (inheriting `BrokerConnection`) and a read-only historical bar/tick replay service.
- **Phase 10: Mentor AI & Settings**: Natural language focus/bias compiler and audited settings module.

### Phase 11 to 13: Signal, Notifications & API Assembly
- **Phase 11: Strategy Engine**: Technical pattern scanner running rule-sets against indicators (independent of market bias).
- **Phase 12: Notification Module**: Event-driven notification system pushes workflow events to DB and streams them instantly to the UI via WebSockets.
- **Phase 13: Master API Router & WebSocket Hub**: Merged all 19 module routers under `/api/v1` and set up root-level multiplexed WebSockets.

### Phase 14: End-to-End Integration Tests (Implemented in this Session)
- **Infrastructure**: Added `InMemoryEventBus` and `TestSystem` helper under `backend/tests/integration/conftest.py` to allow sub-second, zero-dependency testing of all workflow branches.
- **Happy Path (`test_happy_path.py`)**: Validates the trade lifecycle from signal detection through position closure.
- **Rejection Flows (`test_rejections.py`)**: Tests Risk rejections, Constitution violations, manual user rejects, and transition matrix enforcement.
- **Timeouts (`test_timeouts.py`)**: Models USER_APPROVAL, ORDER_EXECUTION, and POSITION_EXIT timeout state paths.
- **Recovery (`test_recovery.py`)**: Validates restoring the in-memory state machine from database transition logs.

---

## 3. Test Execution Results

All integration tests are runnable via a lightweight scratch runner:

```bash
python backend/tests/integration/scratch_runner.py
```

### Output:
```
Running TestHappyPath.test_all_critical_events_published... PASSED
Running TestHappyPath.test_correlation_id_is_consistent... PASSED
Running TestHappyPath.test_full_lifecycle_reaches_post_trade... PASSED
Running TestHappyPath.test_pnl_in_position_closed_is_positive_for_target... PASSED
Running TestHappyPath.test_state_transitions_are_monotonic... PASSED
Running TestHappyPath.test_transition_history_is_complete... PASSED
...
Running TestStateRecovery.test_recovery_from_empty_history... PASSED
Running TestStateRecovery.test_recovery_preserves_correlation_id... PASSED
Running TestStateRecovery.test_recovery_to_mid_workflow_state... PASSED

--------------------------------------------------
Test Run Finished. Passed: 49, Failed: 0
```

---

## 4. Guide for Future Feature Implementations

If you are a coding agent picking up this codebase, here is how to extend the system:

1. **Adding a New API Endpoint**:
   - Define your router in `backend/app/modules/<module_name>/api/router.py`.
   - Register it inside the master router file at `backend/app/api/v1/__init__.py`.
2. **Adding a New State Transition**:
   - Add the new state enum inside `backend/app/core/state_machine/models.py`.
   - Define the allowed transitions in the matrix inside `backend/app/core/state_machine/transitions.py`.
   - Write integration tests in `backend/tests/integration/test_rejections.py` or a new test module.
3. **Updating Event Schemas**:
   - Event definitions live inside `backend/app/shared/events/`. Pydantic models are frozen by default. Make sure payloads serialize correctly through RabbitMQ.
