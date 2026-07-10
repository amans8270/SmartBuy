# SmartBuy Backend Foundation

SmartBuy is an AI-powered Trading Operating System. This sprint implements only the production-ready backend foundation for the modular monolith. It contains no market logic, AI logic, broker logic, or trading logic.

## Folders

- `backend/app`: FastAPI application code for the backend modular monolith.
- `backend/app/api`: HTTP delivery layer with versioned API routers.
- `backend/app/core`: infrastructure code owned by the backend foundation.
- `backend/app/core/config`: settings, configuration loading, and environment policy.
- `backend/app/core/database`: SQLAlchemy async database manager, models, and Alembic migrations.
- `backend/app/core/logging`: JSON structured logging setup.
- `backend/app/core/events`: event metadata helpers.
- `backend/app/core/middleware`: request context, request logging, and Prometheus metrics middleware.
- `backend/app/core/exceptions`: centralized exception hierarchy and handlers.
- `backend/app/core/security`: security utilities such as secret redaction.
- `backend/app/core/constants`: shared infrastructure constants.
- `backend/app/core/dependency_injection`: explicit dependency injection container.
- `backend/app/core/redis`: Redis manager.
- `backend/app/core/rabbitmq`: RabbitMQ manager and event bus adapter.
- `backend/app/core/services`: health, version, and status application services.
- `backend/app/shared`: reusable contracts used by core and future modules.
- `backend/app/shared/base_models`: base Pydantic models.
- `backend/app/shared/base_repository`: repository pattern interfaces.
- `backend/app/shared/base_service`: async service lifecycle interfaces.
- `backend/app/shared/responses`: standard API response envelopes.
- `backend/app/shared/utils`: small pure utility functions.
- `backend/app/shared/interfaces`: abstract interfaces such as the event bus.
- `backend/app/shared/events`: immutable domain event envelopes.
- `backend/app/shared/schemas`: API read schemas.
- `backend/app/modules`: reserved package for future independent modules. No trading modules exist yet.
- `infra`: deployment and observability configuration.
- `tests`: unit and integration tests.
- `docs`: architecture and operational documentation.
- `scripts`: local developer commands.

## Design Decisions

- Modular monolith: one deployable backend with strict package boundaries for future modules.
- Clean Architecture: API routes depend on services and schemas, not directly on database, Redis, or RabbitMQ clients.
- DDD ready: `modules` is reserved for bounded contexts, but no trading domain is implemented in this sprint.
- Repository Pattern ready: `AsyncRepository` defines persistence contracts without forcing a concrete repository yet.
- Dependency Injection: `Container` owns application managers and services explicitly.
- CQRS ready: immutable `DomainEvent` and append-only `event_store` migration support future projections.
- Event driven: RabbitMQ manager implements the event bus interface.
- Async only: FastAPI routes, managers, services, and health checks are asynchronous.
- Strong typing: Pydantic v2 models and strict MyPy configuration are used.
- Observability first: JSON logs, request IDs, correlation IDs, duration logging, Prometheus metrics, and OpenTelemetry hooks are included.
- Production error handling: centralized handlers return standard error responses and do not expose stack traces in production.

## Dependencies

- FastAPI: async HTTP API framework.
- SQLAlchemy 2.x: async database access.
- Alembic: database migrations.
- asyncpg: PostgreSQL async driver.
- redis: async Redis client.
- aio-pika: RabbitMQ async client.
- Pydantic v2 and pydantic-settings: typed schemas and environment configuration.
- Structlog: structured JSON logging.
- Prometheus client: metrics endpoint and HTTP metrics.
- OpenTelemetry: optional tracing instrumentation.
- Pytest, pytest-asyncio, pytest-cov: tests and coverage enforcement.
- Ruff, Black, MyPy: linting, formatting, and strict typing.

## Local Run

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Endpoints:

- `GET /api/v1/health`
- `GET /api/v1/version`
- `GET /api/v1/status`
- `GET /metrics`

Developer checks:

```powershell
python -m pip install -e ".[dev]"
pytest
ruff check backend tests
black --check backend tests
mypy
```

