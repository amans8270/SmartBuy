"use client";

import React, { useState } from "react";

/* ─── Benefit items ─── */
const BENEFITS = [
  {
    icon: (
      <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
        <path d="M10 2v4M10 14v4M2 10h4M14 10h4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"/>
        <circle cx="10" cy="10" r="3" stroke="currentColor" strokeWidth="1.8"/>
      </svg>
    ),
    title: "₹10 Lakh Virtual Capital",
    description:
      "Start with ₹10,00,000 in virtual funds. Every recommendation is paper-executed at real market prices with live option premiums from the Upstox feed.",
  },
  {
    icon: (
      <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
        <polyline points="2,14 6,9 10,12 14,6 18,8" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M18 8v4h-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
      </svg>
    ),
    title: "Historical Trade Replay",
    description:
      "Replay any past AI recommendation on historical data. See exactly how the 14-agent system would have called a trade on past market days.",
  },
  {
    icon: (
      <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
        <rect x="2" y="4" width="16" height="13" rx="2" stroke="currentColor" strokeWidth="1.8"/>
        <path d="M2 8h16" stroke="currentColor" strokeWidth="1.5" opacity="0.5"/>
        <path d="M6 12h4M6 14.5h2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
      </svg>
    ),
    title: "Full Performance Analytics",
    description:
      "Track win-rate, average profit per trade, maximum drawdown, Sharpe ratio, and agent-level attribution — all in a live dashboard.",
  },
  {
    icon: (
      <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
        <path d="M10 2L4 5v5c0 4 3.3 7.2 6 8 2.7-.8 6-4 6-8V5l-6-3z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round"/>
        <path d="M7 10l2 2 4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
      </svg>
    ),
    title: "Zero Financial Risk",
    description:
      "No real money. No brokerage fees. No emotional bias from capital at stake. Build discipline and trust in the AI system before going live.",
  },
];

/* ─── Mini sparkline ─── */
function Sparkline({
  points,
  color,
  width = 120,
  height = 40,
}: {
  points: number[];
  color: string;
  width?: number;
  height?: number;
}) {
  const min = Math.min(...points);
  const max = Math.max(...points);
  const range = max - min || 1;
  const step = width / (points.length - 1);

  const coords = points.map((p, i) => ({
    x: i * step,
    y: height - ((p - min) / range) * height * 0.85 - 2,
  }));

  const pathD =
    "M " +
    coords.map(({ x, y }) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" L ");

  // Fill area under the line
  const fillD =
    pathD +
    ` L ${coords[coords.length - 1].x},${height} L 0,${height} Z`;

  return (
    <svg width={width} height={height} style={{ display: "block" }}>
      <defs>
        <linearGradient id={`sg-${color.replace(/[^a-z]/gi, "")}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.3" />
          <stop offset="100%" stopColor={color} stopOpacity="0.02" />
        </linearGradient>
      </defs>
      <path d={fillD} fill={`url(#sg-${color.replace(/[^a-z]/gi, "")})`} />
      <path
        d={pathD}
        fill="none"
        stroke={color}
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Last dot */}
      <circle
        cx={coords[coords.length - 1].x}
        cy={coords[coords.length - 1].y}
        r="3"
        fill={color}
      />
    </svg>
  );
}

/* ─── Trade row in the mock UI ─── */
function TradeRow({
  symbol,
  type,
  pnl,
  pnlPct,
  positive,
}: {
  symbol: string;
  type: string;
  pnl: string;
  pnlPct: string;
  positive: boolean;
}) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        padding: "10px 0",
        borderBottom: "1px solid var(--lp-border)",
      }}
    >
      <div>
        <div
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: "12px",
            fontWeight: 600,
            color: "var(--text-primary)",
            letterSpacing: "-0.01em",
          }}
        >
          {symbol}
        </div>
        <div
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "11px",
            color: "var(--text-muted)",
            marginTop: "2px",
          }}
        >
          {type}
        </div>
      </div>
      <div style={{ textAlign: "right" }}>
        <div
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: "13px",
            fontWeight: 700,
            color: positive ? "var(--lp-profit)" : "var(--lp-loss)",
          }}
        >
          {positive ? "+" : ""}
          {pnl}
        </div>
        <div
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: "10.5px",
            color: positive ? "var(--lp-profit)" : "var(--lp-loss)",
            marginTop: "2px",
          }}
        >
          {positive ? "▲" : "▼"} {pnlPct}
        </div>
      </div>
    </div>
  );
}

/* ─── Product UI Mockup ─── */
function PaperTradingMockup() {
  const [tab, setTab] = useState<"overview" | "trades">("overview");

  const equityCurve = [100, 103, 101, 108, 112, 109, 115, 118, 117, 123, 126, 128, 125, 132, 138, 134, 141, 148];
  const dailyPnl = [12, -3, 45, 22, -8, 67, 89, -12, 34, 78, 56, -4, 91, 43, 66, -11, 82, 108];

  return (
    <div
      style={{
        background: "var(--bg-surface)",
        border: "1px solid var(--lp-border)",
        borderRadius: "20px",
        boxShadow: "var(--shadow-lg)",
        overflow: "hidden",
        maxWidth: "520px",
        width: "100%",
      }}
    >
      {/* Mock browser chrome bar */}
      <div
        style={{
          background: "var(--bg-surface-2)",
          borderBottom: "1px solid var(--lp-border)",
          padding: "10px 16px",
          display: "flex",
          alignItems: "center",
          gap: "6px",
        }}
      >
        <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#FC5753", display: "inline-block" }} />
        <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#FDBC40", display: "inline-block" }} />
        <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: "#34C84A", display: "inline-block" }} />
        <span
          style={{
            flex: 1,
            height: "22px",
            background: "var(--bg-surface)",
            border: "1px solid var(--lp-border)",
            borderRadius: "6px",
            marginLeft: "8px",
            display: "flex",
            alignItems: "center",
            paddingLeft: "8px",
          }}
        >
          <span style={{ fontFamily: "var(--font-mono)", fontSize: "10px", color: "var(--text-muted)" }}>
            app.smartbuy.io/paper
          </span>
        </span>
      </div>

      {/* Dashboard header */}
      <div
        style={{
          padding: "20px 24px 0",
          background: "var(--bg-surface)",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: "16px",
          }}
        >
          <div>
            <div
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "11px",
                fontWeight: 600,
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.06em",
                marginBottom: "2px",
              }}
            >
              Paper Portfolio
            </div>
            <div
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "26px",
                fontWeight: 700,
                color: "var(--text-primary)",
                letterSpacing: "-0.03em",
              }}
            >
              ₹11,48,320
            </div>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "6px",
                marginTop: "3px",
              }}
            >
              <span style={{ fontFamily: "var(--font-mono)", fontSize: "12px", fontWeight: 600, color: "var(--lp-profit)" }}>
                ▲ +₹1,48,320 (+14.83%)
              </span>
              <span style={{ fontFamily: "var(--font-body)", fontSize: "11px", color: "var(--text-muted)" }}>
                All time
              </span>
            </div>
          </div>

          {/* Paper mode badge */}
          <div
            style={{
              padding: "6px 12px",
              borderRadius: "999px",
              background: "var(--lp-profit-bg)",
              border: "1px solid rgba(4,120,87,0.2)",
              display: "flex",
              alignItems: "center",
              gap: "5px",
            }}
          >
            <span className="animate-subtle-pulse" style={{ width: "6px", height: "6px", borderRadius: "50%", background: "var(--lp-profit)", display: "inline-block" }} />
            <span style={{ fontFamily: "var(--font-body)", fontSize: "11px", fontWeight: 700, color: "var(--lp-profit)" }}>
              Paper Mode
            </span>
          </div>
        </div>

        {/* Equity chart */}
        <div style={{ margin: "0 -4px 4px" }}>
          <Sparkline points={equityCurve} color="var(--lp-profit)" width={468} height={60} />
        </div>

        {/* Tabs */}
        <div style={{ display: "flex", gap: "0", borderBottom: "1px solid var(--lp-border)" }}>
          {(["overview", "trades"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              style={{
                padding: "8px 16px",
                fontFamily: "var(--font-body)",
                fontSize: "12.5px",
                fontWeight: 600,
                color: tab === t ? "var(--lp-accent)" : "var(--text-muted)",
                background: "transparent",
                border: "none",
                borderBottom: `2px solid ${tab === t ? "var(--lp-accent)" : "transparent"}`,
                cursor: "pointer",
                transition: "all 0.15s ease",
                textTransform: "capitalize",
              }}
            >
              {t === "overview" ? "Overview" : "Recent Trades"}
            </button>
          ))}
        </div>
      </div>

      {/* Tab content */}
      <div style={{ padding: "16px 24px 20px" }}>
        {tab === "overview" ? (
          <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
            {/* Stat grid */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
              {[
                { label: "Win Rate", value: "78.4%", sub: "89 of 114 trades", color: "var(--lp-profit)", sparkData: [55,62,68,71,74,76,77,78,78,78] },
                { label: "Avg R:R",  value: "1 : 2.6", sub: "per closed trade", color: "var(--lp-accent)",  sparkData: [1.8,2.1,2.3,2.4,2.5,2.6,2.6,2.7,2.6,2.6] },
                { label: "Max DD",   value: "−4.2%",  sub: "peak drawdown",   color: "var(--lp-loss)",    sparkData: [2,3,4,4,4.2,3.8,3.5,3.9,4.2,4.2] },
                { label: "Sharpe",   value: "2.34",   sub: "annual Sharpe",   color: "var(--text-primary)", sparkData: [1.2,1.5,1.8,1.9,2,2.1,2.2,2.3,2.34,2.34] },
              ].map((s) => (
                <div
                  key={s.label}
                  style={{
                    padding: "12px",
                    background: "var(--bg-surface-2)",
                    border: "1px solid var(--lp-border)",
                    borderRadius: "12px",
                  }}
                >
                  <div style={{ fontFamily: "var(--font-body)", fontSize: "10.5px", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "4px" }}>
                    {s.label}
                  </div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "17px", fontWeight: 700, color: s.color, letterSpacing: "-0.02em", marginBottom: "2px" }}>
                    {s.value}
                  </div>
                  <div style={{ fontFamily: "var(--font-body)", fontSize: "10.5px", color: "var(--text-muted)" }}>
                    {s.sub}
                  </div>
                </div>
              ))}
            </div>

            {/* Daily P&L sparkline strip */}
            <div style={{ padding: "12px", background: "var(--bg-surface-2)", border: "1px solid var(--lp-border)", borderRadius: "12px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                <span style={{ fontFamily: "var(--font-body)", fontSize: "11px", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Daily P&L (last 18 sessions)
                </span>
                <span style={{ fontFamily: "var(--font-mono)", fontSize: "12px", fontWeight: 600, color: "var(--lp-profit)" }}>
                  +₹14,832 today
                </span>
              </div>
              <Sparkline points={dailyPnl} color="var(--lp-accent)" width={420} height={44} />
            </div>
          </div>
        ) : (
          <div>
            <TradeRow symbol="NIFTY 24450 CE" type="AI Approved · Thu Expiry" pnl="₹4,320" pnlPct="28.4%" positive={true} />
            <TradeRow symbol="BANKNIFTY 52300 PE" type="AI Approved · Thu Expiry" pnl="₹2,180" pnlPct="15.1%" positive={true} />
            <TradeRow symbol="NIFTY 24600 CE" type="Stopped Out · Auto-Exit" pnl="₹-980" pnlPct="−6.2%" positive={false} />
            <TradeRow symbol="NIFTY 24400 PE" type="AI Approved · Thu Expiry" pnl="₹6,750" pnlPct="44.2%" positive={true} />
            <TradeRow symbol="BANKNIFTY 52500 CE" type="Rejected by Governor" pnl="₹0" pnlPct="0.0%" positive={true} />
          </div>
        )}
      </div>
    </div>
  );
}

/* ─── Main Section ─── */
export function PaperTradingSection() {
  return (
    <section
      id="paper-trading"
      style={{
        backgroundColor: "var(--bg-surface)",
        padding: "96px 0",
      }}
    >
      <div
        style={{
          maxWidth: "1200px",
          margin: "0 auto",
          padding: "0 24px",
        }}
      >
        {/* ── Two-column layout ── */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: "64px",
            alignItems: "center",
          }}
          className="grid-cols-1 lg:grid-cols-2"
        >
          {/* LEFT — Benefits copy */}
          <div>
            <div className="badge badge-amber" style={{ marginBottom: "16px" }}>
              Risk-Free Practice Environment
            </div>

            <h2
              style={{
                fontFamily: "var(--font-display)",
                fontSize: "clamp(30px, 4vw, 50px)",
                fontWeight: 400,
                color: "var(--text-primary)",
                letterSpacing: "-0.02em",
                lineHeight: 1.1,
                marginBottom: "16px",
              }}
            >
              Trade without risk.{" "}
              <em style={{ fontStyle: "italic", color: "var(--lp-accent)" }}>
                Learn without loss.
              </em>
            </h2>

            <p
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "16px",
                color: "var(--text-secondary)",
                lineHeight: 1.65,
                marginBottom: "40px",
              }}
            >
              SmartBuy&apos;s Paper Trading Engine mirrors real NIFTY and BankNIFTY market
              conditions using live data — so every session builds genuine insight.
            </p>

            {/* Benefit list */}
            <div style={{ display: "flex", flexDirection: "column", gap: "24px", marginBottom: "40px" }}>
              {BENEFITS.map((b, i) => (
                <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: "14px" }}>
                  <div
                    style={{
                      width: "38px",
                      height: "38px",
                      borderRadius: "10px",
                      background: "var(--lp-accent-light)",
                      border: "1px solid rgba(180,83,9,0.18)",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      color: "var(--lp-accent)",
                      flexShrink: 0,
                    }}
                  >
                    {b.icon}
                  </div>
                  <div>
                    <div
                      style={{
                        fontFamily: "var(--font-body)",
                        fontSize: "14.5px",
                        fontWeight: 700,
                        color: "var(--text-primary)",
                        marginBottom: "4px",
                        letterSpacing: "-0.01em",
                      }}
                    >
                      {b.title}
                    </div>
                    <div
                      style={{
                        fontFamily: "var(--font-body)",
                        fontSize: "13px",
                        color: "var(--text-secondary)",
                        lineHeight: 1.6,
                      }}
                    >
                      {b.description}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* CTA */}
            <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
              <a href="#" className="btn-primary">
                Start Paper Trading Free
                <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
                  <path d="M3 8h10M9 4l4 4-4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </a>
              <span style={{ fontFamily: "var(--font-body)", fontSize: "12.5px", color: "var(--text-muted)" }}>
                No account needed to view demo
              </span>
            </div>
          </div>

          {/* RIGHT — Mockup */}
          <div
            style={{
              display: "flex",
              justifyContent: "center",
              alignItems: "flex-start",
            }}
          >
            <PaperTradingMockup />
          </div>
        </div>
      </div>
    </section>
  );
}
