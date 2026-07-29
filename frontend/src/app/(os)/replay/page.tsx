"use client";

import { useState } from "react";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { Clock, FastForward, Play, RotateCcw, SkipForward, Square } from "lucide-react";

export default function ReplayPage() {
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [progress, setProgress] = useState(35);
  const [date, setDate] = useState("2026-07-24");
  const [symbol, setSymbol] = useState("NIFTY");

  const togglePlay = () => {
    setIsPlaying((prev) => !prev);
    if (!isPlaying) {
      toast.success(`Started replay session (${speed}x speed)`);
    } else {
      toast.message("Replay session paused");
    }
  };

  const handleReset = () => {
    setIsPlaying(false);
    setProgress(0);
    toast.message("Replay session reset to 09:15 IST");
  };

  return (
    <ModulePage
      title="Historical Tick Replay Engine"
      subtitle="Replay past trading sessions at high speed to backtest AI Governor decision workflows and strategy scanners."
    >
      {/* Session Selection & Status Hero */}
      <Panel className="p-5 border-l-4 border-l-teal-500 bg-teal-500/5 mb-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone={isPlaying ? "profit" : "warn"}>
                {isPlaying ? "REPLAY RUNNING" : "REPLAY PAUSED"}
              </Badge>
              <Badge tone="paper">TICK-BY-TICK SIMULATION</Badge>
            </div>
            <h2 className="mt-2 text-2xl font-bold text-white flex items-center gap-2">
              <Clock className="h-6 w-6 text-teal-400" /> Historical Session: {symbol} ({date})
            </h2>
            <p className="text-xs text-[var(--muted)] mt-1 font-mono">
              Replay Time: 10:42:15 IST · Total Ticks Processed: 48,250
            </p>
          </div>

          <div className="flex items-center gap-2">
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              className="rounded-lg border border-[var(--border)] bg-black/40 px-3 py-1.5 font-mono text-xs text-white outline-none"
            />
            {["NIFTY", "BANKNIFTY"].map((s) => (
              <Button
                key={s}
                size="sm"
                variant={symbol === s ? "default" : "secondary"}
                onClick={() => setSymbol(s)}
                className="font-semibold text-xs"
              >
                {s}
              </Button>
            ))}
          </div>
        </div>
      </Panel>

      {/* Media-Player Control Console */}
      <Panel className="p-6 border-t-2 border-t-cyan-500">
        <div className="flex flex-col gap-4">
          {/* Progress Scrubber Bar */}
          <div>
            <div className="flex justify-between text-xs font-mono text-[var(--muted)] mb-1">
              <span>09:15 IST (Market Open)</span>
              <span className="text-cyan-300 font-bold">10:42 IST (35% Completed)</span>
              <span>15:30 IST (Market Close)</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              value={progress}
              onChange={(e) => setProgress(Number(e.target.value))}
              className="w-full h-2 rounded-lg bg-white/10 accent-[var(--accent)] cursor-pointer"
            />
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center justify-between gap-4 pt-2">
            <div className="flex items-center gap-2">
              <Button
                size="lg"
                onClick={togglePlay}
                className={`flex items-center gap-2 font-semibold ${
                  isPlaying ? "bg-rose-600 hover:bg-rose-700 text-white" : "bg-emerald-600 hover:bg-emerald-700 text-white"
                }`}
              >
                {isPlaying ? <Square className="h-4 w-4 fill-current" /> : <Play className="h-4 w-4 fill-current" />}
                <span>{isPlaying ? "Pause Replay" : "Play Session"}</span>
              </Button>

              <Button variant="secondary" size="lg" onClick={handleReset} className="flex items-center gap-1.5">
                <RotateCcw className="h-4 w-4" /> Reset
              </Button>

              <Button
                variant="secondary"
                size="lg"
                onClick={() => setProgress((p) => Math.min(100, p + 5))}
                className="flex items-center gap-1.5"
              >
                <SkipForward className="h-4 w-4" /> Step +5m
              </Button>
            </div>

            {/* Speed Selector */}
            <div className="flex items-center gap-1.5 border border-[var(--border)] bg-black/40 p-1 rounded-lg">
              <span className="text-xs font-mono text-[var(--muted)] px-2">Speed:</span>
              {[1, 2, 5, 10, 50].map((s) => (
                <Button
                  key={s}
                  size="sm"
                  variant={speed === s ? "default" : "ghost"}
                  onClick={() => {
                    setSpeed(s);
                    toast.info(`Playback speed set to ${s}x`);
                  }}
                  className="font-mono text-xs px-2.5 py-1 h-7"
                >
                  {s}x
                </Button>
              ))}
            </div>
          </div>
        </div>
      </Panel>
    </ModulePage>
  );
}
