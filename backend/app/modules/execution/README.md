# Execution Engine Module

The **Execution Engine** module is the single, stateful gateway allowed to route trade recommendations to the Broker Integration Layer. It enforces strict compliance gating, distributed locking, and automatic fill tracking.

## Core Features
1. **Exactly-Once Execution**: Enforced using distributed Redis and database locks based on trade `correlation_id` to prevent dual-order submissions.
2. **Strict State Machine**: Tracks transitions from `CREATED` to `VALIDATED`, `SUBMITTED`, `PENDING`, `PARTIALLY_FILLED`, and `FILLED`/`FAILED`/`CANCELLED`/`REJECTED`.
3. **Transient Failure Retry**: Uses exponential backoff retry on temporary network and broker outages (HTTP 5xx), while immediately failing on non-transient issues (e.g. insufficient balance).
4. **Broker Synchronization**: Automatically aligns local status records with broker execution reports.
5. **Real-time Streaming**: Broadcasts live status updates and fill history over WebSockets.
6. **Telemetry & Latency Monitoring**: Telemetry tracking order latency, fill latency, and sync failures.

## Directory Structure
```
execution/
├── api/
│   ├── router.py             # REST API routes
│   └── websocket.py          # WebSocket updates streaming route
├── cache/
│   └── execution_cache.py    # Redis session cache and lock manager
├── domain/
│   ├── entities.py           # Domain entities (immutable where possible)
│   └── exceptions.py         # Custom engine exceptions
├── events/
│   └── events.py             # RabbitMQ domain event classes
├── execution_manager/
│   └── manager.py            # Orchestrator & retry logic
├── health/
│   └── health_service.py     # Latency & retry telemetry monitor
├── order_manager/
│   └── manager.py            # Low-level orders & fill averages manager
├── repositories/
│   └── execution_repository.py # SQLAlchemy raw-SQL persistence repo
├── schemas/
│   └── schemas.py            # Pydantic schemas and DTOs
├── services/
│   ├── order_audit_service.py # Immutable payload audit log service
│   ├── order_state_machine.py # State machine rules checker
│   ├── execution_publisher.py # Domain event publisher
│   ├── replay_processor.py    # Safe history replay service
│   └── execution_coordinator.py # RabbitMQ subscriber and delegator
├── synchronization/
│   └── sync_service.py       # Broker poll/sync alignment service
└── tests/
    └── test_execution_engine.py # Comprehensive test suite
```

## Running Tests
Run all tests inside the virtual environment:
```bash
.venv\Scripts\python.exe -m pytest backend/app/modules/execution/tests/test_execution_engine.py -o addopts=""
```
For full architecture specifications and diagrams, see [Architecture.md](file:///x:/smartBuy/backend/app/modules/execution/Architecture.md).
