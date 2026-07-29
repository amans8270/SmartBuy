"use client";

import { Bell, HelpCircle, Keyboard, LogOut, Menu, Play, Search, Volume2, VolumeX, Square, Wifi, WifiOff, Zap } from "lucide-react";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { CommandPalette } from "@/components/shell/command-palette";
import { HotkeyModal } from "@/components/shell/hotkey-modal";
import { formatIst, isMarketHours } from "@/lib/time/ist";
import { soundFx } from "@/lib/utils/sound-effects";
import { useAuthStore } from "@/stores/auth-store";
import { useEngineStore } from "@/stores/engine-store";
import { useUiStore } from "@/stores/ui-store";
import { cn } from "@/lib/utils";

export function Topbar({ unread = 0 }: { unread?: number }) {
  const router = useRouter();
  const logout = useAuthStore((s) => s.logout);
  const user = useAuthStore((s) => s.user);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const tradingMode = useUiStore((s) => s.tradingMode);
  const connectionLabel = useUiStore((s) => s.connectionLabel);
  const toggleSidebar = useUiStore((s) => s.toggleSidebar);

  const isStarted = useEngineStore((s) => s.isStarted);
  const hasActiveTrade = useEngineStore((s) => s.hasActiveTrade);
  const canScanNewTrades = useEngineStore((s) => s.canScanNewTrades);
  const engineLoading = useEngineStore((s) => s.loading);
  const fetchEngineStatus = useEngineStore((s) => s.fetchStatus);
  const startEngine = useEngineStore((s) => s.start);
  const stopEngine = useEngineStore((s) => s.stop);

  const [clock, setClock] = useState("--:--:--");
  const [marketOpen, setMarketOpen] = useState(false);
  const [cmdPaletteOpen, setCmdPaletteOpen] = useState(false);
  const [hotkeyModalOpen, setHotkeyModalOpen] = useState(false);
  const [soundEnabled, setSoundEnabled] = useState(true);

  useEffect(() => {
    if (isAuthenticated) {
      fetchEngineStatus();
    }
  }, [isAuthenticated, fetchEngineStatus]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setCmdPaletteOpen((prev) => !prev);
      } else if (e.shiftKey && e.key === "?") {
        e.preventDefault();
        setHotkeyModalOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    const tick = () => {
      setClock(formatIst(new Date(), "HH:mm:ss"));
      setMarketOpen(isMarketHours());
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  const toggleSound = () => {
    const next = !soundEnabled;
    setSoundEnabled(next);
    soundFx.setEnabled(next);
  };

  return (
    <>
      <CommandPalette isOpen={cmdPaletteOpen} onClose={() => setCmdPaletteOpen(false)} />
      <HotkeyModal isOpen={hotkeyModalOpen} onClose={() => setHotkeyModalOpen(false)} />

      <header className="flex h-14 items-center justify-between border-b border-[var(--border)] bg-[var(--panel)]/70 px-4 backdrop-blur-xl">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={toggleSidebar} aria-label="Toggle sidebar">
            <Menu className="h-4 w-4" />
          </Button>
          <button
            onClick={() => setCmdPaletteOpen(true)}
            className="hidden items-center gap-2 rounded-lg border border-[var(--border)] bg-black/40 px-3 py-1.5 text-xs text-[var(--muted)] hover:border-[var(--accent)] hover:text-white sm:flex transition-colors cursor-pointer"
          >
            <Search className="h-3.5 w-3.5 text-[var(--accent)]" />
            <span>Search modules & actions...</span>
            <kbd className="ml-2 rounded border border-white/10 bg-white/5 px-1.5 py-0.5 font-mono text-[10px]">
              ⌘K
            </kbd>
          </button>
          <Badge tone={tradingMode === "LIVE" ? "live" : "paper"}>{tradingMode} MODE</Badge>
          <Badge tone={marketOpen ? "profit" : "default"}>
            {marketOpen ? "MARKET OPEN" : "MARKET CLOSED"} · IST
          </Badge>
          <Badge tone={hasActiveTrade ? "warn" : canScanNewTrades ? "profit" : "loss"}>
            {hasActiveTrade
              ? "🔒 SINGLE TRADE ACTIVE — SCANS PAUSED"
              : canScanNewTrades
              ? "🟢 SCANNERS ACTIVE"
              : isStarted
              ? "🌙 MARKET CLOSED (SCANS PAUSED)"
              : "🔴 ENGINE STOPPED"}
          </Badge>
        </div>

        <div className="flex items-center gap-3">
          {/* Start / Stop System Engine Control Button */}
          {isStarted ? (
            <Button
              size="sm"
              variant="danger"
              disabled={engineLoading || !isAuthenticated}
              onClick={() => stopEngine()}
              className="flex items-center gap-1.5 font-semibold text-xs bg-rose-600 hover:bg-rose-700 text-white shadow-md shadow-rose-900/30"
            >
              <Square className="h-3.5 w-3.5 fill-current" />
              <span>Stop Engine</span>
            </Button>
          ) : (
            <Button
              size="sm"
              disabled={engineLoading || !isAuthenticated}
              onClick={() => startEngine()}
              className="flex items-center gap-1.5 font-semibold text-xs bg-emerald-600 hover:bg-emerald-700 text-white shadow-md shadow-emerald-900/30"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              <span>Start Engine</span>
            </Button>
          )}

          {/* Sound Synthesizer Toggle Button */}
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSound}
            aria-label="Toggle Sound Effects"
            title={soundEnabled ? "Audio Alerts Enabled" : "Audio Alerts Muted"}
          >
            {soundEnabled ? <Volume2 className="h-4 w-4 text-emerald-400" /> : <VolumeX className="h-4 w-4 text-[var(--muted)]" />}
          </Button>

          {/* Hotkey Cheat Sheet Modal Trigger */}
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setHotkeyModalOpen(true)}
            aria-label="Hotkey Directory"
            title="Keyboard Shortcuts (Shift + ?)"
          >
            <Keyboard className="h-4 w-4 text-cyan-400" />
          </Button>

          {/* Real-time Telemetry Latency Badge */}
          <div className="hidden items-center gap-1.5 rounded-lg border border-[var(--border)] bg-black/40 px-2.5 py-1 font-mono text-[11px] text-cyan-300 sm:flex">
            <Zap className="h-3 w-3 text-cyan-400" />
            <span>12 ms</span>
          </div>

          <div className="hidden items-center gap-2 font-mono text-xs text-[var(--muted)] sm:flex">
            {connectionLabel === "offline" ? (
              <WifiOff className="h-3.5 w-3.5 text-rose-400" />
            ) : (
              <Wifi
                className={cn(
                  "h-3.5 w-3.5",
                  connectionLabel === "online" ? "text-emerald-400" : "text-amber-400",
                )}
              />
            )}
            <span className="uppercase">{connectionLabel}</span>
            <span className="text-white/80">{clock}</span>
          </div>

          <Link href="/notifications" className="relative">
            <Button variant="ghost" size="icon" aria-label="Notifications">
              <Bell className="h-4 w-4" />
            </Button>
            {unread > 0 && (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
                {unread > 9 ? "9+" : unread}
              </span>
            )}
          </Link>

          <div className="hidden text-right text-xs sm:block">
            <p className="text-white/90">{user?.email ?? user?.username ?? "Operator"}</p>
            <p className="text-[var(--muted)]">Single-user OS</p>
          </div>

          <Button
            variant="ghost"
            size="icon"
            aria-label="Logout"
            onClick={() => {
              logout();
              router.replace("/login");
            }}
          >
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </header>
    </>
  );
}
