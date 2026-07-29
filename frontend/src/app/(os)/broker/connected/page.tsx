"use client";

import Link from "next/link";
import { Suspense, useEffect, useMemo } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, XCircle, Loader2, Link2 } from "lucide-react";
import { toast } from "sonner";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { getBrokerHealth, getBrokerLoginUrl, getBrokerProfile } from "@/lib/api/trading";
import { ApiError } from "@/lib/api/client";

function BrokerConnectedContent() {
  const params = useSearchParams();
  const status = (params.get("status") || "").toLowerCase();
  const detail = params.get("detail") || "";
  const broker = params.get("broker") || "upstox";
  const ok = status === "success" || status === "ok" || status === "connected";
  const failed = status === "error" || status === "failed" || status === "fail";

  const profile = useQuery({
    queryKey: ["broker", "profile"],
    queryFn: getBrokerProfile,
    enabled: ok,
    retry: 1,
  });

  const health = useQuery({
    queryKey: ["broker", "health"],
    queryFn: getBrokerHealth,
    enabled: ok,
    retry: 1,
  });

  useEffect(() => {
    if (ok) toast.success("Broker connected");
    if (failed) toast.error(detail || "Broker connection failed");
  }, [ok, failed, detail]);

  const title = useMemo(() => {
    if (ok) return "Broker connected";
    if (failed) return "Broker connection failed";
    return "Broker OAuth";
  }, [ok, failed]);

  const reconnect = async () => {
    try {
      const res = await getBrokerLoginUrl();
      if (!res?.url) throw new Error("No authorization URL returned");
      window.location.href = res.url;
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Could not start broker login";
      toast.error(msg);
    }
  };

  return (
    <ModulePage
      title={title}
      subtitle={`OAuth return from ${broker}. Backend exchanged the authorization code and redirected here.`}
      actions={
        <div className="flex flex-wrap gap-2">
          <Link
            href="/settings"
            className="inline-flex h-10 items-center rounded-md border border-[var(--border)] bg-[var(--panel-2)] px-4 text-sm hover:border-[var(--accent)]"
          >
            Settings
          </Link>
          <Link
            href="/dashboard"
            className="inline-flex h-10 items-center rounded-md border border-[var(--border)] bg-[var(--panel-2)] px-4 text-sm hover:border-[var(--accent)]"
          >
            Command
          </Link>
        </div>
      }
    >
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel className="p-5">
          <div className="flex items-start gap-3">
            {ok ? (
              <CheckCircle2 className="mt-0.5 h-6 w-6 text-emerald-400" />
            ) : failed ? (
              <XCircle className="mt-0.5 h-6 w-6 text-rose-400" />
            ) : (
              <Link2 className="mt-0.5 h-6 w-6 text-cyan-400" />
            )}
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={ok ? "paper" : failed ? "loss" : "default"}>
                  {status || "unknown"}
                </Badge>
                <Badge>{broker}</Badge>
              </div>
              {detail ? (
                <p className="font-mono text-xs text-[var(--muted)] break-all">{detail}</p>
              ) : (
                <p className="text-sm text-[var(--muted)]">
                  {ok
                    ? "Tokens were stored encrypted on the backend. You can trade once mode is PAPER/LIVE."
                    : failed
                      ? "Start the flow again from Settings → Connect broker. State expires after 10 minutes."
                      : "Open this page after Upstox redirects, or start Connect broker from Settings."}
                </p>
              )}
              <div className="flex flex-wrap gap-2 pt-2">
                {(failed || !ok) && (
                  <Button onClick={() => void reconnect()}>
                    <Link2 className="mr-2 h-4 w-4" />
                    Connect broker
                  </Button>
                )}
                {ok && (
                  <Button variant="secondary" onClick={() => void profile.refetch()}>
                    Refresh profile
                  </Button>
                )}
              </div>
            </div>
          </div>
        </Panel>

        <Panel className="p-5">
          <h3 className="text-sm font-semibold">Session check</h3>
          {!ok ? (
            <p className="mt-3 text-sm text-[var(--muted)]">
              Profile is loaded only after a successful OAuth callback.
            </p>
          ) : profile.isLoading || health.isLoading ? (
            <div className="mt-6 flex items-center gap-2 text-sm text-[var(--muted)]">
              <Loader2 className="h-4 w-4 animate-spin" />
              Checking broker session…
            </div>
          ) : profile.isError ? (
            <p className="mt-3 text-sm text-rose-300">
              {profile.error instanceof ApiError
                ? profile.error.message
                : "Could not load broker profile. Token may still be warming up — retry."}
            </p>
          ) : (
            <pre className="mt-3 max-h-80 overflow-auto font-mono text-xs text-[var(--muted)]">
              {JSON.stringify(
                {
                  profile: profile.data ?? null,
                  health: health.data ?? null,
                },
                null,
                2,
              )}
            </pre>
          )}
        </Panel>
      </div>
    </ModulePage>
  );
}

export default function BrokerConnectedPage() {
  return (
    <Suspense
      fallback={
        <ModulePage title="Broker OAuth" subtitle="Loading redirect result…">
          <Panel className="flex items-center gap-2 p-6 text-sm text-[var(--muted)]">
            <Loader2 className="h-4 w-4 animate-spin" />
            Reading OAuth status…
          </Panel>
        </ModulePage>
      }
    >
      <BrokerConnectedContent />
    </Suspense>
  );
}
