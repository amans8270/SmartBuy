"use client";

import { create } from "zustand";
import {
  getMe,
  getStoredRefreshToken,
  login as apiLogin,
  logoutLocal,
  refreshTokens,
  register as apiRegister,
} from "@/lib/api/auth";
import { setAccessToken, setRefreshHandler } from "@/lib/api/client";
import type { UserProfile } from "@/lib/api/types";

type AuthState = {
  user: UserProfile | null;
  hydrated: boolean;
  booting: boolean;
  isAuthenticated: boolean;
  hydrate: () => Promise<void>;
  login: (username: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    username?: string;
    full_name?: string;
  }) => Promise<void>;
  logout: () => void;
  setBooting: (v: boolean) => void;
};

export const useAuthStore = create<AuthState>((set, get) => {
  setRefreshHandler(async () => {
    const tokens = await refreshTokens();
    return tokens?.access_token ?? null;
  });

  return {
    user: null,
    hydrated: false,
    booting: false,
    isAuthenticated: false,

    hydrate: async () => {
      if (get().hydrated) return;
      try {
        const refresh = getStoredRefreshToken();
        if (refresh) {
          const tokens = await refreshTokens();
          if (tokens?.access_token) {
            const user = await getMe();
            set({ user, isAuthenticated: true, hydrated: true });
            return;
          }
        }
      } catch {
        logoutLocal();
      }
      set({ user: null, isAuthenticated: false, hydrated: true });
    },

    login: async (username, password) => {
      await apiLogin(username, password);
      const user = await getMe();
      set({ user, isAuthenticated: true, hydrated: true });
    },

    register: async (payload) => {
      await apiRegister(payload);
      try {
        const user = await getMe();
        set({ user, isAuthenticated: true, hydrated: true });
      } catch {
        set({ isAuthenticated: Boolean(getStoredRefreshToken()), hydrated: true });
      }
    },

    logout: () => {
      logoutLocal();
      setAccessToken(null);
      set({ user: null, isAuthenticated: false, booting: false });
    },

    setBooting: (v) => set({ booting: v }),
  };
});
