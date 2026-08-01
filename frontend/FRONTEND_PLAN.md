# SmartBuy Trading OS — Frontend Implementation Plan

> **⚠️ Superseded (2026-08-01):** the cinematic HUD plan below has been replaced by
> [`REBUILD_PLAN.md`](./REBUILD_PLAN.md) — a simpler, non-tech-user-first UI (5-item
> nav, daily ritual dashboard, Muhurat tab). This file is kept for history.

**Date:** 2026-07-19  
**Status:** Superseded — see REBUILD_PLAN.md  
**Backend:** FastAPI JWT API + WebSockets (no UI exists yet)

---

## 1. Locked decisions (from you)

| Decision | Choice |
|----------|--------|
| Stack | **Next.js + React + TypeScript** (App Router) |
| Visual intensity | **High** — 3D + particles (Three.js / R3F), with reduced-motion fallback |
| MVP scope | **Full OS surface** (all major modules in UI) |
| Approval UX | **Single Approval Center** (one screen; hide dual backend modules) |
| Trading mode | **Paper first; Live locked** until explicit unlock |
| Repo layout | **`frontend/`** monorepo folder |

---

## 2. Product experience (cinematic flow)

### 2.1 Act 1 — Landing (AI / gaming shell)

**Route:** `/`

**Feel:** Dark command-center / neural trading OS, not a bland fintech site.

**Scene (WebGL):**
- Orbiting particle field + neural graph (nodes = market / risk / AI departments)
- Subtle rotating NIFTY-style HUD rings, scanlines, chromatic glow
- Ambient “system boot” audio optional (muted by default; user toggle)
- Live fake telemetry crawl (or real `/health` pulse) so it feels online

**Primary CTA:**  
**“Let’s Go Make Money”**  
→ triggers **UI shift animation** (not a hard page cut):
1. Camera punch-in / particles collapse into a portal
2. HUD panels fold into a vertical card silhouette
3. Crossfade + route transition into Login (~1.2–1.8s)
4. Prefers-reduced-motion: short 300ms fade only

**Secondary:** System status, Paper-first badge, “How SmartBuy works” (short scroll or modal).

### 2.2 Act 2 — Auth

**Routes:** `/login`, `/register` (register optional behind feature flag if single-operator)

**Backend:**
- `POST /api/v1/auth/login` (OAuth2 form: username + password)
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/auth/me` (JWT)

**UX:**
- Holographic auth card over residual 3D background (lighter than landing)
- On success: token store → **AI boot animation** → dashboard
  - Sequence: “IDENTITY VERIFIED” → “LOADING DEPARTMENTS” → department icons light up → cut to `/dashboard`
- On failure: red glitch toast; no dashboard leak

**Tokens:**
- Access + refresh in **httpOnly cookies** (preferred) *or* memory + secure cookie hybrid  
- Initial MVP acceptable: `access_token` in memory + `refresh_token` in `httpOnly` cookie via Next Route Handlers (BFF) to avoid XSS on access token if possible  
- WebSocket auth: `?token=<access>` (matches backend)

### 2.3 Act 3 — Trading OS Dashboard

**Route:** `/dashboard` (and nested module routes)

**Layout:** App shell with:
- Top bar: mode (PAPER / LIVE locked), connection health, clock IST, notifications
- Left rail: modules
- Center: active workspace
- Right drawer (optional): Mentor AI + alerts

**Default landing after login:** Command Dashboard (regime + opportunities + approval CTA + position strip).

---

## 3. Information architecture (Full OS)

```
/                          Landing cinematic
/login                     Auth
/register                  Auth
/dashboard                 Command center (home)
/approval                  Single Approval Center  ★ primary money path
/market                    Market data + option chain
/indicators                Indicator panels
/regime                    Market regime
/strategies                Strategy engine
/opportunities             Trade opportunities
/research                  Research reports
/debate                    Debate reports
/decision                  Decision / recommendations
/risk                      Daily risk status
/execution                 Orders / executions
/positions                 Live position + timeline + manual exit
/paper                     Paper account
/journal                   Trade journal
/replay                    Replay sessions
/mentor                    Mentor AI chat
/analytics                 Analytics
/notifications             Notification center
/settings                  Settings (risk, broker mode, UX)
/workflow                  Active workflow / governor state
```

**Protected:** everything under `/dashboard` and modules requires valid session.  
**Public:** `/`, `/login`, `/register`.

---

## 4. Backend API map (frontend must consume)

Base: `SMARTBUY_API_V1_PREFIX` → default `/api/v1`  
Auth header: `Authorization: Bearer <access>`

### Core
| Area | Endpoints / WS |
|------|----------------|
| Health | `GET /health`, `/version`, `/status`, `/metrics` |
| Auth | `/auth/login`, `/register`, `/refresh`, `/me` |
| Workflow | `GET /workflow/active`, `/workflow/history` |

### Pipeline (trade path)
| Module | REST (representative) | WebSocket |
|--------|----------------------|-----------|
| Market | `/market/...` ticks, candles, chain, snapshot | `/ws/market/{symbol}?token=` |
| Indicators | `/indicators/...` | module WS if used |
| Regime | `/market-regime/...` | `/ws/...` regime |
| Strategies | `/strategies/...` | strategy WS |
| Opportunities | `/opportunities/...` | `/opportunities/ws/{instrument}` |
| Research | `/research/report/{id}` | research WS |
| Debate | `/debate/report/{id}` | debate WS |
| Decision | `/decision/current-decision`, `/{correlation_id}` | decision WS |
| Risk | `/risk/daily-status`, `/{correlation_id}` | — |
| **Approval Center** | Approval + Trade Review APIs unified in UI | approval/review WS if present |
| Execution | `/execution/...` | execution WS |
| Position | `/position/current`, `/pnl`, `/manual-exit` | `/ws/position?token=` |
| Notifications | `/notifications...` | `/ws/notifications?token=` |

### Support
Paper, journal, replay, mentor, analytics, settings, broker, constitution (read/audit).

**UI rule:** Approval Center is one product surface that may call:
- Approval session APIs **and/or**
- Trade Review approve/reject/paper/watch  

Backend dual paths stay internal; user sees **one** Approve / Reject / Paper / Watch flow.

---

## 5. Recommended tech stack (concrete)

```
frontend/
  Next.js 15 (App Router)
  TypeScript (strict)
  Tailwind CSS 4 + CSS variables (design tokens)
  shadcn/ui + Radix (accessible controls)
  Framer Motion (page + HUD transitions)
  @react-three/fiber + drei + three (landing + boot scenes)
  TanStack Query (server state)
  Zustand (UI/session ephemeral state)
  Zod + openapi-typescript (typed API)
  axios or ky (HTTP client)
  date-fns-tz (IST trading clock)
  recharts or lightweight-charts (candles / PnL)
  sonner (toasts)
  eslint + prettier + vitest + playwright
```

**Env:**
```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_WS_BASE_URL=ws://localhost:8000
NEXT_PUBLIC_DEFAULT_SYMBOL=NIFTY
NEXT_PUBLIC_ENABLE_LIVE=false
```

---

## 6. Design system — “Trading OS HUD”

### 6.1 Visual language
- Background: near-black `#05070D` + deep navy panels
- Accents: electric cyan / lime profit / rose loss / amber warning
- Typography: geometric sans (e.g. Geist / Inter) + mono for numbers
- Corners: slight radius; glass panels `backdrop-blur` + 1px neon borders
- Motion: 120–200ms micro; 800–1800ms cinematic only on landing/login/boot
- Density: desktop-first trading density; tablet usable; mobile = read + approve only

### 6.2 Accessibility / performance
- `prefers-reduced-motion`: disable R3F heavy scenes; static poster + CSS
- Cap DPR on mobile; pause WebGL when tab hidden
- Never block approve/reject on animations
- Color is not the only signal (icons + text for P&amp;L)

### 6.3 Mode chrome (critical UX)
- **PAPER** badge always visible (green outline)
- **LIVE** badge only after unlock; red pulse; confirmation modal:
  - Type `LIVE` + acknowledge risk
  - Only enabled if `NEXT_PUBLIC_ENABLE_LIVE` and backend `broker_mode` / settings allow

---

## 7. Architecture (frontend)

```
frontend/
  app/
    (public)/
      page.tsx                 # Landing cinematic
      login/page.tsx
      register/page.tsx
    (os)/
      layout.tsx               # App shell, auth gate
      dashboard/page.tsx
      approval/page.tsx
      market/page.tsx
      ...
    api/                       # optional BFF route handlers
  components/
    cinematic/                 # LandingScene, BootSequence, PortalTransition
    shell/                     # Sidebar, TopBar, StatusPills
    approval/                  # Unified Approval Center
    charts/
    trading/
  features/                    # feature modules (hooks + UI)
    auth/
    market/
    approval/
    position/
    ...
  lib/
    api/client.ts
    api/generated/             # openapi types
    ws/useWebSocket.ts
    auth/session.ts
    time/ist.ts
  stores/
    ui-store.ts
    connection-store.ts
  styles/
    globals.css
```

### State strategy
| Kind | Tool |
|------|------|
| Server data | TanStack Query (REST) |
| Streams | WS hooks → Query cache updates / Zustand slices |
| Auth session | Secure storage + refresh interceptor |
| UI (sidebar, drawers) | Zustand |
| Forms | React Hook Form + Zod |

### WebSocket pattern
```ts
// Single reconnecting client per channel
useWsChannel('/ws/position', token, {
  onMessage: (msg) => queryClient.setQueryData(['position','current'], msg)
})
```
- Auto-reconnect with backoff  
- Pause when unauthenticated  
- Heartbeat via backend receive loop (client sends ping text periodically)

---

## 8. Key screens (Full OS) — what “done” looks like

### 8.1 Command Dashboard
- Active workflow card (`/workflow/active`)
- Regime chip + confidence
- Top opportunities list → deep link
- **Approval urgent banner** if pending session
- Position strip (symbol, entry, LTP, PnL, SL, target) or “FLAT”
- Daily risk meter (`/risk/daily-status`)
- Notification preview

### 8.2 Single Approval Center ★
**Most important money UI.**

Layout (single scrollable command card):
1. Instrument + direction + score  
2. Entry / SL / targets / qty (risk-sized)  
3. Research summary (expand full report)  
4. Debate outcome + strength  
5. Decision confidence / quality  
6. Risk checks pass/fail  
7. Countdown timer (approval timeout)  
8. Actions: **Approve** | **Reject** | **Paper** | **Watch**

Rules:
- Disable Approve if timer expired, workflow locked, or active position exists  
- Approve → optimistic UI → wait execution/position events  
- Clear PAPER vs LIVE label on the button (“Approve PAPER trade”)

### 8.3 Positions
- Live mark-to-market via `/ws/position`
- Timeline of SL moves / exit reasons
- Manual exit (confirm modal)
- History table

### 8.4 Market / Indicators / Regime
- Symbol switcher (NIFTY / BANKNIFTY)
- Candle chart + indicator overlays
- Option chain table (ATM highlight)
- Regime history sparkline

### 8.5 Pipeline viewers (Research → Debate → Decision)
- Correlation/opportunity ID context from selection
- Side-by-side evidence panels
- “Open in Approval” when risk-approved

### 8.6 Strategies / Opportunities
- Rankings, configs, enable/disable (if API allows)
- Opportunity feed with priority filters

### 8.7 Execution
- Orders list, cancel/modify where supported
- Status badges: SUBMITTED → FILLED / REJECTED

### 8.8 Paper / Replay / Journal / Mentor / Analytics / Settings
- Paper: balance, reset, history  
- Replay: load session, play controls + WS  
- Journal: list/edit notes  
- Mentor: chat + today’s context  
- Analytics: PnL curves, win rate  
- Settings: risk %, max daily loss, notifications, **Live unlock**, theme density  

---

## 9. Cinematic implementation plan

### Phase C0 — Foundation (3–5 days)
- Scaffold Next.js in `frontend/`
- Tailwind + design tokens + shadcn
- API client + auth login/refresh/me
- Route groups public vs OS
- Empty shell layout

### Phase C1 — Cinematic auth (4–6 days)
- Landing R3F scene + CTA
- Portal transition to login
- Login/register forms
- Boot sequence to dashboard
- Reduced-motion paths
- Performance budget (60fps desktop target on mid GPU)

### Phase C2 — Money path MVP inside Full OS (5–8 days)
Even with Full OS goal, **ship this path first inside the shell**:
1. Dashboard skeleton  
2. Approval Center (unified)  
3. Position live view  
4. Notifications WS  
5. Paper badge + settings mode  
6. Manual exit  

*This is when the product becomes usable for paper trading.*

### Phase C3 — Market intelligence (5–7 days)
- Market, indicators, regime, strategies, opportunities
- Charts + WS ticks

### Phase C4 — AI departments (4–6 days)
- Research, debate, decision, workflow governor views
- Correlation-linked navigation

### Phase C5 — Ops & learning (4–6 days)
- Execution, risk detail, journal, replay, mentor, analytics, settings polish
- Live unlock UX (still default locked)

### Phase C6 — Hardening (3–5 days)
- Playwright e2e: landing → login → dashboard → approve paper  
- Error boundaries, empty states, offline banners  
- Bundle split: R3F only on public routes  
- Docker service for frontend in compose (optional)

**Calendar estimate (1 strong FE eng):** ~6–9 weeks Full OS polished.  
**2 eng:** ~4–5 weeks with parallel cinematic + OS modules.

---

## 10. Implementation rules (quality)

1. **No trade action without explicit click** — animations never auto-approve.  
2. **Paper is default** — Live requires double confirm + settings.  
3. **One Approval Center** — no duplicate Approve buttons elsewhere except deep links.  
4. **IST clock** everywhere for session/15:20 awareness.  
5. **Optimistic UI only where reversible**; orders/approvals wait for server ack.  
6. **Typed API** — generate types from OpenAPI when backend exposes `/openapi.json`.  
7. **WS resilience** — show “LIVE FEED” / “RECONNECTING” pills.  
8. **Kill-switch UX** — Settings + top bar: pause new entries (if backend settings support; else FE flag).  

---

## 11. Docker / monorepo integration (later)

```yaml
# docker-compose addition (future)
frontend:
  build: ./frontend
  ports: ["3000:3000"]
  environment:
    NEXT_PUBLIC_API_BASE_URL: http://localhost:8000
```

Local dev:
```bash
# terminal 1 — backend
docker compose up
# terminal 2 — frontend
cd frontend && npm run dev
```

---

## 12. Success metrics

| Metric | Target |
|--------|--------|
| Landing → Login transition | Feels intentional; &lt; 2s; no jank |
| Login → Dashboard boot | Clear “AI OS” moment; &lt; 2.5s |
| Time to first paper approve | &lt; 3 clicks from dashboard when pending |
| Position PnL update latency | Visibly near-real-time via WS |
| Lighthouse / a11y | Keyboard usable on Approval + Login |
| Bundle | Landing JS isolated; OS route doesn’t load full R3F if possible |

---

## 13. Risks & mitigations

| Risk | Mitigation |
|------|------------|
| Dual Approval vs Trade Review APIs diverge | Adapter layer `features/approval/api.ts` normalizes DTOs |
| Backend pipeline gaps | UI shows workflow state honestly (“waiting risk”, “no feed”) |
| Heavy 3D kills laptops | DPR cap, LOD, reduced-motion, pause offscreen |
| WS token expiry | Refresh access before reconnect; re-auth modal |
| Scope creep (Full OS) | Ship C2 money path before C3–C5 polish |

---

## 14. Immediate next implementation steps

When you say **start building**:

1. Scaffold `frontend` with Next.js + Tailwind + shadcn  
2. Implement auth client + middleware protection  
3. Build LandingScene + portal transition + Login  
4. Boot animation → Dashboard shell  
5. Approval Center + Position + Notifications  
6. Expand module pages per Phase C3–C5  

---

## 15. Open items (non-blocking; defaults chosen)

| Item | Default if you don’t care |
|------|---------------------------|
| Brand name on landing | “SmartBuy” / “Trading OS” |
| Audio on landing | Off by default |
| Register public? | Yes in dev; can lock later |
| Chart lib | `lightweight-charts` for candles |
| Component kit | shadcn/ui |

---

## Bottom line

- **Frontend = Next.js App Router in `frontend/`**, cinematic high-end landing, portal to login, AI boot into a **full Trading OS**.  
- **Single Approval Center** is the heart of the product UI.  
- **Paper-first / Live locked** is non-negotiable chrome.  
- Build in phases: **Foundation → Cinematic auth → Money path → Market → AI depts → Ops → Hardening**.

Say **“start frontend”** (or “start phase C0”) when you want implementation to begin in the repo.
