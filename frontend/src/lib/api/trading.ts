import { apiRequest, ApiError } from "@/lib/api/client";
import type {
  ActivePosition,
  ApprovalSession,
  DailyRiskStatus,
  EngineStatus,
  MarketRegime,
  NotificationItem,
  TradeOpportunity,
  WorkflowContext,
} from "@/lib/api/types";

export async function getWorkflowActive() {
  return apiRequest<WorkflowContext>("/workflow/active");
}

export async function getDailyRisk() {
  return apiRequest<DailyRiskStatus>("/risk/daily-status");
}

export async function getCurrentPosition() {
  return apiRequest<ActivePosition | null>("/position/current");
}

export async function getPositionHistory() {
  return apiRequest<ActivePosition[]>("/position/history");
}

export async function manualExitPosition(body?: Record<string, unknown>) {
  return apiRequest<unknown>("/position/manual-exit", {
    method: "POST",
    body: body ?? {},
  });
}

export async function getNotifications() {
  return apiRequest<NotificationItem[]>("/notifications");
}

export async function getUnreadCount() {
  return apiRequest<{ count: number } | number>("/notifications/unread-count");
}

export async function markNotificationRead(id: string) {
  return apiRequest<void>(`/notifications/${id}/read`, { method: "PUT" });
}

export async function markAllNotificationsRead() {
  return apiRequest<void>("/notifications/read-all", { method: "PUT" });
}

/** Unified Approval Center — try review current, fall back to approval pending. */
export async function getPendingApproval(): Promise<ApprovalSession | null> {
  try {
    const review = await apiRequest<ApprovalSession>("/trade-review/current");
    if (review && (review.status === "PENDING" || review.review_id || review.approval_id)) {
      return { ...review, _source: "review" };
    }
  } catch {
    /* fall through */
  }
  try {
    const approval = await apiRequest<ApprovalSession>("/approval/pending");
    if (approval) return { ...approval, _source: "approval" };
  } catch {
    /* none */
  }
  return null;
}

export async function approveTrade(session: ApprovalSession) {
  const source = session._source;
  if (source === "review" || session.review_id) {
    return apiRequest<unknown>("/trade-review/approve", {
      method: "POST",
      body: { review_id: session.review_id ?? session.approval_id },
    });
  }
  return apiRequest<unknown>("/approval/approve", {
    method: "POST",
    body: { approval_id: session.approval_id ?? session.review_id },
  });
}

export async function rejectTrade(session: ApprovalSession, reason: string) {
  const source = session._source;
  if (source === "review" || session.review_id) {
    return apiRequest<unknown>("/trade-review/reject", {
      method: "POST",
      body: {
        review_id: session.review_id ?? session.approval_id,
        reason,
      },
    });
  }
  return apiRequest<unknown>("/approval/reject", {
    method: "POST",
    body: {
      approval_id: session.approval_id ?? session.review_id,
      reason,
    },
  });
}

export async function paperTrade(session: ApprovalSession) {
  return apiRequest<unknown>("/trade-review/paper", {
    method: "POST",
    body: { review_id: session.review_id ?? session.approval_id },
  });
}

export async function watchTrade(session: ApprovalSession) {
  return apiRequest<unknown>("/trade-review/watch", {
    method: "POST",
    body: { review_id: session.review_id ?? session.approval_id },
  });
}

export async function getOpportunities() {
  return apiRequest<TradeOpportunity[]>("/opportunities/current-opportunities");
}

export async function getRegime(symbol: string, timeframe = "5m") {
  return apiRequest<MarketRegime>(`/market-regime/${symbol}/${timeframe}/current-regime`);
}

export async function getMarketSnapshot(symbol: string) {
  return apiRequest<Record<string, unknown>>(`/market-data/snapshot?symbol=${encodeURIComponent(symbol)}`);
}

export interface PaperAccount {
  balance: number;
  used_margin: number;
  available_margin: number;
  total_pnl: number;
}

export interface PaperTradeFill {
  trade_id: string;
  order_id: string;
  symbol: string;
  direction: string;
  quantity: number;
  requested_price: number;
  simulated_fill_price: number;
  slippage: number;
  brokerage_charged: number;
  created_at: string | null;
}

export async function getPaperAccount() {
  return apiRequest<PaperAccount>("/paper-trading/account");
}

export async function updatePaperCapital(newBalance: number) {
  return apiRequest<PaperAccount>("/paper-trading/capital", {
    method: "POST",
    body: { new_balance: newBalance },
  });
}

export async function resetPaperAccount(initialBalance: number = 100000) {
  return apiRequest<PaperAccount>("/paper-trading/reset", {
    method: "POST",
    body: { initial_balance: initialBalance },
  });
}

export async function getPaperHistory() {
  return apiRequest<PaperTradeFill[]>("/paper-trading/history");
}

export async function getSettings() {
  return apiRequest<Record<string, Record<string, unknown>>>("/settings");
}

export async function updateSettings(category: string, values: Record<string, unknown>) {
  return apiRequest<void>(`/settings/${category}`, {
    method: "PUT",
    body: values,
  });
}

export async function getSystemHealth() {
  return apiRequest<Record<string, unknown>>("/health");
}

export async function getBrokerLoginUrl() {
  return apiRequest<{ url: string; state?: string }>("/broker/login");
}

export async function getBrokerProfile() {
  return apiRequest<Record<string, unknown>>("/broker/profile");
}

export async function getBrokerHealth() {
  return apiRequest<Record<string, unknown>>("/broker/health");
}

export async function logoutBroker() {
  return apiRequest<{ status: string; message: string }>("/broker/logout", {
    method: "POST",
  });
}

export async function getEngineStatus() {
  return apiRequest<EngineStatus>("/engine/status");
}

export async function startEngine() {
  return apiRequest<EngineStatus>("/engine/start", {
    method: "POST",
  });
}

export async function stopEngine() {
  return apiRequest<EngineStatus>("/engine/stop", {
    method: "POST",
  });
}

export interface TokenStatus {
  has_token: boolean;
  is_valid: boolean;
  expires_at: string | null;
  minutes_remaining: number | null;
  source: "database" | "env" | "none";
}

export async function getTokenStatus() {
  return apiRequest<TokenStatus>("/broker/token-status");
}

export async function setDailyToken(access_token: string) {
  return apiRequest<TokenStatus>("/broker/set-token", {
    method: "POST",
    body: { access_token },
  });
}

// ─── Market-closed activation error contract ─────────────────────────────────

export type MarketClosedInfo = {
  message: string;
  /** ISO timestamp (with +05:30 offset) of next market open, from the backend. */
  next_open_ist: string | null;
};

/**
 * Extract the backend's structured market_closed error (POST /engine/start
 * responds 400 with detail: {code, message, next_open_ist}).
 */
export function getMarketClosedInfo(err: unknown): MarketClosedInfo | null {
  if (!(err instanceof ApiError)) return null;
  const body = err.detail;
  if (typeof body !== "object" || !body || !("detail" in body)) return null;
  const detail = (body as { detail: unknown }).detail;
  if (typeof detail !== "object" || !detail || !("code" in detail)) return null;
  const d = detail as { code: unknown; message?: unknown; next_open_ist?: unknown };
  if (d.code !== "market_closed") return null;
  return {
    message:
      typeof d.message === "string"
        ? d.message
        : "Indian market is closed. Trading can be started 09:15–15:30 IST, Mon–Fri.",
    next_open_ist: typeof d.next_open_ist === "string" ? d.next_open_ist : null,
  };
}
