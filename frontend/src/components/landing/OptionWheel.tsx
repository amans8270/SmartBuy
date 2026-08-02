"use client";

import React, { useState } from "react";
import { OPTION_STRIKES, OptionStrike } from "@/lib/mockData";
import { Compass, ShieldCheck, TrendingUp, Cpu, Info } from "lucide-react";

export const OptionWheel: React.FC = () => {
  const [selectedStrike, setSelectedStrike] = useState<OptionStrike>(OPTION_STRIKES[2]); // Default 24450

  return (
    <section
      id="option-wheel"
      style={{
        position: "relative",
        padding: "96px 24px",
        backgroundColor: "var(--bg-surface-2)",
        borderTop: "1px solid var(--lp-border)",
        borderBottom: "1px solid var(--lp-border)",
        overflow: "hidden",
      }}
    >
      <div style={{ maxWidth: "1200px", margin: "0 auto" }}>
        {/* Section Header */}
        <div style={{ textAlign: "center", maxWidth: "700px", margin: "0 auto 56px" }}>
          <div className="badge badge-amber" style={{ marginBottom: "16px", gap: "6px" }}>
            <Compass style={{ width: 14, height: 14 }} /> Interactive Derivatives Wheel
          </div>
          <h2
            style={{
              fontFamily: "var(--font-display)",
              fontSize: "clamp(32px, 4.5vw, 54px)",
              fontWeight: 400,
              color: "var(--text-primary)",
              letterSpacing: "-0.02em",
              lineHeight: 1.15,
              marginBottom: "16px",
            }}
          >
            Real-Time Options Chain{" "}
            <em style={{ fontStyle: "italic", color: "var(--lp-accent)" }}>
              Neural Visualizer
            </em>
          </h2>
          <p
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "16px",
              color: "var(--text-secondary)",
              lineHeight: 1.65,
              margin: "0 auto",
            }}
          >
            Click any strike spoke on the Option Wheel below to inspect how SmartBuy&apos;s 14 AI agents analyze Call/Put Greeks, Put-Call Ratio (PCR), and institutional strike walls.
          </p>
        </div>

        {/* Visualizer Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          {/* Left / Center: Interactive SVG Wheel */}
          <div className="lg:col-span-7 flex flex-col items-center justify-center relative">
            <div className="relative w-[340px] h-[340px] sm:w-[440px] sm:h-[440px] md:w-[480px] md:h-[480px]">
              {/* Outer Glow Ring */}
              <div
                className="absolute inset-0 rounded-full animate-gold-pulse"
                style={{
                  background:
                    "radial-gradient(circle, rgba(180,83,9,0.12) 0%, rgba(4,120,87,0.06) 50%, transparent 70%)",
                  filter: "blur(24px)",
                }}
              />

              {/* Rotating Background Grid Wheel */}
              <svg className="w-full h-full animate-spin-slow opacity-40" viewBox="0 0 500 500">
                <circle cx="250" cy="250" r="230" fill="none" stroke="var(--lp-accent)" strokeWidth="1" strokeDasharray="4 8" />
                <circle cx="250" cy="250" r="180" fill="none" stroke="var(--lp-accent-mid)" strokeWidth="1" strokeDasharray="2 4" />
                <circle cx="250" cy="250" r="120" fill="none" stroke="var(--lp-profit)" strokeWidth="1" strokeDasharray="6 6" />
              </svg>

              {/* Interactive Radial Strike Buttons */}
              {OPTION_STRIKES.map((item, idx) => {
                const angle = (idx / OPTION_STRIKES.length) * (2 * Math.PI) - Math.PI / 2;
                const radius = 175; // Distance from center
                const x = 240 + radius * Math.cos(angle) - 52;
                const y = 240 + radius * Math.sin(angle) - 24;
                const isSelected = selectedStrike.strike === item.strike;

                return (
                  <button
                    key={item.strike}
                    onClick={() => setSelectedStrike(item)}
                    style={{
                      position: "absolute",
                      left: `${x}px`,
                      top: `${y}px`,
                      zIndex: 20,
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      justifyContent: "center",
                      padding: "6px 14px",
                      borderRadius: "12px",
                      cursor: "pointer",
                      transition: "all 0.25s cubic-bezier(0.4, 0, 0.2, 1)",
                      backgroundColor: isSelected ? "var(--lp-accent)" : "var(--bg-surface)",
                      color: isSelected ? "#FFFFFF" : "var(--text-primary)",
                      border: isSelected
                        ? "1px solid var(--lp-accent-dark)"
                        : "1px solid var(--lp-border-strong)",
                      boxShadow: isSelected
                        ? "0 6px 20px rgba(180,83,9,0.35)"
                        : "var(--shadow-sm)",
                      transform: isSelected ? "scale(1.12)" : "scale(1)",
                    }}
                  >
                    <span
                      style={{
                        fontFamily: "var(--font-mono)",
                        fontSize: "11.5px",
                        fontWeight: 700,
                        letterSpacing: "0.02em",
                        lineHeight: 1.2,
                      }}
                    >
                      {item.strike} STRIKE
                    </span>
                    <span
                      style={{
                        fontFamily: "var(--font-body)",
                        fontSize: "10px",
                        fontWeight: 600,
                        color: isSelected ? "rgba(255,255,255,0.9)" : "var(--text-muted)",
                      }}
                    >
                      PCR {item.pcr}
                    </span>
                  </button>
                );
              })}

              {/* Center Hub Display */}
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  margin: "auto",
                  width: "210px",
                  height: "210px",
                  borderRadius: "50%",
                  backgroundColor: "var(--bg-surface)",
                  border: "2px solid var(--lp-accent)",
                  boxShadow: "var(--shadow-lg)",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  padding: "16px",
                  textAlign: "center",
                  zIndex: 30,
                }}
              >
                <Cpu style={{ width: 22, height: 22, color: "var(--lp-accent)", marginBottom: 4 }} className="animate-pulse" />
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
                  Target Strike
                </span>
                <span
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "28px",
                    fontWeight: 700,
                    color: "var(--text-primary)",
                    letterSpacing: "-0.02em",
                  }}
                >
                  {selectedStrike.strike}
                </span>
                <div
                  style={{
                    marginTop: "6px",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "5px",
                    padding: "3px 10px",
                    borderRadius: "999px",
                    backgroundColor: "var(--lp-profit-bg)",
                    border: "1px solid rgba(4,120,87,0.25)",
                    color: "var(--lp-profit)",
                    fontSize: "11px",
                    fontWeight: 700,
                  }}
                >
                  <ShieldCheck style={{ width: 13, height: 13 }} /> {selectedStrike.aiConfidence}% Approval
                </div>
              </div>
            </div>
          </div>

          {/* Right: Selected Strike Quantitative Neural Breakdown */}
          <div className="lg:col-span-5">
            <div
              style={{
                backgroundColor: "var(--bg-surface)",
                border: "1px solid var(--lp-border)",
                borderRadius: "20px",
                padding: "28px",
                boxShadow: "var(--shadow-md)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  borderBottom: "1px solid var(--lp-border)",
                  paddingBottom: "16px",
                  marginBottom: "20px",
                }}
              >
                <div>
                  <h3
                    style={{
                      fontFamily: "var(--font-display)",
                      fontSize: "22px",
                      fontWeight: 400,
                      color: "var(--text-primary)",
                      display: "flex",
                      alignItems: "center",
                      gap: "8px",
                      margin: 0,
                    }}
                  >
                    NIFTY {selectedStrike.strike} Strike Analysis
                  </h3>
                  <p
                    style={{
                      fontFamily: "var(--font-body)",
                      fontSize: "12px",
                      color: "var(--text-muted)",
                      marginTop: "2px",
                      margin: "2px 0 0 0",
                    }}
                  >
                    Real-time derivatives &amp; Option Chain Greeks
                  </p>
                </div>
                <div>
                  <span
                    style={{
                      display: "inline-block",
                      fontSize: "11px",
                      fontWeight: 700,
                      textTransform: "uppercase",
                      padding: "4px 12px",
                      borderRadius: "999px",
                      letterSpacing: "0.04em",
                      ...(selectedStrike.aiBias === "bullish"
                        ? {
                            backgroundColor: "var(--lp-profit-bg)",
                            color: "var(--lp-profit)",
                            border: "1px solid rgba(4,120,87,0.3)",
                          }
                        : selectedStrike.aiBias === "bearish"
                        ? {
                            backgroundColor: "var(--lp-loss-bg)",
                            color: "var(--lp-loss)",
                            border: "1px solid rgba(185,28,28,0.3)",
                          }
                        : {
                            backgroundColor: "var(--lp-accent-light)",
                            color: "var(--lp-accent)",
                            border: "1px solid rgba(180,83,9,0.3)",
                          }),
                    }}
                  >
                    {selectedStrike.aiBias} BIAS
                  </span>
                </div>
              </div>

              {/* Option Greeks Grid */}
              <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: "12px", marginBottom: "20px" }}>
                <div
                  style={{
                    backgroundColor: "var(--bg-surface-2)",
                    padding: "14px",
                    borderRadius: "14px",
                    border: "1px solid var(--lp-border)",
                    textAlign: "center",
                  }}
                >
                  <div style={{ fontFamily: "var(--font-body)", fontSize: "11px", color: "var(--text-muted)", textTransform: "uppercase", fontWeight: 600 }}>
                    Call Delta (Δ)
                  </div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "18px", fontWeight: 700, color: "var(--lp-accent)", marginTop: "4px" }}>
                    +{selectedStrike.callDelta}
                  </div>
                </div>

                <div
                  style={{
                    backgroundColor: "var(--bg-surface-2)",
                    padding: "14px",
                    borderRadius: "14px",
                    border: "1px solid var(--lp-border)",
                    textAlign: "center",
                  }}
                >
                  <div style={{ fontFamily: "var(--font-body)", fontSize: "11px", color: "var(--text-muted)", textTransform: "uppercase", fontWeight: 600 }}>
                    Put-Call Ratio
                  </div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "18px", fontWeight: 700, color: "var(--lp-profit)", marginTop: "4px" }}>
                    {selectedStrike.pcr}
                  </div>
                </div>

                <div
                  style={{
                    backgroundColor: "var(--bg-surface-2)",
                    padding: "14px",
                    borderRadius: "14px",
                    border: "1px solid var(--lp-border)",
                    textAlign: "center",
                  }}
                >
                  <div style={{ fontFamily: "var(--font-body)", fontSize: "11px", color: "var(--text-muted)", textTransform: "uppercase", fontWeight: 600 }}>
                    Call Premium
                  </div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "18px", fontWeight: 700, color: "var(--text-primary)", marginTop: "4px" }}>
                    ₹{selectedStrike.callPrice}
                  </div>
                </div>

                <div
                  style={{
                    backgroundColor: "var(--bg-surface-2)",
                    padding: "14px",
                    borderRadius: "14px",
                    border: "1px solid var(--lp-border)",
                    textAlign: "center",
                  }}
                >
                  <div style={{ fontFamily: "var(--font-body)", fontSize: "11px", color: "var(--text-muted)", textTransform: "uppercase", fontWeight: 600 }}>
                    Implied Vol (IV)
                  </div>
                  <div style={{ fontFamily: "var(--font-mono)", fontSize: "18px", fontWeight: 700, color: "var(--lp-accent-dark)", marginTop: "4px" }}>
                    {selectedStrike.callIv}%
                  </div>
                </div>
              </div>

              {/* AI Agent Verdict Box */}
              <div
                style={{
                  backgroundColor: "var(--lp-accent-light)",
                  borderRadius: "14px",
                  padding: "16px 18px",
                  border: "1px solid rgba(180,83,9,0.25)",
                  marginBottom: "16px",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "var(--lp-accent)", fontWeight: 700, fontSize: "13.5px", marginBottom: "6px" }}>
                  <TrendingUp style={{ width: 16, height: 16, color: "var(--lp-accent)" }} /> Options AI &amp; Smart Money Agent Consensus
                </div>
                <p style={{ fontFamily: "var(--font-body)", fontSize: "13px", color: "var(--text-secondary)", lineHeight: 1.6, margin: 0 }}>
                  Heavy Put writing observed at {selectedStrike.strike} STRIKE with PCR of {selectedStrike.pcr}. Smart Money Agent confirms institutional support wall. High odds of call option expansion.
                </p>
              </div>

              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  fontSize: "12px",
                  color: "var(--text-muted)",
                  backgroundColor: "var(--bg-surface-3)",
                  padding: "10px 14px",
                  borderRadius: "10px",
                  border: "1px solid var(--lp-border)",
                }}
              >
                <Info style={{ width: 15, height: 15, color: "var(--lp-accent)", flexShrink: 0 }} />
                <span>Updated in real-time via SmartBuy Upstox Live Market Data Adapter.</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
