"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  EyeOff,
  HelpCircle,
  Key,
  Play,
  RefreshCw,
  Square,
} from "lucide-react";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { getTokenStatus, setDailyToken } from "@/lib/api/trading";
import { formatIst, isMarketHours } from "@/lib/time/ist";
import { useEngineStore } from "@/stores/engine-store";
import { cn } from "@/lib/utils";

function formatLeft(ms: number): string {
  if (ms <= 0) return "0m";
  const mins = Math.floor(ms / 60000);
  const h = Math.floor(mins / 60);
  return h > 0 ? `${h}h ${mins % 60}m` : `${mins}m`;
}

/**
 * Step 1. The daily Upstox access key.
 */
function TokenStep({ onValidChange }: { onValidChange: (v: boolean) => void }) {
  const qc = useQueryClient();
  const [tokenInput, setTokenInput] = useState("");
  const [showToken, setShowToken] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [replaceMode, setReplaceMode] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());

  const tokenStatus = useQuery({
    queryKey: ["broker", "token-status"],
    queryFn: getTokenStatus,
    refetchInterval: 60_000,
    retry: false,
  });

  const status = tokenStatus.data;
  const isValid = status?.is_valid === true;

  useEffect(() => {
    onValidChange(isValid);
  }, [isValid, onValidChange]);

  useEffect(() => {
    const id = setInterval(() => setNowMs(Date.now()), 30_000);
    return () => clearInterval(id);
  }, []);

  // Derived from the ticking clock — no extra state.
  const timeLeft = status?.expires_at
    ? formatLeft(new Date(status.expires_at).getTime() - nowMs)
    : "";

  const activate = useMutation({
    mutationFn: () => setDailyToken(tokenInput.trim()),
    onSuccess: (data) => {
      toast.success(`Key saved — valid for ${formatLeft((data?.minutes_remaining ?? 0) * 60000)}`);
      setTokenInput("");
      setReplaceMode(false);
      qc.invalidateQueries({ queryKey: ["broker"] });
    },
    onError: (err: unknown) => {
      toast.error(err instanceof Error ? err.message : "Could not save the key");
    },
  });

  if (isValid && !replaceMode) {
    const urgent = (status?.minutes_remaining ?? 999) < 60;
    return (
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <CheckCircle2 className={cn("h-5 w-5", urgent ? "text-amber-400" : "text-emerald-400")} />
          <div>
            <p className="text-sm font-semibold text-white">Upstox key active</p>
            <p className={cn("text-xs", urgent ? "text-amber-300" : "text-[var(--muted)]")}>
              {urgent ? "Expires soon" : "Valid"} for {timeLeft} (keys reset daily ~3:30 AM)
            </p>
          </div>
        </div>
        <Button variant="secondary" size="sm" onClick={() => setReplaceMode(true)}>
          Replace key
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        {status?.has_token ? (
          <AlertTriangle className="h-5 w-5 text-amber-400" />
        ) : (
          <Key className="h-5 w-5 text-[var(--muted)]" />
        )}
        <p className="text-sm font-semibold text-white">
          {status?.has_token ? "Upstox key expired — enter today's key" : "Enter today's Upstox key"}
        </p>
      </div>

      <div className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <input
            id="upstox-token-input"
            type={showToken ? "text" : "password"}
            value={tokenInput}
            onChange={(e) => setTokenInput(e.target.value)}
            placeholder="Paste the access key from Upstox (starts with eyJ…)"
            autoComplete="off"
            className="w-full rounded-lg border border-[var(--border)] bg-black/40 px-3 py-2.5 pr-10 text-sm text-white placeholder:text-[var(--muted)]/60 focus:border-cyan-400 focus:outline-none"
          />
          <button
            type="button"
            onClick={() => setShowToken((v) => !v)}
            aria-label={showToken ? "Hide key" : "Show key"}
            className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--muted)] hover:text-white cursor-pointer"
          >
            {showToken ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
        <Button
          id="activate-token-btn"
          onClick={() => activate.mutate()}
          disabled={tokenInput.trim().length < 20 || activate.isPending}
          className="bg-cyan-600 text-white hover:bg-cyan-500"
        >
          {activate.isPending ? (
            <>
              <RefreshCw className="h-4 w-4 animate-spin" /> Saving…
            </>
          ) : (
            "Save key"
          )}
        </Button>
      </div>

      <button
        type="button"
        onClick={() => setHelpOpen((v) => !v)}
        className="flex items-center gap-1.5 text-xs text-cyan-300/80 hover:text-cyan-200 cursor-pointer"
      >
        <HelpCircle className="h-3.5 w-3.5" />
        Where do I get this key?
      </button>
      {helpOpen && (
        <ol className="list-inside list-decimal space-y-1.5 rounded-lg border border-[var(--border)] bg-black/30 p-3 text-xs text-[var(--muted)]">
          <li>
            Open the{" "}
            <a
              href="https://upstox.com/developer/api-documentation/get-token"
              target="_blank"
              rel="noopener noreferrer"
              className="text-cyan-300 underline underline-offset-2"
            >
              Upstox Developer Portal
            </a>{" "}
            and select your app
          </li>
          <li>
            Click <strong className="text-white">Get Token</strong>, complete the login, and copy
            the long <code className="rounded bg-black/50 px-1">access_token</code>
          </li>
          <li>
            Paste it here and press <strong className="text-white">Save key</strong> — it is stored
            encrypted and stays valid until ~3:30 AM
          </li>
        </ol>
      )}
    </div>
  );
}

/**
 * "Today's setup" — the complete daily ritual: connect the key, start trading.
 * The card collapses to a compact status bar once trading is active.
 */
export function DailySetupCard() {
  const isStarted = useEngineStore((s) => s.isStarted);
  const startedAt = useEngineStore((s) => s.startedAt);
  const canScan = useEngineStore((s) => s.canScanNewTrades);
  const hasActiveTrade = useEngineStore((s) => s.hasActiveTrade);
  const engineLoading = useEngineStore((s) => s.loading);
  const start = useEngineStore((s) => s.start);
  const stop = useEngineStore((s) => s.stop);
  const marketClosed = useEngineStore((s) => s.marketClosed);
  const clearMarketClosed = useEngineStore((s) => s.clearMarketClosed);

  const [tokenValid, setTokenValid] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());

  // Single ticking clock; market state + countdowns are derived.
  useEffect(() => {
    const id = setInterval(() => setNowMs(Date.now()), 30_000);
    return () => clearInterval(id);
  }, []);

  const marketOpen = isMarketHours(new Date(nowMs));
  const opensIn = marketClosed?.next_open_ist
    ? formatLeft(new Date(marketClosed.next_open_ist).getTime() - nowMs)
    : "";

  const onStart = async () => {
    const ok = await start();
    if (ok) toast.success("Trading activated for today");
    // market-closed case is rendered inline; unexpected errors toast
    else if (!useEngineStore.getState().marketClosed) {
      toast.error(useEngineStore.getState().error ?? "Could not start trading");
    }
  };

  const onStop = async () => {
    const ok = await stop();
    if (ok) toast.message("Trading stopped for now");
    else toast.error("Could not stop trading");
  };

  // ── Active state: compact status ──────────────────────────────────────────
  if (isStarted) {
    return (
      <Panel className="border-emerald-500/40 bg-emerald-950/15 p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <span className="relative flex h-3 w-3">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
              <span className="relative inline-flex h-3 w-3 rounded-full bg-emerald-400" />
            </span>
            <div>
              <h2 className="text-lg font-bold text-white">
                Trading is active
                {startedAt && (
                  <span className="ml-2 text-sm font-normal text-[var(--muted)]">
                    since {formatIst(startedAt, "h:mm a")}
                  </span>
                )}
              </h2>
              <p className="text-xs text-[var(--muted)]">
                {hasActiveTrade
                  ? "A trade is open — the system is watching it for you."
                  : canScan
                    ? "Scanning for opportunities. You'll be asked before anything is placed."
                    : marketOpen
                      ? "Waiting for the right setup."
                      : "Market closed for today — scanning paused automatically."}
              </p>
            </div>
          </div>
          <Button
            variant="danger"
            size="sm"
            disabled={engineLoading}
            onClick={onStop}
            className="flex items-center gap-1.5"
          >
            <Square className="h-3.5 w-3.5 fill-current" />
            Stop trading
          </Button>
        </div>
      </Panel>
    );
  }

  // ── Inactive state: the two-step ritual ───────────────────────────────────
  return (
    <Panel className="p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
        <div>
          <h2 className="text-lg font-bold text-white">Today&rsquo;s setup</h2>
          <p className="text-xs text-[var(--muted)]">
            Two quick steps and you&rsquo;re done for the day.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="text-[var(--muted)]">Market hours 9:15 AM – 3:30 PM IST ·</span>
          <span className={cn("font-semibold", marketOpen ? "text-emerald-300" : "text-rose-300")}>
            {marketOpen ? "open now" : "closed now"}
          </span>
        </div>
      </div>

      {/* Step 1 */}
      <div className="border-b border-[var(--border)]/60 py-4">
        <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-cyan-500/15 text-xs font-bold text-cyan-300">
            1
          </span>
          Today&rsquo;s Upstox key
        </p>
        <TokenStep onValidChange={setTokenValid} />
      </div>

      {/* Step 2 */}
      <div className="pt-4">
        <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-cyan-500/15 text-xs font-bold text-cyan-300">
            2
          </span>
          Start trading
        </p>

        <div className="flex flex-wrap items-center gap-4">
          <Button
            id="start-trading-btn"
            size="lg"
            onClick={onStart}
            disabled={engineLoading}
            className="bg-gradient-to-r from-emerald-500 to-teal-500 font-bold text-black hover:brightness-110 cursor-pointer"
          >
            {engineLoading ? (
              <>
                <RefreshCw className="h-4 w-4 animate-spin" /> Starting…
              </>
            ) : (
              <>
                <Play className="h-4 w-4 fill-current" /> Start trading
              </>
            )}
          </Button>
          <p className="text-xs text-[var(--muted)]">
            {tokenValid
              ? "Live Upstox user trading key attached for broker execution. Press to start during market hours."
              : "Pre-configured live market feed connected for AI Paper Trading. Press to start during market hours."}
          </p>
        </div>

        {/* Market-closed rejection from the backend */}
        {marketClosed && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-3 rounded-lg border border-rose-500/40 bg-rose-500/10 p-4"
          >
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" />
            <div className="space-y-1">
              <p className="text-sm font-semibold text-rose-200">Market is closed right now</p>
              <p className="text-sm text-rose-200/80">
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
                className="text-xs text-rose-300/80 underline underline-offset-2 hover:text-rose-200 cursor-pointer"
              >
                Dismiss
              </button>
            </div>
          </div>
        )}
      </div>
    </Panel>

  );
}
