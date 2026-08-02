import React from "react";
import { TickerBar } from "@/components/landing/TickerBar";
import { Navbar } from "@/components/landing/Navbar";
import { HeroSection } from "@/components/landing/HeroSection";
import { OptionWheel } from "@/components/landing/OptionWheel";
import { AgentGrid } from "@/components/landing/AgentGrid";
import { DebateArena } from "@/components/landing/DebateArena";
import { PipelineSection } from "@/components/landing/PipelineSection";
import { PaperTradingSection } from "@/components/landing/PaperTradingSection";
import { ConstitutionSection } from "@/components/landing/ConstitutionSection";
import { Footer } from "@/components/landing/Footer";
import { SmoothScroll } from "@/components/landing/SmoothScroll";

export const metadata = {
  title: "SmartBuy AI Trading OS — 14-Agent AI Engine for Options Trading",
  description:
    "Institutional multi-agent AI operating system for quantitative Indian options trading. 14 specialized AI agents, adversarial debate engine, risk constitution, and paper trading.",
};

export default function LandingPage() {
  return (
    <SmoothScroll>
      <main
        style={{
          minHeight: "100vh",
          backgroundColor: "var(--bg-primary)",
          color: "var(--text-primary)",
          fontFamily: "var(--font-body)",
          overflowX: "hidden",
        }}
      >
        <TickerBar />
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
    </SmoothScroll>
  );
}
