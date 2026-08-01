"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import {
  getCurrentPosition,
  getPositionHistory,
  manualExitPosition,
} from "@/lib/api/trading";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Modal } from "@/components/ui/modal";
import { formatInr, formatPct, cn } from "@/lib/utils";
import { useWebSocket } from "@/lib/ws/useWebSocket";
import { isMarketHours } from "@/lib/time/ist";
import type { ActivePosition } from "@/lib/api/types";
import { AlertTriangle, Clock, Shield, Target } from "lucide-react";

export default function TradesPage() {
  const qc = useQueryClient();
  const current = useQuery({ queryKey: ["position", "current"], queryFn: getCurrentPosition });
  const history = useQuery({ queryKey: ["position", "history"], queryFn: getPositionHistory });

  const [squareOffLeft, setSquareOffLeft] = useState<string>("--:--");
  const [confirmExit, setConfirmExit] = useState(false);

  useWebSocket<ActivePosition>("/ws/position", {
    onMessage: (msg) => qc.setQueryData(["position", "current"], msg),
  });

  // Countdown to the 15:20 IST auto square-off (only meaningful while open & market live)
  useEffect(() => {
    const timer = setInterval(() => {
      const istMs = Date.now() + 5.5 * 3600 * 1000;
      const targetDate = new Date(istMs);
      targetDate.setUTCHours(15, 20, 0, 0);
      const diffMs = targetDate.getTime() - istMs;
      setSquareOffLeft(
        diffMs <= 0
          ? "closed for today"
          : `${Math.floor(diffMs / 60000)}m ${Math.floor((diffMs % 60000) / 1000)}s`,
      );
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const exit = useMutation({
    mutationFn: () => manualExitPosition({ reason: "MANUAL_UI" }),
    onSuccess: () => {
      toast.success("Exit requested — closing the trade");
      setConfirmExit(false);
      void qc.invalidateQueries({ queryKey: ["position"] });
    },
    onError: (e: Error) => toast.error(e.message || "Exit failed"),
  });

  const p = current.data;
  const pnl = Number(p?.pnl ?? 0);
  const flat = !p;

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-white">Trades</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">
          Your open trade and today&rsquo;s closed trades, live.
        </p>
      </div>

      {flat ? (
        <Panel className="p-8 text-center">
          <h3 className="text-lg font-medium text-white">No open trade</h3>
          <p className="mt-2 text-sm text-[var(--muted)]">
            {isMarketHours()
              ? "When you approve a trade and it fills, it shows up here with live P&L."
              : "The market is closed — trades happen between 9:15 AM and 3:30 PM IST."}
          </p>
        </Panel>
      ) : (
        <>
          {/* Live position hero */}
          <Panel className="border-l-4 border-l-emerald-400 p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <Badge tone="profit">OPEN</Badge>
                <h2 className="mt-2 text-3xl font-bold text-white">
                  {p.symbol}
                  {p.strike_price ? (
                    <span className="ml-2 align-middle text-sm font-normal text-[var(--muted)]">
                      {p.option_type ?? "CE"} @ ₹{p.strike_price}
                    </span>
                  ) : null}
                </h2>
                <p className="mt-1 text-xs text-[var(--muted)]">{p.quantity} lots</p>
              </div>
              <div className="text-right">
                <p className="text-[11px] uppercase tracking-wider text-[var(--muted)]">
                  Live P&amp;L
                </p>
                <p
                  className={cn(
                    "mt-0.5 font-mono text-4xl font-bold tracking-tight",
                    pnl >= 0 ? "text-[var(--profit)]" : "text-[var(--loss)]",
                  )}
                >
                  {formatInr(pnl)}{" "}
                  <span className="text-lg font-semibold">
                    ({formatPct(Number(p.pnl_percent ?? 0))})
                  </span>
                </p>
              </div>
            </div>

            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-[var(--border)] bg-black/30 px-3.5 py-2.5">
                <p className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-[var(--muted)]">
                  <Shield className="h-3 w-3 text-rose-400" /> Safety stop
                </p>
                <p className="mt-1 font-mono text-sm font-bold text-rose-300">
                  ₹{p.current_stop_loss}
                </p>
              </div>
              <div className="rounded-lg border border-[var(--border)] bg-black/30 px-3.5 py-2.5">
                <p className="text-[10px] uppercase tracking-wider text-[var(--muted)]">
                  Entry → Now
                </p>
                <p className="mt-1 font-mono text-sm text-white">
                  ₹{p.entry_price} → <span className="font-bold text-cyan-300">₹{p.current_price}</span>
                </p>
              </div>
              <div className="rounded-lg border border-[var(--border)] bg-black/30 px-3.5 py-2.5">
                <p className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-[var(--muted)]">
                  <Target className="h-3 w-3 text-emerald-400" /> Target
                </p>
                <p className="mt-1 font-mono text-sm font-bold text-emerald-300">
                  {p.target_1 ? `₹${p.target_1}` : "—"}
                </p>
              </div>
            </div>

            {/* Safety strip */}
            <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border)] pt-4">
              <div className="flex items-center gap-2 text-xs text-[var(--muted)]">
                <Clock className="h-4 w-4 text-amber-400" />
                Auto square-off at 3:20 PM IST
                {isMarketHours() && (
                  <span className="font-semibold text-amber-300">({squareOffLeft} left)</span>
                )}
              </div>
              <Button
                variant="danger"
                size="sm"
                disabled={exit.isPending}
                onClick={() => setConfirmExit(true)}
                className="flex items-center gap-1.5"
              >
                <AlertTriangle className="h-4 w-4" />
                Exit this trade
              </Button>
            </div>
          </Panel>
        </>
      )}

      {/* History */}
      <Panel className="p-5">
        <h3 className="mb-3 text-sm font-semibold text-white">Closed trades</h3>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-left text-xs">
            <thead className="border-b border-[var(--border)] text-[10px] uppercase tracking-wider text-[var(--muted)]">
              <tr>
                <th className="pb-2">Symbol</th>
                <th className="pb-2">Entry</th>
                <th className="pb-2">Exit</th>
                <th className="pb-2">Why it closed</th>
                <th className="pb-2 text-right">P&amp;L</th>
              </tr>
            </thead>
            <tbody>
              {(history.data ?? []).map((h) => (
                <tr
                  key={String(h.position_id)}
                  className="border-t border-[var(--border)] transition-colors hover:bg-white/5"
                >
                  <td className="py-2.5 font-semibold text-white">{h.symbol}</td>
                  <td className="py-2.5 font-mono">₹{h.entry_price}</td>
                  <td className="py-2.5 font-mono">{h.exit_price ? `₹${h.exit_price}` : "—"}</td>
                  <td className="py-2.5 text-[var(--muted)]">{h.exit_reason ?? "—"}</td>
                  <td
                    className={cn(
                      "py-2.5 text-right font-mono font-bold",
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
            <p className="py-4 text-center text-sm text-[var(--muted)]">No trades yet.</p>
          )}
        </div>
      </Panel>

      {/* Exit confirmation */}
      <Modal isOpen={confirmExit} onClose={() => setConfirmExit(false)} title="Exit this trade?">
        <p className="text-sm text-[var(--muted)]">
          The trade in <strong className="text-white">{p?.symbol}</strong> will be closed
          immediately at the current market price. This cannot be undone.
        </p>
        <div className="mt-5 flex justify-end gap-3">
          <Button variant="secondary" size="sm" onClick={() => setConfirmExit(false)}>
            Keep the trade
          </Button>
          <Button
            variant="danger"
            size="sm"
            disabled={exit.isPending}
            onClick={() => exit.mutate()}
            className="bg-rose-600 text-white hover:bg-rose-700"
          >
            {exit.isPending ? "Exiting…" : "Yes, exit now"}
          </Button>
        </div>
      </Modal>
    </div>
  );
}
