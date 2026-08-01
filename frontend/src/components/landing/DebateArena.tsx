"use client";

import React, { useState } from "react";

/* ─── Scenario data ─── */
const SCENARIOS = {
  approved: {
    label: "Approved Trade",
    description: "NIFTY 24,450 CE — Thursday Expiry Breakout",
    governorVerdict: "APPROVED",
    governorConfidence: 84.5,
    verdictColor: "var(--lp-profit)",
    verdictBg: "var(--lp-profit-bg)",
    bull: {
      confidence: 92,
      stance: "STRONG BUY",
      summary:
        "VWAP confluence with heavy put writing support at 24,400 strike. Market structure favors continuation.",
      points: [
        "Heavy Put writing at 24,400 strike: +8.4M OI contracts added in last 30 min.",
        "ADX at 34.2 — trend accelerating, no exhaustion signal on 15m timeframe.",
        "Price above VWAP by +0.4%; volume expansion at 2.3× average confirms institutional buying.",
        "Estimated Risk:Reward of 1:2.8 — well above minimum 1:2 threshold.",
      ],
    },
    bear: {
      confidence: 18,
      stance: "MINOR COUNTER",
      summary:
        "Overhead call writing wall at 24,500 strike — minor resistance. Risk mitigated by tight stop-loss.",
      points: [
        "12.1M OI at 24,500 CE — call writing resistance, but distance to strike is 50 pts.",
        "IV percentile at 28% — options are under-priced, favoring buyers, not writers.",
        "No RSI divergence or MACD crossover against the trade direction detected.",
      ],
    },
    risk: {
      passed: true,
      verdict: "CONSTITUTION PASSED",
      items: [
        { label: "Stop-Loss",       value: "24,410  (−25 pts)",  ok: true  },
        { label: "Capital at Risk",  value: "1.2% of account",   ok: true  },
        { label: "Auto-Exit",        value: "15:20 IST active",  ok: true  },
        { label: "Strike Liquidity", value: "High (6.2M OI)",    ok: true  },
        { label: "Daily Drawdown",   value: "Headroom: 0.8%",    ok: true  },
      ],
    },
  },
  rejected: {
    label: "Rejected Trade",
    description: "NIFTY 24,550 CE — Suspected Bull Trap",
    governorVerdict: "REJECTED",
    governorConfidence: 42.0,
    verdictColor: "var(--lp-loss)",
    verdictBg: "var(--lp-loss-bg)",
    bull: {
      confidence: 58,
      stance: "WEAK BUY",
      summary:
        "Price broke above 24,480 resistance, however confluence is thin. Only 3 of 9 research agents concur.",
      points: [
        "Price above short-term 5m resistance at 24,480.",
        "PCR improved marginally from 0.78 to 0.88 in last 15 min.",
        "Trend agent shows neutral — ADX at 18.4, not confirming strong directional move.",
      ],
    },
    bear: {
      confidence: 88,
      stance: "STRONG COUNTER",
      summary:
        "Classic bull trap pattern. Massive call writing wall, bearish divergence on RSI, and theta decay risk is extreme near expiry.",
      points: [
        "Massive 18.2M OI call writing wall at 24,550 strike — institutions actively selling calls here.",
        "Hidden RSI bearish divergence on 5m chart: price made higher high, RSI made lower high.",
        "Only 90 minutes to expiry — theta decay will erode call premium by ~40% even on flat moves.",
        "India VIX spiked +8% in last 20 min — unexpected event risk present.",
      ],
    },
    risk: {
      passed: false,
      verdict: "CONSTITUTION FAILED",
      items: [
        { label: "Confidence Score",  value: "42.0% < 75% min",  ok: false },
        { label: "Risk:Reward",       value: "1:0.9 below 1:2",  ok: false },
        { label: "Strike Liquidity",  value: "Bid-Ask spread: 18 pts", ok: false },
        { label: "Auto-Exit",         value: "15:20 IST active",  ok: true  },
        { label: "Daily Drawdown",    value: "Headroom: 0.3%",    ok: false },
      ],
    },
  },
};

type ScenarioKey = keyof typeof SCENARIOS;

export function DebateArena() {
  const [scenario, setScenario] = useState<ScenarioKey>("approved");
  const data = SCENARIOS[scenario];

  return (
    <section
      id="debate"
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
        {/* ── Section header ── */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "flex-end",
            justifyContent: "space-between",
            gap: "24px",
            marginBottom: "48px",
          }}
        >
          <div style={{ maxWidth: "560px" }}>
            <div className="badge badge-amber" style={{ marginBottom: "16px" }}>
              Adversarial Trial System
            </div>
            <h2
              style={{
                fontFamily: "var(--font-display)",
                fontSize: "clamp(30px, 4vw, 50px)",
                fontWeight: 400,
                color: "var(--text-primary)",
                letterSpacing: "-0.02em",
                lineHeight: 1.1,
                marginBottom: "12px",
              }}
            >
              The Bull vs. Bear{" "}
              <em style={{ fontStyle: "italic", color: "var(--lp-accent)" }}>
                Debate Engine
              </em>
            </h2>
            <p
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "15px",
                color: "var(--text-secondary)",
                lineHeight: 1.65,
              }}
            >
              Every signal triggers a structured adversarial trial. Three specialist
              agents argue, counter-argue, and audit — before the AI Governor issues
              a final verdict.
            </p>
          </div>

          {/* Scenario toggle */}
          <div
            style={{
              display: "inline-flex",
              background: "var(--bg-surface-2)",
              border: "1px solid var(--lp-border)",
              borderRadius: "12px",
              padding: "4px",
              gap: "4px",
              flexShrink: 0,
            }}
          >
            {(["approved", "rejected"] as ScenarioKey[]).map((key) => (
              <button
                key={key}
                onClick={() => setScenario(key)}
                style={{
                  padding: "8px 18px",
                  borderRadius: "9px",
                  fontFamily: "var(--font-body)",
                  fontSize: "13px",
                  fontWeight: 600,
                  cursor: "pointer",
                  border: "none",
                  transition: "all 0.18s ease",
                  background:
                    scenario === key
                      ? key === "approved"
                        ? "var(--lp-profit)"
                        : "var(--lp-loss)"
                      : "transparent",
                  color: scenario === key ? "#fff" : "var(--text-secondary)",
                  boxShadow:
                    scenario === key ? "0 2px 8px rgba(0,0,0,0.12)" : "none",
                }}
              >
                {key === "approved" ? "✓ Approved Trade" : "✕ Rejected Trade"}
              </button>
            ))}
          </div>
        </div>

        {/* ── Trade label strip ── */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "12px",
            marginBottom: "24px",
            padding: "12px 16px",
            background: "var(--bg-surface-2)",
            border: "1px solid var(--lp-border)",
            borderRadius: "10px",
          }}
        >
          <span
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: "11px",
              fontWeight: 600,
              color: "var(--text-muted)",
              textTransform: "uppercase",
              letterSpacing: "0.07em",
            }}
          >
            Scenario
          </span>
          <span
            style={{
              width: "1px",
              height: "14px",
              background: "var(--lp-border-strong)",
            }}
          />
          <span
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "14px",
              fontWeight: 600,
              color: "var(--text-primary)",
            }}
          >
            {data.description}
          </span>
          <span style={{ marginLeft: "auto" }}>
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "6px",
                padding: "4px 12px",
                borderRadius: "999px",
                background: data.verdictBg,
                fontFamily: "var(--font-mono)",
                fontSize: "11px",
                fontWeight: 700,
                color: data.verdictColor,
                letterSpacing: "0.06em",
              }}
            >
              AI Governor: {data.governorVerdict} ({data.governorConfidence}%)
            </span>
          </span>
        </div>

        {/* ── 3-column debate bento ── */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(3, 1fr)",
            gap: "16px",
            alignItems: "start",
          }}
          className="grid-cols-1 md:grid-cols-3"
        >
          {/* 1. Bull Case */}
          <DebateCard
            accentColor="var(--lp-profit)"
            accentBg="var(--lp-profit-bg)"
            borderColor="rgba(4,120,87,0.3)"
            label="Bull Case Agent"
            sublabel="Builds maximum upside thesis"
            confidencePct={data.bull.confidence}
            confidenceColor="var(--lp-profit)"
            stance={data.bull.stance}
            stanceColor="var(--lp-profit)"
            stanceBg="var(--lp-profit-bg)"
            summary={data.bull.summary}
            points={data.bull.points}
            pointDot="var(--lp-profit)"
          />

          {/* 2. Bear Case */}
          <DebateCard
            accentColor="var(--lp-loss)"
            accentBg="var(--lp-loss-bg)"
            borderColor="rgba(185,28,28,0.3)"
            label="Bear Case Agent"
            sublabel="Searches for traps & weaknesses"
            confidencePct={data.bear.confidence}
            confidenceColor="var(--lp-loss)"
            stance={data.bear.stance}
            stanceColor="var(--lp-loss)"
            stanceBg="var(--lp-loss-bg)"
            summary={data.bear.summary}
            points={data.bear.points}
            pointDot="var(--lp-loss)"
          />

          {/* 3. Risk Auditor */}
          <RiskAuditorCard data={data.risk} />
        </div>
      </div>
    </section>
  );
}

/* ─── Reusable debate column card ─── */
function DebateCard({
  accentColor,
  accentBg,
  borderColor,
  label,
  sublabel,
  confidencePct,
  confidenceColor,
  stance,
  stanceColor,
  stanceBg,
  summary,
  points,
  pointDot,
}: {
  accentColor: string;
  accentBg: string;
  borderColor: string;
  label: string;
  sublabel: string;
  confidencePct: number;
  confidenceColor: string;
  stance: string;
  stanceColor: string;
  stanceBg: string;
  summary: string;
  points: string[];
  pointDot: string;
}) {
  return (
    <div
      style={{
        background: "var(--bg-surface)",
        border: `1px solid ${borderColor}`,
        borderRadius: "16px",
        overflow: "hidden",
        boxShadow: "var(--shadow-sm)",
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* Colored header band */}
      <div
        style={{
          background: accentBg,
          borderBottom: `1px solid ${borderColor}`,
          padding: "16px 20px",
        }}
      >
        <div
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "14px",
            fontWeight: 700,
            color: accentColor,
            marginBottom: "2px",
          }}
        >
          {label}
        </div>
        <div
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "11.5px",
            color: "var(--text-muted)",
          }}
        >
          {sublabel}
        </div>
      </div>

      {/* Body */}
      <div style={{ padding: "20px", flex: 1, display: "flex", flexDirection: "column", gap: "16px" }}>
        {/* Confidence meter */}
        <div>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginBottom: "6px",
            }}
          >
            <span
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "11px",
                fontWeight: 600,
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.06em",
              }}
            >
              Confidence
            </span>
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "13px",
                fontWeight: 700,
                color: confidenceColor,
              }}
            >
              {confidencePct}%
            </span>
          </div>
          <div
            style={{
              height: "5px",
              borderRadius: "999px",
              background: "var(--bg-surface-2)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${confidencePct}%`,
                height: "100%",
                background: confidenceColor,
                borderRadius: "999px",
                transition: "width 0.5s ease",
              }}
            />
          </div>
        </div>

        {/* Summary */}
        <p
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "13px",
            color: "var(--text-secondary)",
            lineHeight: 1.6,
            margin: 0,
          }}
        >
          {summary}
        </p>

        {/* Evidence points */}
        <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "flex", flexDirection: "column", gap: "9px" }}>
          {points.map((pt, i) => (
            <li
              key={i}
              style={{
                display: "flex",
                alignItems: "flex-start",
                gap: "8px",
                fontFamily: "var(--font-body)",
                fontSize: "12.5px",
                color: "var(--text-secondary)",
                lineHeight: 1.5,
              }}
            >
              <span
                style={{
                  width: "5px",
                  height: "5px",
                  borderRadius: "50%",
                  background: pointDot,
                  flexShrink: 0,
                  marginTop: "6px",
                }}
              />
              {pt}
            </li>
          ))}
        </ul>
      </div>

      {/* Stance footer */}
      <div
        style={{
          padding: "12px 20px",
          borderTop: `1px solid ${borderColor}`,
          background: stanceBg,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <span
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: "11px",
            fontWeight: 700,
            color: stanceColor,
            letterSpacing: "0.07em",
            textTransform: "uppercase",
          }}
        >
          STANCE: {stance}
        </span>
      </div>
    </div>
  );
}

/* ─── Risk Auditor card ─── */
function RiskAuditorCard({
  data,
}: {
  data: (typeof SCENARIOS)["approved"]["risk"];
}) {
  const accentColor = data.passed ? "var(--lp-accent)" : "var(--lp-loss)";
  const accentBg = data.passed ? "var(--lp-accent-light)" : "var(--lp-loss-bg)";
  const borderColor = data.passed
    ? "rgba(180,83,9,0.25)"
    : "rgba(185,28,28,0.3)";

  return (
    <div
      style={{
        background: "var(--bg-surface)",
        border: `1px solid ${borderColor}`,
        borderRadius: "16px",
        overflow: "hidden",
        boxShadow: "var(--shadow-sm)",
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* Header */}
      <div
        style={{
          background: accentBg,
          borderBottom: `1px solid ${borderColor}`,
          padding: "16px 20px",
        }}
      >
        <div
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "14px",
            fontWeight: 700,
            color: accentColor,
            marginBottom: "2px",
          }}
        >
          Risk Auditor Agent
        </div>
        <div
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "11.5px",
            color: "var(--text-muted)",
          }}
        >
          Constitution & capital safety checker
        </div>
      </div>

      {/* Checklist */}
      <div style={{ padding: "20px", flex: 1, display: "flex", flexDirection: "column", gap: "10px" }}>
        {data.items.map((item, i) => (
          <div
            key={i}
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "10px 12px",
              borderRadius: "9px",
              background: item.ok ? "var(--lp-profit-bg)" : "var(--lp-loss-bg)",
              border: `1px solid ${item.ok ? "rgba(4,120,87,0.15)" : "rgba(185,28,28,0.15)"}`,
              gap: "12px",
            }}
          >
            <span
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "12px",
                fontWeight: 600,
                color: "var(--text-secondary)",
                flexShrink: 0,
              }}
            >
              {item.label}
            </span>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "6px",
              }}
            >
              <span
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "11px",
                  fontWeight: 500,
                  color: item.ok ? "var(--lp-profit)" : "var(--lp-loss)",
                  textAlign: "right",
                }}
              >
                {item.value}
              </span>
              <span
                style={{
                  width: "16px",
                  height: "16px",
                  borderRadius: "50%",
                  background: item.ok ? "var(--lp-profit)" : "var(--lp-loss)",
                  color: "#fff",
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: "9px",
                  fontWeight: 700,
                  flexShrink: 0,
                }}
              >
                {item.ok ? "✓" : "✕"}
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Verdict footer */}
      <div
        style={{
          padding: "12px 20px",
          borderTop: `1px solid ${borderColor}`,
          background: accentBg,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <span
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: "11px",
            fontWeight: 700,
            color: accentColor,
            letterSpacing: "0.07em",
            textTransform: "uppercase",
          }}
        >
          {data.verdict}
        </span>
      </div>
    </div>
  );
}
