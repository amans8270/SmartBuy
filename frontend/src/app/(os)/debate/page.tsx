"use client";

import { useQuery } from "@tanstack/react-query";
import { apiRequest } from "@/lib/api/client";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle, Bot, CheckCircle2, Flame, ShieldAlert, Sparkles, TrendingDown, TrendingUp } from "lucide-react";

interface DebateTurn {
  speaker: "Bull Agent" | "Bear Agent" | "Risk Arbiter";
  argument: string;
  points: string[];
  confidence: number;
}

export default function DebatePage() {
  const debateData = useQuery({
    queryKey: ["debate", "latest"],
    queryFn: () => apiRequest<Record<string, unknown>>("/debate/latest").catch(() => ({})),
  });

  const debateTurns: DebateTurn[] = [
    {
      speaker: "Bull Agent",
      argument: "Strong trend continuation thesis backed by 5m EMA cross and PCR put writing at 24,400.",
      points: [
        "EMA 9 > EMA 20 on 5m timeframe",
        "Put Call Ratio (PCR) at 1.15 showing strong floor",
        "Breakout volume 1.8x 20-period average",
      ],
      confidence: 88,
    },
    {
      speaker: "Bear Agent",
      argument: "Counter-thesis: Overhead resistance at 24,550 and upcoming US CPI inflation release risk.",
      points: [
        "Major call open interest resistance at 24,550",
        "RSI near overbought territory (68)",
        "Macro event risk ahead",
      ],
      confidence: 42,
    },
    {
      speaker: "Risk Arbiter",
      argument: "Verdict: APPROVED WITH STRICT RISK LOCK. Target 1: 24,520 (before resistance), SL: 24,410.",
      points: [
        "Risk-to-Reward ratio: 1 : 2.4",
        "Position size limited to 2% max portfolio risk",
        "Mandatory 15:20 IST exit enforced",
      ],
      confidence: 90,
    },
  ];

  return (
    <ModulePage
      title="Adversarial Debate Arena"
      subtitle="Bull Agent vs Bear Agent adversarial debate evaluated by Risk Arbiter before trade approval."
    >
      {/* Debate Verdict Header */}
      <Panel className="p-5 border-l-4 border-l-emerald-500 bg-emerald-500/5 mb-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone="profit">DEBATE COMPLETE</Badge>
              <Badge tone="paper">CONSENSUS REACHED</Badge>
            </div>
            <h2 className="mt-2 text-2xl font-bold text-white flex items-center gap-2">
              <Sparkles className="h-6 w-6 text-emerald-400" /> Verdict: Bullish Advantage (76% vs 24%)
            </h2>
            <p className="text-xs text-[var(--muted)] mt-1 font-mono">
              Symbol: NIFTY26JUL24500CE · Recommended Side: BULLISH BUY
            </p>
          </div>

          <div className="text-right">
            <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">
              Arbiter Quality Score
            </p>
            <p className="font-mono text-3xl font-bold text-emerald-400">9.1 / 10</p>
          </div>
        </div>
      </Panel>

      {/* Debate Arena Transcript */}
      <div className="space-y-4">
        {debateTurns.map((turn) => {
          const isBull = turn.speaker === "Bull Agent";
          const isBear = turn.speaker === "Bear Agent";
          const isArbiter = turn.speaker === "Risk Arbiter";

          return (
            <Panel
              key={turn.speaker}
              className={`p-5 border ${
                isBull
                  ? "border-emerald-500/30 bg-emerald-500/5"
                  : isBear
                  ? "border-rose-500/30 bg-rose-500/5"
                  : "border-cyan-500/30 bg-cyan-500/5"
              }`}
            >
              <div className="flex items-center justify-between mb-3 border-b border-[var(--border)] pb-2">
                <div className="flex items-center gap-2.5">
                  {isBull && <TrendingUp className="h-5 w-5 text-emerald-400" />}
                  {isBear && <TrendingDown className="h-5 w-5 text-rose-400" />}
                  {isArbiter && <Bot className="h-5 w-5 text-cyan-400" />}
                  <h3 className="text-base font-bold text-white">{turn.speaker}</h3>
                </div>

                <Badge tone={isBull ? "profit" : isBear ? "loss" : "warn"}>
                  {turn.confidence}% Confidence
                </Badge>
              </div>

              <p className="text-sm font-semibold text-white/90 mb-3">{turn.argument}</p>

              {/* Key Bullet Points */}
              <div className="rounded-lg border border-[var(--border)] bg-black/40 p-3">
                <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium mb-2">
                  Key Supporting Evidences
                </p>
                <ul className="space-y-1.5">
                  {turn.points.map((pt) => (
                    <li key={pt} className="flex items-center gap-2 text-xs font-mono text-white/80">
                      <CheckCircle2 className={`h-3.5 w-3.5 ${isBull ? "text-emerald-400" : isBear ? "text-rose-400" : "text-cyan-400"}`} />
                      <span>{pt}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </Panel>
          );
        })}
      </div>
    </ModulePage>
  );
}
