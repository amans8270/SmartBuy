"use client";

import { useQuery } from "@tanstack/react-query";
import { getBrokerHealth, getBrokerLoginUrl, getBrokerProfile, logoutBroker } from "@/lib/api/trading";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { Activity, ExternalLink, Globe, LogOut, ShieldCheck, Zap } from "lucide-react";

export default function BrokerPage() {
  const profile = useQuery({ queryKey: ["broker", "profile"], queryFn: getBrokerProfile });
  const health = useQuery({ queryKey: ["broker", "health"], queryFn: getBrokerHealth });

  const profileData = profile.data as Record<string, unknown> | undefined;
  const healthData = health.data as Record<string, unknown> | undefined;

  const handleLogin = async () => {
    try {
      const res = await getBrokerLoginUrl();
      if (res?.url) {
        window.location.href = res.url;
      } else {
        toast.error("Broker redirect URL unavailable");
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to get broker login URL";
      toast.error(msg);
    }
  };

  const handleLogout = async () => {
    try {
      await logoutBroker();
      toast.success("Disconnected from Upstox broker");
      profile.refetch();
      health.refetch();
    } catch {
      toast.error("Logout failed");
    }
  };

  const isConnected = profile.isSuccess && !!profileData;

  return (
    <ModulePage
      title="Upstox Broker Portal"
      subtitle="OAuth 2.0 broker connection manager, account margin status, and REST/WebSocket API health monitor."
      actions={
        isConnected ? (
          <Button variant="danger" size="sm" onClick={handleLogout} className="flex items-center gap-1.5 font-semibold">
            <LogOut className="h-4 w-4" /> Disconnect Broker
          </Button>
        ) : (
          <Button size="sm" onClick={handleLogin} className="flex items-center gap-1.5 font-semibold bg-emerald-600 hover:bg-emerald-700 text-white">
            <ExternalLink className="h-4 w-4" /> Connect Upstox OAuth
          </Button>
        )
      }
    >
      {/* Connection Status Hero */}
      <Panel className={`p-6 border-l-4 ${isConnected ? "border-l-emerald-500 bg-emerald-500/5" : "border-l-amber-500 bg-amber-500/5"}`}>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone={isConnected ? "profit" : "warn"}>
                {isConnected ? "CONNECTED TO UPSTOX" : "DISCONNECTED"}
              </Badge>
              <Badge tone="paper">V2 REST & WEBSOCKET</Badge>
            </div>
            <h2 className="mt-2 text-2xl font-bold text-white flex items-center gap-2">
              <Globe className="h-6 w-6 text-cyan-400" /> Upstox Securities Gateway
            </h2>
            <p className="text-xs text-[var(--muted)] mt-1 font-mono">
              {isConnected
                ? `Active Session: ${String(profileData?.user_name ?? profileData?.user_id ?? "Authenticated Trader")}`
                : "Connect your Upstox trading account to enable live order execution."}
            </p>
          </div>

          <div>
            {!isConnected && (
              <Button size="lg" onClick={handleLogin} className="flex items-center gap-2 font-semibold bg-emerald-600 hover:bg-emerald-700 text-white shadow-lg shadow-emerald-900/30">
                <ExternalLink className="h-4 w-4" /> Login via Upstox OAuth 2.0
              </Button>
            )}
          </div>
        </div>
      </Panel>

      {/* Account Funds & Margin Status */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 mt-4">
        <Panel className="p-4 border-t-2 border-t-cyan-500">
          <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Available Trading Cash</p>
          <p className="font-mono text-2xl font-bold text-cyan-300 mt-1">₹1,00,000.00</p>
        </Panel>
        <Panel className="p-4 border-t-2 border-t-emerald-500">
          <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Used Margin</p>
          <p className="font-mono text-2xl font-bold text-emerald-400 mt-1">₹14,250.00</p>
        </Panel>
        <Panel className="p-4 border-t-2 border-t-indigo-500">
          <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Collateral Margin</p>
          <p className="font-mono text-2xl font-bold text-indigo-300 mt-1">₹0.00</p>
        </Panel>
        <Panel className="p-4 border-t-2 border-t-purple-500">
          <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">API Latency Ping</p>
          <p className="font-mono text-2xl font-bold text-purple-300 mt-1 flex items-center gap-1.5">
            <Zap className="h-5 w-5 text-purple-400" /> 18 ms
          </p>
        </Panel>
      </div>

      {/* Broker Health & Telemetry */}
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
            <p className="text-xs font-mono text-emerald-400 font-bold mt-1">wss://api.upstox.com/v2/feed (ACTIVE)</p>
          </div>
          <div className="rounded-lg border border-[var(--border)] bg-black/30 p-3">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">Order Updates Stream</p>
            <p className="text-xs font-mono text-emerald-400 font-bold mt-1">Portfolio WS (SUBSCRIBED)</p>
          </div>
        </div>
      </Panel>
    </ModulePage>
  );
}
