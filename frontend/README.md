# SmartBuy Frontend — Trading OS

Next.js 16 App Router UI for the SmartBuy AI Trading Operating System.

## Quick start

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

Backend should be running on `http://localhost:8000` (see root `docker compose up`).

## Experience flow

1. **Landing** (`/`) — 3D neural HUD → **Let’s Go Make Money**
2. **Portal transition** → **Login** (`/login`)
3. **Verified login** → AI boot sequence → **Command Center** (`/dashboard`)

## Key routes

| Route | Purpose |
|-------|---------|
| `/` | Cinematic landing |
| `/login` `/register` | Auth |
| `/dashboard` | Command center |
| `/approval` | Single Approval Center |
| `/positions` | Live position + manual exit |
| `/market` … `/settings` | Full OS modules |

## Stack

- Next.js 16 + React 19 + TypeScript
- Tailwind CSS 4 + custom HUD tokens
- Framer Motion · R3F/Three.js
- TanStack Query · Zustand
- WebSocket hooks (`/ws/position`, `/ws/notifications`, …)

## Env

```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_WS_BASE_URL=ws://localhost:8000
NEXT_PUBLIC_API_PREFIX=/api/v1
NEXT_PUBLIC_DEFAULT_SYMBOL=NIFTY
NEXT_PUBLIC_ENABLE_LIVE=false
```

## Scripts

- `npm run dev` — development
- `npm run build` — production build
- `npm run start` — serve build
- `npm run lint` — ESLint

See `FRONTEND_PLAN.md` for the full product plan.
