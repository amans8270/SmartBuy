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

/** Auth endpoints return either a flat token pair or { tokens, user }. */
type AuthResponse = Partial<TokenPair> & {
  tokens?: Partial<TokenPair>;
  user?: UserProfile;
};

export async function login(username: string, password: string): Promise<AuthResult> {
  const raw = await apiRequest<AuthResponse>("/auth/login", {
    method: "POST",
    form: true,
    body: { username, password, grant_type: "password" },
    token: null,
  });

  const tokens = raw?.tokens ?? raw ?? {};
  const access_token = tokens.access_token ?? "";
  const refresh_token = tokens.refresh_token ?? "";

  setAccessToken(access_token);
  storeRefreshToken(refresh_token);
  return {
    access_token,
    refresh_token,
    user: raw?.user,
  };
}

export async function register(payload: {
  email: string;
  password: string;
  username?: string;
  full_name?: string;
}): Promise<AuthResult> {
  const raw = await apiRequest<AuthResponse>("/auth/register", {
    method: "POST",
    body: payload,
    token: null,
  });

  const tokens = raw?.tokens ?? raw ?? {};
  const access_token = tokens.access_token ?? "";
  const refresh_token = tokens.refresh_token ?? "";

  if (access_token) {
    setAccessToken(access_token);
    storeRefreshToken(refresh_token);
  }
  return {
    access_token,
    refresh_token,
    user: raw?.user,
  };
}

export async function refreshTokens(): Promise<TokenPair | null> {
  const refresh = getStoredRefreshToken();
  if (!refresh) return null;
  try {
    const raw = await apiRequest<AuthResponse>("/auth/refresh", {
      method: "POST",
      body: { refresh_token: refresh },
      token: null,
    });
    const tokens = raw?.tokens ?? raw ?? {};
    const access_token = tokens.access_token;
    const refresh_token = tokens.refresh_token;

    if (access_token) {
      setAccessToken(access_token);
      storeRefreshToken(refresh_token ?? null);
      return { access_token, refresh_token: refresh_token ?? refresh };
    }
    return null;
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
