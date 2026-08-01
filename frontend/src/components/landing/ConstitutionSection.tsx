"use client";

import React from "react";

const RULES = [
  {
    number: "01",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <path d="M12 2L4 6v6c0 5 3.6 9.4 8 10 4.4-.6 8-5 8-10V6l-8-4z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round"/>
        <path d="M9 12l2 2 4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
      </svg>
    ),
    title: "Hard Daily Loss Cap",
    rule: "2% Maximum Daily Drawdown",
    description:
      "If the paper (or live) portfolio loses 2% in a single trading session, the system automatically halts all new recommendations for the remainder of that day. No override is possible.",
    tag: "CAPITAL PROTECTION",
    tagColor: "var(--lp-loss)",
    tagBg: "var(--lp-loss-bg)",
  },
  {
    number: "02",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <rect x="3" y="3" width="7" height="7" rx="1.5" stroke="currentColor" strokeWidth="1.8"/>
        <rect x="14" y="3" width="7" height="7" rx="1.5" stroke="currentColor" strokeWidth="1.8"/>
        <rect x="3" y="14" width="7" height="7" rx="1.5" stroke="currentColor" strokeWidth="1.8"/>
        <path d="M14 17.5h7M17.5 14v7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" opacity="0.4"/>
      </svg>
    ),
    title: "Concurrent Position Limit",
    rule: "Maximum 3 Simultaneous Trades",
    description:
      "No more than 3 active option positions may be open at any point. This prevents over-leveraging and ensures each trade receives full monitoring bandwidth from the AI system.",
    tag: "RISK CONCENTRATION",
    tagColor: "var(--lp-accent)",
    tagBg: "var(--lp-accent-light)",
  },
  {
    number: "03",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.8"/>
        <path d="M12 7v5.5l3.5 2" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M7 12h1M16 12h1M12 7v1M12 16v1" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" opacity="0.5"/>
      </svg>
    ),
    title: "Mandatory Intraday Exit",
    rule: "Auto Square-Off at 15:20 IST",
    description:
      "All open positions are automatically squared off at 15:20 IST, 10 minutes before market close. This eliminates overnight gap risk and theta-bleed from holding expiring contracts.",
    tag: "INTRADAY SAFETY",
    tagColor: "var(--lp-profit)",
    tagBg: "var(--lp-profit-bg)",
  },
  {
    number: "04",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z" stroke="currentColor" strokeWidth="1.8"/>
        <path d="M8 12h8M12 8v8" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" opacity="0.4"/>
        <path d="M9 9l6 6M15 9l-6 6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"/>
      </svg>
    ),
    title: "Minimum Risk-Reward Filter",
    rule: "Every Trade Must Be ≥ 1:2 R:R",
    description:
      "No trade recommendation is issued unless the calculated Risk:Reward ratio is at least 1:2. This means for every ₹1 of risk, the minimum expected gain must be ₹2. Non-negotiable.",
    tag: "QUALITY GATE",
    tagColor: "#7C3AED",
    tagBg: "#EDE9FE",
  },
];

export function ConstitutionSection() {
  return (
    <section
      id="constitution"
      style={{
        backgroundColor: "var(--bg-surface-2)",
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
        {/* ── Section header ── */}
        <div
          style={{
            maxWidth: "620px",
            marginBottom: "56px",
          }}
        >
          <div className="badge badge-amber" style={{ marginBottom: "16px" }}>
            Immutable Safety Layer
          </div>
          <h2
            style={{
              fontFamily: "var(--font-display)",
              fontSize: "clamp(30px, 4vw, 50px)",
              fontWeight: 400,
              color: "var(--text-primary)",
              letterSpacing: "-0.02em",
              lineHeight: 1.1,
              marginBottom: "14px",
            }}
          >
            The AI{" "}
            <em style={{ fontStyle: "italic", color: "var(--lp-accent)" }}>
              Constitution
            </em>
            {" "}— 4 rules that cannot be broken
          </h2>
          <p
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "15.5px",
              color: "var(--text-secondary)",
              lineHeight: 1.65,
            }}
          >
            These rules are hardcoded into the system — they cannot be
            overridden by any AI agent, Governor output, or user preference.
            They exist to protect your capital, unconditionally.
          </p>
        </div>

        {/* ── Rules grid ── */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
            gap: "20px",
          }}
        >
          {RULES.map((rule) => (
            <div
              key={rule.number}
              style={{
                background: "var(--bg-surface)",
                border: "1px solid var(--lp-border)",
                borderRadius: "18px",
                padding: "28px",
                display: "flex",
                flexDirection: "column",
                gap: "0",
                boxShadow: "var(--shadow-sm)",
                transition: "box-shadow 0.2s ease, transform 0.2s ease",
              }}
              onMouseEnter={(e) => {
                (e.currentTarget as HTMLDivElement).style.boxShadow = "var(--shadow-md)";
                (e.currentTarget as HTMLDivElement).style.transform = "translateY(-2px)";
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLDivElement).style.boxShadow = "var(--shadow-sm)";
                (e.currentTarget as HTMLDivElement).style.transform = "translateY(0)";
              }}
            >
              {/* Number + icon row */}
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  marginBottom: "20px",
                }}
              >
                <span
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "11px",
                    fontWeight: 700,
                    color: "var(--text-muted)",
                    letterSpacing: "0.1em",
                  }}
                >
                  RULE {rule.number}
                </span>
                <div
                  style={{
                    width: "44px",
                    height: "44px",
                    borderRadius: "12px",
                    background: "var(--bg-surface-2)",
                    border: "1px solid var(--lp-border)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    color: "var(--text-secondary)",
                  }}
                >
                  {rule.icon}
                </div>
              </div>

              {/* Rule headline */}
              <div
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "12.5px",
                  fontWeight: 700,
                  color: rule.tagColor,
                  letterSpacing: "0.03em",
                  marginBottom: "6px",
                }}
              >
                {rule.rule}
              </div>

              {/* Title */}
              <div
                style={{
                  fontFamily: "var(--font-body)",
                  fontSize: "18px",
                  fontWeight: 700,
                  color: "var(--text-primary)",
                  letterSpacing: "-0.02em",
                  lineHeight: 1.25,
                  marginBottom: "12px",
                }}
              >
                {rule.title}
              </div>

              {/* Description */}
              <p
                style={{
                  fontFamily: "var(--font-body)",
                  fontSize: "13px",
                  color: "var(--text-secondary)",
                  lineHeight: 1.65,
                  flex: 1,
                  marginBottom: "20px",
                }}
              >
                {rule.description}
              </p>

              {/* Category tag */}
              <span
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  alignSelf: "flex-start",
                  padding: "4px 10px",
                  borderRadius: "999px",
                  background: rule.tagBg,
                  color: rule.tagColor,
                  fontFamily: "var(--font-body)",
                  fontSize: "10px",
                  fontWeight: 700,
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                  border: `1px solid ${rule.tagColor}30`,
                }}
              >
                {rule.tag}
              </span>
            </div>
          ))}
        </div>

        {/* ── Bottom guarantee strip ── */}
        <div
          style={{
            marginTop: "48px",
            padding: "24px 28px",
            background: "var(--bg-surface)",
            border: "1px solid var(--lp-border)",
            borderRadius: "14px",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "16px",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" style={{ color: "var(--lp-profit)", flexShrink: 0 }}>
              <path d="M12 2L4 6v6c0 5 3.6 9.4 8 10 4.4-.6 8-5 8-10V6l-8-4z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round"/>
              <path d="M9 12l2 2 4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <span style={{ fontFamily: "var(--font-body)", fontSize: "14.5px", fontWeight: 700, color: "var(--text-primary)" }}>
              Constitution-compliant by design
            </span>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "10px" }}>
            {["15:20 Auto-Exit", "≤2% Daily Loss Cap", "Max 3 Positions", "≥1:2 R:R Always"].map((pill) => (
              <span
                key={pill}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "5px",
                  padding: "5px 12px",
                  borderRadius: "999px",
                  background: "var(--lp-profit-bg)",
                  border: "1px solid rgba(4,120,87,0.18)",
                  fontFamily: "var(--font-mono)",
                  fontSize: "11px",
                  fontWeight: 600,
                  color: "var(--lp-profit)",
                }}
              >
                ✓ {pill}
              </span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
