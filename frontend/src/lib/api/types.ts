export type ApiResponse<T> = {
  success: boolean;
  data: T;
  message?: string | null;
  error?: string | null;
};

export type TokenPair = {
  access_token: string;
  refresh_token: string;
  token_type?: string;
};

export type AuthResult = TokenPair & {
  user?: UserProfile;
};

export type UserProfile = {
  id: string;
  email: string;
  username?: string;
  full_name?: string | null;
  is_active?: boolean;
};

export type WorkflowContext = {
  workflow_id: string | null;
  correlation_id: string | null;
  ai_state: string;
  system_state: string;
  pnl: number;
  market_snapshot?: Record<string, unknown>;
  indicators?: Record<string, unknown>;
  regime?: string | Record<string, unknown>;
};

export type DailyRiskStatus = {
  date?: string;
  realized_pnl?: number;
  daily_loss_used?: number;
  daily_loss_remaining?: number;
  max_daily_loss?: number;
  trades_today?: number;
  [key: string]: unknown;
};

export type ActivePosition = {
  position_id: string;
  correlation_id: string;
  symbol: string;
  option_type?: string;
  strike_price?: number;
  entry_price: number;
  current_price: number;
  quantity: number;
  initial_stop_loss?: number;
  current_stop_loss: number;
  target_1?: number;
  target_2?: number;
  pnl?: number;
  pnl_percent?: number;
  status: string;
  exit_price?: number | null;
  exit_reason?: string | null;
  [key: string]: unknown;
};

export type NotificationItem = {
  id: string;
  title: string;
  message: string;
  level?: string;
  read?: boolean;
  created_at?: string;
  [key: string]: unknown;
};

export type ApprovalSession = {
  approval_id?: string;
  review_id?: string;
  correlation_id: string;
  status: string;
  symbol?: string;
  direction?: string;
  expires_at?: string;
  seconds_remaining?: number;
  trade_card?: Record<string, unknown>;
  workspace?: Record<string, unknown>;
  risk_summary?: Record<string, unknown>;
  evidence_summary?: Record<string, unknown>;
  [key: string]: unknown;
};

export type TradeOpportunity = {
  opportunity_id: string;
  symbol: string;
  score?: number;
  side?: string;
  direction?: string;
  strategy?: string;
  status?: string;
  [key: string]: unknown;
};

export type MarketRegime = {
  regime?: string;
  confidence?: number;
  quality?: number;
  symbol?: string;
  timeframe?: string;
  [key: string]: unknown;
};

export type EngineStatus = {
  is_started: boolean;
  engine_state: "STOPPED" | "RUNNING" | string;
  is_market_hours?: boolean;
  has_active_trade?: boolean;
  can_scan_new_trades?: boolean;
  active_symbol?: string | null;
  started_at?: string | null;
  started_by?: string | null;
};

