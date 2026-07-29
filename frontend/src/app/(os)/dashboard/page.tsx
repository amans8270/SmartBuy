"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  getCurrentPosition,
  getDailyRisk,
  getOpportunities,
  getPendingApproval,
  getWorkflowActive,
} from "@/lib/api/trading";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatInr, formatPct, cn } from "@/lib/utils";
import { config } from "@/lib/config";
import { useWebSocket } from "@/lib/ws/useWebSocket";
import { useQueryClient } from "@tanstack/react-query";
import { useEngineStore } from "@/stores/engine-store";
import { Play, Square } from "lucide-react";
import type { ActivePosition } from "@/lib/api/types";

export default function DashboardPage() {
  const qc = useQueryClient();

  const isStarted = useEngineStore((s) => s.isStarted);
  const isMarketHours = useEngineStore((s) => s.isMarketHours);
  const hasActiveTrade = useEngineStore((s) => s.hasActiveTrade);
  const canScanNewTrades = useEngineStore((s) => s.canScanNewTrades);
  const activeSymbol = useEngineStore((s) => s.activeSymbol);
  const startedBy = useEngineStore((s) => s.startedBy);
  const engineLoading = useEngineStore((s) => s.loading);
  const startEngine = useEngineStore((s) => s.start);
  const stopEngine = useEngineStore((s) => s.stop);

  const workflow = useQuery({ queryKey: ["workflow", "active"], queryFn: getWorkflowActive });
  const risk = useQuery({ queryKey: ["risk", "daily"], queryFn: getDailyRisk });
  const position = useQuery({ queryKey: ["position", "current"], queryFn: getCurrentPosition });
  const approval = useQuery({
    queryKey: ["approval", "pending"],
    queryFn: getPendingApproval,
    refetchInterval: 8_000,
  });
  const opps = useQuery({ queryKey: ["opportunities"], queryFn: getOpportunities });

  useWebSocket<ActivePosition>("/ws/position", {
    enabled: true,
    onMessage: (msg) => {
      qc.setQueryData(["position", "current"], msg);
    },
  });

  const pnl = Number(position.data?.pnl ?? workflow.data?.pnl ?? 0);
  const riskUsed = Number(risk.data?.daily_loss_used ?? 0);
  const riskMax = Number(risk.data?.max_daily_loss ?? 5000);
  const riskPct = riskMax > 0 ? Math.min(100, (riskUsed / riskMax) * 100) : 0;

  return (
    <ModulePage
      title="Command Center"
      subtitle="Live OS snapshot — regime, opportunities, approvals, and open risk."
    >
      {/* Engine Status Banner */}
      <Panel
        className={cn(
          "p-4 border",
          hasActiveTrade
            ? "border-amber-500/30 bg-amber-500/5"
            : canScanNewTrades
            ? "border-emerald-500/30 bg-emerald-500/5"
            : "border-rose-500/30 bg-rose-500/5",
        )}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Badge tone={hasActiveTrade ? "warn" : canScanNewTrades ? "profit" : "loss"}>
              {hasActiveTrade
                ? "🔒 SINGLE TRADE ACTIVE — SCANS PAUSED"
                : canScanNewTrades
                ? "🟢 SCANNERS ACTIVE"
                : isStarted
                ? "🌙 MARKET CLOSED (09:15-15:30 IST)"
                : "🔴 ENGINE STOPPED"}
            </Badge>
            <div>
              <p className="text-sm font-semibold text-white">
                {hasActiveTrade
                  ? `Active Position Open (${activeSymbol ?? "NIFTY"}) — New Trade Scans Paused`
                  : canScanNewTrades
                  ? `Trading OS Active & Scanning Market ${startedBy ? `(Operator: ${startedBy})` : ""}`
                  : isStarted
                  ? "Trading Engine Active — Paused Outside Indian Market Hours (09:15 - 15:30 IST)"
                  : "Trading Engine Idle — Login & Click Start to Enable Automated Workflows"}
              </p>
              <p className="text-xs text-[var(--muted)]">
                {hasActiveTrade
                  ? "100% of tick stream processing is focused strictly on managing the open trade SL & targets."
                  : canScanNewTrades
                  ? "Strategy scanners and AI Governor workflows are evaluating NIFTY/BankNIFTY opportunities."
                  : isStarted
                  ? "Market hours enforcer active. Scanners automatically resume at 09:15 IST."
                  : "No background trading operations will run until the system is started."}
              </p>
            </div>
          </div>
          <div>
            {isStarted ? (
              <Button
                size="sm"
                variant="danger"
                disabled={engineLoading}
                onClick={() => stopEngine()}
                className="flex items-center gap-1.5 font-semibold text-xs bg-rose-600 hover:bg-rose-700 text-white"
              >
                <Square className="h-3.5 w-3.5 fill-current" />
                <span>Stop Engine</span>
              </Button>
            ) : (
              <Button
                size="sm"
                disabled={engineLoading}
                onClick={() => startEngine()}
                className="flex items-center gap-1.5 font-semibold text-xs bg-emerald-600 hover:bg-emerald-700 text-white"
              >
                <Play className="h-3.5 w-3.5 fill-current" />
                <span>Start Trading OS</span>
              </Button>
            )}
          </div>
        </div>
      </Panel>
      {approval.data && (
        <Panel className="border-amber-400/30 bg-amber-500/5 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <Badge tone="warn">Action required</Badge>
              <p className="mt-2 text-lg font-semibold text-white">
                Trade pending approval
              </p>
              <p className="text-sm text-[var(--muted)]">
                {String(approval.data.symbol ?? "Instrument")} ·{" "}
                {String(approval.data.direction ?? "—")} · correlation{" "}
                <span className="font-mono text-xs">
                  {String(approval.data.correlation_id).slice(0, 8)}…
                </span>
              </p>
            </div>
            <Link
              href="/approval"
              className="inline-flex h-10 items-center justify-center rounded-md bg-[var(--accent)] px-4 text-sm font-medium text-black hover:brightness-110"
            >
              Open Approval Center
            </Link>
          </div>
        </Panel>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Panel className="p-4 lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold">Active workflow</h3>
            <Badge>{workflow.data?.ai_state ?? "IDLE"}</Badge>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Stat label="System state" value={workflow.data?.system_state ?? "—"} />
            <Stat
              label="Regime"
              value={
                typeof workflow.data?.regime === "string"
                  ? workflow.data.regime
                  : String((workflow.data?.regime as { regime?: string } | undefined)?.regime ?? "—")
              }
            />
            <Stat label="Default symbol" value={config.defaultSymbol} />
          </div>
        </Panel>

        <Panel className="p-4">
          <h3 className="mb-3 text-sm font-semibold">Daily risk</h3>
          <p className="font-mono text-2xl text-white">
            {formatInr(riskUsed)} <span className="text-sm text-[var(--muted)]">/ {formatInr(riskMax)}</span>
          </p>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10">
            <div
              className={cn(
                "h-full rounded-full transition-all",
                riskPct > 80 ? "bg-rose-400" : "bg-cyan-400",
              )}
              style={{ width: `${riskPct}%` }}
            />
          </div>
          <p className="mt-2 text-xs text-[var(--muted)]">
            Remaining headroom {formatInr(Number(risk.data?.daily_loss_remaining ?? riskMax - riskUsed))}
          </p>
        </Panel>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold">Open position</h3>
            <Link href="/positions" className="text-xs text-cyan-300 hover:underline">
              Details
            </Link>
          </div>
          {position.data ? (
            <div className="space-y-2">
              <p className="text-lg font-semibold text-white">
                {position.data.symbol}{" "}
                <span className="text-sm text-[var(--muted)]">{position.data.status}</span>
              </p>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <Stat label="Entry" value={String(position.data.entry_price)} mono />
                <Stat label="LTP" value={String(position.data.current_price)} mono />
                <Stat label="SL" value={String(position.data.current_stop_loss)} mono />
                <Stat
                  label="PnL"
                  value={`${formatInr(pnl)} (${formatPct(Number(position.data.pnl_percent ?? 0))})`}
                  mono
                  tone={pnl >= 0 ? "profit" : "loss"}
                />
              </div>
            </div>
          ) : (
            <p className="text-sm text-[var(--muted)]">FLAT — no active position</p>
          )}
        </Panel>

        <Panel className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold">Top opportunities</h3>
            <Link href="/opportunities" className="text-xs text-cyan-300 hover:underline">
              View all
            </Link>
          </div>
          <div className="space-y-2">
            {(opps.data ?? []).slice(0, 5).map((o) => (
              <div
                key={String(o.opportunity_id)}
                className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-black/20 px-3 py-2 text-sm"
              >
                <span className="font-medium">{o.symbol}</span>
                <span className="font-mono text-xs text-cyan-300">
                  score {Number(o.score ?? 0).toFixed(1)}
                </span>
              </div>
            ))}
            {!opps.data?.length && (
              <p className="text-sm text-[var(--muted)]">No opportunities scored yet.</p>
            )}
          </div>
        </Panel>
      </div>
    </ModulePage>
  );
}

function Stat({
  label,
  value,
  mono,
  tone,
}: {
  label: string;
  value: string;
  mono?: boolean;
  tone?: "profit" | "loss";
}) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/20 px-3 py-2">
      <p className="text-[10px] uppercase tracking-wider text-[var(--muted)]">{label}</p>
      <p
        className={cn(
          "mt-0.5 text-sm text-white",
          mono && "font-mono",
          tone === "profit" && "text-[var(--profit)]",
          tone === "loss" && "text-[var(--loss)]",
        )}
      >
        {value}
      </p>
    </div>
  );
}
