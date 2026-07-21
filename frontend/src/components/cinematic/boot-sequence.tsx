"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";

const STEPS = [
  "IDENTITY VERIFIED",
  "TEMPORAL CHANNEL LOCKED",
  "LOADING MARKET DEPARTMENTS",
  "SYNCING RISK ENGINE",
  "ARMING APPROVAL CENTER",
  "TRADING OS ONLINE",
];

export function BootSequence({
  active,
  onComplete,
}: {
  active: boolean;
  onComplete: () => void;
}) {
  const [step, setStep] = useState(0);

  useEffect(() => {
    if (!active) {
      setStep(0);
      return;
    }
    setStep(0);
    const timers: ReturnType<typeof setTimeout>[] = [];
    STEPS.forEach((_, i) => {
      timers.push(setTimeout(() => setStep(i), i * 240));
    });
    timers.push(setTimeout(() => onComplete(), STEPS.length * 240 + 280));
    return () => timers.forEach(clearTimeout);
  }, [active, onComplete]);

  return (
    <AnimatePresence>
      {active && (
        <motion.div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-[#02040a]/96 backdrop-blur-md"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0, scale: 1.04 }}
          transition={{ duration: 0.25 }}
        >
          <div className="pointer-events-none absolute inset-0 jarvis-scanlines opacity-30" />
          <div className="pointer-events-none absolute inset-0 jarvis-grid opacity-20" />

          <motion.div
            className="absolute h-64 w-64 rounded-full border border-cyan-400/20"
            animate={{ rotate: 360, scale: [1, 1.08, 1] }}
            transition={{ rotate: { duration: 8, repeat: Infinity, ease: "linear" }, scale: { duration: 2, repeat: Infinity } }}
          />
          <motion.div
            className="absolute h-48 w-48 rounded-full border border-emerald-400/15"
            animate={{ rotate: -360 }}
            transition={{ duration: 6, repeat: Infinity, ease: "linear" }}
          />

          <div className="relative w-full max-w-md px-6">
            <div className="mb-6 text-center">
              <p className="font-mono text-[10px] uppercase tracking-[0.45em] text-cyan-400/90">
                SmartBuy · Neural Boot
              </p>
              <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
                Initializing Trading OS
              </h2>
            </div>
            <div className="space-y-2 rounded-xl border border-cyan-500/25 bg-black/50 p-4 font-mono text-xs shadow-[0_0_40px_rgba(34,211,238,0.12)]">
              {STEPS.map((label, i) => (
                <motion.div
                  key={label}
                  initial={{ opacity: 0.2, x: -10 }}
                  animate={{
                    opacity: i <= step ? 1 : 0.25,
                    x: 0,
                    color: i < step ? "#4ade80" : i === step ? "#22d3ee" : "#64748b",
                  }}
                  className="flex items-center gap-2"
                >
                  <span className="w-3 text-[10px] opacity-70">
                    {i < step ? "✓" : i === step ? "›" : "·"}
                  </span>
                  {label}
                </motion.div>
              ))}
            </div>
            <div className="mt-4 h-1 overflow-hidden rounded-full bg-white/10">
              <motion.div
                className="h-full bg-gradient-to-r from-cyan-400 via-sky-300 to-emerald-400"
                initial={{ width: "0%" }}
                animate={{ width: `${((step + 1) / STEPS.length) * 100}%` }}
                transition={{ ease: "easeOut", duration: 0.22 }}
              />
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
