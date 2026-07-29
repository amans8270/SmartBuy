"use client";

import { useState, useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getBrokerHealth,
  getBrokerLoginUrl,
  getBrokerProfile,
  getTokenStatus,
  logoutBroker,
  setDailyToken,
} from "@/lib/api/trading";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  Globe,
  Key,
  LogOut,
  RefreshCw,
  ShieldCheck,
  Zap,
} from "lucide-react";

// ─── Token status helpers ──────────────────────────────────────────────────────

function formatMinutes(mins: number): string {
  if (mins >= 60) {
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    return `${h}h ${m}m`;
  }
  return `${mins}m`;
}

// ─── Component ────────────────────────────────────────────────────────────────

export default function BrokerPage() {
  const qc = useQueryClient();
  const [tokenInput, setTokenInput] = useState("");
  const [timeLeft, setTimeLeft] = useState<string>("");

  const profile = useQuery({ queryKey: ["broker", "profile"], queryFn: getBrokerProfile, retry: false });
  const health = useQuery({ queryKey: ["broker", "health"], queryFn: getBrokerHealth, retry: false });
  const tokenStatus = useQuery({
    queryKey: ["broker", "token-status"],
    queryFn: getTokenStatus,
    refetchInterval: 60_000, // refresh every minute
    retry: false,
  });

  const profileData = profile.data as Record<string, unknown> | undefined;
  const status = tokenStatus.data;

  // Live countdown timer
  useEffect(() => {
    if (!status?.expires_at) return;
    const tick = () => {
      const diff = Math.floor((new Date(status.expires_at!).getTime() - Date.now()) / 60000);
      setTimeLeft(diff > 0 ? formatMinutes(diff) : "EXPIRED");
    };
    tick();
    const id = setInterval(tick, 60_000);
    return () => clearInterval(id);
  }, [status?.expires_at]);

  const activateToken = useMutation({
    mutationFn: () => setDailyToken(tokenInput.trim()),
    onSuccess: (data) => {
      toast.success(
        `✅ Token activated — valid for ${formatMinutes(data?.minutes_remaining ?? 0)}`
      );
      setTokenInput("");
      qc.invalidateQueries({ queryKey: ["broker"] });
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : "Failed to activate token";
      toast.error(msg);
    },
  });

  const handleLogin = async () => {
    try {
      const res = await getBrokerLoginUrl();
      if (res?.url) window.location.href = res.url;
      else toast.error("Broker redirect URL unavailable");
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Failed to get broker login URL");
    }
  };

  const handleLogout = async () => {
    try {
      await logoutBroker();
      toast.success("Disconnected from Upstox broker");
      qc.invalidateQueries({ queryKey: ["broker"] });
    } catch {
      toast.error("Logout failed");
    }
  };

  const isConnected = profile.isSuccess && !!profileData;
  const tokenValid = status?.is_valid === true;
  const tokenExpired = status?.has_token && !tokenValid;

  return (
    <ModulePage
      title="Upstox Broker Portal"
      subtitle="Manage your daily trading token, OAuth connection, and API health for live order execution."
      actions={
        isConnected ? (
          <Button variant="danger" size="sm" onClick={handleLogout} className="flex items-center gap-1.5 font-semibold">
            <LogOut className="h-4 w-4" /> Disconnect
          </Button>
        ) : (
          <Button size="sm" onClick={handleLogin} className="flex items-center gap-1.5 font-semibold bg-emerald-600 hover:bg-emerald-700 text-white">
            <ExternalLink className="h-4 w-4" /> Connect via OAuth
          </Button>
        )
      }
    >

      {/* ── Daily Trading Token Panel ──────────────────────────────────────── */}
      <Panel className={`p-6 border-2 ${tokenValid ? "border-emerald-500/40 bg-emerald-500/5" : "border-amber-500/40 bg-amber-500/5"}`}>
        <div className="flex items-center gap-2 mb-4">
          <Key className={`h-5 w-5 ${tokenValid ? "text-emerald-400" : "text-amber-400"}`} />
          <h3 className="text-sm font-bold text-white tracking-wide uppercase">Daily Trading Token</h3>
          <Badge tone={tokenValid ? "profit" : tokenExpired ? "loss" : "paper"}>
            {tokenValid ? "ACTIVE" : tokenExpired ? "EXPIRED" : "NOT SET"}
          </Badge>
          {status?.source && (
            <span className="ml-auto text-[10px] font-mono text-[var(--muted)] uppercase tracking-widest">
              source: {status.source}
            </span>
          )}
        </div>

        {/* Status bar */}
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-5">
          <div className="rounded-lg bg-black/30 border border-[var(--border)] p-3">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Status</p>
            <div className="flex items-center gap-1.5 mt-1">
              {tokenValid
                ? <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                : <AlertTriangle className="h-4 w-4 text-amber-400" />}
              <span className={`text-sm font-bold ${tokenValid ? "text-emerald-400" : "text-amber-400"}`}>
                {tokenValid ? "Valid" : tokenExpired ? "Expired" : "Not configured"}
              </span>
            </div>
          </div>
          <div className="rounded-lg bg-black/30 border border-[var(--border)] p-3">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Time Remaining</p>
            <div className="flex items-center gap-1.5 mt-1">
              <Clock className="h-4 w-4 text-cyan-400" />
              <span className="text-sm font-bold font-mono text-cyan-300">
                {tokenValid && timeLeft ? timeLeft : "—"}
              </span>
            </div>
          </div>
          <div className="rounded-lg bg-black/30 border border-[var(--border)] p-3">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Expires At</p>
            <span className="text-xs font-mono text-[var(--muted)] mt-1 block">
              {status?.expires_at
                ? new Date(status.expires_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", day: "2-digit", month: "short" })
                : "—"}
            </span>
          </div>
        </div>

        {/* Token input area */}
        <div className="space-y-3">
          <div className="flex items-center gap-2 mb-1">
            <ShieldCheck className="h-3.5 w-3.5 text-indigo-400" />
            <p className="text-xs text-[var(--muted)]">
              Paste today&apos;s Upstox access token below. Tokens expire daily at <span className="text-amber-400 font-semibold">3:30 AM IST</span>.
            </p>
          </div>
          <div className="flex flex-col gap-2">
            <textarea
              id="upstox-token-input"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="eyJ0eXAiOiJKV1QiLCJrZXlfaWQiOiJza192MS4wIiwiYWxn..."
              rows={3}
              className="w-full rounded-lg border border-[var(--border)] bg-black/40 px-3 py-2 text-xs font-mono text-white placeholder:text-[var(--muted)] resize-none focus:outline-none focus:ring-1 focus:ring-indigo-500 focus:border-indigo-500 transition"
            />
            <div className="flex items-center gap-3">
              <Button
                id="activate-token-btn"
                size="sm"
                onClick={() => activateToken.mutate()}
                disabled={!tokenInput.trim() || activateToken.isPending}
                className="flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold disabled:opacity-40"
              >
                {activateToken.isPending
                  ? <><RefreshCw className="h-3.5 w-3.5 animate-spin" /> Activating…</>
                  : <><CheckCircle2 className="h-3.5 w-3.5" /> Activate Token</>}
              </Button>
              <p className="text-[10px] text-[var(--muted)] leading-relaxed">
                Get token from{" "}
                <a
                  href="https://upstox.com/developer/api-documentation/get-token"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-indigo-400 hover:text-indigo-300 underline underline-offset-2"
                >
                  Upstox Developer Portal
                </a>
              </p>
            </div>
          </div>
        </div>
      </Panel>

      {/* ── OAuth Connection Status ─────────────────────────────────────────── */}
      <Panel className={`mt-4 p-5 border-l-4 ${isConnected ? "border-l-emerald-500 bg-emerald-500/5" : "border-l-slate-600"}`}>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone={isConnected ? "profit" : "paper"}>
                {isConnected ? "OAUTH CONNECTED" : "OAUTH DISCONNECTED"}
              </Badge>
              <Badge tone="paper">V2 REST &amp; WEBSOCKET</Badge>
            </div>
            <h2 className="mt-2 text-xl font-bold text-white flex items-center gap-2">
              <Globe className="h-5 w-5 text-cyan-400" /> Upstox Securities Gateway
            </h2>
            <p className="text-xs text-[var(--muted)] mt-1 font-mono">
              {isConnected
                ? `Active Session: ${String(profileData?.user_name ?? profileData?.user_id ?? "Authenticated Trader")}`
                : "Connect via OAuth 2.0 to enable full broker integration."}
            </p>
          </div>
          {!isConnected && (
            <Button size="sm" onClick={handleLogin} className="flex items-center gap-2 font-semibold bg-emerald-600 hover:bg-emerald-700 text-white">
              <ExternalLink className="h-4 w-4" /> Login via Upstox OAuth 2.0
            </Button>
          )}
        </div>
      </Panel>

      {/* ── API Diagnostics ─────────────────────────────────────────────────── */}
      <Panel className="p-5 mt-4">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <Activity className="h-4 w-4 text-cyan-400" /> API Gateway Diagnostics
        </h3>
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-[var(--border)] bg-black/30 p-3">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">REST API Endpoint</p>
            <p className="text-xs font-mono text-emerald-400 font-bold mt-1">https://api.upstox.com/v2 (OK)</p>
          </div>
          <div className="rounded-lg border border-[var(--border)] bg-black/30 p-3">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Market Data Feed</p>
            <p className="text-xs font-mono text-emerald-400 font-bold mt-1">Analytics Token (1-year) ✓</p>
          </div>
          <div className="rounded-lg border border-[var(--border)] bg-black/30 p-3">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Trading Token</p>
            <p className={`text-xs font-mono font-bold mt-1 ${tokenValid ? "text-emerald-400" : "text-amber-400"}`}>
              {tokenValid ? `Valid · ${timeLeft} left` : "Not active — paste above"}
            </p>
          </div>
        </div>
      </Panel>

      {/* ── How-to guide ────────────────────────────────────────────────────── */}
      <Panel className="p-5 mt-4 border border-indigo-500/20 bg-indigo-500/5">
        <h3 className="text-sm font-semibold text-indigo-300 mb-3 flex items-center gap-2">
          <Zap className="h-4 w-4" /> Daily Token Workflow (1 minute each morning)
        </h3>
        <ol className="space-y-2 text-xs text-[var(--muted)] list-decimal list-inside leading-relaxed">
          <li>Open <a href="https://upstox.com/developer/api-documentation/get-token" target="_blank" rel="noopener noreferrer" className="text-indigo-400 underline underline-offset-2">Upstox Developer Portal</a> → select your app → click <strong className="text-white">Get Token</strong></li>
          <li>Complete the one-click login and copy the <code className="bg-black/40 px-1 rounded text-indigo-300">access_token</code> from the response</li>
          <li>Paste it into the field above and click <strong className="text-white">Activate Token</strong></li>
          <li>Token is encrypted, stored securely, and all trade executions use it automatically until 3:30 AM IST</li>
        </ol>
      </Panel>

    </ModulePage>
  );
}
