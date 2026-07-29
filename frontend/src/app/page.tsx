"use client";

import dynamic from "next/dynamic";
import { motion, useReducedMotion } from "framer-motion";
import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import { TimeWarpOverlay } from "@/components/cinematic/time-warp";
import { CircularLinks } from "@/components/cinematic/circular-links";

const LandingScene = dynamic(
  () =>
    import("@/components/cinematic/landing-scene").then((m) => m.LandingScene),
  { ssr: false, loading: () => <div className="absolute inset-0 bg-[#02040a]" /> },
);

export default function LandingPage() {
  const router = useRouter();
  const reduce = useReducedMotion();
  const [collapsing, setCollapsing] = useState(false);
  const [warping, setWarping] = useState(false);

  const go = () => {
    if (reduce) {
      router.push("/login");
      return;
    }
    setCollapsing(true);
    window.setTimeout(() => setWarping(true), 380);
  };

  const onWarpDone = useCallback(() => {
    router.push("/login?from=portal");
  }, [router]);

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#02040a] selection:bg-cyan-500/30 selection:text-cyan-200">
      <LandingScene collapsing={collapsing} />

      {/* Top HUD Status Bar */}
      <div className="pointer-events-none absolute inset-0 z-[1]">
        <div className="absolute left-6 top-6 flex items-center gap-3 font-mono text-[10px] uppercase tracking-[0.45em] text-cyan-300/60">
          <span className="relative flex h-2 w-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-cyan-400 opacity-75" />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-cyan-400 jarvis-link-blink" />
          </span>
          SmartBuy // JARVIS TRADING OS
        </div>
        <div className="absolute right-6 top-6 flex items-center gap-3 font-mono text-[10px] uppercase tracking-[0.35em] text-cyan-300/50">
          <span className="hidden sm:inline text-cyan-400/30">FASTAPI CORE · 12ms</span>
          <span className="inline-block h-1.5 w-1.5 rounded-full bg-emerald-400 jarvis-link-blink" style={{ animationDelay: "0.4s" }} />
          LINK ACTIVE
        </div>

        {/* Bottom Telemetry Ticker */}
        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 flex items-center gap-6 font-mono text-[9px] uppercase tracking-[0.4em] text-cyan-400/40">
          <span className="hidden md:inline">REGIME: <strong className="text-cyan-300">BULLISH VOLATILE</strong></span>
          <span className="text-cyan-500/20">•</span>
          <span>UPSTOX: <strong className="text-emerald-400">CONNECTED</strong></span>
          <span className="text-cyan-500/20">•</span>
          <span className="hidden md:inline">RISK GUARD: <strong className="text-cyan-300">CONSTITUTION ACTIVE</strong></span>
        </div>
      </div>

      {/* Floating Holographic Feature Chips */}
      {!reduce && !collapsing && (
        <div className="pointer-events-none absolute inset-0 z-10 hidden lg:block overflow-hidden">
          {/* Top Left Feature */}
          <motion.div
            initial={{ opacity: 0, x: -30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.8, delay: 0.3 }}
            className="absolute top-1/4 left-[10%] max-w-xs rounded-xl border border-cyan-500/20 bg-black/40 p-3.5 backdrop-blur-md shadow-[0_0_20px_rgba(34,211,238,0.08)]"
          >
            <div className="flex items-center gap-2 font-mono text-[10px] font-bold uppercase tracking-wider text-cyan-300">
              <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 jarvis-core-pulse" />
              AI Multi-Agent Debate
            </div>
            <p className="mt-1 text-[11px] text-slate-400 leading-relaxed">
              Bull vs Bear agent debate with Gemini & Groq LLMs reaching consensus before trade execution.
            </p>
          </motion.div>

          {/* Top Right Feature */}
          <motion.div
            initial={{ opacity: 0, x: 30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.8, delay: 0.5 }}
            className="absolute top-1/4 right-[10%] max-w-xs rounded-xl border border-cyan-500/20 bg-black/40 p-3.5 backdrop-blur-md shadow-[0_0_20px_rgba(34,211,238,0.08)]"
          >
            <div className="flex items-center gap-2 font-mono text-[10px] font-bold uppercase tracking-wider text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 jarvis-core-pulse" />
              Realtime Upstox Stream
            </div>
            <p className="mt-1 text-[11px] text-slate-400 leading-relaxed">
              Sub-millisecond WebSocket ticks for NIFTY, BANKNIFTY & Equities with live paper execution.
            </p>
          </motion.div>

          {/* Bottom Left Feature */}
          <motion.div
            initial={{ opacity: 0, x: -30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.8, delay: 0.7 }}
            className="absolute bottom-1/4 left-[12%] max-w-xs rounded-xl border border-cyan-500/20 bg-black/40 p-3.5 backdrop-blur-md shadow-[0_0_20px_rgba(34,211,238,0.08)]"
          >
            <div className="flex items-center gap-2 font-mono text-[10px] font-bold uppercase tracking-wider text-amber-300">
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400 jarvis-core-pulse" />
              Constitution Risk Guard
            </div>
            <p className="mt-1 text-[11px] text-slate-400 leading-relaxed">
              Strict max daily drawdown limits & position sizing rules preventing rogue trades automatically.
            </p>
          </motion.div>

          {/* Bottom Right Feature */}
          <motion.div
            initial={{ opacity: 0, x: 30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.8, delay: 0.9 }}
            className="absolute bottom-1/4 right-[12%] max-w-xs rounded-xl border border-cyan-500/20 bg-black/40 p-3.5 backdrop-blur-md shadow-[0_0_20px_rgba(34,211,238,0.08)]"
          >
            <div className="flex items-center gap-2 font-mono text-[10px] font-bold uppercase tracking-wider text-indigo-300">
              <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 jarvis-core-pulse" />
              Institutional Analytics
            </div>
            <p className="mt-1 text-[11px] text-slate-400 leading-relaxed">
              Sharpe ratio, drawdowns, market regime classification, and replay simulation mode.
            </p>
          </motion.div>
        </div>
      )}

      {/* Main Reactor Center */}
      <div className="relative z-10 flex min-h-screen items-center justify-center">
        <motion.div
          className="relative flex flex-col items-center"
          initial={{ opacity: 0, scale: 0.85, y: 24 }}
          animate={{
            opacity: collapsing ? 0 : 1,
            scale: collapsing ? 0.6 : 1,
            y: collapsing ? -30 : 0,
          }}
          transition={{ duration: collapsing ? 0.35 : 0.9, ease: [0.22, 1, 0.36, 1] }}
        >
          {!reduce && !collapsing && (
            <CircularLinks className="z-0 scale-100 sm:scale-110" />
          )}

          <motion.button
            type="button"
            onClick={go}
            disabled={collapsing || warping}
            aria-label="Let’s Make Money"
            className="group relative z-10 isolate cursor-pointer disabled:cursor-wait"
            whileHover={reduce ? undefined : { scale: 1.07 }}
            whileTap={reduce ? undefined : { scale: 0.95 }}
          >
            <span className="absolute -inset-10 -z-10 rounded-full bg-cyan-400/20 blur-3xl jarvis-orb-pulse" />
            <span className="absolute -inset-3 -z-10 rounded-full border border-cyan-400/50 jarvis-ring-spin jarvis-ring-breathe" />
            <span className="absolute -inset-6 -z-10 rounded-full border border-cyan-300/30 jarvis-ring-spin-rev" />

            {/* inner blinking tick ring */}
            <span
              className="absolute -inset-1 -z-10 rounded-full jarvis-ring-spin"
              style={{ animationDuration: "6s" }}
            >
              {Array.from({ length: 16 }).map((_, i) => (
                <span
                  key={i}
                  className="absolute left-1/2 top-0 h-1.5 w-px origin-[50%_calc(3.75rem+2px)] bg-cyan-200/70 sm:origin-[50%_calc(4.5rem+2px)]"
                  style={{
                    transform: `translateX(-50%) rotate(${(i / 16) * 360}deg)`,
                    opacity: i % 2 === 0 ? 1 : 0.35,
                  }}
                />
              ))}
            </span>

            <span className="relative flex h-[8.5rem] w-[8.5rem] items-center justify-center rounded-full border border-cyan-300/70 bg-[radial-gradient(circle_at_35%_30%,rgba(165,243,252,0.45),rgba(8,47,73,0.9)_55%,rgba(2,6,23,0.98))] shadow-[0_0_50px_rgba(34,211,238,0.6),inset_0_0_35px_rgba(34,211,238,0.35)] transition-all duration-300 group-hover:shadow-[0_0_80px_rgba(34,211,238,0.9),inset_0_0_50px_rgba(34,211,238,0.5)] group-hover:border-cyan-200 sm:h-40 sm:w-40">
              <span className="absolute inset-2 rounded-full border border-cyan-200/30" />
              <span className="absolute inset-[18%] rounded-full border border-cyan-100/45 jarvis-core-pulse" />

              {/* orbiting blink dots on button edge */}
              {!reduce &&
                Array.from({ length: 8 }).map((_, i) => {
                  const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
                  const r = 52;
                  return (
                    <span
                      key={i}
                      className="absolute h-1.5 w-1.5 rounded-full bg-cyan-200 jarvis-link-blink sm:h-2 sm:w-2"
                      style={{
                        left: `calc(50% + ${Math.cos(a) * r}px)`,
                        top: `calc(50% + ${Math.sin(a) * r}px)`,
                        transform: "translate(-50%, -50%)",
                        animationDelay: `${(i / 8) * 1.2}s`,
                        animationDuration: "1.2s",
                      }}
                    />
                  );
                })}

              <span className="px-3 text-center font-mono text-xs font-bold uppercase leading-tight tracking-[0.2em] text-cyan-50 drop-shadow-[0_0_14px_rgba(34,211,238,1)] sm:text-sm">
                Let’s
                <br />
                Make
                <br />
                Money
              </span>
            </span>
          </motion.button>

          <motion.div
            className="relative z-10 mt-10 flex flex-col items-center gap-1.5"
            animate={reduce ? undefined : { opacity: [0.4, 1, 0.4] }}
            transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
          >
            <p className="font-mono text-[10px] uppercase tracking-[0.55em] text-cyan-200/60">
              Click Core to Launch OS
            </p>
            <div className="flex items-center gap-1.5 font-mono text-[9px] text-cyan-400/40">
              <span>INITIALIZE PORTAL</span>
              <span className="h-1 w-1 rounded-full bg-cyan-400 jarvis-link-blink" />
            </div>
          </motion.div>
        </motion.div>
      </div>

      <TimeWarpOverlay
        active={warping}
        label="OPENING TEMPORAL LINK · AUTH GATE"
        tone="cyan"
        durationMs={850}
        onComplete={onWarpDone}
      />
    </div>
  );
}

