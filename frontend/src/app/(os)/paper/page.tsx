"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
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

function formatRupees(amount: number | undefined) {
  if (amount === undefined || isNaN(amount)) return "₹0.00";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(amount);
}

export default function PaperPage() {
  const qc = useQueryClient();
  const [isCapitalModalOpen, setIsCapitalModalOpen] = useState(false);
  const [newCapitalInput, setNewCapitalInput] = useState("");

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
          <Badge variant="outline" className="border-emerald-500/50 bg-emerald-500/10 text-emerald-400">
            PAPER SAFE-MODE
          </Badge>
          <Badge
            variant="outline"
            className={
              isMarketOpen
                ? "border-emerald-500/50 bg-emerald-500/10 text-emerald-400"
                : "border-amber-500/50 bg-amber-500/10 text-amber-400"
            }
          >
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
          <div className="text-xs font-medium text-[var(--muted)]">Realized P&L</div>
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

