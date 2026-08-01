import React from "react";
import { Navbar } from "@/components/landing/Navbar";
import { HeroSection } from "@/components/landing/HeroSection";
import { OptionWheel } from "@/components/landing/OptionWheel";
import { AgentGrid } from "@/components/landing/AgentGrid";
import { DebateArena } from "@/components/landing/DebateArena";
import { PipelineSection } from "@/components/landing/PipelineSection";
import { PaperTradingSection } from "@/components/landing/PaperTradingSection";
import { ConstitutionSection } from "@/components/landing/ConstitutionSection";
import { Footer } from "@/components/landing/Footer";

export const metadata = {
  title: "SmartBuy AI Trading OS — 14-Agent AI Engine for Options Trading",
  description: "Institutional multi-agent AI operating system for quantitative Indian options trading. Features 14 specialized AI agents, adversarial debate engine, risk constitution, and paper trading.",
};

export default function LandingPage() {
  return (
    <main className="min-h-screen bg-[#0b0e14] text-slate-100 selection:bg-amber-500/30 selection:text-white relative">
      <Navbar />
      <HeroSection />
      <OptionWheel />
      <AgentGrid />
      <DebateArena />
      <PipelineSection />
      <PaperTradingSection />
      <ConstitutionSection />
      <Footer />
    </main>
  );
}
