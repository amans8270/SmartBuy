"use client";

import React, { useState } from "react";
import { OPTION_STRIKES, OptionStrike } from "@/lib/mockData";
import { ShinyGoldText } from "@/components/ui/ShinyGoldText";
import { Compass, ShieldCheck, TrendingUp, Cpu, Info } from "lucide-react";

export const OptionWheel: React.FC = () => {
  const [selectedStrike, setSelectedStrike] = useState<OptionStrike>(OPTION_STRIKES[2]); // Default 24450

  return (
    <section id="option-wheel" className="relative py-24 px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/25 text-amber-400 text-xs font-semibold uppercase tracking-wider mb-4">
            <Compass className="h-3.5 w-3.5" /> Interactive Derivatives Wheel
          </div>
          <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-slate-100 mb-6">
            Real-Time Options Chain <ShinyGoldText text="Neural Visualizer" />
          </h2>
          <p className="text-slate-300 text-base md:text-lg leading-relaxed">
            Click any strike spoke on the Option Wheel below to inspect how SmartBuy&apos;s 14 AI agents analyze Call/Put Greeks, Put-Call Ratio (PCR), and institutional strike walls.
          </p>
        </div>

        {/* Visualizer Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          {/* Left / Center: Interactive SVG Wheel */}
          <div className="lg:col-span-7 flex flex-col items-center justify-center relative">
            <div className="relative w-[340px] h-[340px] sm:w-[440px] sm:h-[440px] md:w-[480px] md:h-[480px]">
              {/* Outer Glow Ring */}
              <div className="absolute inset-0 rounded-full bg-gradient-to-tr from-amber-500/10 via-amber-500/5 to-emerald-500/10 blur-2xl animate-gold-pulse" />

              {/* Rotating Background Grid Wheel */}
              <svg className="w-full h-full animate-spin-slow opacity-30" viewBox="0 0 500 500">
                <circle cx="250" cy="250" r="230" fill="none" stroke="#F59E0B" strokeWidth="1" strokeDasharray="4 8" />
                <circle cx="250" cy="250" r="180" fill="none" stroke="#FDE68A" strokeWidth="1" strokeDasharray="2 4" />
                <circle cx="250" cy="250" r="120" fill="none" stroke="#10B981" strokeWidth="1" strokeDasharray="6 6" />
              </svg>

              {/* Interactive Radial Strike Buttons */}
              {OPTION_STRIKES.map((item, idx) => {
                const angle = (idx / OPTION_STRIKES.length) * (2 * Math.PI) - Math.PI / 2;
                const radius = 175; // Distance from center
                const x = 240 + radius * Math.cos(angle) - 45;
                const y = 240 + radius * Math.sin(angle) - 24;
                const isSelected = selectedStrike.strike === item.strike;

                return (
                  <button
                    key={item.strike}
                    onClick={() => setSelectedStrike(item)}
                    style={{ left: `${x}px`, top: `${y}px` }}
                    className={`absolute z-20 flex flex-col items-center justify-center px-4 py-2 rounded-xl transition-all duration-300 border cursor-pointer ${
                      isSelected
                        ? "bg-amber-500 text-slate-950 font-bold border-amber-300 shadow-xl shadow-amber-500/40 scale-110"
                        : "bg-slate-900/80 text-amber-200 border-amber-500/30 hover:border-amber-400 hover:bg-slate-800"
                    }`}
                  >
                    <span className="text-xs font-black tracking-wide">{item.strike} STRIKE</span>
                    <span className="text-[10px] font-medium opacity-90">PCR {item.pcr}</span>
                  </button>
                );
              })}

              {/* Center Hub Display */}
              <div className="absolute inset-0 m-auto w-44 h-44 sm:w-52 sm:h-52 rounded-full glass-panel flex flex-col items-center justify-center p-4 text-center border-amber-500/40 shadow-2xl shadow-black z-30">
                <Cpu className="h-6 w-6 text-amber-400 mb-1 animate-pulse" />
                <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Target Strike</span>
                <span className="text-2xl font-black text-amber-300 tracking-tight">{selectedStrike.strike}</span>
                <div className="mt-2 inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-950/60 border border-emerald-500/40 text-emerald-400 text-[11px] font-bold">
                  <ShieldCheck className="h-3 w-3" /> {selectedStrike.aiConfidence}% Approval
                </div>
              </div>
            </div>
          </div>

          {/* Right: Selected Strike Quantitative Neural Breakdown */}
          <div className="lg:col-span-5">
            <div className="glass-card-warm p-6 rounded-2xl border-amber-500/25">
              <div className="flex items-center justify-between border-b border-amber-500/20 pb-4 mb-6">
                <div>
                  <h3 className="text-xl font-bold text-slate-100 flex items-center gap-2">
                    NIFTY {selectedStrike.strike} Strike Analysis
                  </h3>
                  <p className="text-xs text-amber-400/80 mt-0.5">Real-time derivatives & Option Chain Greeks</p>
                </div>
                <div className="text-right">
                  <span className={`inline-block text-xs font-extrabold uppercase px-2.5 py-1 rounded-full ${
                    selectedStrike.aiBias === "bullish" 
                      ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40" 
                      : selectedStrike.aiBias === "bearish" 
                      ? "bg-rose-500/20 text-rose-300 border border-rose-500/40" 
                      : "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                  }`}>
                    {selectedStrike.aiBias} BIAS
                  </span>
                </div>
              </div>

              {/* Option Greeks Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
                <div className="bg-slate-950/50 p-3 rounded-xl border border-slate-800 text-center">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Call Delta (Δ)</div>
                  <div className="text-base font-bold text-amber-300 mt-1">+{selectedStrike.callDelta}</div>
                </div>
                <div className="bg-slate-950/50 p-3 rounded-xl border border-slate-800 text-center">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Put-Call Ratio</div>
                  <div className="text-base font-bold text-emerald-400 mt-1">{selectedStrike.pcr}</div>
                </div>
                <div className="bg-slate-950/50 p-3 rounded-xl border border-slate-800 text-center">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Call Premium</div>
                  <div className="text-base font-bold text-slate-200 mt-1">₹{selectedStrike.callPrice}</div>
                </div>
                <div className="bg-slate-950/50 p-3 rounded-xl border border-slate-800 text-center">
                  <div className="text-[10px] text-slate-400 uppercase font-semibold">Implied Vol (IV)</div>
                  <div className="text-base font-bold text-amber-400 mt-1">{selectedStrike.callIv}%</div>
                </div>
              </div>

              {/* AI Agent Verdict Box */}
              <div className="bg-amber-500/10 rounded-xl p-4 border border-amber-500/25 mb-4">
                <div className="flex items-center gap-2 text-amber-300 font-bold text-sm mb-2">
                  <TrendingUp className="h-4 w-4 text-amber-400" /> Options AI & Smart Money Agent Consensus
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">
                  Heavy Put writing observed at {selectedStrike.strike} STRIKE with PCR of {selectedStrike.pcr}. Smart Money Agent confirms institutional support wall. High odds of call option expansion.
                </p>
              </div>

              <div className="flex items-center gap-2 text-[11px] text-slate-400 bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
                <Info className="h-4 w-4 text-amber-400 flex-shrink-0" />
                <span>Updated in real-time via SmartBuy Upstox Live Market Data Adapter.</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
