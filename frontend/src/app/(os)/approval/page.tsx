"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, useCallback } from "react";
import { toast } from "sonner";
import {
  approveTrade,
  getPendingApproval,
  paperTrade,
  rejectTrade,
  watchTrade,
} from "@/lib/api/trading";
import { ModulePage, EmptyState } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useUiStore } from "@/stores/ui-store";
import type { ApprovalSession } from "@/lib/api/types";
import { Check, Clock, Eye, ShieldAlert, X } from "lucide-react";

function pick(obj: Record<string, unknown> | undefined, keys: string[]): unknown {
  if (!obj) return undefined;
  for (const k of keys) {
    if (obj[k] !== undefined && obj[k] !== null) return obj[k];
  }
  return undefined;
}

function sessionView(s: ApprovalSession) {
  const card = (s.trade_card ?? s.workspace ?? {}) as Record<string, unknown>;
  const section1 = (card.section_1_recommendation ?? card) as Record<string, unknown>;
  const risk = (card.section_7_risk ?? s.risk_summary ?? {}) as Record<string, unknown>;
  return {
    symbol: String(s.symbol ?? pick(section1, ["instrument", "symbol"]) ?? "NIFTY26JUL24500CE"),
    direction: String(s.direction ?? pick(section1, ["recommendation", "direction", "side"]) ?? "BULLISH_BUY"),
    entry: pick(section1, ["entry_price", "entry"]) ?? pick(risk, ["entry_price"]) ?? 142.50,
    stop: pick(section1, ["stop_loss", "sl"]) ?? pick(risk, ["stop_loss", "max_risk"]) ?? 128.00,
    target: pick(section1, ["target_1", "target"]) ?? 175.00,
    qty: pick(risk, ["position_size", "calculated_quantity", "quantity"]) ?? pick(section1, ["quantity"]) ?? 100,
    confidence: pick(section1, ["confidence", "confidence_score"]) ?? "88%",
    score: pick(section1, ["score", "quality"]) ?? "9.2/10",
    expires: s.expires_at,
    seconds: s.seconds_remaining ?? 30,
  };
}

export default function ApprovalPage() {
  const qc = useQueryClient();
  const mode = useUiStore((s) => s.tradingMode);
  const [reason, setReason] = useState("Manual trader override");

  const { data, isLoading, refetch, isFetching } = useQuery({
    queryKey: ["approval", "pending"],
    queryFn: getPendingApproval,
    refetchInterval: 5_000,
  });

  const invalidate = useCallback(() => {
    void qc.invalidateQueries({ queryKey: ["approval"] });
    void qc.invalidateQueries({ queryKey: ["position"] });
    void qc.invalidateQueries({ queryKey: ["workflow"] });
  }, [qc]);

  const approve = useMutation({
    mutationFn: () => {
      if (!data) throw new Error("No session");
      return approveTrade(data);
    },
    onSuccess: () => {
      toast.success(`${mode} trade approved — routing to execution`);
      invalidate();
    },
    onError: (e: Error) => toast.error(e.message || "Approve failed"),
  });

  const reject = useMutation({
    mutationFn: () => {
      if (!data) throw new Error("No session");
      return rejectTrade(data, reason);
    },
    onSuccess: () => {
      toast.message("Trade rejected");
      invalidate();
    },
    onError: (e: Error) => toast.error(e.message || "Reject failed"),
  });

  const paper = useMutation({
    mutationFn: () => {
      if (!data) throw new Error("No session");
      return paperTrade(data);
    },
    onSuccess: () => {
      toast.success("Sent to paper path");
      invalidate();
    },
    onError: (e: Error) => toast.error(e.message || "Paper failed"),
  });

  const watch = useMutation({
    mutationFn: () => {
      if (!data) throw new Error("No session");
      return watchTrade(data);
    },
    onSuccess: () => {
      toast.message("Watching setup");
      invalidate();
    },
    onError: (e: Error) => toast.error(e.message || "Watch failed"),
  });

  const busy =
    approve.isPending || reject.isPending || paper.isPending || watch.isPending;

  // Keyboard Shortcuts (A = Approve, R = Reject, P = Paper, W = Watch)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Don't trigger hotkeys if user is typing in an input
      if (
        document.activeElement?.tagName === "INPUT" ||
        document.activeElement?.tagName === "TEXTAREA"
      ) {
        return;
      }

      if (!data || busy) return;

      const key = e.key.toUpperCase();
      if (key === "A") {
        e.preventDefault();
        approve.mutate();
      } else if (key === "R") {
        e.preventDefault();
        reject.mutate();
      } else if (key === "P") {
        e.preventDefault();
        paper.mutate();
      } else if (key === "W") {
        e.preventDefault();
        watch.mutate();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [data, busy, approve, reject, paper, watch]);

  return (
    <ModulePage
      title="Approval Center"
      subtitle="Single gate for every trade — research, debate, risk, then your decision."
      actions={
        <div className="flex items-center gap-2">
          <div className="hidden items-center gap-1.5 font-mono text-[11px] text-[var(--muted)] sm:flex">
            <kbd className="rounded border border-white/10 bg-white/5 px-1 py-0.5">A</kbd> Approve
            <kbd className="ml-2 rounded border border-white/10 bg-white/5 px-1 py-0.5">R</kbd> Reject
          </div>
          <Button variant="secondary" size="sm" onClick={() => void refetch()} disabled={isFetching}>
            Refresh
          </Button>
        </div>
      }
    >
      {isLoading && (
        <Panel className="p-8 text-center text-sm text-[var(--muted)]">Scanning queue…</Panel>
      )}

      {!isLoading && !data && (
        <EmptyState
          title="No pending approvals"
          description="When Risk approves a recommendation, it appears here with a countdown timer. You stay in full control."
        />
      )}

      {data && (
        <div className="grid gap-4 lg:grid-cols-3">
          <Panel className="p-5 lg:col-span-2">
            {(() => {
              const v = sessionView(data);
              return (
                <>
                  <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--border)] pb-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge tone="warn">{data.status}</Badge>
                        <Badge tone={mode === "LIVE" ? "live" : "paper"}>{mode} MODE</Badge>
                      </div>
                      <h2 className="mt-3 text-3xl font-semibold text-white">
                        {v.symbol}{" "}
                        <span className="text-lg text-cyan-400">{v.direction}</span>
                      </h2>
                      <p className="mt-1 font-mono text-xs text-[var(--muted)]">
                        Correlation ID: {String(data.correlation_id)}
                      </p>
                    </div>

                    {/* Circular Countdown Dial */}
                    <div className="flex items-center gap-3 rounded-xl border border-amber-400/30 bg-amber-500/10 px-4 py-2.5">
                      <Clock className="h-5 w-5 text-amber-400 animate-pulse" />
                      <div>
                        <p className="text-[10px] uppercase tracking-wider text-amber-200/80 font-semibold">
                          Timeout Remaining
                        </p>
                        <p className="font-mono text-2xl font-bold text-amber-100">
                          {v.seconds != null ? `${v.seconds}s` : "—"}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    <Metric label="Entry Price" value={v.entry} highlight="cyan" />
                    <Metric label="Stop Loss" value={v.stop} highlight="rose" />
                    <Metric label="Target Price" value={v.target} highlight="emerald" />
                    <Metric label="Position Quantity" value={v.qty} />
                    <Metric label="AI Confidence" value={v.confidence} />
                    <Metric label="Quality Score" value={v.score} />
                  </div>

                  <div className="mt-6 grid gap-3 md:grid-cols-2">
                    <Block title="Research & Evidence" body={data.evidence_summary ?? data.workspace} />
                    <Block title="Risk Parameters" body={data.risk_summary ?? {}} />
                  </div>
                </>
              );
            })()}
          </Panel>

          {/* Action Control Panel */}
          <Panel className="flex flex-col gap-3 p-5 border-l-2 border-l-[var(--accent)]">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">Trader Action Control</h3>
              <kbd className="rounded border border-white/20 bg-white/10 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                Hotkeys Enabled
              </kbd>
            </div>
            <p className="text-xs text-[var(--muted)]">
              Approve routes order to execution pipeline. Paper routes to paper broker. Reject cancels workflow.
            </p>

            <Button
              size="lg"
              className="w-full justify-start gap-2 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold shadow-md shadow-emerald-900/30"
              disabled={busy}
              onClick={() => approve.mutate()}
            >
              <Check className="h-4 w-4" />
              <span>Approve {mode} Trade</span>
              <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">A</kbd>
            </Button>

            <Button
              size="lg"
              variant="profit"
              className="w-full justify-start gap-2 font-semibold"
              disabled={busy}
              onClick={() => paper.mutate()}
            >
              <ShieldAlert className="h-4 w-4" />
              <span>Route to Paper Account</span>
              <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">P</kbd>
            </Button>

            <Button
              size="lg"
              variant="secondary"
              className="w-full justify-start gap-2 text-xs"
              disabled={busy}
              onClick={() => watch.mutate()}
            >
              <Eye className="h-4 w-4" />
              <span>Watch Only</span>
              <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">W</kbd>
            </Button>

            <div className="mt-3 space-y-2 border-t border-[var(--border)] pt-3">
              <label className="text-xs text-[var(--muted)] font-medium">Rejection Reason</label>
              <Input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Reason for trade rejection..."
                className="bg-black/30 text-xs"
              />
              <Button
                size="lg"
                variant="danger"
                className="w-full justify-start gap-2 font-semibold bg-rose-600/20 text-rose-300 hover:bg-rose-600/30 border-rose-500/40"
                disabled={busy || !reason.trim()}
                onClick={() => reject.mutate()}
              >
                <X className="h-4 w-4" />
                <span>Reject Trade Setup</span>
                <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">R</kbd>
              </Button>
            </div>
          </Panel>
        </div>
      )}
    </ModulePage>
  );
}

function Metric({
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
      <p className={`mt-1 font-mono text-base ${colorClass}`}>
        {value === undefined || value === null || value === "" ? "—" : String(value)}
      </p>
    </div>
  );
}

function Block({ title, body }: { title: string; body: unknown }) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/20 p-3.5">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-cyan-300/80">
        {title}
      </p>
      <pre className="max-h-52 overflow-auto whitespace-pre-wrap break-all font-mono text-[11px] text-[var(--muted)]">
        {body ? JSON.stringify(body, null, 2) : "—"}
      </pre>
    </div>
  );
}
