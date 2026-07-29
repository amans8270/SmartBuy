"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { getBrokerLoginUrl, getSettings, logoutBroker } from "@/lib/api/trading";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { config } from "@/lib/config";
import { useUiStore } from "@/stores/ui-store";
import { ApiError } from "@/lib/api/client";
import Link from "next/link";

export default function SettingsPage() {
  const qc = useQueryClient();
  const settings = useQuery({ queryKey: ["settings"], queryFn: getSettings });
  const tradingMode = useUiStore((s) => s.tradingMode);
  const liveUnlocked = useUiStore((s) => s.liveUnlocked);
  const unlockLive = useUiStore((s) => s.unlockLive);
  const lockLive = useUiStore((s) => s.lockLive);
  const [confirm, setConfirm] = useState("");
  const [brokerBusy, setBrokerBusy] = useState(false);

  const connectBroker = async () => {
    setBrokerBusy(true);
    try {
      const res = await getBrokerLoginUrl();
      if (!res?.url) throw new Error("No authorization URL returned");
      window.location.href = res.url;
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Broker login failed";
      toast.error(msg);
      setBrokerBusy(false);
    }
  };

  const disconnectBroker = async () => {
    setBrokerBusy(true);
    try {
      await logoutBroker();
      toast.success("Broker session cleared");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Logout failed";
      toast.error(msg);
    } finally {
      setBrokerBusy(false);
    }
  };

  return (
    <ModulePage
      title="Settings"
      subtitle="Risk, broker mode, and operator preferences. Live stays locked by default."
    >
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel className="p-5">
          <h3 className="text-sm font-semibold">Broker (Upstox)</h3>
          <p className="mt-2 text-sm text-[var(--muted)]">
            Starts OAuth with a signed state. After Upstox login you land on{" "}
            <Link className="text-cyan-300 underline" href="/broker/connected">
              /broker/connected
            </Link>
            .
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Button disabled={brokerBusy} onClick={() => void connectBroker()}>
              Connect broker
            </Button>
            <Button
              variant="secondary"
              disabled={brokerBusy}
              onClick={() => void disconnectBroker()}
            >
              Disconnect
            </Button>
          </div>
        </Panel>

        <Panel className="p-5">
          <h3 className="text-sm font-semibold">Trading mode</h3>
          <div className="mt-3 flex items-center gap-2">
            <Badge tone={tradingMode === "LIVE" ? "live" : "paper"}>{tradingMode}</Badge>
            <span className="text-xs text-[var(--muted)]">
              Backend flag NEXT_PUBLIC_ENABLE_LIVE={String(config.enableLive)}
            </span>
          </div>
          {config.enableLive ? (
            <div className="mt-4 space-y-3">
              {!liveUnlocked ? (
                <>
                  <p className="text-sm text-[var(--muted)]">
                    Type <span className="font-mono text-rose-300">LIVE</span> to unlock live
                    controls. Real capital risk applies.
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
                      toast.warning("Live mode unlocked in UI — ensure broker_mode is LIVE");
                      setConfirm("");
                    }}
                  >
                    Unlock Live
                  </Button>
                </>
              ) : (
                <Button variant="secondary" onClick={() => lockLive()}>
                  Return to Paper
                </Button>
              )}
            </div>
          ) : (
            <p className="mt-3 text-sm text-[var(--muted)]">
              Live UI is disabled for this build. Paper trading only.
            </p>
          )}
        </Panel>

        <Panel className="p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold">Backend settings</h3>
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
      </div>
    </ModulePage>
  );
}
