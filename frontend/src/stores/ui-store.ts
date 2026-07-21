"use client";

import { create } from "zustand";
import { config } from "@/lib/config";

export type TradingMode = "PAPER" | "LIVE";

type UiState = {
  sidebarCollapsed: boolean;
  tradingMode: TradingMode;
  liveUnlocked: boolean;
  connectionLabel: "online" | "degraded" | "offline";
  portalActive: boolean;
  setSidebarCollapsed: (v: boolean) => void;
  toggleSidebar: () => void;
  setTradingMode: (m: TradingMode) => void;
  unlockLive: () => void;
  lockLive: () => void;
  setConnectionLabel: (v: UiState["connectionLabel"]) => void;
  setPortalActive: (v: boolean) => void;
};

export const useUiStore = create<UiState>((set) => ({
  sidebarCollapsed: false,
  tradingMode: "PAPER",
  liveUnlocked: false,
  connectionLabel: "online",
  portalActive: false,
  setSidebarCollapsed: (v) => set({ sidebarCollapsed: v }),
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  setTradingMode: (m) => {
    if (m === "LIVE" && !config.enableLive) return;
    set({ tradingMode: m });
  },
  unlockLive: () => {
    if (!config.enableLive) return;
    set({ liveUnlocked: true, tradingMode: "LIVE" });
  },
  lockLive: () => set({ liveUnlocked: false, tradingMode: "PAPER" }),
  setConnectionLabel: (v) => set({ connectionLabel: v }),
  setPortalActive: (v) => set({ portalActive: v }),
}));
