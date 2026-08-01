"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import Link from "next/link";
import {
  getBrokerLoginUrl,
  getPaperAccount,
  getSettings,
  logoutBroker,
} from "@/lib/api/trading";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { config } from "@/lib/config";
import { formatInr } from "@/lib/utils";
import { useUiStore } from "@/stores/ui-store";
import { ApiError } from "@/lib/api/client";
import { Key, Wrench } from "lucide-react";

/** Legacy module surfaces for power users / debugging — intentionally tucked away. */
const ADVANCED_TOOLS = [
  { href: "/market", label: "Market data" },
  { href: "/indicators", label: "Indicators" },
  { href: "/regime", label: "Market regime" },
  { href: "/strategies", label: "Strategies" },
  { href: "/opportunities", label: "Opportunities" },
  { href: "/research", label: "Research" },
  { href: "/debate", label: "Debate" },
  { href: "/decision", label: "Decision" },
  { href: "/risk", label: "Risk detail" },
  { href: "/execution", label: "Execution" },
  { href: "/paper", label: "Paper account (raw)" },
  { href: "/journal", label: "Journal" },
  { href: "/replay", label: "Replay" },
  { href: "/mentor", label: "Mentor AI" },
  { href: "/analytics", label: "Analytics" },
  { href: "/broker", label: "Broker portal" },
  { href: "/notifications", label: "Notifications" },
];

export default function SettingsPage() {
  const qc = useQueryClient();
  const settings = useQuery({ queryKey: ["settings"], queryFn: getSettings });
  const paper = useQuery({ queryKey: ["paper", "account"], queryFn: getPaperAccount, retry: false });
  const tradingMode = useUiStore((s) => s.tradingMode);
  const liveUnlocked = useUiStore((s) => s.liveUnlocked);
  const unlockLive = useUiStore((s) => s.unlockLive);
  const lockLive = useUiStore((s) => s.lockLive);
  const [confirm, setConfirm] = useState("");
  const [brokerBusy, setBrokerBusy] = useState(false);

  const balance = Number(
    (paper.data as Record<string, unknown> | undefined)?.balance ??
      (paper.data as Record<string, unknown> | undefined)?.cash ??
      0,
  );

  const connectBroker = async () => {
    setBrokerBusy(true);
    try {
      const res = await getBrokerLoginUrl();
      if (!res?.url) throw new Error("No authorization URL returned");
      window.location.href = res.url;
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Broker login failed");
      setBrokerBusy(false);
    }
  };

  const disconnectBroker = async () => {
    setBrokerBusy(true);
    try {
      await logoutBroker();
      toast.success("Disconnected from Upstox");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Disconnect failed");
    } finally {
      setBrokerBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-white">Settings</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">
          Everything optional lives here. Your daily routine is on Home.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Daily key pointer */}
        <Panel className="p-5">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
            <Key className="h-4 w-4 text-cyan-300" /> Daily Upstox key
          </h3>
          <p className="mt-2 text-sm text-[var(--muted)]">
            Your broker key changes every day. Enter it once each morning — it lives on the Home
            screen under <em>Today&rsquo;s setup</em>.
          </p>
          <Link
            href="/dashboard"
            className="mt-4 inline-flex h-9 items-center rounded-lg bg-cyan-600 px-4 text-sm font-semibold text-black hover:bg-cyan-500"
          >
            Open Today&rsquo;s setup
          </Link>
        </Panel>

        {/* Trading mode */}
        <Panel className="p-5">
          <h3 className="text-sm font-semibold text-white">Trading mode</h3>
          <div className="mt-3 flex items-center gap-2">
            <Badge tone={tradingMode === "LIVE" ? "live" : "paper"}>{tradingMode}</Badge>
            <span className="text-xs text-[var(--muted)]">
              {tradingMode === "LIVE" ? "Real money at risk" : "Practice mode — no real money"}
            </span>
          </div>
          {config.enableLive ? (
            <div className="mt-4 space-y-3">
              {!liveUnlocked ? (
                <>
                  <p className="text-sm text-[var(--muted)]">
                    Type <span className="font-mono text-rose-300">LIVE</span> to switch on real
                    trading. Only do this when you fully understand the risk.
                  </p>
                  <Input
                    value={confirm}
                    onChange={(e) => setConfirm(e.target.value)}
                    placeholder="Type LIVE"
                  />
                  <Button
                    variant="danger"
                    disabled={confirm !== "LIVE"}
                    onClick={() => {
                      unlockLive();
                      toast.warning("Live trading unlocked — real money at risk");
                      setConfirm("");
                    }}
                  >
                    Switch to live
                  </Button>
                </>
              ) : (
                <Button variant="secondary" onClick={() => lockLive()}>
                  Back to paper
                </Button>
              )}
            </div>
          ) : (
            <p className="mt-3 text-sm text-[var(--muted)]">
              Live trading is disabled in this build — paper trades only.
            </p>
          )}
        </Panel>

        {/* Paper account */}
        <Panel className="p-5">
          <h3 className="text-sm font-semibold text-white">Practice account</h3>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="text-sm text-[var(--muted)]">Balance</span>
            <span className="font-mono text-xl font-bold text-white">
              {paper.data ? formatInr(balance) : "—"}
            </span>
          </div>
          <p className="mt-2 text-xs text-[var(--muted)]">
            All approvals go here unless live mode is unlocked.
          </p>
        </Panel>

        {/* Broker account (advanced) */}
        <Panel className="p-5">
          <h3 className="text-sm font-semibold text-white">Upstox account (advanced)</h3>
          <p className="mt-2 text-sm text-[var(--muted)]">
            Sign in with Upstox directly instead of pasting a daily key. Optional — the daily key on
            Home is the simple way.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Button disabled={brokerBusy} onClick={() => void connectBroker()}>
              Sign in with Upstox
            </Button>
            <Button variant="secondary" disabled={brokerBusy} onClick={() => void disconnectBroker()}>
              Disconnect
            </Button>
          </div>
        </Panel>
      </div>

      {/* Advanced tools */}
      <Panel className="p-5">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
          <Wrench className="h-4 w-4 text-cyan-300" /> Advanced tools
        </h3>
        <p className="mt-1 text-xs text-[var(--muted)]">
          Internal dashboards used for debugging — you don&rsquo;t need these day to day.
        </p>
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
          {ADVANCED_TOOLS.map((t) => (
            <Link
              key={t.href}
              href={t.href}
              className="rounded-lg border border-[var(--border)] px-3 py-2 text-sm text-[var(--muted)] transition-colors hover:border-cyan-400/40 hover:text-white"
            >
              {t.label}
            </Link>
          ))}
        </div>
      </Panel>

      {/* System info */}
      <details className="group">
        <summary className="cursor-pointer select-none text-sm text-[var(--muted)] hover:text-white">
          System information (technical)
        </summary>
        <Panel className="mt-3 p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Backend settings</h3>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => void qc.invalidateQueries({ queryKey: ["settings"] })}
            >
              Refresh
            </Button>
          </div>
          <pre className="max-h-96 overflow-auto font-mono text-xs text-[var(--muted)]">
            {JSON.stringify(settings.data ?? {}, null, 2)}
          </pre>
        </Panel>
      </details>
    </div>
  );
}
