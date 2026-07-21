"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";

type WarpPhase = "idle" | "engage" | "streak" | "exit";

export type TimeWarpTone = "cyan" | "amber" | "emerald";

const TONE: Record<
  TimeWarpTone,
  { core: string; glow: string; streak: string; flash: string }
> = {
  cyan: {
    core: "from-cyan-300 via-sky-400 to-blue-600",
    glow: "rgba(34,211,238,0.55)",
    streak: "bg-cyan-200",
    flash: "bg-cyan-100",
  },
  amber: {
    core: "from-amber-200 via-orange-400 to-rose-600",
    glow: "rgba(251,191,36,0.5)",
    streak: "bg-amber-100",
    flash: "bg-amber-50",
  },
  emerald: {
    core: "from-emerald-200 via-cyan-400 to-teal-700",
    glow: "rgba(52,211,153,0.5)",
    streak: "bg-emerald-100",
    flash: "bg-white",
  },
};

export function TimeWarpOverlay({
  active,
  label = "TEMPORAL LINK ENGAGED",
  tone = "cyan",
  durationMs = 900,
  onComplete,
}: {
  active: boolean;
  label?: string;
  tone?: TimeWarpTone;
  durationMs?: number;
  onComplete?: () => void;
}) {
  const reduce = useReducedMotion();
  const [phase, setPhase] = useState<WarpPhase>("idle");
  const palette = TONE[tone];

  useEffect(() => {
    if (!active) {
      setPhase("idle");
      return;
    }

    if (reduce) {
      onComplete?.();
      return;
    }

    setPhase("engage");
    const t1 = window.setTimeout(() => setPhase("streak"), durationMs * 0.22);
    const t2 = window.setTimeout(() => setPhase("exit"), durationMs * 0.72);
    const t3 = window.setTimeout(() => onComplete?.(), durationMs);

    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
      window.clearTimeout(t3);
    };
  }, [active, durationMs, onComplete, reduce]);

  const streaks = Array.from({ length: 28 }, (_, i) => i);

  return (
    <AnimatePresence>
      {active && !reduce && (
        <motion.div
          className="pointer-events-none fixed inset-0 z-[200] overflow-hidden"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.12 }}
        >
          <motion.div
            className="absolute inset-0 bg-[#02040a]"
            animate={{
              opacity: phase === "exit" ? 1 : phase === "streak" ? 0.92 : 0.55,
            }}
            transition={{ duration: 0.18 }}
          />

          <motion.div
            className="absolute left-1/2 top-1/2 h-[140vmax] w-[140vmax] -translate-x-1/2 -translate-y-1/2 rounded-full"
            style={{
              background: `radial-gradient(circle, ${palette.glow} 0%, transparent 55%)`,
            }}
            initial={{ scale: 0.15, opacity: 0 }}
            animate={{
              scale: phase === "exit" ? 8 : phase === "streak" ? 2.4 : 0.9,
              opacity: phase === "exit" ? 0 : 1,
              rotate: phase === "streak" ? 40 : 0,
            }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          />

          <div className="absolute inset-0 flex items-center justify-center">
            <motion.div
              className={`h-40 w-40 rounded-full bg-gradient-to-br ${palette.core} blur-[1px]`}
              style={{
                boxShadow: `0 0 80px ${palette.glow}, inset 0 0 40px rgba(255,255,255,0.35)`,
              }}
              animate={{
                scale: phase === "engage" ? [0.4, 1.15, 1] : phase === "streak" ? [1, 0.35] : 6,
                opacity: phase === "exit" ? 0 : 1,
                rotate: phase === "streak" ? 180 : 0,
              }}
              transition={{ duration: 0.45, ease: "easeInOut" }}
            />
          </div>

          <div className="absolute inset-0 origin-center">
            {streaks.map((i) => {
              const angle = (i / streaks.length) * 360;
              const delay = (i % 7) * 0.02;
              const len = 35 + (i % 5) * 12;
              return (
                <motion.div
                  key={i}
                  className={`absolute left-1/2 top-1/2 h-[2px] w-[${len}vmax] origin-left ${palette.streak}`}
                  style={{
                    width: `${len}vmax`,
                    rotate: `${angle}deg`,
                    background: `linear-gradient(90deg, transparent, rgba(255,255,255,0.95), transparent)`,
                    boxShadow: `0 0 12px ${palette.glow}`,
                  }}
                  initial={{ scaleX: 0, opacity: 0, x: 0 }}
                  animate={{
                    scaleX: phase === "idle" ? 0 : [0, 1.4, 2.2],
                    opacity: phase === "exit" ? 0 : [0, 1, 0.15],
                    x: phase === "streak" ? ["0vmax", "8vmax", "22vmax"] : 0,
                  }}
                  transition={{
                    duration: 0.55,
                    delay,
                    ease: [0.33, 1, 0.68, 1],
                  }}
                />
              );
            })}
          </div>

          <motion.div
            className={`absolute inset-0 ${palette.flash}`}
            initial={{ opacity: 0 }}
            animate={{
              opacity: phase === "exit" ? [0, 0.95, 0] : phase === "streak" ? [0, 0.12, 0] : 0,
            }}
            transition={{ duration: 0.28 }}
          />

          <div className="absolute inset-0 opacity-30 mix-blend-screen [background-image:repeating-linear-gradient(0deg,transparent,transparent_2px,rgba(255,255,255,0.35)_3px)]" />

          <motion.div
            className="absolute inset-x-0 bottom-[18%] text-center"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: phase === "exit" ? 0 : 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            <p className="font-mono text-[10px] uppercase tracking-[0.55em] text-cyan-100/90">
              {label}
            </p>
            <div className="mx-auto mt-3 h-px w-48 overflow-hidden bg-white/10">
              <motion.div
                className="h-full bg-gradient-to-r from-transparent via-cyan-200 to-transparent"
                animate={{ x: ["-100%", "100%"] }}
                transition={{ duration: 0.45, repeat: Infinity, ease: "linear" }}
              />
            </div>
          </motion.div>

          <div className="pointer-events-none absolute inset-0 jarvis-scanlines opacity-40" />
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export function useTimeWarpNavigate(
  navigate: () => void,
  opts?: { durationMs?: number },
) {
  const reduce = useReducedMotion();
  const [warping, setWarping] = useState(false);
  const durationMs = opts?.durationMs ?? 900;

  const trigger = () => {
    if (reduce) {
      navigate();
      return;
    }
    setWarping(true);
  };

  const onComplete = () => {
    navigate();
  };

  return { warping, trigger, onComplete, durationMs, setWarping };
}
