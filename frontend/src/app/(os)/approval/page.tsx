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
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useUiStore } from "@/stores/ui-store";
import type { ApprovalSession } from "@/lib/api/types";
import { Check, Clock, Eye, X } from "lucide-react";

function pick(obj: Record<string, unknown> | undefined, keys: string[]): unknown {
  if (!obj) return undefined;
  for (const k of keys) {
    if (obj[k] !== undefined && obj[k] !== null) return obj[k];
  }
  return undefined;
}

/** Extract what we actually know — never invent numbers for a money screen. */
function sessionView(s: ApprovalSession) {
  const card = (s.trade_card ?? s.workspace ?? {}) as Record<string, unknown>;
  const section1 = (card.section_1_recommendation ?? card) as Record<string, unknown>;
  const risk = (card.section_7_risk ?? s.risk_summary ?? {}) as Record<string, unknown>;
  return {
    symbol: pick(section1, ["instrument", "symbol"]) ?? s.symbol,
    direction: pick(section1, ["recommendation", "direction", "side"]) ?? s.direction,
    entry: pick(section1, ["entry_price", "entry"]) ?? pick(risk, ["entry_price"]),
    stop: pick(section1, ["stop_loss", "sl"]) ?? pick(risk, ["stop_loss"]),
    target: pick(section1, ["target_1", "target"]),
    qty: pick(risk, ["position_size", "calculated_quantity", "quantity"]) ?? pick(section1, ["quantity"]),
    confidence: pick(section1, ["confidence", "confidence_score"]),
    score: pick(section1, ["score", "quality"]),
    seconds: s.seconds_remaining,
  };
}

export default function ApprovalPage() {
  const qc = useQueryClient();
  const mode = useUiStore((s) => s.tradingMode);
  const [reason, setReason] = useState("");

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
      toast.success("Trade approved — sending it to the market");
      invalidate();
    },
    onError: (e: Error) => toast.error(e.message || "Approve failed"),
  });

  const reject = useMutation({
    mutationFn: () => {
      if (!data) throw new Error("No session");
      return rejectTrade(data, reason.trim() || "Declined");
    },
    onSuccess: () => {
      toast.message("Trade declined");
      invalidate();
    },
    onError: (e: Error) => toast.error(e.message || "Decline failed"),
  });

  const paper = useMutation({
    mutationFn: () => {
      if (!data) throw new Error("No session");
      return paperTrade(data);
    },
    onSuccess: () => {
      toast.success("Try it as paper — no real money used");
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
      toast.message("Marked watch-only — no order placed");
      invalidate();
    },
    onError: (e: Error) => toast.error(e.message || "Watch failed"),
  });

  const busy = approve.isPending || reject.isPending || paper.isPending || watch.isPending;

  // Keyboard shortcuts: A approve · R decline · P paper · W watch
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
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
    <div className="mx-auto max-w-5xl space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Decisions</h1>
          <p className="mt-1 text-sm text-[var(--muted)]">
            The system finds setups — you always make the final call.
          </p>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void refetch()} disabled={isFetching}>
          Refresh
        </Button>
      </div>

      {isLoading && (
        <Panel className="p-8 text-center text-sm text-[var(--muted)]">Checking for new setups…</Panel>
      )}

      {!isLoading && !data && (
        <Panel className="p-8 text-center">
          <h3 className="text-lg font-medium text-white">Nothing waiting for you</h3>
          <p className="mt-2 text-sm text-[var(--muted)]">
            When the system finds a strong setup, it appears here with a countdown. No order is
            ever placed without your approval.
          </p>
        </Panel>
      )}

      {data && (
        <div className="grid gap-4 lg:grid-cols-3">
          {/* Trade card */}
          <Panel className="p-5 lg:col-span-2">
            {(() => {
              const v = sessionView(data);
              return (
                <>
                  <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--border)] pb-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge tone="warn">WAITING FOR YOU</Badge>
                        <Badge tone={mode === "LIVE" ? "live" : "paper"}>{mode}</Badge>
                      </div>
                      <h2 className="mt-3 text-3xl font-semibold text-white">
                        {v.symbol ? String(v.symbol) : "Trade setup"}{" "}
                        {v.direction && (
                          <span className="text-lg text-cyan-400">{String(v.direction)}</span>
                        )}
                      </h2>
                    </div>

                    <div className="flex items-center gap-3 rounded-xl border border-amber-400/30 bg-amber-500/10 px-4 py-2.5">
                      <Clock className="h-5 w-5 animate-pulse text-amber-400" />
                      <div>
                        <p className="text-[10px] font-semibold uppercase tracking-wider text-amber-200/80">
                          Decide within
                        </p>
                        <p className="font-mono text-2xl font-bold text-amber-100">
                          {v.seconds != null ? `${v.seconds}s` : "—"}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    <Metric label="Buy at" value={v.entry} highlight="cyan" />
                    <Metric label="Safety stop" value={v.stop} highlight="rose" />
                    <Metric label="Target" value={v.target} highlight="emerald" />
                    <Metric label="Quantity" value={v.qty} />
                    <Metric label="AI confidence" value={v.confidence} />
                    <Metric label="Quality score" value={v.score} />
                  </div>

                  <details className="group mt-6 rounded-lg border border-[var(--border)] bg-black/20">
                    <summary className="cursor-pointer select-none px-4 py-3 text-xs font-semibold uppercase tracking-wider text-[var(--muted)] hover:text-white">
                      Technical details (optional reading)
                    </summary>
                    <div className="grid gap-3 border-t border-[var(--border)] p-4 md:grid-cols-2">
                      <Block title="Research & evidence" body={data.evidence_summary ?? data.workspace} />
                      <Block title="Risk settings" body={data.risk_summary ?? {}} />
                    </div>
                  </details>
                </>
              );
            })()}
          </Panel>

          {/* Actions */}
          <Panel className="flex flex-col gap-3 border-l-2 border-l-amber-400/50 p-5">
            <h3 className="text-sm font-semibold text-white">Your call</h3>
            <p className="text-xs text-[var(--muted)]">
              Nothing happens until you choose. Keys: A approve · R decline.
            </p>

            <Button
              size="lg"
              className="w-full justify-start gap-2 bg-emerald-600 font-semibold text-white shadow-md shadow-emerald-900/30 hover:bg-emerald-700"
              disabled={busy}
              onClick={() => approve.mutate()}
            >
              <Check className="h-4 w-4" />
              <span>Approve {mode === "LIVE" ? "live" : "paper"} trade</span>
              <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">A</kbd>
            </Button>

            <Button
              size="lg"
              variant="profit"
              className="w-full justify-start gap-2 font-semibold"
              disabled={busy}
              onClick={() => paper.mutate()}
            >
              <Eye className="h-4 w-4" />
              <span>Try as paper (no real money)</span>
              <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">P</kbd>
            </Button>

            <Button
              size="lg"
              variant="secondary"
              className="w-full justify-start gap-2"
              disabled={busy}
              onClick={() => watch.mutate()}
            >
              <Clock className="h-4 w-4" />
              <span>Watch only</span>
              <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">W</kbd>
            </Button>

            <div className="mt-3 space-y-2 border-t border-[var(--border)] pt-3">
              <label className="text-xs font-medium text-[var(--muted)]">
                Why decline? (optional note)
              </label>
              <Input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="e.g. market feels choppy today"
                className="bg-black/30 text-xs"
              />
              <Button
                size="lg"
                variant="danger"
                className="w-full justify-start gap-2"
                disabled={busy}
                onClick={() => reject.mutate()}
              >
                <X className="h-4 w-4" />
                <span>Decline this trade</span>
                <kbd className="ml-auto rounded bg-black/30 px-1.5 py-0.5 font-mono text-[10px]">R</kbd>
              </Button>
            </div>
          </Panel>
        </div>
      )}
    </div>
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
      <p className="text-[10px] font-medium uppercase tracking-wider text-[var(--muted)]">{label}</p>
      <p className={`mt-1 font-mono text-base ${colorClass}`}>
        {value === undefined || value === null || value === "" ? "—" : String(value)}
      </p>
    </div>
  );
}

function Block({ title, body }: { title: string; body: unknown }) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/20 p-3.5">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-cyan-300/80">{title}</p>
      <pre className="max-h-52 overflow-auto whitespace-pre-wrap break-all font-mono text-[11px] text-[var(--muted)]">
        {body ? JSON.stringify(body, null, 2) : "—"}
      </pre>
    </div>
  );
}
