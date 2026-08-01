"use client";

import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getCurrentPosition,
  getDailyRisk,
  getOpportunities,
  getPendingApproval,
} from "@/lib/api/trading";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { DailySetupCard } from "@/components/dashboard/daily-setup-card";
import { MuhuratTeaser } from "@/components/dashboard/muhurat-teaser";
import { formatInr, formatPct, cn } from "@/lib/utils";
import { formatIst } from "@/lib/time/ist";
import { useWebSocket } from "@/lib/ws/useWebSocket";
import { useEffect, useState } from "react";
import { AlertTriangle, ArrowUpRight, Briefcase } from "lucide-react";
import type { ActivePosition } from "@/lib/api/types";

function greeting(now: Date): string {
  const h = Number(formatIst(now, "H"));
  if (h < 12) return "Good morning";
  if (h < 17) return "Good afternoon";
  return "Good evening";
}

export default function DashboardPage() {
  const qc = useQueryClient();
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 60_000);
    return () => clearInterval(id);
  }, []);

  const risk = useQuery({ queryKey: ["risk", "daily"], queryFn: getDailyRisk });
  const position = useQuery({ queryKey: ["position", "current"], queryFn: getCurrentPosition });
  const approval = useQuery({
    queryKey: ["approval", "pending"],
    queryFn: getPendingApproval,
    refetchInterval: 6_000,
  });
  const opps = useQuery({ queryKey: ["opportunities"], queryFn: getOpportunities });

  useWebSocket<ActivePosition>("/ws/position", {
    enabled: true,
    onMessage: (msg) => qc.setQueryData(["position", "current"], msg),
  });

  const pending = approval.data;
  const pos = position.data ?? null;
  const pnl = Number(pos?.pnl ?? 0);
  const realized = Number(risk.data?.realized_pnl ?? 0);
  const tradesToday = Number(risk.data?.trades_today ?? 0);
  const riskUsed = Number(risk.data?.daily_loss_used ?? 0);
  const riskMax = Number(risk.data?.max_daily_loss ?? 5000);
  const riskPct = riskMax > 0 ? Math.min(100, (riskUsed / riskMax) * 100) : 0;
  const oppList = (opps.data ?? []).slice(0, 3);

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-white">
          {greeting(now)}
        </h1>
        <p className="mt-1 text-sm text-[var(--muted)]">
          {formatIst(now, "EEEE, d MMMM yyyy")} · your trading day at a glance
        </p>
      </div>

      {/* Daily ritual: key + activation */}
      <DailySetupCard />

      {/* Decision needed */}
      {pending && (
        <Panel className="border-amber-400/40 bg-amber-500/10 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-start gap-3">
              <div className="rounded-lg bg-amber-500/20 p-2 text-amber-300">
                <AlertTriangle className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">A trade needs your decision</h3>
                <p className="text-xs text-amber-200/80">
                  {String(pending.symbol ?? "NIFTY")} · {String(pending.direction ?? "BUY")}
                  {typeof pending.seconds_remaining === "number" &&
                    ` · ${Math.max(0, Math.round(pending.seconds_remaining))}s left`}
                </p>
              </div>
            </div>
            <Link
              href="/approval"
              className="inline-flex h-10 items-center gap-1.5 rounded-lg bg-amber-400 px-5 text-sm font-bold text-black transition-colors hover:bg-amber-300"
            >
              <span>Review &amp; decide</span>
              <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>
        </Panel>
      )}

      {/* Status row */}
      <div className="grid gap-4 md:grid-cols-3">
        {/* Open position */}
        <Panel className="p-4">
          <div className="flex items-center justify-between border-b border-[var(--border)] pb-2.5">
            <h3 className="flex items-center gap-2 text-sm font-bold text-white">
              <Briefcase className="h-4 w-4 text-cyan-300" />
              Open trade
            </h3>
            <Link href="/trades" className="text-xs text-cyan-300 hover:underline">
              All trades →
            </Link>
          </div>
          <div className="mt-3">
            {pos ? (
              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-base font-bold text-white">{pos.symbol}</span>
                  <Badge tone={pnl >= 0 ? "profit" : "loss"}>
                    {formatInr(pnl)} ({formatPct(Number(pos.pnl_percent ?? 0))})
                  </Badge>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg border border-[var(--border)] bg-black/40 px-2.5 py-1.5">
                    <p className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Entry</p>
                    <p className="font-mono text-sm text-white">{formatInr(pos.entry_price)}</p>
                  </div>
                  <div className="rounded-lg border border-[var(--border)] bg-black/40 px-2.5 py-1.5">
                    <p className="text-[10px] uppercase tracking-wider text-[var(--muted)]">Now</p>
                    <p className="font-mono text-sm text-white">{formatInr(pos.current_price)}</p>
                  </div>
                </div>
              </div>
            ) : (
              <p className="py-3 text-center text-sm text-[var(--muted)]">No open trade right now</p>
            )}
          </div>
        </Panel>

        {/* Today at a glance */}
        <Panel className="p-4">
          <div className="flex items-center justify-between border-b border-[var(--border)] pb-2.5">
            <h3 className="text-sm font-bold text-white">Today at a glance</h3>
          </div>
          <div className="mt-3 space-y-3">
            <div className="flex items-baseline justify-between">
              <span className="text-sm text-[var(--muted)]">P&amp;L</span>
              <span
                className={cn(
                  "font-mono text-lg font-bold",
                  realized >= 0 ? "text-emerald-300" : "text-rose-300",
                )}
              >
                {formatInr(realized)}
              </span>
            </div>
            <div className="flex items-baseline justify-between">
              <span className="text-sm text-[var(--muted)]">Trades taken</span>
              <span className="font-mono text-sm text-white">{tradesToday}</span>
            </div>
            <div>
              <div className="flex items-baseline justify-between text-xs text-[var(--muted)]">
                <span>Daily loss guard</span>
                <span>
                  {formatInr(riskUsed)} / {formatInr(riskMax)}
                </span>
              </div>
              <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-800">
                <div
                  className={cn(
                    "h-full rounded-full transition-all duration-500",
                    riskPct > 80 ? "bg-rose-500" : "bg-gradient-to-r from-cyan-500 to-teal-400",
                  )}
                  style={{ width: `${riskPct}%` }}
                />
              </div>
            </div>
          </div>
        </Panel>

        {/* Auspicious timing teaser */}
        <MuhuratTeaser />
      </div>

      {/* What the system is watching */}
      <Panel className="p-4">
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-2.5">
          <h3 className="text-sm font-bold text-white">What the system is watching</h3>
          <Link href="/approval" className="text-xs text-cyan-300 hover:underline">
            Decisions →
          </Link>
        </div>
        <div className="mt-3 space-y-2">
          {oppList.map((o, idx) => (
            <div
              key={String(o.opportunity_id || idx)}
              className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-black/40 px-3.5 py-2.5 text-sm"
            >
              <div className="flex items-center gap-3">
                <span className="font-bold text-white">{o.symbol}</span>
                <span className="text-xs text-[var(--muted)]">{o.strategy ?? "—"}</span>
              </div>
              <span className="font-mono text-xs text-emerald-300">
                score {Number(o.score ?? 0).toFixed(0)}
              </span>
            </div>
          ))}
          {oppList.length === 0 && (
            <p className="py-3 text-center text-sm text-[var(--muted)]">
              Nothing yet — when the engine finds a strong setup, you&rsquo;ll be asked to review it.
            </p>
          )}
        </div>
      </Panel>
    </div>
  );
}
