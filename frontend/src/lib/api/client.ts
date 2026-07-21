import { apiUrl } from "@/lib/config";
import type { ApiResponse } from "@/lib/api/types";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  token?: string | null;
  form?: boolean;
  signal?: AbortSignal;
};

let accessTokenMemory: string | null = null;
let refreshHandler: (() => Promise<string | null>) | null = null;

export function setAccessToken(token: string | null) {
  accessTokenMemory = token;
}

export function getAccessToken(): string | null {
  return accessTokenMemory;
}

export function setRefreshHandler(handler: (() => Promise<string | null>) | null) {
  refreshHandler = handler;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers: Record<string, string> = {
    Accept: "application/json",
  };

  let body: BodyInit | undefined;
  if (options.form && options.body && typeof options.body === "object") {
    const form = new URLSearchParams();
    for (const [k, v] of Object.entries(options.body as Record<string, string>)) {
      form.set(k, String(v));
    }
    body = form;
    headers["Content-Type"] = "application/x-www-form-urlencoded";
  } else if (options.body !== undefined) {
    body = JSON.stringify(options.body);
    headers["Content-Type"] = "application/json";
  }

  const token = options.token === undefined ? accessTokenMemory : options.token;
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(apiUrl(path), {
    method: options.method ?? (options.body ? "POST" : "GET"),
    headers,
    body,
    signal: options.signal,
    credentials: "include",
  });

  if (res.status === 401 && refreshHandler && !path.includes("/auth/")) {
    const next = await refreshHandler();
    if (next) {
      return apiRequest<T>(path, { ...options, token: next });
    }
  }

  if (!res.ok) {
    let detail: unknown = null;
    try {
      detail = await res.json();
    } catch {
      detail = await res.text();
    }
    const msg =
      typeof detail === "object" &&
      detail &&
      "detail" in detail &&
      typeof (detail as { detail: unknown }).detail === "string"
        ? (detail as { detail: string }).detail
        : `Request failed (${res.status})`;
    throw new ApiError(msg, res.status, detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const json = (await res.json()) as ApiResponse<T> | T;
  if (
    json &&
    typeof json === "object" &&
    "success" in json &&
    "data" in json
  ) {
    const wrapped = json as ApiResponse<T>;
    if (!wrapped.success) {
      throw new ApiError(wrapped.error || wrapped.message || "API error", res.status, wrapped);
    }
    return wrapped.data;
  }
  return json as T;
}
