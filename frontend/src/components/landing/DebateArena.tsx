"use client";

import React, { useState } from "react";
import { ShinyGoldText } from "@/components/ui/ShinyGoldText";
import { ShieldAlert, TrendingUp, ShieldCheck, Scale, AlertTriangle } from "lucide-react";

export const DebateArena: React.FC = () => {
  const [scenario, setScenario] = useState<"bullish" | "trap">("bullish");

  return (
    <section id="debate" className="relative py-24 px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/25 text-amber-400 text-xs font-semibold uppercase tracking-wider mb-4">
            <Scale className="h-3.5 w-3.5" /> Adversarial Trial System
          </div>
          <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-slate-100 mb-6">
            The Bull vs. Bear <ShinyGoldText text="Debate Engine" />
          </h2>
          <p className="text-slate-300 text-base md:text-lg leading-relaxed">
            Before any trade reaches the user, SmartBuy forces an adversarial debate. The Bull Agent builds the upside case, the Bear Agent searches for traps, and the Risk Auditor calculates invalidation bounds.
          </p>
        </div>

        {/* Interactive Scenario Toggle */}
        <div className="flex justify-center mb-12">
          <div className="inline-flex p-1.5 rounded-2xl bg-slate-900 border border-amber-500/20">
            <button
              onClick={() => setScenario("bullish")}
              className={`px-6 py-2.5 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                scenario === "bullish"
                  ? "bg-amber-500 text-slate-950 shadow-md shadow-amber-500/20"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Scenario A: High-Probability Bull Breakout
            </button>
            <button
              onClick={() => setScenario("trap")}
              className={`px-6 py-2.5 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                scenario === "trap"
                  ? "bg-rose-500 text-white shadow-md shadow-rose-500/20"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              Scenario B: Discovered Bull Trap (Rejected Trade)
            </button>
          </div>
        </div>

        {/* 3-Column Debate Cards */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* 1. Bull Case Card */}
          <div className="glass-card-emerald p-6 rounded-2xl border-emerald-500/30 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4 border-b border-emerald-500/20 pb-3">
                <div className="flex items-center gap-2 text-emerald-400 font-bold text-base">
                  <TrendingUp className="h-5 w-5" /> Bull Case Agent
                </div>
                <span className="text-xs font-extrabold text-emerald-300 bg-emerald-950/80 px-2.5 py-0.5 rounded-full border border-emerald-500/40">
                  {scenario === "bullish" ? "Confidence 92%" : "Confidence 60%"}
                </span>
              </div>
              <p className="text-xs text-slate-300 mb-4 font-semibold">
                {scenario === "bullish"
                  ? "Bullish Thesis: NIFTY 15m higher-low structure confirmed with 2.3x volume expansion at VWAP."
                  : "Bullish Thesis: Price broke above 24,480 resistance line."}
              </p>
              <ul className="space-y-2 text-xs text-slate-300 mb-6">
                <li className="flex items-start gap-2">
                  <span className="text-emerald-400 font-bold">•</span>
                  <span>Heavy Put writing (+8.4M contracts) at 24,400 strike support.</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-emerald-400 font-bold">•</span>
                  <span>ADX indicator at 34.2 shows strong accelerating trend.</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-emerald-400 font-bold">•</span>
                  <span>Estimated Reward-to-Risk ratio: 1 : 2.8.</span>
                </li>
              </ul>
            </div>
            <div className="text-[11px] font-bold text-emerald-400 bg-emerald-950/50 p-2.5 rounded-lg border border-emerald-500/30 text-center">
              STANCE: AGGRESSIVE BUY
            </div>
          </div>

          {/* 2. Bear Case Card */}
          <div className="glass-card-rose p-6 rounded-2xl border-rose-500/30 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4 border-b border-rose-500/20 pb-3">
                <div className="flex items-center gap-2 text-rose-400 font-bold text-base">
                  <ShieldAlert className="h-5 w-5" /> Bear Case Agent
                </div>
                <span className="text-xs font-extrabold text-rose-300 bg-rose-950/80 px-2.5 py-0.5 rounded-full border border-rose-500/40">
                  {scenario === "bullish" ? "Counter 18%" : "Counter 88% (HIGH)"}
                </span>
              </div>
              <p className="text-xs text-slate-300 mb-4 font-semibold">
                {scenario === "bullish"
                  ? "Adversary Audit: Minor overhead call writing at 24,500 CE, but risk mitigated by tight stop."
                  : "Adversary Counter: Major Bull Trap! 24,500 Call writing wall is massive (12.1M OI). RSI showing hidden divergence."}
              </p>
              <ul className="space-y-2 text-xs text-slate-300 mb-6">
                <li className="flex items-start gap-2">
                  <span className="text-rose-400 font-bold">•</span>
                  <span>{scenario === "bullish" ? "Option IV low (28% percentile)." : "High theta decay risk near 3:00 PM."}</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-rose-400 font-bold">•</span>
                  <span>{scenario === "bullish" ? "No RSI divergence detected." : "Bearish MACD crossover on 5m chart."}</span>
                </li>
              </ul>
            </div>
            <div className={`text-[11px] font-bold p-2.5 rounded-lg border text-center ${
              scenario === "bullish"
                ? "bg-slate-900 text-slate-400 border-slate-800"
                : "bg-rose-950 text-rose-300 border-rose-500/40"
            }`}>
              {scenario === "bullish" ? "STANCE: MINOR COUNTER" : "STANCE: TRAP DETECTED (REJECT)"}
            </div>
          </div>

          {/* 3. Risk Auditor Card */}
          <div className="glass-card-warm p-6 rounded-2xl border-amber-500/30 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4 border-b border-amber-500/20 pb-3">
                <div className="flex items-center gap-2 text-amber-400 font-bold text-base">
                  <ShieldCheck className="h-5 w-5" /> Risk Auditor Agent
                </div>
                <span className="text-xs font-extrabold text-amber-300 bg-amber-950/80 px-2.5 py-0.5 rounded-full border border-amber-500/40">
                  {scenario === "bullish" ? "Passed (84.5%)" : "FAILED (42.0%)"}
                </span>
              </div>
              <p className="text-xs text-slate-300 mb-4 font-semibold">
                {scenario === "bullish"
                  ? "Risk Envelope: Trade passes capital safety checks. Stop loss at 24,410 (-25 pts). 1.2% capital risk."
                  : "Risk Invalidation: Setup fails minimum confidence threshold (42% < 75%). Risk-Reward skewed 1:0.9."}
              </p>
              <div className="bg-slate-950 p-3 rounded-xl border border-slate-800 text-xs text-slate-300 mb-4">
                <div className="flex justify-between mb-1">
                  <span>Mandatory Auto-Exit:</span>
                  <span className="font-bold text-amber-400">15:20 IST</span>
                </div>
                <div className="flex justify-between">
                  <span>Max Drawdown Shield:</span>
                  <span className="font-bold text-emerald-400">Active</span>
                </div>
              </div>
            </div>
            <div className={`text-[11px] font-bold p-2.5 rounded-lg border text-center ${
              scenario === "bullish"
                ? "bg-emerald-950/80 text-emerald-300 border-emerald-500/40"
                : "bg-rose-950/80 text-rose-300 border-rose-500/40"
            }`}>
              {scenario === "bullish" ? "VERDICT: APPROVED FOR USER" : "VERDICT: AUTO-REJECTED BY RISK GATE"}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
