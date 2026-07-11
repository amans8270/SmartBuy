# Approval Workflow Engine Architecture

This document describes the design, database schemas, state transitions, sequence diagrams, and events for the manual approval engine.

---

## 1. State Machine

An approval session transitions through these states. Only one state exists at any time.

```mermaid
stateDiagram-v2
    [*] --> CREATED : RiskApproved
    CREATED --> PENDING : Single Trade Rule Passed
    CREATED --> REJECTED : Single Trade Rule Failed
    PENDING --> APPROVED : Trader Approves
    PENDING --> REJECTED : Trader Rejects
    PENDING --> EXPIRED : Timeout (120s)
    APPROVED --> ARCHIVED : Auto-Archive
    REJECTED --> ARCHIVED : Auto-Archive
    EXPIRED --> ARCHIVED : Auto-Archive
    ARCHIVED --> [*]
```

---

## 2. Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Trader
    participant API as approval/api
    participant Manager as ApprovalSessionManager
    participant Validator as ApprovalValidator
    participant Lock as WorkflowLockManager
    participant Cache as ApprovalCache
    participant Repo as ApprovalRepository
    participant Pub as ApprovalPublisher

    Trader->>API: POST /approval/approve (approval_id)
    API->>Manager: approve_session(...)
    Manager->>Validator: validate_approve(...)
    Note over Validator: Checks: Status PENDING,<br/>Not Expired, No Active Position,<br/>Market Open, Window Active
    Validator-->>Manager: Validation Passed
    Manager->>Lock: acquire_lock(correlation_id)
    Lock->>Cache: acquire_lock
    Cache-->>Lock: Lock Acquired
    Manager->>Repo: save_session(status=APPROVED)
    Manager->>Pub: publish_approved(TradeApproved)
    Manager->>Repo: save_session(status=ARCHIVED)
    Manager->>Cache: invalidate_session / clear_pending
    Manager->>Lock: release_lock
    Lock-->>Manager: Lock Released
    Manager-->>API: Success Response
    API-->>Trader: JSON {"status": "APPROVED"}
```

---

## 3. ER Diagram

```mermaid
erDiagram
    approval_sessions {
        uuid approval_id PK
        uuid correlation_id FK
        varchar status
        integer expires_in
        timestamp expires_at
        timestamp created_at
        timestamp updated_at
        timestamp approved_at
        timestamp rejected_at
        timestamp expired_at
        timestamp archived_at
        uuid approved_by
        uuid rejected_by
        text rejection_reason
        text trade_card_json
        text risk_summary_json
        text evidence_summary_json
        uuid decision_id
        uuid risk_id
        varchar trader_ip
    }

    approval_audit {
        uuid audit_id PK
        uuid approval_id FK
        uuid correlation_id
        varchar action
        uuid actor_id
        varchar trader_ip
        text reason
        uuid decision_id
        uuid risk_id
        float duration_ms
        timestamp recorded_at
        text metadata_json
    }

    workflow_locks {
        uuid lock_id PK
        uuid approval_id FK
        uuid correlation_id
        timestamp acquired_at
        timestamp expires_at
        varchar holder
    }

    approval_sessions ||--o{ approval_audit : audits
    approval_sessions ||--o| workflow_locks : locks
```

---

## 4. Event Flow

```
[Inbound Events]
  │
  ├── RiskApproved ───────► [ApprovalCoordinator] ──► Create Session ──► Publish ApprovalCreated / Pending
  │
  └── MarketClosed ───────► Auto-Reject Pending Sessions

[Outbound Events]
  │
  ├── ApprovalCreated ────► Published on event bus when session starts
  ├── ApprovalPending ────► Awaiting trader interaction
  ├── TradeApproved ──────► Emitted upon manual approve
  ├── TradeRejected ──────► Emitted upon manual reject / auto-reject
  ├── TradeExpired ───────► Emitted on timeout
  └── ApprovalArchived ───► Emitted when session reaches terminal archive state
```

---

## 5. API Documentation

| Method | Endpoint | Description | Payload / DTO |
|---|---|---|---|
| **POST** | `/api/v1/approval/approve` | Approve a pending session | `ApproveRequest` |
| **POST** | `/api/v1/approval/reject` | Reject a pending session | `RejectRequest` |
| **GET** | `/api/v1/approval/pending` | Get current pending session | `PendingApprovalDTO` |
| **GET** | `/api/v1/approval/status` | Get status of pending session | `ApprovalStatusDTO` |
| **GET** | `/api/v1/approval/history` | Get past approval sessions | `List[ApprovalHistoryItemDTO]` |
| **GET** | `/api/v1/approval/{id}` | Get specific session details | `ApprovalSessionDTO` |
