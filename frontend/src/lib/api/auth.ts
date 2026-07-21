import { apiRequest, setAccessToken } from "@/lib/api/client";
import type { AuthResult, TokenPair, UserProfile } from "@/lib/api/types";

const REFRESH_KEY = "smartbuy_refresh_token";

export function getStoredRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_KEY);
}

export function storeRefreshToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (!token) localStorage.removeItem(REFRESH_KEY);
  else localStorage.setItem(REFRESH_KEY, token);
}

export async function login(username: string, password: string): Promise<AuthResult> {
  const data = await apiRequest<AuthResult>("/auth/login", {
    method: "POST",
    form: true,
    body: { username, password, grant_type: "password" },
    token: null,
  });
  setAccessToken(data.access_token);
  storeRefreshToken(data.refresh_token);
  return data;
}

export async function register(payload: {
  email: string;
  password: string;
  username?: string;
  full_name?: string;
}): Promise<AuthResult> {
  const data = await apiRequest<AuthResult>("/auth/register", {
    method: "POST",
    body: payload,
    token: null,
  });
  if (data.access_token) {
    setAccessToken(data.access_token);
    storeRefreshToken(data.refresh_token);
  }
  return data;
}

export async function refreshTokens(): Promise<TokenPair | null> {
  const refresh = getStoredRefreshToken();
  if (!refresh) return null;
  try {
    const data = await apiRequest<TokenPair>("/auth/refresh", {
      method: "POST",
      body: { refresh_token: refresh },
      token: null,
    });
    setAccessToken(data.access_token);
    storeRefreshToken(data.refresh_token);
    return data;
  } catch {
    setAccessToken(null);
    storeRefreshToken(null);
    return null;
  }
}

export async function getMe(): Promise<UserProfile> {
  return apiRequest<UserProfile>("/auth/me");
}

export function logoutLocal() {
  setAccessToken(null);
  storeRefreshToken(null);
}
