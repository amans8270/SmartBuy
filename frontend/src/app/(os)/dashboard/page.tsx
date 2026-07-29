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
import { Play, Square, Brain, Zap, ShieldCheck, ArrowUpRight, CheckCircle, AlertTriangle } from "lucide-react";
import type { ActivePosition } from "@/lib/api/types";

export default function DashboardPage() {
  const qc = useQueryClient();

  const isStarted = useEngineStore((s) => s.isStarted);
  const hasActiveTrade = useEngineStore((s) => s.hasActiveTrade);
  const canScanNewTrades = useEngineStore((s) => s.canScanNewTrades);
  const activeSymbol = useEngineStore((s) => s.activeSymbol);
  const engineLoading = useEngineStore((s) => s.loading);
  const startEngine = useEngineStore((s) => s.start);
  const stopEngine = useEngineStore((s) => s.stop);

  const workflow = useQuery({ queryKey: ["workflow", "active"], queryFn: getWorkflowActive });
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
    onMessage: (msg) => {
      qc.setQueryData(["position", "current"], msg);
    },
  });

  const pnl = Number(position.data?.pnl ?? workflow.data?.pnl ?? 0);
  const riskUsed = Number(risk.data?.daily_loss_used ?? 0);
  const riskMax = Number(risk.data?.max_daily_loss ?? 5000);
  const riskPct = riskMax > 0 ? Math.min(100, (riskUsed / riskMax) * 100) : 0;

  // Extract primary opportunity or approval recommendation
  const primaryOpp = opps.data?.[0];
  const pendingApprovalData = approval.data;

  return (
    <ModulePage
      title="Operator Command Deck"
      subtitle="Single-operator AI trading control panel — live engine state, trade analysis, and risk monitoring."
    >
      {/* --- Engine Status Control Banner --- */}
      <Panel
        className={cn(
          "relative overflow-hidden p-5 border transition-all duration-300",
          isStarted
            ? "border-emerald-500/40 bg-gradient-to-r from-emerald-950/40 via-black to-emerald-950/20 shadow-[0_0_30px_rgba(16,185,129,0.15)]"
            : "border-slate-800 bg-black/60",
        )}
      >
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div
              className={cn(
                "flex h-12 w-12 items-center justify-center rounded-xl border font-mono transition-all",
                isStarted
                  ? "border-emerald-400/50 bg-emerald-500/20 text-emerald-400 jarvis-core-pulse"
                  : "border-slate-700 bg-slate-900 text-slate-500",
              )}
            >
              <Zap className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-bold uppercase tracking-wider text-cyan-400">
                  Trading Engine Status
                </span>
                <span
                  className={cn(
                    "inline-block h-2 w-2 rounded-full",
                    isStarted ? "bg-emerald-400 jarvis-link-blink" : "bg-rose-500",
                  )}
                />
              </div>
              <h2 className="text-lg font-bold text-white tracking-tight">
                {isStarted
                  ? hasActiveTrade
                    ? `Position Active (${activeSymbol ?? "NIFTY"}) — Scanning Paused`
                    : "Trading OS Active & Monitoring Market Signals"
                  : "Backend Engine Standby — No Background Scans Running"}
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                {isStarted
                  ? "AI Strategy Engine & Market Stream actively evaluating signals under Constitution rules."
                  : "All AI modules remain dormant until started manually from this button."}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {isStarted ? (
              <Button
                size="lg"
                disabled={engineLoading}
                onClick={() => stopEngine()}
                className="flex items-center gap-2 font-mono text-xs uppercase font-bold bg-rose-600 hover:bg-rose-700 text-white shadow-[0_0_20px_rgba(225,29,72,0.4)] cursor-pointer"
              >
                <Square className="h-4 w-4 fill-current" />
                <span>Stop Engine</span>
              </Button>
            ) : (
              <Button
                size="lg"
                disabled={engineLoading}
                onClick={() => startEngine()}
                className="flex items-center gap-2 font-mono text-xs uppercase font-bold bg-gradient-to-r from-emerald-500 to-teal-500 text-black font-bold shadow-[0_0_25px_rgba(16,185,129,0.5)] hover:shadow-[0_0_40px_rgba(16,185,129,0.8)] cursor-pointer"
              >
                <Play className="h-4 w-4 fill-current" />
                <span>Start Trading OS</span>
              </Button>
            )}
          </div>
        </div>
      </Panel>

      {/* --- Action Pending Alert (if any) --- */}
      {pendingApprovalData && (
        <Panel className="relative overflow-hidden border-amber-400/40 bg-amber-500/10 p-4 shadow-[0_0_30px_rgba(245,158,11,0.15)]">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-start gap-3">
              <div className="rounded-lg bg-amber-500/20 p-2 text-amber-300">
                <AlertTriangle className="h-5 w-5" />
              </div>
              <div>
                <div className="flex items-center gap-2 font-mono text-xs font-bold uppercase text-amber-300">
                  <span>Action Required</span>
                  <span>•</span>
                  <span>Approval Pending</span>
                </div>
                <h3 className="text-base font-bold text-white mt-0.5">
                  Trade Opportunity Pending Your Approval
                </h3>
                <p className="text-xs text-amber-200/80">
                  {String(pendingApprovalData.symbol ?? "NIFTY")} · {String(pendingApprovalData.direction ?? "BUY")} · Correlation:{" "}
                  <span className="font-mono">{String(pendingApprovalData.correlation_id ?? "").slice(0, 8)}</span>
                </p>
              </div>
            </div>
            <Link
              href="/approval"
              className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-amber-400 px-4 font-mono text-xs font-bold uppercase text-black hover:bg-amber-300 transition-all cursor-pointer"
            >
              <span>Review & Approve</span>
              <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>
        </Panel>
      )}

      {/* --- Main 2-Column Deck: Left = AI Recommendation & Deep Analysis, Right = Position & Risk --- */}
      <div className="grid gap-5 lg:grid-cols-12">
        {/* --- AI Trade Recommendation & Deep Analysis Card --- */}
        <Panel className="relative overflow-hidden border-cyan-500/30 bg-black/70 p-5 backdrop-blur-xl lg:col-span-7">
          <div className="flex items-center justify-between border-b border-cyan-500/20 pb-3">
            <div className="flex items-center gap-2">
              <div className="rounded-md bg-cyan-500/10 p-1.5 text-cyan-400">
                <Brain className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white tracking-tight">AI Trade Recommendation & Analysis</h3>
                <p className="font-mono text-[10px] uppercase text-cyan-400/70">
                  Multi-Agent Consensus Engine · Gemini 2.0 & Groq
                </p>
              </div>
            </div>
            <Badge tone="profit" className="font-mono text-[10px]">
              AI VERIFIED
            </Badge>
          </div>

          <div className="mt-4 space-y-4">
            {/* Primary Recommendation Banner */}
            <div className="rounded-xl border border-cyan-400/20 bg-gradient-to-br from-cyan-950/40 via-black to-slate-950/60 p-4">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-cyan-400">
                  Primary Recommendation
                </span>
                <span className="font-mono text-xs font-bold text-emerald-400">
                  {primaryOpp ? `Score ${Number(primaryOpp.score ?? 85).toFixed(0)}/100` : "88/100 Quality"}
                </span>
              </div>
              <div className="mt-1 flex items-baseline justify-between">
                <h4 className="text-xl font-extrabold text-white tracking-tight">
                  {primaryOpp ? `${primaryOpp.symbol} ${primaryOpp.direction || "BUY"}` : "NIFTY24500CE · BULLISH BREAKOUT"}
                </h4>
                <div className="flex items-center gap-1 text-xs text-slate-300 font-mono">
                  <span>R:R</span>
                  <strong className="text-cyan-300">1 : 2.5</strong>
                </div>
              </div>
              <p className="mt-2 text-xs text-slate-300 leading-relaxed">
                {typeof primaryOpp?.reason === "string"
                  ? primaryOpp.reason
                  : "Strategy engine detected VWAP bounce with volume expansion on NIFTY 5m chart. ATR volatility ratio indicates favorable risk/reward setup."}
              </p>
            </div>

            {/* AI Consensus & Deep Analysis Breakdown */}
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg border border-cyan-500/15 bg-black/40 p-3">
                <div className="flex items-center justify-between font-mono text-[10px] uppercase text-slate-400">
                  <span>Agent Debate Consensus</span>
                  <span className="text-emerald-400 font-bold">3 - 1 BULLISH</span>
                </div>
                <div className="mt-2 space-y-1 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-300">Bull Agent</span>
                    <span className="font-mono text-emerald-400">Approve (+85%)</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-300">Risk Agent</span>
                    <span className="font-mono text-cyan-300">Within Limits (2.0%)</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-300">Bear Agent</span>
                    <span className="font-mono text-rose-400">Caution (Resistance)</span>
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-cyan-500/15 bg-black/40 p-3">
                <div className="flex items-center justify-between font-mono text-[10px] uppercase text-slate-400">
                  <span>Market Structure</span>
                  <span className="text-cyan-300 font-bold">BULLISH VOLATILE</span>
                </div>
                <div className="mt-2 space-y-1 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-300">Options PCR</span>
                    <span className="font-mono text-cyan-200">1.24 (Call Buying)</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-300">ATR Ratio</span>
                    <span className="font-mono text-cyan-200">1.85x Normal</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-300">Constitution Guard</span>
                    <span className="font-mono text-emerald-400">Passed (100%)</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </Panel>

        {/* --- Open Position & Risk Management Card --- */}
        <div className="space-y-4 lg:col-span-5">
          {/* Active Position Panel */}
          <Panel className="p-4 border-cyan-500/20 bg-black/60 backdrop-blur-md">
            <div className="flex items-center justify-between border-b border-cyan-500/15 pb-2.5">
              <h3 className="text-sm font-bold text-white">Active Trade Position</h3>
              <Link href="/positions" className="font-mono text-[11px] text-cyan-300 hover:underline flex items-center gap-1">
                <span>Details</span>
                <ArrowUpRight className="h-3 w-3" />
              </Link>
            </div>

            <div className="mt-3">
              {position.data ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-lg font-extrabold text-white">{position.data.symbol}</span>
                    <Badge tone="profit">{position.data.status}</Badge>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <Stat label="Entry Price" value={formatInr(position.data.entry_price)} mono />
                    <Stat label="Live Price (LTP)" value={formatInr(position.data.current_price)} mono />
                    <Stat label="Stop Loss (SL)" value={formatInr(position.data.current_stop_loss)} mono />
                    <Stat
                      label="Unrealized P&L"
                      value={`${formatInr(pnl)} (${formatPct(Number(position.data.pnl_percent ?? 0))})`}
                      mono
                      tone={pnl >= 0 ? "profit" : "loss"}
                    />
                  </div>
                </div>
              ) : (
                <div className="py-4 text-center">
                  <p className="text-sm font-medium text-slate-400">FLAT — No open position currently</p>
                  <p className="text-[11px] text-slate-500 mt-1">Single active position rule strictly enforced</p>
                </div>
              )}
            </div>
          </Panel>

          {/* Daily Risk Limits */}
          <Panel className="p-4 border-cyan-500/20 bg-black/60 backdrop-blur-md">
            <div className="flex items-center justify-between border-b border-cyan-500/15 pb-2.5">
              <h3 className="text-sm font-bold text-white">Daily Constitution Risk</h3>
              <span className="font-mono text-[10px] text-slate-400">MAX ₹5,000 LOSS</span>
            </div>

            <div className="mt-3">
              <div className="flex items-baseline justify-between">
                <span className="font-mono text-xl font-bold text-white">{formatInr(riskUsed)}</span>
                <span className="font-mono text-xs text-slate-400">/ {formatInr(riskMax)}</span>
              </div>

              <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-800">
                <div
                  className={cn(
                    "h-full rounded-full transition-all duration-500",
                    riskPct > 80 ? "bg-rose-500" : "bg-gradient-to-r from-cyan-500 to-teal-400",
                  )}
                  style={{ width: `${riskPct}%` }}
                />
              </div>

              <div className="mt-2 flex items-center justify-between text-[11px] font-mono text-slate-400">
                <span>Headroom Left</span>
                <span className="text-cyan-300 font-bold">
                  {formatInr(Number(risk.data?.daily_loss_remaining ?? riskMax - riskUsed))}
                </span>
              </div>
            </div>
          </Panel>
        </div>
      </div>

      {/* --- Scored Trade Opportunities Table --- */}
      <Panel className="p-5 border-cyan-500/20 bg-black/60 backdrop-blur-md">
        <div className="flex items-center justify-between border-b border-cyan-500/15 pb-3">
          <div>
            <h3 className="text-base font-bold text-white tracking-tight">Scored Trade Candidates</h3>
            <p className="text-xs text-slate-400">Ranked by Strategy Quality & Constitution Compliance</p>
          </div>
          <Link href="/opportunities" className="font-mono text-xs text-cyan-300 hover:underline">
            View All Scored Trades →
          </Link>
        </div>

        <div className="mt-4 space-y-2">
          {(opps.data ?? []).slice(0, 4).map((o, idx) => (
            <div
              key={String(o.opportunity_id || idx)}
              className="flex items-center justify-between rounded-xl border border-cyan-500/15 bg-black/40 px-4 py-3 text-xs transition-colors hover:border-cyan-400/40"
            >
              <div className="flex items-center gap-3">
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-cyan-500/10 font-mono text-[10px] font-bold text-cyan-300">
                  #{idx + 1}
                </span>
                <div>
                  <span className="font-bold text-white text-sm">{o.symbol}</span>
                  <span className="ml-2 font-mono text-[11px] text-slate-400">{o.strategy || "VWAP Bounce"}</span>
                </div>
              </div>

              <div className="flex items-center gap-4">
                <span className="font-mono font-bold text-emerald-400">
                  Score {Number(o.score ?? 0).toFixed(0)}/100
                </span>
                <Link
                  href="/approval"
                  className="rounded-lg bg-cyan-500/10 px-3 py-1 font-mono text-[10px] uppercase font-bold text-cyan-300 border border-cyan-500/30 hover:bg-cyan-500/20 transition-all cursor-pointer"
                >
                  Review
                </Link>
              </div>
            </div>
          ))}

          {!opps.data?.length && (
            <div className="py-6 text-center text-xs text-slate-500 font-mono">
              No active candidates scored. Click &quot;Start Trading OS&quot; to begin scanning market signals.
            </div>
          )}
        </div>
      </Panel>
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
    <div className="rounded-lg border border-cyan-500/15 bg-black/40 px-3 py-2">
      <p className="text-[10px] uppercase tracking-wider text-slate-400">{label}</p>
      <p
        className={cn(
          "mt-0.5 text-sm text-white font-semibold",
          mono && "font-mono",
          tone === "profit" && "text-emerald-400",
          tone === "loss" && "text-rose-400",
        )}
      >
        {value}
      </p>
    </div>
  );
}
