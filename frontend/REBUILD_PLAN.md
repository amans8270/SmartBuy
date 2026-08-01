# SmartBuy Frontend Rebuild — "Simple Trading Companion"

**Date:** 2026-08-01
**Status:** ✅ **Implemented** (all 6 phases; build clean, 15/15 UI tests, 104/104 backend unit tests)
**Goal:** Non-technical user runs a *daily ritual*, not a cockpit. Abstract the background machinery; show only what matters.
**Constraints:** Minimal backend changes. Existing trading system untouched. Muhurat tab is insight-only.

---

## 0. Current-state analysis (findings)

### 0.1 What's wrong for a non-tech user

| # | Problem | Evidence |
|---|---------|----------|
| 1 | **Navigation overload** | 19 sidebar items + 2 hidden pages (`/broker`, `/notifications`); 9 of 19 pages dump raw JSON |
| 2 | **Daily ritual is scattered** | Upstox token paste lives on hidden `/broker` page; engine start exists in 3 places (topbar, dashboard, palette) |
| 3 | **Internals leak into UI** | Raw JSON (`/settings`, `/paper`, stub modules, evidence blocks), correlation IDs, "regime classification", "arbiter verdicts" |
| 4 | **Mock data mixed with real** | Dashboard AI card, market option chain, research/debate/mentor pages show hardcoded numbers alongside live data |
| 5 | **Cinematic friction** | three.js landing + portal transition + boot sequence stand between the user and the one daily task |

### 0.2 Critical backend defects the frontend currently hits

| # | Defect | Impact |
|---|--------|--------|
| A | Frontend calls `POST /api/v1/system/engine/start` etc., backend mounts `/api/v1/engine/*` (no `/system` prefix) | **Engine start/stop 404s — activation is broken today** (`frontend/src/lib/api/trading.ts:169-182` vs `backend/app/api/v1/system.py`) |
| B | Broker router uses `container.token_manager` / `container.token_repository`, container defines `broker_token_manager` / `broker_token_repository` | **`/broker/set-token` + `/broker/token-status` throw AttributeError — token ritual is broken** (`backend/app/modules/broker/api/router.py:195,202,222,225` vs `container.py:580,586`) |
| C | `EngineControlService.start_engine()` starts at any time; hours checked only silently in `can_scan_new_trades()` | No "market is closed" rejection possible — must add explicit gate (`backend/app/core/services/engine_control.py:138-158`) |

---

## 1. Product model: the Daily Ritual

For a non-tech user there are exactly three moments:

1. **Morning (before 9:15 or at open):** log in → paste today's Upstox access key → press **Start trading**.
2. **During the day:** get notified when a trade needs a decision → Approve / Reject.
3. **Evening:** see today's P&L and trades.

Everything else — research agents, debates, regime, indicators, strategies — is background machinery the UI should *not* expose by default.

---

## 2. New information architecture

```
/            → smart redirect (authed → /dashboard, else /login). Cinema landing removed.
/login       → plain, fast login card. No boot theatre.
/dashboard   → HOME: Today's setup ritual + live status + attention banner
/approval    → "Decision needed" (existing page, simplified, JSON tucked away)
/trades      → NEW: live position + today's trades + history (replaces /positions; /positions redirects here)
/muhurat     → NEW: auspicious timing insight (separate tab, zero trading interference)
/settings    → broker OAuth (advanced), paper account, notifications, "Advanced tools" links
```

- **Sidebar: 5 items** (Home, Decisions, Trades, Muhurat, Settings). Collapsible rail retained.
- **Legacy module pages stay live at their URLs** (`/market`, `/research`, `/indicators`, ...) but are unlinked from nav and reachable via Settings → "Advanced tools". Nothing breaks; power debugging remains.
- Topbar slimmed: logo, **Market OPEN/CLOSED chip**, PAPER/LIVE chip, connection dot, IST clock, bell (unread), user menu. **Start/stop removed from topbar** — single activation point = dashboard.
- Copy system: human words only. "Engine" → "Trading service". "Approval" → "Decision needed". Correlation IDs, regimes, arbiters never appear in primary UI.

---

## 3. Dashboard — "Today's setup" ritual card (core build)

Two-step checklist, ordered, impossible to misread:

**Step 1 — Today's Upstox key**
- Token valid → green chip: "Connected · expires ~3:30 AM tomorrow" + small "Replace key" button.
- Not set/expired → paste box (password-style input, show/hide eye), **"Where do I get this key?"** expandable 3-step guide with link to Upstox, **Save key** button.
- Inline errors from backend (expired token, too short) rendered as plain sentences.

**Step 2 — Start trading**
- Disabled until Step 1 green, with reason shown ("Add today's key to continue").
- Market-hours line always visible: "Market hours: 9:15 AM – 3:30 PM IST · **Open now** / **Closed**".
- Click **Start trading** → `POST /engine/start`.
  - **Market open** → success: "Trading is active since 9:42 AM", card converts to compact status + **Stop** button.
  - **Market closed** → friendly error state in-card + toast: "Market is closed right now. You can start trading between 9:15 AM and 3:30 PM IST, Monday–Friday. **Opens in 5h 12m.**" (uses `next_open_ist` from the API error contract in §5).

**Below the ritual card:**
- 🔴 **"Decision needed" banner** whenever an approval is pending (poll + WS) → deep-links to `/approval`.
- **Today's position** strip (WS `/ws/position`): symbol, entry, LTP, P&L (₹ + %, icon + colour), or calm "No open position".
- **Today at a glance:** daily P&L vs daily-loss limit bar, trade count, PAPER/LIVE chip.
- **Muhurat teaser chip:** current auspicious status ("Abhijit Muhurat in 22 min" / "Rahu Kaal until 10:42") → deep link to `/muhurat`.
- Token-expiry warning elevated here (currently buried in `/broker`).

No mock content anywhere on this page. Honest empty states ("No signal yet — the system is scanning").

---

## 4. Approvals & Trades — simplify, don't rebuild

- **/approval:** keep layout, countdown, A/R/P/W hotkeys. Move Research/Debate/Decision/Risk JSON into a collapsed **"Technical details"** accordion. Buttons relabelled: "Approve trade", "Reject", "Try as paper", "Watch". Mobile: thumb-sized stacked buttons.
- **/trades:** merge current-position hero (existing WS), 15:20 square-off countdown, and history table into one page; link each row to journal. `/positions` 301-redirects to `/trades`.

---

## 5. Backend changes (Phase 0 — tiny, safe)

1. **Fix token ritual (defect B):** `container.token_manager` → `container.broker_token_manager`, `container.token_repository` → `container.broker_token_repository` in `modules/broker/api/router.py`.
2. **Fix engine paths (defect A):** `frontend/src/lib/api/trading.ts` `/system/engine/*` → `/engine/*`.
3. **Market-hours activation gate (defect C):** in `EngineControlService.start_engine()`, if `not is_indian_market_hours()` raise `MarketClosedError`; `system.py` maps it to **HTTP 400**:
   ```json
   { "detail": {
       "code": "market_closed",
       "message": "Indian market is closed. Trading can be started 09:15–15:30 IST, Mon–Fri.",
       "next_open_ist": "2026-08-03T09:15:00+05:30"
   } }
   ```
   - `next_open_ist` computed as next weekday (Mon–Fri) 09:15 IST.
   - Escape hatch for dev/tests: `SMARTBUY_ENGINE_REQUIRE_MARKET_HOURS=false`.
4. **Tests:** engine-gate unit tests (frozen clock: Sat, 08:00, 10:00, 15:45 cases), token-router regression test for defect B.

**Explicitly out of scope (later):** NSE holiday calendar — noted as future enhancement (static holiday list → gate + banner "Market holiday today: <name>").

---

## 6. Muhurat tab — `/muhurat` (insight-only, fully client-side)

**Principle (priest's + engineer's):** classical panchang elements are pure functions of date, time, and location. Compute locally in TypeScript — deterministic, private, offline, zero cost, zero trading-system coupling. **Nothing here gates, delays, or alters any trade.** Permanent disclaimer banner: *"For cultural insight only. SmartBuy's engine trades on its own logic and does not use muhurat timing."*

**`lib/muhurat/` (pure TS, unit-tested):**
- Solar position (NOAA equations) → **sunrise/sunset** for chosen city (preset list: Mumbai default = NSE, Delhi, Kolkata, Chennai, Bengaluru, Hyderabad, Ahmedabad, Pune, Jaipur, Lucknow; custom lat/lng optional; persisted in localStorage).
- **Rahu Kaal** (avoid beginnings) — weekday-fixed octant of the day (Mon 2nd, Sat 3rd, Fri 4th, Wed 5th, Thu 6th, Tue 7th, Sun 8th).
- **Yama Ghanta** and **Gulika Kaal** — standard weekday octant tables (same 1/8-day model).
- **Abhijit Muhurat** — solar noon ± 24 min (the universally auspicious window).
- **Hora** — planetary hours from sunrise in Chaldean order starting from the day-lord; first hora of the day = day lord. Trading-favourable: **Mercury (Budha, commerce)**, **Jupiter (Guru, growth)**, **Venus (Shukra, wealth)**; caution: Saturn, Sun, Mars horas.
- **Tithi** (Sun–Moon elongation ÷ 12°) and **Nakshatra** (sidereal Moon ÷ 13°20′, Lahiri ayanamsa ≈ 23–24° per epoch) — approximate, labelled as such.

**UI:**
- Hero card: **right-now status** — "Good time (Abhijit Muhurat)" / "Avoid: Rahu Kaal (ends 10:42 AM)" with countdown.
- **Day timeline strip** 09:15–15:30 IST with colour blocks: green = auspicious, amber = neutral, red = avoid — aligned to actual market hours.
- **"Best windows today"** list (intersection of auspicious blocks with market hours), e.g. "11:48 AM – 12:36 PM · Abhijit Muhurat · Mercury hora".
- Panchang summary card: Tithi, Nakshatra, Vara, sunrise/sunset.
- Countdown "Next auspicious window in …".

---

## 7. Phasing & estimates (1 engineer)

| Phase | Scope | Estimate |
|-------|-------|----------|
| **0. Backend fixes** | Defects A/B fixes, market-hours gate + error contract, tests | 0.5–1 day |
| **1. Shell reset** | `/` redirect, remove R3F/three from app (uninstall `three`, `@react-three/*`, drop boot/warp theatrics), 5-item sidebar, slim topbar, copy rewrite | 1 day |
| **2. Dashboard ritual** | Setup checklist card, token step, activation + market-closed error UX, position strip, glance card, attention banner, muhurat teaser | 1.5–2 days |
| **3. Approval + Trades** | Accordions for technical detail, copy, merged trades page, redirect, mobile pass | 1 day |
| **4. Muhurat tab** | panchang lib + golden-value unit tests, timeline UI, city selector | 1.5–2 days |
| **5. Settings** | Consolidate broker/paper/notifications, "Advanced tools" section, Live-unlock moved here only | 0.5 day |
| **6. Hardening** | Empty/error states, Playwright e2e (login → key → activate incl. Saturday case), a11y/keyboard, bundle check | 1 day |
| | **Total** | **~6–8 days** |

---

## 8. Non-negotiable rules carried forward

1. No trade action without explicit click; approvals wait for server ack (no optimism where money moves).
2. PAPER-first: LIVE stays behind settings unlock; badge always visible.
3. IST clock everywhere; 15:20 square-off awareness retained.
4. WS resilience pills ("Live feed" / "Reconnecting").
5. Muhurat never interferes with trading logic — presentation layer only, no API calls into trading paths.
6. Legacy routes remain functional; only nav visibility changes.

## 9. Risks

| Risk | Mitigation |
|------|-----------|
| Engine gate blocks legitimate testing after hours | `SMARTBUY_ENGINE_REQUIRE_MARKET_HOURS=false` escape hatch |
| Upstox token expires daily ~3:30 AM → morning confusion | Dashboard Step-1 state resets with "Enter today's key" + toast |
| Panchang approximations challenged by pundits | Label "approximate"; sunrise-based kaal blocks (the load-bearing feature) are exact for the chosen city |
| Hidden nav items apparently "missing" | Settings → Advanced tools section lists all 14 legacy modules |
| Backend's daily-jobs wiring quirk (mock feed by default) | Dashboard shows honest states; no synthetic/mock data rendered |
