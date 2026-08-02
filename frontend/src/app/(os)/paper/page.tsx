"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  AlertTriangle,
  Play,
  RefreshCw,
  Square,
} from "lucide-react";
import {
  getPaperAccount,
  getPaperHistory,
  updatePaperCapital,
  resetPaperAccount,
  getEngineStatus,
} from "@/lib/api/trading";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { useEngineStore } from "@/stores/engine-store";

function formatRupees(amount: number | undefined) {
  if (amount === undefined || isNaN(amount)) return "₹0.00";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(amount);
}

function formatLeft(ms: number): string {
  if (ms <= 0) return "0m";
  const mins = Math.floor(ms / 60000);
  const h = Math.floor(mins / 60);
  return h > 0 ? `${h}h ${mins % 60}m` : `${mins}m`;
}

export default function PaperPage() {
  const qc = useQueryClient();
  const [isCapitalModalOpen, setIsCapitalModalOpen] = useState(false);
  const [newCapitalInput, setNewCapitalInput] = useState("");
  const [nowMs, setNowMs] = useState(() => Date.now());

  useEffect(() => {
    const id = setInterval(() => setNowMs(Date.now()), 30_000);
    return () => clearInterval(id);
  }, []);

  const isEngineStarted = useEngineStore((s) => s.isStarted);
  const startedAt = useEngineStore((s) => s.startedAt);
  const engineLoading = useEngineStore((s) => s.loading);
  const startEngine = useEngineStore((s) => s.start);
  const stopEngine = useEngineStore((s) => s.stop);
  const marketClosed = useEngineStore((s) => s.marketClosed);
  const clearMarketClosed = useEngineStore((s) => s.clearMarketClosed);

  const accountQuery = useQuery({
    queryKey: ["paper", "account"],
    queryFn: getPaperAccount,
    refetchInterval: 5000,
  });

  const historyQuery = useQuery({
    queryKey: ["paper", "history"],
    queryFn: getPaperHistory,
    refetchInterval: 5000,
  });

  const engineQuery = useQuery({
    queryKey: ["engine", "status"],
    queryFn: getEngineStatus,
    refetchInterval: 10000,
  });

  const updateCapitalMutation = useMutation({
    mutationFn: (val: number) => updatePaperCapital(val),
    onSuccess: () => {
      toast.success("Paper capital updated successfully!");
      setIsCapitalModalOpen(false);
      void qc.invalidateQueries({ queryKey: ["paper"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const resetMutation = useMutation({
    mutationFn: () => resetPaperAccount(100000),
    onSuccess: () => {
      toast.success("Paper account reset to ₹1,00,000");
      void qc.invalidateQueries({ queryKey: ["paper"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const account = accountQuery.data;
  const history = historyQuery.data ?? [];
  const isMarketOpen = engineQuery.data?.is_market_hours ?? false;

  const opensIn = marketClosed?.next_open_ist
    ? formatLeft(new Date(marketClosed.next_open_ist).getTime() - nowMs)
    : "";

  const onStartEngine = async () => {
    const ok = await startEngine();
    if (ok) toast.success("AI Paper Trading Engine activated!");
    else if (!useEngineStore.getState().marketClosed) {
      toast.error(useEngineStore.getState().error ?? "Could not start trading engine");
    }
  };

  const onStopEngine = async () => {
    const ok = await stopEngine();
    if (ok) toast.message("AI Paper Trading Engine stopped.");
    else toast.error("Could not stop engine");
  };

  const handleCapitalSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const num = parseFloat(newCapitalInput);
    if (isNaN(num) || num < 0) {
      toast.error("Please enter a valid positive capital amount.");
      return;
    }
    updateCapitalMutation.mutate(num);
  };

  return (
    <ModulePage
      title="Paper Trading System"
      subtitle="Default safe testbed — practice AI strategy recommendations with zero financial risk."
      actions={
        <div className="flex items-center gap-2">
          <Badge tone="paper">
            PAPER SAFE-MODE
          </Badge>
          <Badge tone={isMarketOpen ? "paper" : "warn"}>
            {isMarketOpen ? "LIVE MARKET OPEN" : "MARKET CLOSED (09:15-15:30 IST)"}
          </Badge>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              setNewCapitalInput(account?.balance ? String(account.balance) : "100000");
              setIsCapitalModalOpen(true);
            }}
          >
            Modify Capital
          </Button>
          <Button
            variant="danger"
            size="sm"
            disabled={resetMutation.isPending}
            onClick={() => {
              if (window.confirm("Reset paper account and clear trade history?")) {
                resetMutation.mutate();
              }
            }}
          >
            Reset Account
          </Button>
        </div>
      }
    >
      {/* AI Paper Trading Engine Control Card */}
      <Panel className="p-4 border-cyan-500/30 bg-cyan-950/20">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="relative flex h-3 w-3">
              <span className={`absolute inline-flex h-full w-full animate-ping rounded-full ${isEngineStarted ? "bg-emerald-400 opacity-60" : "bg-amber-400 opacity-30"}`} />
              <span className={`relative inline-flex h-3 w-3 rounded-full ${isEngineStarted ? "bg-emerald-400" : "bg-amber-400"}`} />
            </span>
            <div>
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                {isEngineStarted ? "AI Paper Engine Active" : "AI Paper Engine Inactive"}
                {startedAt && (
                  <span className="text-xs font-normal text-[var(--muted)]">
                    since {new Date(startedAt).toLocaleTimeString()}
                  </span>
                )}
              </h2>
              <p className="text-xs text-[var(--muted)] mt-0.5">
                {isEngineStarted
                  ? "Consuming live Upstox market data feed to generate paper trade recommendations."
                  : "Click Start Trading during live market opening hours (09:15 AM – 03:30 PM IST) to run the 14 AI agents."}
              </p>
            </div>
          </div>
          <div>
            {isEngineStarted ? (
              <Button
                variant="danger"
                size="sm"
                disabled={engineLoading}
                onClick={onStopEngine}
                className="flex items-center gap-1.5 cursor-pointer"
              >
                <Square className="h-3.5 w-3.5 fill-current" />
                Stop AI Engine
              </Button>
            ) : (
              <Button
                id="paper-start-trading-btn"
                size="sm"
                disabled={engineLoading}
                onClick={onStartEngine}
                className="bg-gradient-to-r from-emerald-500 to-teal-500 font-bold text-black hover:brightness-110 flex items-center gap-1.5 cursor-pointer"
              >
                {engineLoading ? (
                  <>
                    <RefreshCw className="h-4 w-4 animate-spin" /> Starting…
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4 fill-current" /> Start Trading
                  </>
                )}
              </Button>
            )}
          </div>
        </div>

        {/* Market-closed rejection warning banner */}
        {marketClosed && (
          <div
            role="alert"
            className="mt-3 flex items-start gap-3 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" />
            <div className="space-y-1 flex-1">
              <p className="font-semibold text-rose-200">Market is closed right now</p>
              <p className="text-rose-200/80">
                Please press the <strong className="text-rose-100">Start Trading</strong> button during market opening hours (
                <strong className="text-rose-100">09:15 AM to 03:30 PM IST, Monday to Friday</strong>
                ).
                {opensIn && (
                  <>
                    {" "}
                    Market opens in <strong className="text-rose-100">{opensIn}</strong>.
                  </>
                )}
              </p>
              <button
                type="button"
                onClick={clearMarketClosed}
                className="text-[11px] text-rose-300/80 underline underline-offset-2 hover:text-rose-200 cursor-pointer"
              >
                Dismiss
              </button>
            </div>
          </div>
        )}
      </Panel>

      {/* Account Metric Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Panel className="p-4 border border-[var(--border)] bg-[var(--card)]">
          <div className="text-xs font-medium text-[var(--muted)]">Total Virtual Capital</div>
          <div className="mt-1 text-2xl font-bold text-emerald-400">
            {formatRupees(account?.balance)}
          </div>
          <div className="mt-1 text-[11px] text-[var(--muted)]">User-modifiable sandbox balance</div>
        </Panel>

        <Panel className="p-4 border border-[var(--border)] bg-[var(--card)]">
          <div className="text-xs font-medium text-[var(--muted)]">Available Margin</div>
          <div className="mt-1 text-2xl font-bold text-sky-400">
            {formatRupees(account?.available_margin)}
          </div>
          <div className="mt-1 text-[11px] text-[var(--muted)]">Unallocated paper capital</div>
        </Panel>

        <Panel className="p-4 border border-[var(--border)] bg-[var(--card)]">
          <div className="text-xs font-medium text-[var(--muted)]">Used Margin</div>
          <div className="mt-1 text-2xl font-bold text-amber-400">
            {formatRupees(account?.used_margin)}
          </div>
          <div className="mt-1 text-[11px] text-[var(--muted)]">Locked in open paper positions</div>
        </Panel>

        <Panel className="p-4 border border-[var(--border)] bg-[var(--card)]">
          <div className="text-xs font-medium text-[var(--muted)]">Realized P&amp;L</div>
          <div
            className={`mt-1 text-2xl font-bold ${
              (account?.total_pnl ?? 0) >= 0 ? "text-emerald-400" : "text-rose-400"
            }`}
          >
            {formatRupees(account?.total_pnl)}
          </div>
          <div className="mt-1 text-[11px] text-[var(--muted)]">Net profit/loss since reset</div>
        </Panel>
      </div>

      {/* Trade Execution History */}
      <Panel className="p-4">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-[var(--foreground)]">
            Simulated Paper Trade Executions
          </h3>
          <span className="text-xs text-[var(--muted)]">
            {history.length} {history.length === 1 ? "trade" : "trades"} logged
          </span>
        </div>

        {history.length === 0 ? (
          <div className="py-8 text-center text-xs text-[var(--muted)] border border-dashed border-[var(--border)] rounded-md">
            No paper trades executed yet. Approve an AI recommendation in Trade Review to simulate execution during live market hours.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-[var(--foreground)]">
              <thead className="border-b border-[var(--border)] text-[11px] uppercase tracking-wider text-[var(--muted)]">
                <tr>
                  <th className="pb-2">Time (IST)</th>
                  <th className="pb-2">Order ID</th>
                  <th className="pb-2">Symbol</th>
                  <th className="pb-2">Side</th>
                  <th className="pb-2 text-right">Qty</th>
                  <th className="pb-2 text-right">Req. Price</th>
                  <th className="pb-2 text-right">Fill Price</th>
                  <th className="pb-2 text-right">Slippage</th>
                  <th className="pb-2 text-right">Brokerage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {history.map((t) => (
                  <tr key={t.trade_id} className="hover:bg-white/5">
                    <td className="py-2.5 font-mono text-[11px] text-[var(--muted)]">
                      {t.created_at ? new Date(t.created_at).toLocaleTimeString() : "—"}
                    </td>
                    <td className="py-2.5 font-mono text-[11px]">{t.order_id}</td>
                    <td className="py-2.5 font-semibold">{t.symbol}</td>
                    <td className="py-2.5">
                      <span
                        className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-bold ${
                          t.direction === "BUY"
                            ? "bg-emerald-500/20 text-emerald-400"
                            : "bg-rose-500/20 text-rose-400"
                        }`}
                      >
                        {t.direction}
                      </span>
                    </td>
                    <td className="py-2.5 text-right font-mono">{t.quantity}</td>
                    <td className="py-2.5 text-right font-mono">₹{t.requested_price.toFixed(2)}</td>
                    <td className="py-2.5 text-right font-mono text-emerald-400 font-semibold">
                      ₹{t.simulated_fill_price.toFixed(2)}
                    </td>
                    <td className="py-2.5 text-right font-mono text-amber-400">
                      +{t.slippage.toFixed(2)}
                    </td>
                    <td className="py-2.5 text-right font-mono">₹{t.brokerage_charged.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      {/* Modify Capital Modal */}
      <Modal
        isOpen={isCapitalModalOpen}
        onClose={() => setIsCapitalModalOpen(false)}
        title="Modify Virtual Paper Capital"
      >
        <form onSubmit={handleCapitalSubmit} className="space-y-4">
          <p className="text-xs text-[var(--muted)]">
            Set custom virtual capital to test strategy sizing without clearing your trade history logs.
          </p>
          <div>
            <label className="block mb-1 text-xs font-medium text-[var(--foreground)]">
              New Capital Balance (₹)
            </label>
            <Input
              type="number"
              step="1000"
              min="0"
              value={newCapitalInput}
              onChange={(e) => setNewCapitalInput(e.target.value)}
              placeholder="e.g. 250000"
              required
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={() => setIsCapitalModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="default" type="submit" disabled={updateCapitalMutation.isPending}>
              {updateCapitalMutation.isPending ? "Updating..." : "Save Capital"}
            </Button>
          </div>
        </form>
      </Modal>
    </ModulePage>
  );
}
