"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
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

export default function PositionsPage() {
  const qc = useQueryClient();
  const current = useQuery({ queryKey: ["position", "current"], queryFn: getCurrentPosition });
  const history = useQuery({ queryKey: ["position", "history"], queryFn: getPositionHistory });

  useWebSocket<ActivePosition>("/ws/position", {
    onMessage: (msg) => qc.setQueryData(["position", "current"], msg),
  });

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
      title="Positions"
      subtitle="Live mark-to-market, stop management, and forced square-off."
      actions={
        p ? (
          <Button
            variant="danger"
            disabled={exit.isPending}
            onClick={() => {
              if (window.confirm("Request manual exit for the active position?")) {
                exit.mutate();
              }
            }}
          >
            Manual exit
          </Button>
        ) : undefined
      }
    >
      {!p && (
        <EmptyState
          title="No open position"
          description="When an entry fills, live PnL, SL, and targets stream here over WebSocket."
        />
      )}

      {p && (
        <Panel className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <Badge>{p.status}</Badge>
              <h2 className="mt-2 text-2xl font-semibold">{p.symbol}</h2>
              <p className="font-mono text-xs text-[var(--muted)]">{p.correlation_id}</p>
            </div>
            <p
              className={cn(
                "font-mono text-3xl font-semibold",
                pnl >= 0 ? "text-[var(--profit)]" : "text-[var(--loss)]",
              )}
            >
              {formatInr(pnl)}{" "}
              <span className="text-base">{formatPct(Number(p.pnl_percent ?? 0))}</span>
            </p>
          </div>
          <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Cell label="Qty" value={p.quantity} />
            <Cell label="Entry" value={p.entry_price} />
            <Cell label="LTP" value={p.current_price} />
            <Cell label="Stop" value={p.current_stop_loss} />
            <Cell label="Target 1" value={p.target_1} />
            <Cell label="Option" value={p.option_type} />
            <Cell label="Strike" value={p.strike_price} />
          </div>
        </Panel>
      )}

      <Panel className="p-4">
        <h3 className="mb-3 text-sm font-semibold">History</h3>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="text-[10px] uppercase tracking-wider text-[var(--muted)]">
              <tr>
                <th className="pb-2">Symbol</th>
                <th className="pb-2">Status</th>
                <th className="pb-2">Entry</th>
                <th className="pb-2">Exit</th>
                <th className="pb-2">PnL</th>
              </tr>
            </thead>
            <tbody>
              {(history.data ?? []).map((h) => (
                <tr key={String(h.position_id)} className="border-t border-[var(--border)]">
                  <td className="py-2">{h.symbol}</td>
                  <td className="py-2">{h.status}</td>
                  <td className="py-2 font-mono">{h.entry_price}</td>
                  <td className="py-2 font-mono">{h.exit_price ?? "—"}</td>
                  <td
                    className={cn(
                      "py-2 font-mono",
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
            <p className="text-sm text-[var(--muted)]">No closed positions yet.</p>
          )}
        </div>
      </Panel>
    </ModulePage>
  );
}

function Cell({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/20 px-3 py-2">
      <p className="text-[10px] uppercase tracking-wider text-[var(--muted)]">{label}</p>
      <p className="mt-1 font-mono text-sm">{value == null || value === "" ? "—" : String(value)}</p>
    </div>
  );
}
