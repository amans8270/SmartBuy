"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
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
    symbol: String(s.symbol ?? pick(section1, ["instrument", "symbol"]) ?? "—"),
    direction: String(s.direction ?? pick(section1, ["recommendation", "direction", "side"]) ?? "—"),
    entry: pick(section1, ["entry_price", "entry"]) ?? pick(risk, ["entry_price"]),
    stop: pick(section1, ["stop_loss", "sl"]) ?? pick(risk, ["stop_loss", "max_risk"]),
    target: pick(section1, ["target_1", "target"]),
    qty: pick(risk, ["position_size", "calculated_quantity", "quantity"]) ?? pick(section1, ["quantity"]),
    confidence: pick(section1, ["confidence", "confidence_score"]),
    score: pick(section1, ["score", "quality"]),
    expires: s.expires_at,
    seconds: s.seconds_remaining,
  };
}

export default function ApprovalPage() {
  const qc = useQueryClient();
  const mode = useUiStore((s) => s.tradingMode);
  const [reason, setReason] = useState("Not a high-quality setup");

  const { data, isLoading, refetch, isFetching } = useQuery({
    queryKey: ["approval", "pending"],
    queryFn: getPendingApproval,
    refetchInterval: 5_000,
  });

  const invalidate = () => {
    void qc.invalidateQueries({ queryKey: ["approval"] });
    void qc.invalidateQueries({ queryKey: ["position"] });
    void qc.invalidateQueries({ queryKey: ["workflow"] });
  };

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

  return (
    <ModulePage
      title="Approval Center"
      subtitle="Single gate for every trade — research, debate, risk, then your decision."
      actions={
        <Button variant="secondary" size="sm" onClick={() => void refetch()} disabled={isFetching}>
          Refresh
        </Button>
      }
    >
      {isLoading && (
        <Panel className="p-8 text-center text-sm text-[var(--muted)]">Scanning queue…</Panel>
      )}

      {!isLoading && !data && (
        <EmptyState
          title="No pending approvals"
          description="When Risk approves a recommendation, it appears here with a countdown. You stay in full control."
        />
      )}

      {data && (
        <div className="grid gap-4 lg:grid-cols-3">
          <Panel className="p-5 lg:col-span-2">
            {(() => {
              const v = sessionView(data);
              return (
                <>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge tone="warn">{data.status}</Badge>
                        <Badge tone={mode === "LIVE" ? "live" : "paper"}>{mode}</Badge>
                      </div>
                      <h2 className="mt-3 text-3xl font-semibold text-white">
                        {v.symbol}{" "}
                        <span className="text-lg text-cyan-300">{v.direction}</span>
                      </h2>
                      <p className="mt-1 font-mono text-xs text-[var(--muted)]">
                        corr {String(data.correlation_id)}
                      </p>
                    </div>
                    <div className="rounded-lg border border-amber-400/30 bg-amber-500/10 px-4 py-2 text-right">
                      <p className="text-[10px] uppercase tracking-wider text-amber-200/80">
                        Timeout
                      </p>
                      <p className="font-mono text-xl text-amber-100">
                        {v.seconds != null ? `${v.seconds}s` : v.expires ? String(v.expires) : "—"}
                      </p>
                    </div>
                  </div>

                  <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <Metric label="Entry" value={v.entry} />
                    <Metric label="Stop loss" value={v.stop} />
                    <Metric label="Target" value={v.target} />
                    <Metric label="Quantity" value={v.qty} />
                    <Metric label="Confidence" value={v.confidence} />
                    <Metric label="Quality / score" value={v.score} />
                  </div>

                  <div className="mt-6 grid gap-3 md:grid-cols-2">
                    <Block title="Evidence" body={data.evidence_summary ?? data.workspace} />
                    <Block title="Risk summary" body={data.risk_summary ?? {}} />
                  </div>
                </>
              );
            })()}
          </Panel>

          <Panel className="flex flex-col gap-3 p-5">
            <h3 className="text-sm font-semibold">Trader actions</h3>
            <p className="text-xs text-[var(--muted)]">
              Approve places an order via the execution pipeline. Paper routes through the paper
              broker. Reject ends the workflow.
            </p>
            <Button
              size="lg"
              className="w-full"
              disabled={busy}
              onClick={() => approve.mutate()}
            >
              Approve {mode} trade
            </Button>
            <Button
              size="lg"
              variant="profit"
              className="w-full"
              disabled={busy}
              onClick={() => paper.mutate()}
            >
              Paper trade
            </Button>
            <Button
              size="lg"
              variant="secondary"
              className="w-full"
              disabled={busy}
              onClick={() => watch.mutate()}
            >
              Watch only
            </Button>
            <div className="mt-2 space-y-2 border-t border-[var(--border)] pt-3">
              <label className="text-xs text-[var(--muted)]">Reject reason</label>
              <Input value={reason} onChange={(e) => setReason(e.target.value)} />
              <Button
                size="lg"
                variant="danger"
                className="w-full"
                disabled={busy || !reason.trim()}
                onClick={() => reject.mutate()}
              >
                Reject
              </Button>
            </div>
          </Panel>
        </div>
      )}
    </ModulePage>
  );
}

function Metric({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/25 px-3 py-2">
      <p className="text-[10px] uppercase tracking-wider text-[var(--muted)]">{label}</p>
      <p className="mt-1 font-mono text-sm text-white">
        {value === undefined || value === null || value === "" ? "—" : String(value)}
      </p>
    </div>
  );
}

function Block({ title, body }: { title: string; body: unknown }) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/20 p-3">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-cyan-300/80">
        {title}
      </p>
      <pre className="max-h-48 overflow-auto whitespace-pre-wrap break-all font-mono text-[11px] text-[var(--muted)]">
        {body ? JSON.stringify(body, null, 2) : "—"}
      </pre>
    </div>
  );
}
