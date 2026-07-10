# Phase 1: Event System Foundation — Implementation Plan

## Overview
Implement the Event Store database schema (Alembic migration) and all enhanced Domain Event classes for the SmartBuy backend.

---

## Part 1: Database Migration (Replace 0001)

### File: `backend/app/core/database/migrations/versions/0001_create_event_store.py`
**Replace the existing file entirely** with a single migration that creates all 4 tables with the new SB-EVT-001/SB-DB-001 schema.

**Tables:**
1. **`event_store`** — UUID PK, `event_name` (VARCHAR, indexed), `event_version` (VARCHAR), `timestamp` (TIMESTAMPTZ, indexed), `correlation_id` (UUID, indexed), `causation_id` (UUID, indexed), `source_module` (VARCHAR, indexed), `source_service` (VARCHAR), `aggregate_id` (UUID, indexed), `payload` (JSONB), `metadata` (JSONB), `created_at` (TIMESTAMPTZ, server_default=now())
2. **`state_transitions`** — `transition_id` (UUID PK), `workflow_id` (UUID, indexed), `correlation_id` (UUID, indexed), `previous_state`/`next_state`/`trigger_event`/`initiating_module` (VARCHAR), `timestamp` (TIMESTAMPTZ), `metadata` (JSONB), `created_at` (TIMESTAMPTZ)
3. **`audit_logs`** — `audit_id` (UUID PK), `timestamp` (TIMESTAMPTZ, indexed), `action`/`module` (indexed)/`entity_type` (VARCHAR), `entity_id` (UUID), `user_id` (UUID nullable), `correlation_id` (UUID, indexed), `request_id` (VARCHAR), `old_state`/`new_state` (JSONB nullable), `metadata` (JSONB), `created_at` (TIMESTAMPTZ)
4. **`dead_letter_queue`** — `dlq_id` (UUID PK), `event_id` (UUID), `original_event` (JSONB), `failure_reason` (TEXT), `retry_count` (INTEGER), `failure_timestamp` (TIMESTAMPTZ), `processing_module` (VARCHAR), `status` (VARCHAR, default 'pending'), `created_at` (TIMESTAMPTZ), `resolved_at` (TIMESTAMPTZ nullable)

All columns: UUID PKs, `server_default=sa.func.now()` for timestamps, `sa.dialects.postgresql.JSONB()` for JSONB, composite indexes where sensible. `down_revision = None`.

---

## Part 2: Update SQLAlchemy Models

### File: `backend/app/core/database/models.py`
**Replace** the existing `EventStoreRecord` with new ORM models matching the new schema:
- `EventStoreRecord` — mapped to the new `event_store` columns
- `StateTransitionRecord` — mapped to `state_transitions`
- `AuditLogRecord` — mapped to `audit_logs`
- `DeadLetterQueueRecord` — mapped to `dead_letter_queue`

All using `Mapped[]` / `mapped_column()` pattern from the existing code.

---

## Part 3: Enhanced Event Classes

### File: `backend/app/shared/events/domain_event.py`
**Enhance** the existing `DomainEvent` to match the new spec:
- Add `event_name` (str), `event_version` (str = "1.0"), `correlation_id` (UUID, **required**), `causation_id` (UUID | None), `source_module` (str), `source_service` (str | None), `aggregate_id` (UUID | None)
- Keep `event_id` (UUID), `timestamp` (datetime, UTC), `payload` (dict), `metadata` (dict), frozen=True
- Add helper property `to_event_store_dict()` for DB serialization

### File structure — one file per category:
Each file contains:
1. A **Pydantic payload model** (BaseModel, frozen) with typed/validated fields
2. An **Event class** (inherits `DomainEvent`, frozen=True) with a `model_validator(mode="before")` that builds payload from named fields
3. Default `event_name` and `source_module` via `Field(default=...)`

| File | Category | Events |
|------|----------|--------|
| `system.py` | System | ApplicationStarted, ApplicationStopped, ModuleRegistered, HealthChanged, ConfigurationReloaded |
| `market.py` | Market | TickReceived, CandleClosed, OptionChainUpdated, VWAPUpdated, MarketOpened, MarketClosed |
| `indicator.py` | Indicator | EMAUpdated, RSIUpdated, MACDUpdated, ATRUpdated, SuperTrendUpdated, IndicatorsCalculated |
| `research.py` | Research | TrendAnalysisCompleted, MomentumAnalysisCompleted, VolumeAnalysisCompleted, PriceActionAnalysisCompleted, OptionsChainAnalysisCompleted, ResearchCompleted |
| `decision.py` | Decision | RecommendationCreated, RecommendationRejected, ConfidenceCalculated, DecisionCompleted |
| `risk.py` | Risk | RiskApproved, RiskRejected, QuantityCalculated, DailyLossLimitReached, RiskValidationCompleted |
| `constitution.py` | Constitution | ConstitutionApproved, ConstitutionRejected, RuleViolationDetected, WorkflowViolationDetected, PositionViolationDetected, TradingWindowViolationDetected |
| `approval.py` | Approval | UserApprovalRequested, UserApproved, UserRejected, ApprovalExpired |
| `execution.py` | Execution | OrderSubmitted, OrderAccepted, OrderRejected, OrderFilled, OrderCancelled, ExecutionCompleted |
| `position.py` | Position | PositionOpened, StopLossMoved, ExitTriggered, PositionClosed, PositionUpdated |
| `learning.py` | Learning | TradeRecorded, DatasetUpdated, AgentScoreUpdated, ReplayGenerated, PostTradeAnalysisCompleted |
| `state_machine.py` | State Machine | StateEntered, StateExited, TransitionRejected, StateFailed |
| `error.py` | Error/DLQ | EventProcessingFailed |

### File: `backend/app/shared/events/__init__.py`
Re-export `DomainEvent` + all event classes from each category file for convenient imports.

---

## Part 4: Update Tests

### File: `tests/unit/shared/test_domain_event.py`
Update to test the enhanced `DomainEvent` — new field names (`event_name`, `correlation_id` as UUID, `source_module`), immutability, `to_event_store_dict()`.

### File: `tests/unit/shared/test_events.py` (NEW)
Tests for each event category:
- Payload validation (valid + invalid data)
- Correct `event_name` and `source_module` defaults
- Immutability

---

## Execution Order
1. Write migration `0001` (replace)
2. Update `models.py`
3. Enhance `DomainEvent` base class
4. Create all 13 category event files
5. Update `events/__init__.py` with all exports
6. Update/add tests
7. Run linting and tests to verify