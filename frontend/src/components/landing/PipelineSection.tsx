"use client";

import React, { useState } from "react";
import { PIPELINE_STEPS } from "@/lib/mockData";
import { ShinyGoldText } from "@/components/ui/ShinyGoldText";
import { GitCommit, ArrowRight, CheckCircle2 } from "lucide-react";

export const PipelineSection: React.FC = () => {
  const [activeStep, setActiveStep] = useState<number>(0);

  return (
    <section className="relative py-24 px-6 lg:px-8 bg-slate-950/40">
      <div className="mx-auto max-w-7xl">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/25 text-amber-400 text-xs font-semibold uppercase tracking-wider mb-4">
            <GitCommit className="h-3.5 w-3.5" /> Systematic Consensus Engine
          </div>
          <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-slate-100 mb-6">
            How SmartBuy Recommends <ShinyGoldText text="Winning Trades" />
          </h2>
          <p className="text-slate-300 text-base md:text-lg leading-relaxed">
            Every trade recommendation passes through a rigorous 6-step consensus pipeline. Nothing is left to emotion or black-box algorithms.
          </p>
        </div>

        {/* Stepper Buttons */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mb-12">
          {PIPELINE_STEPS.map((step, idx) => {
            const isActive = activeStep === idx;
            return (
              <button
                key={step.number}
                onClick={() => setActiveStep(idx)}
                className={`p-4 rounded-xl text-left transition-all duration-300 border cursor-pointer ${
                  isActive
                    ? "bg-amber-500 text-slate-950 border-amber-300 shadow-lg shadow-amber-500/20 font-bold scale-105"
                    : "bg-slate-900/60 text-slate-300 border-slate-800 hover:border-amber-500/30 hover:bg-slate-800"
                }`}
              >
                <div className="text-xs opacity-75 font-mono mb-1">STEP {step.number}</div>
                <div className="text-xs font-bold truncate">{step.subtitle}</div>
              </button>
            );
          })}
        </div>

        {/* Active Step Feature Showcase */}
        <div className="glass-card-warm p-8 rounded-3xl border-amber-500/30 max-w-4xl mx-auto flex flex-col md:flex-row items-center justify-between gap-8">
          <div className="space-y-4 max-w-xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/15 text-amber-300 text-xs font-mono font-bold">
              STAGE {PIPELINE_STEPS[activeStep].number} OF 06
            </div>
            <h3 className="text-2xl md:text-3xl font-bold text-slate-100">
              {PIPELINE_STEPS[activeStep].title}
            </h3>
            <p className="text-slate-300 text-sm md:text-base leading-relaxed">
              {PIPELINE_STEPS[activeStep].description}
            </p>
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400 pt-2">
              <CheckCircle2 className="h-4 w-4" /> Hardcoded Institutional Rule Verified
            </div>
          </div>

          <div className="flex flex-col items-center justify-center p-6 bg-slate-950/80 rounded-2xl border border-slate-800 text-center w-full md:w-64">
            <div className="text-4xl font-black text-amber-400 font-mono mb-2">
              {PIPELINE_STEPS[activeStep].number}
            </div>
            <span className="text-xs font-bold text-slate-300 uppercase tracking-wider">
              {PIPELINE_STEPS[activeStep].subtitle}
            </span>
          </div>
        </div>
      </div>
    </section>
  );
};
