"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import {
  getCurrentPosition,
  getPositionHistory,
  manualExitPosition,
} from "@/lib/api/trading";
import { ModulePage, EmptyState } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { formatInr, formatPct, cn } from "@/lib/utils";
import { useWebSocket } from "@/lib/ws/useWebSocket";
import type { ActivePosition } from "@/lib/api/types";
import { AlertTriangle, Clock, Flame, Shield, Target } from "lucide-react";

export default function PositionsPage() {
  const qc = useQueryClient();
  const current = useQuery({ queryKey: ["position", "current"], queryFn: getCurrentPosition });
  const history = useQuery({ queryKey: ["position", "history"], queryFn: getPositionHistory });

  const [istTimeLeft, setIstTimeLeft] = useState<string>("--:--");

  useWebSocket<ActivePosition>("/ws/position", {
    onMessage: (msg) => qc.setQueryData(["position", "current"], msg),
  });

  // Calculate time remaining until 15:20 IST mandatory option squareoff
  useEffect(() => {
    const timer = setInterval(() => {
      const now = new Date();
      // UTC to IST (+5:30)
      const istMs = now.getTime() + 5.5 * 3600 * 1000;
      const istDate = new Date(istMs);
      const targetDate = new Date(istMs);
      targetDate.setUTCHours(15, 20, 0, 0);

      const diffMs = targetDate.getTime() - istDate.getTime();
      if (diffMs <= 0) {
        setIstTimeLeft("00:00 (SQUARED OFF)");
      } else {
        const mins = Math.floor(diffMs / 60000);
        const secs = Math.floor((diffMs % 60000) / 1000);
        setIstTimeLeft(`${mins}m ${secs}s`);
      }
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const exit = useMutation({
    mutationFn: () => manualExitPosition({ reason: "MANUAL_UI" }),
    onSuccess: () => {
      toast.success("Manual exit requested");
      void qc.invalidateQueries({ queryKey: ["position"] });
    },
    onError: (e: Error) => toast.error(e.message || "Exit failed"),
  });

  const p = current.data;
  const pnl = Number(p?.pnl ?? 0);

  return (
    <ModulePage
      title="Positions & Risk Monitor"
      subtitle="Live mark-to-market PnL stream, trailing stop management, and forced 15:20 IST square-off clock."
      actions={
        p ? (
          <Button
            variant="danger"
            disabled={exit.isPending}
            onClick={() => {
              if (window.confirm("Request emergency manual exit for active position?")) {
                exit.mutate();
              }
            }}
            className="flex items-center gap-1.5 font-semibold bg-rose-600 hover:bg-rose-700 text-white"
          >
            <AlertTriangle className="h-4 w-4" />
            <span>Emergency Exit Position</span>
          </Button>
        ) : undefined
      }
    >
      {!p && (
        <EmptyState
          title="No open active position"
          description="When an order fills, live tick PnL, trailing stop-loss, and target metrics stream here instantly via WebSocket."
        />
      )}

      {p && (
        <div className="space-y-4">
          {/* Main Active Position Hero Panel */}
          <Panel className="p-6 border-l-4 border-l-[var(--accent)] bg-black/40">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <Badge tone="profit">{p.status}</Badge>
                  <Badge tone="paper">INTRADAY OPTIONS</Badge>
                </div>
                <h2 className="mt-2 text-3xl font-bold text-white flex items-center gap-3">
                  {p.symbol}
                  <span className="text-sm font-mono text-cyan-400 border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 rounded">
                    {p.option_type ?? "CE"} {p.strike_price ? `@ ₹${p.strike_price}` : ""}
                  </span>
                </h2>
                <p className="font-mono text-xs text-[var(--muted)] mt-1">
                  Correlation: {p.correlation_id}
                </p>
              </div>

              {/* Live PnL Hero */}
              <div className="text-right">
                <p className="text-[11px] uppercase tracking-wider text-[var(--muted)] font-medium">
                  Live Mark-to-Market PnL
                </p>
                <p
                  className={cn(
                    "font-mono text-4xl font-bold tracking-tight mt-0.5",
                    pnl >= 0 ? "text-[var(--profit)]" : "text-[var(--loss)]",
                  )}
                >
                  {formatInr(pnl)}{" "}
                  <span className="text-lg font-semibold">({formatPct(Number(p.pnl_percent ?? 0))})</span>
                </p>
              </div>
            </div>

            {/* Trailing Stop & Targets Progress Visualizer */}
            <div className="mt-6 border-t border-[var(--border)] pt-4">
              <div className="flex items-center justify-between text-xs font-mono text-[var(--muted)] mb-2">
                <span className="text-rose-400 flex items-center gap-1">
                  <Shield className="h-3.5 w-3.5" /> Stop: ₹{p.current_stop_loss}
                </span>
                <span className="text-cyan-300">Entry: ₹{p.entry_price}</span>
                <span className="text-white font-semibold">LTP: ₹{p.current_price}</span>
                <span className="text-emerald-400 flex items-center gap-1">
                  <Target className="h-3.5 w-3.5" /> Target 1: ₹{p.target_1 ?? "—"}
                </span>
              </div>

              {/* Metric Card Grid */}
              <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <Cell label="Quantity" value={`${p.quantity} lots`} />
                <Cell label="Entry Price" value={`₹${p.entry_price}`} />
                <Cell label="Current LTP" value={`₹${p.current_price}`} highlight="cyan" />
                <Cell label="Active Trailing Stop" value={`₹${p.current_stop_loss}`} highlight="rose" />
                <Cell label="Target 1" value={p.target_1 ? `₹${p.target_1}` : "—"} highlight="emerald" />
                <Cell label="Target 2" value={p.target_2 ? `₹${p.target_2}` : "—"} />
                <Cell label="Option Type" value={p.option_type ?? "CE"} />
                <Cell label="Strike Price" value={p.strike_price ? `₹${p.strike_price}` : "—"} />
              </div>
            </div>
          </Panel>

          {/* 15:20 IST Clock Banner */}
          <Panel className="p-4 border-amber-500/30 bg-amber-500/5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Clock className="h-5 w-5 text-amber-400 animate-pulse" />
                <div>
                  <p className="text-xs font-semibold text-white">15:20 IST Mandatory Square-Off Clock</p>
                  <p className="text-[11px] text-[var(--muted)]">
                    All open intraday Indian options will be automatically liquidated at 15:20 IST.
                  </p>
                </div>
              </div>
              <Badge tone="warn" className="font-mono text-sm">
                Time Remaining: {istTimeLeft}
              </Badge>
            </div>
          </Panel>
        </div>
      )}

      {/* Position History Table */}
      <Panel className="p-5 mt-4">
        <h3 className="mb-3 text-sm font-semibold text-white flex items-center gap-2">
          <Flame className="h-4 w-4 text-cyan-400" /> Closed Positions History
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-xs">
            <thead className="text-[10px] uppercase tracking-wider text-[var(--muted)] border-b border-[var(--border)]">
              <tr>
                <th className="pb-2">Symbol</th>
                <th className="pb-2">Status</th>
                <th className="pb-2">Entry Price</th>
                <th className="pb-2">Exit Price</th>
                <th className="pb-2">Exit Reason</th>
                <th className="pb-2">Realized PnL</th>
              </tr>
            </thead>
            <tbody>
              {(history.data ?? []).map((h) => (
                <tr key={String(h.position_id)} className="border-t border-[var(--border)] hover:bg-white/5 transition-colors">
                  <td className="py-2.5 font-semibold text-white">{h.symbol}</td>
                  <td className="py-2.5">
                    <Badge tone={h.status === "CLOSED" ? "default" : "profit"}>{h.status}</Badge>
                  </td>
                  <td className="py-2.5 font-mono">₹{h.entry_price}</td>
                  <td className="py-2.5 font-mono">{h.exit_price ? `₹${h.exit_price}` : "—"}</td>
                  <td className="py-2.5 text-[var(--muted)]">{h.exit_reason ?? "TARGET_REACHED"}</td>
                  <td
                    className={cn(
                      "py-2.5 font-mono font-bold text-sm",
                      Number(h.pnl ?? 0) >= 0 ? "text-[var(--profit)]" : "text-[var(--loss)]",
                    )}
                  >
                    {h.pnl != null ? formatInr(Number(h.pnl)) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!history.data?.length && (
            <p className="py-4 text-center text-xs text-[var(--muted)]">No closed position logs recorded yet.</p>
          )}
        </div>
      </Panel>
    </ModulePage>
  );
}

function Cell({
  label,
  value,
  highlight,
}: {
  label: string;
  value: unknown;
  highlight?: "cyan" | "emerald" | "rose";
}) {
  const colorClass =
    highlight === "cyan"
      ? "text-cyan-300 font-bold"
      : highlight === "emerald"
      ? "text-emerald-400 font-bold"
      : highlight === "rose"
      ? "text-rose-400 font-bold"
      : "text-white";

  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/30 px-3.5 py-2.5">
      <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">{label}</p>
      <p className={`mt-1 font-mono text-sm ${colorClass}`}>{value == null || value === "" ? "—" : String(value)}</p>
    </div>
  );
}
