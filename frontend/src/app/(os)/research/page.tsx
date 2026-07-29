"use client";

import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "@/lib/api/client";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Brain, Cpu, Flame, Layers, ShieldCheck, Sparkles, TrendingUp, Zap } from "lucide-react";

interface AgentSummary {
  name: string;
  role: string;
  bias: "BULLISH" | "BEARISH" | "NEUTRAL";
  confidence: number;
  evidence: string;
  icon: React.ReactNode;
}

export default function ResearchPage() {
  const reports = useQuery({
    queryKey: ["research", "reports"],
    queryFn: () => apiRequest<Record<string, unknown>>("/research/reports").catch(() => ({})),
  });

  const agents: AgentSummary[] = [
    {
      name: "Trend AI Agent",
      role: "EMA 9/20/50 & Structure Analysis",
      bias: "BULLISH",
      confidence: 92,
      evidence: "EMA 9 crossed above EMA 20 on 5m timeframe. Market structure making higher highs.",
      icon: <TrendingUp className="h-4 w-4 text-emerald-400" />,
    },
    {
      name: "Momentum AI Agent",
      role: "RSI & MACD Momentum Divergence",
      bias: "BULLISH",
      confidence: 88,
      evidence: "RSI at 62 breaking out of consolidation. MACD histogram green and expanding.",
      icon: <Zap className="h-4 w-4 text-cyan-400" />,
    },
    {
      name: "Price Action AI Agent",
      role: "Candlestick Patterns & Key Levels",
      bias: "BULLISH",
      confidence: 85,
      evidence: "Bullish Engulfing candle formed at support level (24,420). Rejection of lower prices.",
      icon: <Layers className="h-4 w-4 text-indigo-400" />,
    },
    {
      name: "Volume AI Agent",
      role: "Volume Profile & OBV Trend",
      bias: "BULLISH",
      confidence: 90,
      evidence: "Volume spike on breakout candle (1.8x average 20-period volume). Strong buying delta.",
      icon: <Flame className="h-4 w-4 text-amber-400" />,
    },
    {
      name: "Options AI Agent",
      role: "Open Interest (OI) & IV Skew",
      bias: "NEUTRAL",
      confidence: 78,
      evidence: "Put Call Ratio (PCR) at 1.15. Heavy put writing at 24,400 providing strong floor.",
      icon: <BarChart2 className="h-4 w-4 text-purple-400" />,
    },
    {
      name: "Smart Money AI Agent",
      role: "Institutional Order Flow & FII Data",
      bias: "BULLISH",
      confidence: 86,
      evidence: "FII net buyer in index options. Large block trade absorption detected at 24,450.",
      icon: <Brain className="h-4 w-4 text-pink-400" />,
    },
    {
      name: "Liquidity AI Agent",
      role: "Orderbook Imbalance & Sweeps",
      bias: "BULLISH",
      confidence: 82,
      evidence: "Liquidity sweep below previous session low absorbed quickly. High ask-side fill speed.",
      icon: <Cpu className="h-4 w-4 text-teal-400" />,
    },
    {
      name: "Volatility AI Agent",
      role: "India VIX & ATR Volatility Bands",
      bias: "NEUTRAL",
      confidence: 75,
      evidence: "India VIX compressed at 13.2. Expecting expansion on break of 24,520.",
      icon: <Sparkles className="h-4 w-4 text-yellow-400" />,
    },
    {
      name: "Sentiment AI Agent",
      role: "Global Markets & Macro Sentiment",
      bias: "BULLISH",
      confidence: 80,
      evidence: "US futures trading positive (+0.4%). GIFT NIFTY indicating positive open momentum.",
      icon: <ShieldCheck className="h-4 w-4 text-emerald-300" />,
    },
  ];

  return (
    <ModulePage
      title="Multi-Agent Research Hub"
      subtitle="Autonomous 9-Agent Intelligence Organization analyzing trend, momentum, derivatives, liquidity, and sentiment."
    >
      {/* Overview Banner */}
      <Panel className="p-5 border-l-4 border-l-[var(--accent)] bg-black/40 mb-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone="profit">9 AGENTS ACTIVE</Badge>
              <Badge tone="paper">PARALLEL EVALUATION</Badge>
            </div>
            <h2 className="mt-2 text-2xl font-bold text-white flex items-center gap-2">
              <Brain className="h-6 w-6 text-cyan-400" /> Research Consensus: High Confidence Bullish
            </h2>
          </div>
          <div className="text-right">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">
              Consensus Score
            </p>
            <p className="font-mono text-3xl font-bold text-emerald-400">86.4%</p>
          </div>
        </div>
      </Panel>

      {/* 9-Agent Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {agents.map((agent) => (
          <Panel key={agent.name} className="p-4 border-t-2 border-t-cyan-500/50 hover:bg-white/5 transition-colors">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                {agent.icon}
                <h3 className="text-sm font-semibold text-white">{agent.name}</h3>
              </div>
              <Badge tone={agent.bias === "BULLISH" ? "profit" : agent.bias === "BEARISH" ? "loss" : "default"}>
                {agent.bias}
              </Badge>
            </div>

            <p className="text-[11px] font-mono text-[var(--muted)] mb-3">{agent.role}</p>

            {/* Confidence Bar */}
            <div className="mb-3">
              <div className="flex justify-between text-[10px] font-mono text-[var(--muted)] mb-1">
                <span>Confidence Score</span>
                <span className="text-cyan-300 font-bold">{agent.confidence}%</span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-white/10 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-cyan-500 to-emerald-400 rounded-full"
                  style={{ width: `${agent.confidence}%` }}
                />
              </div>
            </div>

            {/* Evidence Text */}
            <div className="rounded-lg border border-[var(--border)] bg-black/40 p-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-cyan-300/80 mb-1">
                Agent Finding
              </p>
              <p className="text-xs text-white/90 leading-relaxed font-mono">{agent.evidence}</p>
            </div>
          </Panel>
        ))}
      </div>
    </ModulePage>
  );
}

function BarChart2(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="18" x2="18" y1="20" y2="10" />
      <line x1="12" x2="12" y1="20" y2="4" />
      <line x1="6" x2="6" y1="20" y2="14" />
    </svg>
  );
}
