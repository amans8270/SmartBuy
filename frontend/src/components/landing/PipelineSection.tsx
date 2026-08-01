"use client";

import React, { useState } from "react";
import { PIPELINE_STEPS } from "@/lib/mockData";

/* ─── Step icon SVGs ─── */
const STEP_ICONS = [
  // 01 — Signal detection (radar/scan)
  <svg key="1" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">
    <circle cx="10" cy="10" r="3" stroke="currentColor" strokeWidth="1.8"/>
    <circle cx="10" cy="10" r="6.5" stroke="currentColor" strokeWidth="1.5" strokeDasharray="2.5 2"/>
    <circle cx="10" cy="10" r="9.5" stroke="currentColor" strokeWidth="1.2" strokeDasharray="2 2.5" opacity="0.5"/>
  </svg>,
  // 02 — Research (9 dots / grid)
  <svg key="2" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">
    {[4,10,16].map(cx => [4,10,16].map(cy => (
      <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r="1.5" fill="currentColor" opacity={cx === 10 && cy === 10 ? 1 : 0.5}/>
    )))}
  </svg>,
  // 03 — Debate (two arrows facing)
  <svg key="3" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">
    <path d="M3 7h10l-3-3M17 13H7l3 3" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>,
  // 04 — Synthesis (merge arrows)
  <svg key="4" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">
    <path d="M4 5l6 5-6 5M10 10h7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>,
  // 05 — Shield / constitution
  <svg key="5" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">
    <path d="M10 2L4 5v5c0 4 3.3 7.2 6 8 2.7-.8 6-4 6-8V5l-6-3z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round"/>
    <path d="M7 10l2 2 4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>,
  // 06 — Approval click
  <svg key="6" width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">
    <rect x="3" y="6" width="14" height="10" rx="2" stroke="currentColor" strokeWidth="1.8"/>
    <path d="M7 11l2 2 4-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M3 9h14" stroke="currentColor" strokeWidth="1.5" opacity="0.4"/>
  </svg>,
];

/* ─── Extended step detail copy ─── */
const STEP_DETAILS: { tagline: string; detail: string; metric: string }[] = [
  {
    tagline: "Real-time pattern recognition across all active NIFTY and BankNIFTY contracts.",
    detail:
      "The Strategy Engine monitors live tick data from the Upstox market feed, scanning for technical breakout patterns, VWAP imbalances, option chain PCR shifts, and Open Interest delta changes. A qualifying signal triggers the full 14-agent research pipeline.",
    metric: "< 200ms signal-to-dispatch latency",
  },
  {
    tagline: "Nine domain-specialist AI agents independently analyze the detected opportunity.",
    detail:
      "Each of the 9 Research Agents receives identical market context but evaluates it through a different specialist lens — trend direction, momentum velocity, price action structure, volume delta, options Greeks, smart money footprints, liquidity pools, volatility state, and institutional sentiment. No agent can see another's output, preventing groupthink.",
    metric: "9 independent analyses · parallel execution",
  },
  {
    tagline: "Three adversarial AI agents conduct a structured trial on the signal.",
    detail:
      "The Bull Case Agent builds the strongest possible upside argument. The Bear Case Agent acts as devil's advocate, searching for traps, conflicting signals, and invalidation conditions. The Risk Auditor Agent calculates theta decay exposure, option liquidity spread, and maximum drawdown risk. All three outputs are passed to the AI Governor.",
    metric: "Bull vs. Bear vs. Risk — all three must be heard",
  },
  {
    tagline: "The AI Governor synthesizes all 12 agent outputs into a single confidence score.",
    detail:
      "The Governor weights each agent's contribution by its historical accuracy for the current market regime. A dynamic weighted-average confidence score is computed across all 12 inputs. Only signals scoring ≥ 75% confidence AND Risk:Reward ≥ 1:2 proceed to the Constitution gate. Anything below is automatically rejected and logged.",
    metric: "≥ 75% confidence required to proceed",
  },
  {
    tagline: "Hardcoded capital protection rules are applied before any trade reaches the user.",
    detail:
      "The Constitution Gate enforces non-negotiable rules: daily loss cap lock, maximum concurrent positions limit, option strike bid-ask spread check, and mandatory 15:20 IST intraday square-off scheduling. These rules cannot be overridden by any AI agent or user setting. The gate operates as a deterministic safety layer independent of the AI pipeline.",
    metric: "15:20 IST auto-exit · max drawdown shield",
  },
  {
    tagline: "A clean trade recommendation card is delivered to your workspace for 1-click action.",
    detail:
      "The approved trade appears in your trading dashboard with complete transparency: entry price, stop-loss, target levels, full agent consensus summary, Bull/Bear debate highlights, and constitution check results. You press Approve or Reject. SmartBuy never places an order without explicit human confirmation — in both paper and live modes.",
    metric: "100% human approval authority — always",
  },
];

export function PipelineSection() {
  const [active, setActive] = useState(0);

  return (
    <section
      id="pipeline"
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
        <div style={{ maxWidth: "580px", marginBottom: "60px" }}>
          <div className="badge badge-amber" style={{ marginBottom: "16px" }}>
            Systematic Consensus Engine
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
            How SmartBuy decides{" "}
            <em style={{ fontStyle: "italic", color: "var(--lp-accent)" }}>
              every trade
            </em>
          </h2>
          <p
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "15.5px",
              color: "var(--text-secondary)",
              lineHeight: 1.65,
            }}
          >
            A rigorous 6-stage consensus pipeline. No guesswork, no black-box
            signals. Click any stage to see exactly what happens.
          </p>
        </div>

        {/* ── Main layout: steps list + detail panel ── */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr",
            gap: "32px",
            alignItems: "start",
          }}
          className="grid-cols-1 lg:grid-cols-2"
        >
          {/* LEFT — Step list */}
          <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
            {PIPELINE_STEPS.map((step, idx) => {
              const isActive = active === idx;
              const isPast = idx < active;

              return (
                <button
                  key={step.number}
                  onClick={() => setActive(idx)}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: "14px",
                    padding: "16px 18px",
                    borderRadius: "12px",
                    textAlign: "left",
                    border: "1.5px solid",
                    cursor: "pointer",
                    transition: "all 0.2s ease",
                    background: isActive
                      ? "var(--bg-surface)"
                      : "transparent",
                    borderColor: isActive
                      ? "var(--lp-accent)"
                      : "transparent",
                    boxShadow: isActive ? "var(--shadow-md)" : "none",
                  }}
                >
                  {/* Step number + connector */}
                  <div
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      flexShrink: 0,
                      gap: "4px",
                    }}
                  >
                    {/* Icon circle */}
                    <div
                      style={{
                        width: "40px",
                        height: "40px",
                        borderRadius: "50%",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        background: isActive
                          ? "var(--lp-accent)"
                          : isPast
                          ? "var(--lp-profit-bg)"
                          : "var(--bg-surface-3)",
                        border: `1.5px solid ${
                          isActive
                            ? "var(--lp-accent)"
                            : isPast
                            ? "rgba(4,120,87,0.25)"
                            : "var(--lp-border)"
                        }`,
                        color: isActive
                          ? "#fff"
                          : isPast
                          ? "var(--lp-profit)"
                          : "var(--text-muted)",
                        flexShrink: 0,
                        transition: "all 0.2s ease",
                      }}
                    >
                      {isPast ? (
                        <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
                          <path
                            d="M3 8l3.5 3.5L13 5"
                            stroke="currentColor"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      ) : (
                        STEP_ICONS[idx]
                      )}
                    </div>

                    {/* Connector line */}
                    {idx < PIPELINE_STEPS.length - 1 && (
                      <div
                        style={{
                          width: "2px",
                          height: "18px",
                          background: isPast
                            ? "var(--lp-profit)"
                            : "var(--lp-border)",
                          borderRadius: "1px",
                          transition: "background 0.3s ease",
                        }}
                      />
                    )}
                  </div>

                  {/* Text */}
                  <div style={{ flex: 1, paddingTop: "9px" }}>
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "8px",
                        marginBottom: "3px",
                      }}
                    >
                      <span
                        style={{
                          fontFamily: "var(--font-mono)",
                          fontSize: "10px",
                          fontWeight: 600,
                          color: isActive ? "var(--lp-accent)" : "var(--text-muted)",
                          letterSpacing: "0.07em",
                          textTransform: "uppercase",
                        }}
                      >
                        Step {step.number}
                      </span>
                      {isActive && (
                        <span
                          style={{
                            display: "inline-block",
                            width: "6px",
                            height: "6px",
                            borderRadius: "50%",
                            background: "var(--lp-accent)",
                          }}
                          className="animate-subtle-pulse"
                        />
                      )}
                    </div>
                    <div
                      style={{
                        fontFamily: "var(--font-body)",
                        fontSize: "14px",
                        fontWeight: 700,
                        color: isActive ? "var(--text-primary)" : "var(--text-secondary)",
                        lineHeight: 1.3,
                        marginBottom: "2px",
                        letterSpacing: "-0.01em",
                      }}
                    >
                      {step.title}
                    </div>
                    <div
                      style={{
                        fontFamily: "var(--font-body)",
                        fontSize: "12px",
                        fontWeight: 500,
                        color: "var(--text-muted)",
                      }}
                    >
                      {step.subtitle}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>

          {/* RIGHT — Active step detail card */}
          <div
            style={{
              position: "sticky",
              top: "88px", // below navbar height
            }}
          >
            <div
              style={{
                background: "var(--bg-surface)",
                border: "1px solid var(--lp-border)",
                borderRadius: "20px",
                boxShadow: "var(--shadow-lg)",
                overflow: "hidden",
              }}
            >
              {/* Card top accent bar */}
              <div
                style={{
                  height: "4px",
                  background: `linear-gradient(90deg, var(--lp-accent) 0%, ${
                    active >= 4 ? "var(--lp-profit)" : "var(--lp-accent)"
                  } 100%)`,
                }}
              />

              <div style={{ padding: "32px" }}>
                {/* Step label */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "10px",
                    marginBottom: "20px",
                  }}
                >
                  <div
                    style={{
                      width: "44px",
                      height: "44px",
                      borderRadius: "12px",
                      background: "var(--lp-accent-light)",
                      border: "1px solid rgba(180,83,9,0.2)",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      color: "var(--lp-accent)",
                      flexShrink: 0,
                    }}
                  >
                    {STEP_ICONS[active]}
                  </div>
                  <div>
                    <div
                      style={{
                        fontFamily: "var(--font-mono)",
                        fontSize: "10px",
                        fontWeight: 600,
                        color: "var(--lp-accent)",
                        letterSpacing: "0.08em",
                        textTransform: "uppercase",
                      }}
                    >
                      Stage {PIPELINE_STEPS[active].number} of 06
                    </div>
                    <div
                      style={{
                        fontFamily: "var(--font-body)",
                        fontSize: "18px",
                        fontWeight: 700,
                        color: "var(--text-primary)",
                        letterSpacing: "-0.02em",
                        lineHeight: 1.2,
                      }}
                    >
                      {PIPELINE_STEPS[active].title}
                    </div>
                  </div>
                </div>

                {/* Tagline */}
                <p
                  style={{
                    fontFamily: "var(--font-body)",
                    fontSize: "14.5px",
                    fontWeight: 600,
                    color: "var(--text-primary)",
                    lineHeight: 1.5,
                    marginBottom: "14px",
                  }}
                >
                  {STEP_DETAILS[active].tagline}
                </p>

                {/* Detail */}
                <p
                  style={{
                    fontFamily: "var(--font-body)",
                    fontSize: "13.5px",
                    color: "var(--text-secondary)",
                    lineHeight: 1.7,
                    marginBottom: "24px",
                  }}
                >
                  {STEP_DETAILS[active].detail}
                </p>

                {/* Metric chip */}
                <div
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "8px",
                    padding: "9px 16px",
                    borderRadius: "10px",
                    background: "var(--lp-accent-light)",
                    border: "1px solid rgba(180,83,9,0.18)",
                    marginBottom: "28px",
                  }}
                >
                  <span
                    style={{
                      width: "6px",
                      height: "6px",
                      borderRadius: "50%",
                      background: "var(--lp-accent)",
                      flexShrink: 0,
                    }}
                  />
                  <span
                    style={{
                      fontFamily: "var(--font-mono)",
                      fontSize: "12px",
                      fontWeight: 600,
                      color: "var(--lp-accent)",
                    }}
                  >
                    {STEP_DETAILS[active].metric}
                  </span>
                </div>

                {/* Step navigation */}
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    paddingTop: "20px",
                    borderTop: "1px solid var(--lp-border)",
                  }}
                >
                  <button
                    disabled={active === 0}
                    onClick={() => setActive((v) => Math.max(0, v - 1))}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: "6px",
                      padding: "8px 14px",
                      borderRadius: "8px",
                      fontFamily: "var(--font-body)",
                      fontSize: "13px",
                      fontWeight: 600,
                      color: active === 0 ? "var(--text-muted)" : "var(--text-secondary)",
                      background: "transparent",
                      border: "1px solid var(--lp-border)",
                      cursor: active === 0 ? "not-allowed" : "pointer",
                      opacity: active === 0 ? 0.5 : 1,
                      transition: "all 0.15s ease",
                    }}
                  >
                    <svg width="13" height="13" viewBox="0 0 16 16" fill="none">
                      <path d="M10 4L6 8l4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                    Previous
                  </button>

                  {/* Progress dots */}
                  <div style={{ display: "flex", gap: "5px" }}>
                    {PIPELINE_STEPS.map((_, i) => (
                      <button
                        key={i}
                        onClick={() => setActive(i)}
                        style={{
                          width: i === active ? "20px" : "7px",
                          height: "7px",
                          borderRadius: "999px",
                          background: i <= active ? "var(--lp-accent)" : "var(--lp-border-strong)",
                          border: "none",
                          cursor: "pointer",
                          transition: "all 0.25s ease",
                          padding: 0,
                        }}
                      />
                    ))}
                  </div>

                  <button
                    disabled={active === PIPELINE_STEPS.length - 1}
                    onClick={() =>
                      setActive((v) => Math.min(PIPELINE_STEPS.length - 1, v + 1))
                    }
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: "6px",
                      padding: "8px 14px",
                      borderRadius: "8px",
                      fontFamily: "var(--font-body)",
                      fontSize: "13px",
                      fontWeight: 600,
                      color:
                        active === PIPELINE_STEPS.length - 1
                          ? "var(--text-muted)"
                          : "#fff",
                      background:
                        active === PIPELINE_STEPS.length - 1
                          ? "transparent"
                          : "var(--lp-accent)",
                      border: `1px solid ${
                        active === PIPELINE_STEPS.length - 1
                          ? "var(--lp-border)"
                          : "var(--lp-accent)"
                      }`,
                      cursor:
                        active === PIPELINE_STEPS.length - 1
                          ? "not-allowed"
                          : "pointer",
                      opacity: active === PIPELINE_STEPS.length - 1 ? 0.5 : 1,
                      transition: "all 0.15s ease",
                    }}
                  >
                    Next
                    <svg width="13" height="13" viewBox="0 0 16 16" fill="none">
                      <path d="M6 4l4 4-4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
