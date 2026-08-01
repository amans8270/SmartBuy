"use client";

import { create } from "zustand";
import {
  getEngineStatus,
  getMarketClosedInfo,
  startEngine,
  stopEngine,
  type MarketClosedInfo,
} from "@/lib/api/trading";
import type { EngineStatus } from "@/lib/api/types";

type EngineState = {
  isStarted: boolean;
  engineState: string;
  isMarketHours: boolean;
  hasActiveTrade: boolean;
  canScanNewTrades: boolean;
  activeSymbol: string | null;
  startedBy: string | null;
  startedAt: string | null;
  loading: boolean;
  error: string | null;
  /** Set when start is rejected because the market is closed. */
  marketClosed: MarketClosedInfo | null;
  fetchStatus: () => Promise<EngineStatus | null>;
  start: () => Promise<boolean>;
  stop: () => Promise<boolean>;
  toggle: () => Promise<boolean>;
  clearMarketClosed: () => void;
};

export const useEngineStore = create<EngineState>((set, get) => ({
  isStarted: false,
  engineState: "STOPPED",
  isMarketHours: false,
  hasActiveTrade: false,
  canScanNewTrades: false,
  activeSymbol: null,
  startedBy: null,
  startedAt: null,
  loading: false,
  error: null,
  marketClosed: null,

  fetchStatus: async () => {
    try {
      const res = await getEngineStatus();
      set({
        isStarted: res.is_started,
        engineState: res.engine_state,
        isMarketHours: res.is_market_hours ?? false,
        hasActiveTrade: res.has_active_trade ?? false,
        canScanNewTrades: res.can_scan_new_trades ?? false,
        activeSymbol: res.active_symbol ?? null,
        startedBy: res.started_by ?? null,
        startedAt: res.started_at ?? null,
        error: null,
      });
      return res;
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to fetch engine status";
      set({ error: msg });
      return null;
    }
  },

  start: async () => {
    set({ loading: true, error: null, marketClosed: null });
    try {
      const res = await startEngine();
      set({
        isStarted: res.is_started,
        engineState: res.engine_state,
        isMarketHours: res.is_market_hours ?? false,
        hasActiveTrade: res.has_active_trade ?? false,
        canScanNewTrades: res.can_scan_new_trades ?? false,
        activeSymbol: res.active_symbol ?? null,
        startedBy: res.started_by ?? null,
        startedAt: res.started_at ?? null,
        loading: false,
      });
      return true;
    } catch (err: unknown) {
      const closed = getMarketClosedInfo(err);
      const msg = closed
        ? closed.message
        : err instanceof Error
          ? err.message
          : "Failed to start engine";
      set({ loading: false, error: msg, marketClosed: closed });
      return false;
    }
  },

  stop: async () => {
    set({ loading: true, error: null, marketClosed: null });
    try {
      const res = await stopEngine();
      set({
        isStarted: res.is_started,
        engineState: res.engine_state,
        isMarketHours: res.is_market_hours ?? false,
        hasActiveTrade: res.has_active_trade ?? false,
        canScanNewTrades: res.can_scan_new_trades ?? false,
        activeSymbol: res.active_symbol ?? null,
        startedBy: res.started_by ?? null,
        startedAt: res.started_at ?? null,
        loading: false,
      });
      return true;
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to stop engine";
      set({ loading: false, error: msg });
      return false;
    }
  },

  toggle: async () => {
    const { isStarted, start, stop } = get();
    if (isStarted) {
      return await stop();
    } else {
      return await start();
    }
  },

  clearMarketClosed: () => set({ marketClosed: null }),
}));
