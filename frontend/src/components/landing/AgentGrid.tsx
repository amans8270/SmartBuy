"use client";

import React, { useState } from "react";
import { AGENTS_DATA, AgentData } from "@/lib/mockData";
import { SpotlightGlassCard } from "@/components/ui/SpotlightGlassCard";
import { ShinyGoldText } from "@/components/ui/ShinyGoldText";
import { Sparkles, Brain, Shield, X, Code, CheckCircle, Flame } from "lucide-react";

export const AgentGrid: React.FC = () => {
  const [activeCategory, setActiveCategory] = useState<string>("all");
  const [selectedAgent, setSelectedAgent] = useState<AgentData | null>(null);

  const filteredAgents = AGENTS_DATA.filter((agent) => {
    if (activeCategory === "all") return true;
    return agent.category === activeCategory;
  });

  return (
    <section id="agents" className="relative py-24 px-6 lg:px-8 bg-slate-950/40">
      <div className="mx-auto max-w-7xl">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto mb-14">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/25 text-amber-400 text-xs font-semibold uppercase tracking-wider mb-4">
            <Brain className="h-3.5 w-3.5" /> Neural Committee Architecture
          </div>
          <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-slate-100 mb-6">
            Meet the <ShinyGoldText text="14 Specialized AI Agents" />
          </h2>
          <p className="text-slate-300 text-base md:text-lg leading-relaxed">
            SmartBuy replaces guesswork with a dedicated committee of domain-expert AI agents. Click any agent card to inspect its system prompt and quantitative domain metrics.
          </p>
        </div>

        {/* Category Tabs */}
        <div className="flex flex-wrap items-center justify-center gap-2 mb-12">
          {[
            { id: "all", label: "All 14 Agents" },
            { id: "research", label: "9 Research Agents" },
            { id: "debate", label: "3 Debate Agents" },
            { id: "governance", label: "AI Governor" },
            { id: "coaching", label: "Mentor AI" },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveCategory(tab.id)}
              className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all duration-200 cursor-pointer ${
                activeCategory === tab.id
                  ? "bg-amber-500 text-slate-950 shadow-lg shadow-amber-500/20"
                  : "bg-slate-900/80 text-slate-300 border border-slate-800 hover:border-amber-500/30 hover:text-amber-300"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Agents Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredAgents.map((agent) => (
            <SpotlightGlassCard
              key={agent.id}
              onClick={() => setSelectedAgent(agent)}
              className="cursor-pointer group hover:scale-[1.02]"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-400 group-hover:bg-amber-500 group-hover:text-slate-950 transition-colors">
                    <Sparkles className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-slate-100 group-hover:text-amber-300 transition-colors">
                      {agent.name}
                    </h3>
                    <span className="text-[11px] text-amber-400/90 font-medium">{agent.role}</span>
                  </div>
                </div>
                <span className="text-[10px] font-extrabold uppercase px-2.5 py-0.5 rounded-full bg-slate-800 text-amber-300 border border-amber-500/20">
                  {agent.badge}
                </span>
              </div>

              <p className="text-xs text-slate-300 leading-relaxed mb-4 line-clamp-2">
                {agent.description}
              </p>

              {/* Metrics preview pills */}
              <div className="flex flex-wrap gap-1.5 pt-3 border-t border-amber-500/10">
                {agent.metrics.slice(0, 2).map((m, i) => (
                  <span key={i} className="text-[10px] bg-slate-950/80 text-slate-300 px-2 py-0.5 rounded-md border border-slate-800">
                    {m}
                  </span>
                ))}
                <span className="text-[10px] font-bold text-emerald-400 ml-auto flex items-center gap-1">
                  <CheckCircle className="h-3 w-3" /> {agent.accuracy}% Win Acc.
                </span>
              </div>
            </SpotlightGlassCard>
          ))}
        </div>

        {/* Modal Drawer for Agent Deep Inspection */}
        {selectedAgent && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-fadeIn">
            <div className="relative w-full max-w-2xl glass-card-warm p-6 md:p-8 rounded-3xl border-amber-500/40 shadow-2xl">
              <button
                onClick={() => setSelectedAgent(null)}
                className="absolute top-6 right-6 p-2 rounded-xl bg-slate-800/80 text-slate-400 hover:text-white hover:bg-slate-700 cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>

              <div className="flex items-center gap-3 mb-4">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-500/20 border border-amber-500/40 text-amber-400">
                  <Brain className="h-6 w-6" />
                </div>
                <div>
                  <h3 className="text-xl font-bold text-slate-100">{selectedAgent.name}</h3>
                  <span className="text-xs text-amber-400 font-medium">{selectedAgent.role}</span>
                </div>
              </div>

              <p className="text-sm text-slate-300 mb-6">{selectedAgent.description}</p>

              {/* System Prompt Code Box */}
              <div className="mb-6">
                <div className="flex items-center gap-2 text-xs font-semibold text-amber-400 mb-2">
                  <Code className="h-4 w-4" /> System Prompt Directive
                </div>
                <div className="bg-slate-950 p-4 rounded-xl border border-slate-800 font-mono text-xs text-amber-200/90 leading-relaxed overflow-x-auto">
                  {selectedAgent.systemPrompt}
                </div>
              </div>

              {/* Live Insight Output */}
              <div className="mb-6 bg-amber-500/10 p-4 rounded-xl border border-amber-500/20">
                <div className="flex items-center gap-2 text-xs font-bold text-amber-300 mb-1">
                  <Flame className="h-4 w-4 text-amber-400" /> Live Sample Insight Output
                </div>
                <p className="text-xs text-slate-200 italic">&ldquo;{selectedAgent.sampleInsight}&rdquo;</p>
              </div>

              {/* Metrics Grid */}
              <div>
                <div className="text-xs font-semibold text-slate-300 mb-2">Domain Metrics Checked</div>
                <div className="flex flex-wrap gap-2">
                  {selectedAgent.metrics.map((metric, i) => (
                    <span key={i} className="text-xs bg-slate-900 text-amber-300 px-3 py-1.5 rounded-lg border border-amber-500/30">
                      {metric}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
};
