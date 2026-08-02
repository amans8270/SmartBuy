"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import Link from "next/link";
import {
  getBrokerLoginUrl,
  getPaperAccount,
  getSettings,
  logoutBroker,
  updateSettings,
} from "@/lib/api/trading";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { config } from "@/lib/config";
import { formatInr } from "@/lib/utils";
import { useUiStore } from "@/stores/ui-store";
import { ApiError } from "@/lib/api/client";
import { Cpu, Eye, EyeOff, Key, Save, Wrench } from "lucide-react";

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

  // LLM Provider Form State
  const [showKeys, setShowKeys] = useState<Record<string, boolean>>({});
  const [llmForm, setLlmForm] = useState({
    gemini_api_key: "",
    gemini_model: "gemini-2.0-flash",
    groq_api_key: "",
    groq_model: "llama-3.3-70b-versatile",
    vercel_api_key: "",
    vercel_model: "poolside/laguna-s-2.1-free",
    vercel_base_url: "https://ai-gateway.vercel.sh/v1",
  });

  // Populate LLM form when backend settings load
  useEffect(() => {
    if (settings.data?.AI) {
      const aiData = settings.data.AI as Record<string, unknown>;
      setLlmForm((prev) => ({
        ...prev,
        gemini_api_key: String(aiData.gemini_api_key ?? ""),
        gemini_model: String(aiData.gemini_model ?? "gemini-2.0-flash"),
        groq_api_key: String(aiData.groq_api_key ?? ""),
        groq_model: String(aiData.groq_model ?? "llama-3.3-70b-versatile"),
        vercel_api_key: String(aiData.vercel_api_key ?? ""),
        vercel_model: String(aiData.vercel_model ?? "poolside/laguna-s-2.1-free"),
        vercel_base_url: String(aiData.vercel_base_url ?? "https://ai-gateway.vercel.sh/v1"),
      }));
    }
  }, [settings.data]);

  const saveLlmMutation = useMutation({
    mutationFn: (values: Record<string, unknown>) => updateSettings("AI", values),
    onSuccess: () => {
      toast.success("LLM Provider API keys updated successfully!");
      void qc.invalidateQueries({ queryKey: ["settings"] });
    },
    onError: (err) => {
      toast.error(err instanceof ApiError ? err.message : "Failed to update LLM keys");
    },
  });

  const toggleShowKey = (field: string) => {
    setShowKeys((prev) => ({ ...prev, [field]: !prev[field] }));
  };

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

      {/* AI Specialist Models & Provider Keys Panel */}
      <Panel className="p-5">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="flex items-center gap-2 text-base font-semibold text-white">
              <Cpu className="h-5 w-5 text-cyan-400" /> AI Specialist Models &amp; Provider Keys
            </h3>
            <p className="mt-1 text-xs text-[var(--muted)]">
              Configure free AI provider API keys. Agents automatically load-balance across active
              keys and failover if any provider encounters rate limits.
            </p>
          </div>
          <Button
            size="sm"
            disabled={saveLlmMutation.isPending}
            onClick={() => saveLlmMutation.mutate(llmForm)}
            className="flex items-center gap-1 bg-cyan-600 hover:bg-cyan-500 text-black font-semibold"
          >
            <Save className="h-4 w-4" /> Save AI Keys
          </Button>
        </div>

        <div className="mt-4 grid gap-4 lg:grid-cols-3">
          {/* Provider 1: Google Gemini */}
          <div className="space-y-3 rounded-lg border border-[var(--border)] p-4 bg-[var(--card)]/50">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-white text-sm flex items-center gap-1">
                Google Gemini
              </span>
              <Badge tone={llmForm.gemini_api_key ? "live" : "paper"}>
                {llmForm.gemini_api_key ? "Active" : "Unset"}
              </Badge>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] font-medium">Model</label>
              <select
                value={llmForm.gemini_model}
                onChange={(e) => setLlmForm((p) => ({ ...p, gemini_model: e.target.value }))}
                className="mt-1 w-full rounded-md border border-[var(--border)] bg-black/40 px-3 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-cyan-400"
              >
                <option value="gemini-2.0-flash">gemini-2.0-flash (Recommended)</option>
                <option value="gemini-1.5-flash">gemini-1.5-flash</option>
                <option value="gemini-1.5-pro">gemini-1.5-pro</option>
              </select>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] font-medium">API Key</label>
              <div className="relative mt-1">
                <Input
                  type={showKeys.gemini ? "text" : "password"}
                  value={llmForm.gemini_api_key}
                  onChange={(e) => setLlmForm((p) => ({ ...p, gemini_api_key: e.target.value }))}
                  placeholder="AIzaSy..."
                  className="pr-8 text-xs font-mono"
                />
                <button
                  type="button"
                  onClick={() => toggleShowKey("gemini")}
                  className="absolute right-2 top-2 text-[var(--muted)] hover:text-white"
                >
                  {showKeys.gemini ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>
          </div>

          {/* Provider 2: Groq AI */}
          <div className="space-y-3 rounded-lg border border-[var(--border)] p-4 bg-[var(--card)]/50">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-white text-sm flex items-center gap-1">
                Groq AI
              </span>
              <Badge tone={llmForm.groq_api_key ? "live" : "paper"}>
                {llmForm.groq_api_key ? "Active" : "Unset"}
              </Badge>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] font-medium">Model</label>
              <select
                value={llmForm.groq_model}
                onChange={(e) => setLlmForm((p) => ({ ...p, groq_model: e.target.value }))}
                className="mt-1 w-full rounded-md border border-[var(--border)] bg-black/40 px-3 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-cyan-400"
              >
                <option value="llama-3.3-70b-versatile">llama-3.3-70b-versatile</option>
                <option value="mixtral-8x7b-32768">mixtral-8x7b-32768</option>
                <option value="llama-3.1-8b-instant">llama-3.1-8b-instant</option>
              </select>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] font-medium">API Key</label>
              <div className="relative mt-1">
                <Input
                  type={showKeys.groq ? "text" : "password"}
                  value={llmForm.groq_api_key}
                  onChange={(e) => setLlmForm((p) => ({ ...p, groq_api_key: e.target.value }))}
                  placeholder="gsk_..."
                  className="pr-8 text-xs font-mono"
                />
                <button
                  type="button"
                  onClick={() => toggleShowKey("groq")}
                  className="absolute right-2 top-2 text-[var(--muted)] hover:text-white"
                >
                  {showKeys.groq ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>
          </div>

          {/* Provider 3: Vercel AI Gateway */}
          <div className="space-y-3 rounded-lg border border-[var(--border)] p-4 bg-[var(--card)]/50">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-white text-sm flex items-center gap-1">
                Vercel AI Gateway
              </span>
              <Badge tone={llmForm.vercel_api_key ? "live" : "paper"}>
                {llmForm.vercel_api_key ? "Active" : "Unset"}
              </Badge>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] font-medium">Model</label>
              <select
                value={llmForm.vercel_model}
                onChange={(e) => setLlmForm((p) => ({ ...p, vercel_model: e.target.value }))}
                className="mt-1 w-full rounded-md border border-[var(--border)] bg-black/40 px-3 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-cyan-400"
              >
                <option value="poolside/laguna-s-2.1-free">poolside/laguna-s-2.1-free</option>
                <option value="openai/gpt-4o-mini">openai/gpt-4o-mini</option>
                <option value="anthropic/claude-3-5-sonnet">anthropic/claude-3-5-sonnet</option>
              </select>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] font-medium">API Key</label>
              <div className="relative mt-1">
                <Input
                  type={showKeys.vercel ? "text" : "password"}
                  value={llmForm.vercel_api_key}
                  onChange={(e) => setLlmForm((p) => ({ ...p, vercel_api_key: e.target.value }))}
                  placeholder="vck_..."
                  className="pr-8 text-xs font-mono"
                />
                <button
                  type="button"
                  onClick={() => toggleShowKey("vercel")}
                  className="absolute right-2 top-2 text-[var(--muted)] hover:text-white"
                >
                  {showKeys.vercel ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>
          </div>
        </div>
      </Panel>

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
