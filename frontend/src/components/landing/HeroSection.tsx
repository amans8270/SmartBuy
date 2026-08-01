"use client";

import React from "react";
import Link from "next/link";
import { ShinyGoldText } from "@/components/ui/ShinyGoldText";
import { MagnetButton } from "@/components/ui/MagnetButton";
import { SplashCursor } from "@/components/ui/SplashCursor";
import { StatCounter } from "@/components/ui/StatCounter";
import { ShieldCheck, PlayCircle, Sparkles, TrendingUp, CheckCircle, ArrowRight } from "lucide-react";

export const HeroSection: React.FC = () => {
  return (
    <section className="relative min-h-screen pt-32 pb-20 flex flex-col justify-center overflow-hidden">
      {/* Interactive WebGL Fluid Splash Cursor Effect */}
      <SplashCursor />

      {/* Subtle Warm Grid Background Overlay */}
      <div className="absolute inset-0 warm-grid-pattern opacity-60 pointer-events-none" />

      {/* Warm Ambient Radial Glows */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[600px] h-[350px] bg-amber-500/10 rounded-full blur-[140px] pointer-events-none" />
      <div className="absolute bottom-10 right-10 w-[400px] h-[250px] bg-emerald-500/10 rounded-full blur-[120px] pointer-events-none" />

      <div className="relative z-20 mx-auto max-w-7xl px-6 lg:px-8 text-center">
        {/* Top Institutional Badge */}
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-amber-500/10 border border-amber-500/25 text-amber-300 text-xs font-semibold tracking-wide uppercase mb-8 shadow-lg shadow-amber-500/5">
          <Sparkles className="h-4 w-4 text-amber-400 animate-pulse" />
          <span>Institutional Multi-Agent AI Operating System</span>
        </div>

        {/* Hero Main Headline */}
        <h1 className="text-4xl sm:text-6xl md:text-7xl font-extrabold tracking-tight text-slate-100 max-w-5xl mx-auto leading-[1.15] mb-8">
          The World&apos;s First <ShinyGoldText text="14-Agent AI Engine" /> for Options Trading
        </h1>

        {/* Subtitle */}
        <p className="text-base sm:text-xl text-slate-300 max-w-3xl mx-auto leading-relaxed mb-10 font-normal">
          Zero emotion. Institutional accuracy. 14 specialized AI agents research market structure, conduct adversarial Bull vs. Bear debates, and enforce strict capital rules before recommending high-probability trades.
        </p>

        {/* CTAs */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
          <MagnetButton variant="primary" className="px-8 py-4 text-base font-bold w-full sm:w-auto">
            <Link href="#paper-trading" className="flex items-center gap-2">
              <PlayCircle className="h-5 w-5 text-slate-950" /> Start Paper Trading Free
            </Link>
          </MagnetButton>

          <MagnetButton variant="secondary" className="px-8 py-4 text-base font-bold w-full sm:w-auto">
            <a href="#agents" className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-amber-400" /> Explore 14 AI Agents <ArrowRight className="h-4 w-4" />
            </a>
          </MagnetButton>
        </div>

        {/* Live Glassmorphic Interactive Preview Card */}
        <div className="max-w-4xl mx-auto glass-card-warm p-6 md:p-8 rounded-3xl border-amber-500/30 text-left shadow-2xl relative mb-16">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-amber-500/20 pb-4 mb-6">
            <div className="flex items-center gap-3">
              <div className="flex h-3 w-3 rounded-full bg-emerald-400 animate-ping" />
              <span className="text-xs font-bold text-amber-300 tracking-wider uppercase">Live Trade Opportunity Scan</span>
              <span className="text-xs text-slate-400 font-mono">NIFTY 24,450 CE</span>
            </div>
            <div className="flex items-center gap-2 text-xs font-semibold px-3 py-1 rounded-full bg-emerald-950/70 border border-emerald-500/40 text-emerald-300">
              <ShieldCheck className="h-4 w-4" /> 84.5% AI Consensus Approval
            </div>
          </div>

          {/* Trade Details Bar */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6 bg-slate-950/60 p-4 rounded-xl border border-slate-800">
            <div>
              <div className="text-[11px] text-slate-400 font-medium">Entry Price</div>
              <div className="text-base font-bold text-amber-300 mt-0.5">₹105.00</div>
            </div>
            <div>
              <div className="text-[11px] text-slate-400 font-medium">Stop Loss (Risk)</div>
              <div className="text-base font-bold text-rose-400 mt-0.5">₹80.00 (-25 pts)</div>
            </div>
            <div>
              <div className="text-[11px] text-slate-400 font-medium">Target 1 (Reward)</div>
              <div className="text-base font-bold text-emerald-400 mt-0.5">₹170.00 (+65 pts)</div>
            </div>
            <div>
              <div className="text-[11px] text-slate-400 font-medium">Risk : Reward</div>
              <div className="text-base font-bold text-slate-100 mt-0.5">1 : 2.6</div>
            </div>
          </div>

          {/* Adversarial Consensus Mini Summary */}
          <div className="flex flex-col md:flex-row items-center justify-between gap-4 text-xs text-slate-300 bg-amber-500/5 p-4 rounded-xl border border-amber-500/20">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-amber-400 flex-shrink-0" />
              <span><strong>9 Research Agents</strong> confirmed VWAP breakout + 24,400 Put writing support. <strong>Bear Agent counter</strong> mitigated by tight 25-pt stop.</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle className="h-4 w-4 text-emerald-400" />
              <span className="font-bold text-emerald-300 whitespace-nowrap">Constitution Gate Passed</span>
            </div>
          </div>
        </div>

        {/* Quantitative Metrics Bar */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6 glass-panel p-6 rounded-2xl border-amber-500/20 max-w-4xl mx-auto">
          <StatCounter value="14" label="Specialized AI Agents" sublabel="Research + Debate + Decision" />
          <StatCounter value="78.4%" label="Paper Win-Rate" sublabel="1,480+ Backtested Trades" />
          <StatCounter value="15:20 IST" label="Auto-Exit Rule" sublabel="Zero Overnight Gap Risk" />
          <StatCounter value="₹10,00,000" label="Virtual Capital" sublabel="Risk-Free Sandbox" />
        </div>
      </div>
    </section>
  );
};
