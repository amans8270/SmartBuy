# Execution Engine Architecture & Specifications

The Execution Engine is the final gateway responsible for executing trade recommendations at the broker layer. It guarantees exactly-once execution, strict state machine transitions, retry on transient failures, database and Redis synchronization, and complete audit compliance.

---

## 1. Component Diagram

```mermaid
graph TD
    subgraph "Execution Engine Module"
        Coord[ExecutionCoordinator] --> |Triggers| ExecMgr[ExecutionManager]
        ExecMgr --> |Acquires Lock| LockMgr[WorkflowLockManager]
        ExecMgr --> |Validates Gateways| OrdVal[OrderValidator]
        ExecMgr --> |Places Orders| OrdMgr[OrderManager]
        ExecMgr --> |Logs Requests| Audit[OrderAuditService]
        ExecMgr --> |Emits Status| Pub[ExecutionPublisher]
        OrdMgr --> |Persists| Repo[ExecutionRepository]
        Sync[BrokerSynchronizationService] --> |Polls & Updates| OrdMgr
        Replay[ReplayProcessor] --> |Dry-Runs History| Repo
    end

    subgraph "External Modules"
        Approval[Approval Engine] --> |Publishes TradeApproved| Coord
        Broker[Broker Integration Layer] <--> |API Calls| OrdMgr
        Redis[(Redis Cache)] <--> |Locks & Status| LockMgr
        DB[(SQL database)] <--> |Transactions| Repo
    end
```

---

## 2. Order State Machine

Strict state transitions are governed by the `OrderStateMachine` class. Transitions from terminal states are forbidden.

```mermaid
stateDiagram-v2
    [*] --> CREATED : execute_trade()
    CREATED --> VALIDATED : validate_order()
    CREATED --> FAILED : Validation Error
    
    VALIDATED --> SUBMITTED : submit_order()
    VALIDATED --> FAILED : Lock/Sub Error
    
    SUBMITTED --> PENDING : Broker Accepted (OPEN/PENDING)
    SUBMITTED --> FILLED : Immediate Broker Fill (MARKET)
    SUBMITTED --> REJECTED : Broker Rejected
    SUBMITTED --> FAILED : Transient Failure Limit
    
    PENDING --> PARTIALLY_FILLED : Broker Partial Fill
    PENDING --> FILLED : Broker Fully Filled
    PENDING --> CANCELLED : Trader Cancelled
    PENDING --> REJECTED : Broker Rejection Update
    PENDING --> FAILED : Sync Error
    
    PARTIALLY_FILLED --> PARTIALLY_FILLED : Multi-Fills
    PARTIALLY_FILLED --> FILLED : Final Fill
    PARTIALLY_FILLED --> CANCELLED : Remaining Canceled
    PARTIALLY_FILLED --> FAILED : Sync/Fatal Error

    FILLED --> [*]
    CANCELLED --> [*]
    REJECTED --> [*]
    FAILED --> [*]
```

---

## 3. Sequence Diagram (Human-In-The-Loop Execution Flow)

```mermaid
sequenceDiagram
    autonumber
    actor Trader as Trader
    participant Review as Trade Review Center
    participant Exec as ExecutionCoordinator
    participant Manager as ExecutionManager
    participant Locks as WorkflowLockManager
    participant Broker as Broker Connection

    Trader->>Review: Click "Approve Trade"
    Review->>Exec: Publish TradeApproved / ExecutionRequested
    Exec->>Manager: execute_trade()
    Manager->>Locks: acquire_lock(correlation_id)
    Locks-->>Manager: Lock Acquired
    Manager->>Broker: place_order(BrokerOrder)
    Broker-->>Manager: OrderResponse (broker_order_id, PENDING)
    Manager->>Exec: Broadcast OrderSubmitted / OrderAccepted
    Note over Manager, Broker: Wait for execution fills or poll updates...
```

---

## 4. API Documentation

### REST endpoints
* `GET /api/v1/executions`
  * Returns list of all active/past execution sessions.
* `GET /api/v1/executions/{id}`
  * Returns detailed session metadata, including status and retries.
* `GET /api/v1/executions/orders/list`
  * Returns list of all broker-placed orders.
* `GET /api/v1/executions/orders/{id}`
  * Returns individual order status, quantity, filled price, and fills.
* `POST /api/v1/executions/orders/cancel`
  * Requests cancellation of an open order at the broker.
* `POST /api/v1/executions/orders/modify`
  * Cancels the old order and places a replacement order with updated price/qty.
* `GET /api/v1/executions/health/status`
  * Returns engine latency telemetry, active sessions, and sync failure rates.
* `GET /api/v1/executions/replay/{id}`
  * Plays back transitions for dry-run analysis.

### WebSocket Route
* `/ws/execution`
  * Streams real-time `ExecutionEventDTO` updates, including:
    * `ExecutionStarted`
    * `OrderSubmitted`
    * `OrderPartiallyFilled`
    * `OrderFilled`
    * `ExecutionCompleted`
    * `ExecutionFailed`

---

## 5. Error Handling & Retry Guide

The Execution Engine implements a strict **Transient vs Non-Transient Failure Policy** with exponential backoff:

| Failure Type | Description | Action |
|---|---|---|
| **Transient** | Network timeouts, temporary broker outages, HTTP 5xx codes. | Retry up to 3 times with exponential backoff (`0.5s * 2^retry`). |
| **Non-Transient** | Insufficient funds, exchange rejection (4xx), invalid symbol, format error. | Abort immediately, release lock, transition session to `FAILED`. |

All errors are recorded to compliance logs via `OrderAuditService` and broadcasted to frontends.
