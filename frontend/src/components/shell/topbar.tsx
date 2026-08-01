"use client";

import { Bell, LogOut, Menu, Wifi, WifiOff } from "lucide-react";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatIst, isMarketHours } from "@/lib/time/ist";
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
  const fetchEngineStatus = useEngineStore((s) => s.fetchStatus);

  const [clock, setClock] = useState("--:--:--");
  const [marketOpen, setMarketOpen] = useState(false);

  useEffect(() => {
    if (isAuthenticated) {
      fetchEngineStatus();
      const id = setInterval(fetchEngineStatus, 60_000);
      return () => clearInterval(id);
    }
  }, [isAuthenticated, fetchEngineStatus]);

  useEffect(() => {
    const tick = () => {
      setClock(formatIst(new Date(), "HH:mm:ss"));
      setMarketOpen(isMarketHours());
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <header className="flex h-14 items-center justify-between border-b border-[var(--border)] bg-[var(--panel)]/70 px-4 backdrop-blur-xl">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={toggleSidebar} aria-label="Toggle sidebar">
          <Menu className="h-4 w-4" />
        </Button>
        <Badge tone={isStarted ? "profit" : "default"}>
          {isStarted ? "Trading active" : "Trading stopped"}
        </Badge>
        <Badge tone={marketOpen ? "profit" : "default"}>
          {marketOpen ? "Market open" : "Market closed"}
        </Badge>
        <Badge tone={tradingMode === "LIVE" ? "live" : "paper"}>{tradingMode}</Badge>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden items-center gap-2 text-xs text-[var(--muted)] sm:flex">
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
          <span className="tabular-nums text-white/80">{clock} IST</span>
        </div>

        <Link href="/notifications" className="relative" aria-label="Notifications">
          <Button variant="ghost" size="icon">
            <Bell className="h-4 w-4" />
          </Button>
          {unread > 0 && (
            <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
              {unread > 9 ? "9+" : unread}
            </span>
          )}
        </Link>

        <span className="hidden text-xs text-white/70 md:inline">
          {user?.email ?? user?.username ?? "Operator"}
        </span>

        <Button
          variant="ghost"
          size="icon"
          aria-label="Log out"
          title="Log out"
          onClick={() => {
            logout();
            router.replace("/login");
          }}
        >
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}
