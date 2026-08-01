"use client";

import React from "react";

const FOOTER_LINKS = {
  Product: [
    { label: "AI Agents", href: "#agents" },
    { label: "Option Wheel", href: "#option-wheel" },
    { label: "Debate Arena", href: "#debate" },
    { label: "Pipeline", href: "#pipeline" },
    { label: "Paper Trading", href: "#paper-trading" },
    { label: "Constitution", href: "#constitution" },
  ],
  "How It Works": [
    { label: "Signal Detection", href: "#pipeline" },
    { label: "Research Phase", href: "#agents" },
    { label: "Adversarial Debate", href: "#debate" },
    { label: "AI Governor", href: "#pipeline" },
    { label: "Human Approval", href: "#pipeline" },
  ],
  Resources: [
    { label: "Documentation", href: "#" },
    { label: "API Reference", href: "#" },
    { label: "System Architecture", href: "#" },
    { label: "Agent Prompts", href: "#" },
    { label: "Risk Guidelines", href: "#" },
  ],
  Legal: [
    { label: "Privacy Policy", href: "#" },
    { label: "Terms of Service", href: "#" },
    { label: "SEBI Disclaimer", href: "#" },
    { label: "Risk Disclosure", href: "#" },
  ],
};

export function Footer() {
  const currentYear = new Date().getFullYear();

  return (
    <footer
      style={{
        backgroundColor: "var(--bg-surface)",
        borderTop: "1px solid var(--lp-border)",
      }}
    >
      {/* ── CTA Banner ── */}
      <div
        style={{
          background: "linear-gradient(135deg, #92400E 0%, #B45309 50%, #D97706 100%)",
          padding: "56px 24px",
          textAlign: "center",
        }}
      >
        <div style={{ maxWidth: "600px", margin: "0 auto" }}>
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              padding: "4px 14px",
              borderRadius: "999px",
              background: "rgba(255,255,255,0.15)",
              border: "1px solid rgba(255,255,255,0.2)",
              marginBottom: "20px",
            }}
          >
            <span className="animate-subtle-pulse" style={{ width: "6px", height: "6px", borderRadius: "50%", background: "#FBBF24", display: "inline-block" }} />
            <span style={{ fontFamily: "var(--font-body)", fontSize: "12px", fontWeight: 600, color: "rgba(255,255,255,0.9)", letterSpacing: "0.03em" }}>
              Free Paper Trading · No Credit Card Required
            </span>
          </div>

          <h2
            style={{
              fontFamily: "var(--font-display)",
              fontSize: "clamp(28px, 4vw, 46px)",
              fontWeight: 400,
              color: "#FFFFFF",
              letterSpacing: "-0.02em",
              lineHeight: 1.15,
              marginBottom: "16px",
            }}
          >
            Ready to see the AI committee
            <br />
            <em style={{ fontStyle: "italic", color: "#FDE68A" }}>make your next trade call?</em>
          </h2>

          <p
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "15px",
              color: "rgba(255,255,255,0.8)",
              lineHeight: 1.6,
              marginBottom: "32px",
            }}
          >
            Start paper trading instantly. Watch all 14 AI agents deliberate in
            real-time with zero capital at risk.
          </p>

          <div style={{ display: "flex", justifyContent: "center", gap: "12px", flexWrap: "wrap" }}>
            <a
              href="#paper-trading"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "8px",
                padding: "12px 28px",
                borderRadius: "10px",
                background: "#FFFFFF",
                color: "var(--lp-accent-dark)",
                fontFamily: "var(--font-body)",
                fontSize: "15px",
                fontWeight: 700,
                textDecoration: "none",
                transition: "all 0.2s ease",
                boxShadow: "0 4px 16px rgba(0,0,0,0.15)",
              }}
            >
              Start Paper Trading Free
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
                <path d="M3 8h10M9 4l4 4-4 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </a>
            <a
              href="#agents"
              style={{
                display: "inline-flex",
                alignItems: "center",
                padding: "12px 24px",
                borderRadius: "10px",
                background: "transparent",
                color: "rgba(255,255,255,0.9)",
                border: "1.5px solid rgba(255,255,255,0.4)",
                fontFamily: "var(--font-body)",
                fontSize: "15px",
                fontWeight: 600,
                textDecoration: "none",
                transition: "all 0.2s ease",
              }}
            >
              Explore the AI Agents
            </a>
          </div>
        </div>
      </div>

      {/* ── Main footer grid ── */}
      <div
        style={{
          maxWidth: "1200px",
          margin: "0 auto",
          padding: "56px 24px 40px",
        }}
      >
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "2fr 1fr 1fr 1fr 1fr",
            gap: "40px",
          }}
          className="grid-cols-2 lg:grid-cols-5"
        >
          {/* Brand column */}
          <div>
            {/* Logo */}
            <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "16px" }}>
              <span
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  width: "32px",
                  height: "32px",
                  borderRadius: "8px",
                  background: "linear-gradient(135deg, #B45309 0%, #92400E 100%)",
                }}
              >
                <svg width="16" height="16" viewBox="0 0 20 20" fill="none">
                  <path d="M4 14 L10 4 L16 14" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M7 14 L13 14" stroke="#fff" strokeWidth="2.2" strokeLinecap="round"/>
                </svg>
              </span>
              <span style={{ fontFamily: "var(--font-body)", fontSize: "16px", fontWeight: 700, color: "var(--text-primary)", letterSpacing: "-0.02em" }}>
                SmartBuy OS
              </span>
            </div>

            <p style={{ fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--text-muted)", lineHeight: 1.65, marginBottom: "20px", maxWidth: "220px" }}>
              14-agent AI committee for systematic Indian options trading. Institutional rigor. Human approval. Always.
            </p>

            {/* Trust badges */}
            <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              {[
                { icon: "🔒", label: "End-to-End Encrypted" },
                { icon: "📄", label: "Paper Mode Available" },
                { icon: "🇮🇳", label: "Built for NSE/BSE" },
              ].map((b) => (
                <div
                  key={b.label}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "7px",
                    fontFamily: "var(--font-body)",
                    fontSize: "11.5px",
                    color: "var(--text-muted)",
                  }}
                >
                  <span style={{ fontSize: "12px" }}>{b.icon}</span>
                  {b.label}
                </div>
              ))}
            </div>
          </div>

          {/* Link columns */}
          {Object.entries(FOOTER_LINKS).map(([section, links]) => (
            <div key={section}>
              <div
                style={{
                  fontFamily: "var(--font-body)",
                  fontSize: "11px",
                  fontWeight: 700,
                  color: "var(--text-primary)",
                  textTransform: "uppercase",
                  letterSpacing: "0.08em",
                  marginBottom: "14px",
                }}
              >
                {section}
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "9px" }}>
                {links.map((link) => (
                  <a
                    key={link.label}
                    href={link.href}
                    style={{
                      fontFamily: "var(--font-body)",
                      fontSize: "13px",
                      color: "var(--text-muted)",
                      textDecoration: "none",
                      transition: "color 0.15s ease",
                    }}
                    onMouseEnter={(e) =>
                      ((e.currentTarget as HTMLAnchorElement).style.color = "var(--text-primary)")
                    }
                    onMouseLeave={(e) =>
                      ((e.currentTarget as HTMLAnchorElement).style.color = "var(--text-muted)")
                    }
                  >
                    {link.label}
                  </a>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* ── Divider ── */}
        <div style={{ height: "1px", background: "var(--lp-border)", margin: "40px 0 28px" }} />

        {/* ── SEBI Disclaimer ── */}
        <div
          style={{
            background: "var(--bg-surface-2)",
            border: "1px solid var(--lp-border)",
            borderRadius: "10px",
            padding: "16px 20px",
            marginBottom: "28px",
          }}
        >
          <div style={{ display: "flex", alignItems: "flex-start", gap: "10px" }}>
            <span style={{ fontSize: "14px", flexShrink: 0, marginTop: "1px" }}>⚠️</span>
            <p
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "11.5px",
                color: "var(--text-muted)",
                lineHeight: 1.65,
                margin: 0,
              }}
            >
              <strong style={{ color: "var(--text-secondary)" }}>SEBI Risk Disclosure:</strong>{" "}
              Investments in securities market are subject to market risks. Read all related documents carefully before trading. SmartBuy OS is an AI research and paper trading simulation tool — it does not constitute SEBI-registered investment advice. Past performance of paper trades does not guarantee future live trading results. Options trading involves significant risk of loss. Trade with capital you can afford to lose. All AI agent outputs are for educational and research purposes only.
            </p>
          </div>
        </div>

        {/* ── Bottom bar ── */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
          }}
        >
          <span style={{ fontFamily: "var(--font-body)", fontSize: "12px", color: "var(--text-muted)" }}>
            © {currentYear} SmartBuy OS. Built for Indian options traders.
          </span>

          <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
            {["Privacy", "Terms", "Risk Disclosure"].map((item) => (
              <a
                key={item}
                href="#"
                style={{
                  fontFamily: "var(--font-body)",
                  fontSize: "12px",
                  color: "var(--text-muted)",
                  textDecoration: "none",
                }}
                onMouseEnter={(e) =>
                  ((e.currentTarget as HTMLAnchorElement).style.color = "var(--text-secondary)")
                }
                onMouseLeave={(e) =>
                  ((e.currentTarget as HTMLAnchorElement).style.color = "var(--text-muted)")
                }
              >
                {item}
              </a>
            ))}

            {/* NSE/BSE acknowledgment */}
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "10px",
                color: "var(--text-muted)",
                padding: "3px 8px",
                borderRadius: "4px",
                background: "var(--bg-surface-2)",
                border: "1px solid var(--lp-border)",
              }}
            >
              NSE · BSE · MCX Data
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}
