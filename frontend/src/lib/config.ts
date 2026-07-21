export const config = {
  appName: process.env.NEXT_PUBLIC_APP_NAME ?? "SmartBuy",
  apiBaseUrl: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
  wsBaseUrl: process.env.NEXT_PUBLIC_WS_BASE_URL ?? "ws://localhost:8000",
  apiPrefix: process.env.NEXT_PUBLIC_API_PREFIX ?? "/api/v1",
  defaultSymbol: process.env.NEXT_PUBLIC_DEFAULT_SYMBOL ?? "NIFTY",
  enableLive: process.env.NEXT_PUBLIC_ENABLE_LIVE === "true",
} as const;

export function apiUrl(path: string): string {
  const base = config.apiBaseUrl.replace(/\/$/, "");
  const prefix = config.apiPrefix.startsWith("/")
    ? config.apiPrefix
    : `/${config.apiPrefix}`;
  const p = path.startsWith("/") ? path : `/${path}`;
  return `${base}${prefix}${p}`;
}

export function wsUrl(path: string, token?: string | null): string {
  const base = config.wsBaseUrl.replace(/\/$/, "");
  const p = path.startsWith("/") ? path : `/${path}`;
  const url = `${base}${p}`;
  if (!token) return url;
  const sep = url.includes("?") ? "&" : "?";
  return `${url}${sep}token=${encodeURIComponent(token)}`;
}
