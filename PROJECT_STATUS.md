# SmartBuy Trading OS — Project Status Brief

**Date:** 2026-07-19  
**Scope:** Full repo scan (docs, modules, API wiring, migrations, tests)  
**Stack:** Python 3.13+, FastAPI, SQLAlchemy async, PostgreSQL, Redis, RabbitMQ

---

## 1. What SmartBuy Is

SmartBuy is an **AI-powered Trading Operating System** aimed at **single-user Indian options trading** (NIFTY/BankNIFTY-style workflow). It is a **modular monolith** with:

- Event-driven departments (research → decision → risk → constitution → approval → execution → position)
- A **persisted workflow state machine**
- Clean Architecture / DDD-ready package boundaries
- Observability (JSON logs, Prometheus, OpenTelemetry hooks)

**Product docs present:** `SmartBuy PRD v1.pdf`, `SmartBuy Trading Operating System.docx`, module READMEs/Architecture.md under several engines.

**Not present:** any frontend (`frontend` / `ui` / `web` missing). Backend-only so far.

---

## 2. High-Level Architecture (As Built)

```
Market Data / Mock Feed
        ↓
Indicators → Market Regime → Strategy Engine → Trade Opportunity
        ↓
Research → (Debate Engine*) → Decision / AI Governor
        ↓
Risk → Constitution → User Approval / Trade Review
        ↓
Execution → Broker (Upstox adapter + mock/paper)
        ↓
Position (exits only via events; never places broker orders directly)
        ↓
Learning / Analytics / Journal / Notifications / Mentor AI
```

\* Debate Engine code exists but is **not mounted** on the master API router (see gaps).

**Core infrastructure**

| Area | Location | Status |
|------|----------|--------|
| App factory | `backend/app/main.py` | Done |
| Config / env | `backend/app/core/config` | Done |
| DI container | `backend/app/core/dependency_injection` | Done |
| DB + Alembic | `backend/app/core/database` + 16 migrations | Done (multi-module schemas) |
| Redis / RabbitMQ | `backend/app/core/redis`, `rabbitmq` | Done |
| State machine | `backend/app/core/state_machine` | Done |
| Domain events | `backend/app/shared/events` | Done (many categories) |
| Middleware / metrics / errors | `backend/app/core/middleware`, `exceptions` | Done |
| Auth (JWT) | `backend/app/modules/auth` | Done; public auth router + protected API |

---

## 3. Work Completed (By Phase / Area)

### 3.1 Backend foundation (documented in README + `docs/backend-foundation.md`)

- FastAPI modular layout: `api`, `core`, `shared`, `modules`
- Health / version / status services and endpoints
- Structured logging, request/correlation IDs, Prometheus `/metrics`
- Docker Compose + Dockerfile + infra/prometheus
- Tooling: Ruff, Black, MyPy, Pytest (cov fail-under 90%), pre-commit

### 3.2 Phases 1–14 (per `session_summary.md`)

| Phase | Deliverable | Evidence in repo |
|-------|-------------|------------------|
| 1 | Project + state machine | `core/state_machine`, app structure |
| 2 | Event bus (RabbitMQ + DLQ concepts) | `core/rabbitmq`, event store migration |
| 3 | DI container | `core/dependency_injection` |
| 4 | Indicator engine | `modules/indicator_engine` (~40 files) |
| 5 | AI Governor / decision workflow | `modules/ai_governor`, `decision`, `modules/ai/*` |
| 6 | Risk, broker, execution | `risk`, `broker` (Upstox adapter), `execution` |
| 7 | Position department | `modules/position` (SL, trailing, 15:20 IST exit patterns) |
| 8 | Learning, analytics, journal | `learning`, `analytics`, `trade_journal` |
| 9 | Paper trading + replay | `paper_trading`, `replay` |
| 10 | Mentor AI + settings | `mentor_ai`, `settings` |
| 11 | Strategy engine | `strategy_engine` |
| 12 | Notifications + WS | `notification` |
| 13 | Master API + WS hub | `api/v1/__init__.py`, `main.py` WS router |
| 14 | E2E integration tests | `backend/tests/integration` — reported **49/49 passed** via scratch runner |

### 3.3 Additional domain modules (beyond the phase list)

These are substantial and have their own docs/migrations/tests:

| Module | Role | API registered? |
|--------|------|-----------------|
| `market_data` | Ticks, candles, option chain, mock feed | Yes |
| `market_regime` | Regime classification | Yes |
| `trade_opportunity` | Opportunity scan/score/publish | **No** (no router include) |
| `research` | Multi-analyzer research department | Yes |
| `debate_engine` | Bull/Bear/Risk adversarial gate | **No** |
| `approval` | User approval workflow | Yes |
| `trade_review` | Review workspace before/with approval | Yes |
| `constitution` | Rule gate (audit still placeholder) | Yes |
| `broker` | Upstox REST adapter + connections | Yes |

### 3.4 API surface (mounted today)

**Public:** auth router  

**JWT-protected** (`api/v1`): system, workflow, approval, trade_review, market_data, indicators, market_regime, strategies, research, decision, risk, constitution, execution, position, broker, paper_trading, journal, replay, mentor, notifications, settings, ai_governor, analytics  

**System endpoints (foundation):** `GET /api/v1/health|version|status`, `GET /metrics`

### 3.5 Database

16 Alembic revisions covering event store, state transitions, audit/DLQ, market data, indicators, regime, strategy, opportunity, research, debate, decision, approval, trade review, execution, position, broker, users.

### 3.6 Tests

- Root: `tests/unit/*`, `tests/integration/api/*`
- Per-module: many `backend/app/modules/*/tests`
- Integration workflow suite + `scratch_runner.py` (happy path, rejections, timeouts, recovery)
- ~69 test files; ~729 Python files under `backend`

### 3.7 Docs maturity

- Root README still describes **foundation-only** (“no trading modules”) — **stale** vs actual code.
- Stronger truth: `session_summary.md` + module READMEs/Architecture for execution, research, debate, opportunity, approval, etc.
- PRD/docx exist for product intent.

---

## 4. What Is Only Partial / Stubbed

Observed in code review (not exhaustive):

| Item | Notes |
|------|--------|
| Constitution audit API | Explicit **placeholder** endpoint until query-backed history |
| Trade review health metrics | Hardcoded benchmark placeholder values |
| Some validators / ABCs | `pass` abstract methods (expected); a few empty handlers |
| Research options/momentum analyzers | Soft `pass` paths on missing data |
| Debate / opportunity | Implemented packages but **not first-class on master router** |
| Learning module | Services/repos exist; **no API router** in v1 assembly |
| Live broker production hardness | Upstox adapter present; production ops (token refresh, rate limits, reconnect) need validation in real market hours |
| Real LLM providers | AI modules/prompts exist; production model wiring/cost/safety not documented as complete |
| Frontend / mobile | **None** |
| Multi-user / multi-tenant | Designed as single-user OS; auth is present but product is single-operator |

---

## 5. What Still Needs To Be Done

Prioritized backlog for a production-capable Trading OS.

### P0 — Correctness & product completeness

1. **Reconcile documentation**  
   - Rewrite root `README.md` and `docs/backend-foundation.md` to match Phases 1–14 + all modules.  
   - Single source of truth: architecture diagram, module map, runbook.

2. **Wire missing modules into the runtime pipeline**  
   - Register `trade_opportunity` and `debate_engine` (and optionally `learning`) on API/event subscription lifecycle.  
   - Ensure event chain is consistent:  
     `Indicators/Regime/Strategy → Opportunity → Research → Debate → Decision → Risk → Constitution → Approval → Execution → Position → Learning`.

3. **End-to-end “real stack” verification**  
   - Docker Compose full path: Postgres + Redis + RabbitMQ + app.  
   - Migrate DB, hit health, run one paper trade happy path without `InMemoryEventBus` only.  
   - Confirm RabbitMQ publish/subscribe for every department handoff.

4. **Broker production path**  
   - Harden Upstox auth, order placement, fill sync, websocket market data.  
   - Kill-switches, reconnect, idempotent order keys, circuit breakers.  
   - Clear paper vs live mode switch in settings.

5. **Security & secrets**  
   - Production JWT/settings, secret rotation, `.env` discipline, no secrets in logs (redaction already started).  
   - Rate limiting / CSRF for any browser UI that will call APIs.

### P1 — Trading quality & safety

6. **Constitution & risk completeness**  
   - Replace audit placeholders with real history queries.  
   - Daily loss limits, max positions, trading window (IST), options-specific rules fully enforced and tested against live-like scenarios.

7. **Position management under live ticks**  
   - Validate SL/target/trailing and **mandatory 15:20 IST exit** under real/replay streams.  
   - Confirm Position never calls broker directly (architecture invariant).

8. **AI stack productionization**  
   - Debate + research + decision: real model backends or deterministic fallbacks.  
   - Prompt/versioning, latency budgets, failure modes (timeout → safe reject).  
   - Mentor AI context quality and guardrails.

9. **Approval / trade review UX backend**  
   - Timeouts, WebSocket push reliability, idempotent approve/reject.  
   - Align `approval` vs `trade_review` responsibilities (avoid dual paths).

### P2 — Product surface & ops

10. **Frontend Trading OS UI** (greenfield)  
    - Dashboard: regime, opportunities, research/debate reports, approval queue, positions, P&L, notifications, settings, paper/replay controls.  
    - WebSocket clients for notification/position/execution/replay streams.

11. **Observability & ops**  
    - Dashboards/alerts on Prometheus metrics, DLQ monitoring, runbooks.  
    - Backup/restore for event store and trade history.

12. **Data & learning loop**  
    - Close loop: post-trade analysis → dataset updates → agent score updates → strategy ranking.  
    - Expose learning/analytics APIs consistently; persist under `data/learning_datasets`.

13. **Test & CI hardening**  
    - Unify pytest entry (root tests + module tests + integration scratch runner).  
    - CI pipeline: lint, typecheck, unit, integration, coverage gate.  
    - Contract tests for event schemas across modules.

14. **Performance**  
    - Tick path latency budgets, Redis hot paths, DB index review under load.  
    - Replay engine scale for multi-day bars.

### P3 — Nice-to-have / later

15. Multi-broker adapters beyond Upstox  
16. Multi-user / team mode (if PRD expands)  
17. Mobile clients  
18. Advanced strategy marketplace / plugin registry beyond current strategy engine  

---

## 6. Suggested Next Sprints

| Sprint | Goal | Exit criteria |
|--------|------|----------------|
| **A** | Doc + API wiring truth | README accurate; opportunity + debate on bus/API; learning path defined |
| **B** | Compose E2E paper trade | One full lifecycle on real Redis/Rabbit/Postgres |
| **C** | Broker paper→live gate | Upstox paper proven; live behind explicit flag + risk locks |
| **D** | Approval/position hardening | Timeouts + 15:20 exit + constitution audit real |
| **E** | Minimal UI** | Approve/reject + positions + notifications MVP |
| **F** | Learning loop + CI** | Post-trade metrics feed strategies; green CI on main |

---

## 7. How To Run (Current)

```powershell
Copy-Item .env.example .env
docker compose up --build
# Dev checks
python -m pip install -e ".[dev]"
pytest
ruff check backend tests
black --check backend tests
mypy
# Workflow integration (reported 49 passed)
python backend/tests/integration/scratch_runner.py
```

---

## 8. Repo Map (Quick)

```
SmartBuy/
├── backend/app/
│   ├── api/v1/          # Master routers + system/workflow
│   ├── core/            # Config, DB, Redis, RabbitMQ, SM, DI, middleware
│   ├── shared/          # Events, schemas, base patterns
│   └── modules/         # 25+ domain packages (see §3)
├── backend/tests/       # Integration helpers + workflow tests
├── tests/               # Foundation unit + API integration
├── docs/                # Backend foundation (stale vs code)
├── infra/               # Prometheus
├── scripts/             # Dev scripts
├── data/learning_datasets/
├── session_summary.md   # Best current handover (Phases 1–14)
├── PROJECT_STATUS.md    # This file
└── PRD / Trading OS docs (pdf/docx)
```

---

## 9. Bottom Line

| Dimension | Assessment |
|-----------|------------|
| **Backend breadth** | **Very advanced** — far beyond “foundation”; most trading departments exist with services, events, migrations, and tests |
| **Integration depth** | **Strong in-memory E2E** (Phase 14); full infra E2E and live broker still need proof |
| **API completeness** | Most modules mounted; **opportunity, debate, learning** lag in public assembly |
| **Frontend** | **Not started** |
| **Docs** | Module docs good; **root docs outdated** |
| **Production readiness** | **Not yet** — needs wiring cleanup, live broker hardening, UI, ops, and closed learning loop |

**Work done:** Modular Trading OS backend (Phases 1–14 + extra engines), event/state-machine core, paper/replay paths, Upstox adapter, JWT API surface, extensive tests.  

**Work remaining:** Accurate docs, finish pipeline wiring, real-stack & live-broker validation, safety/audit completeness, frontend, ops/CI, and production AI/broker hardening.
)
