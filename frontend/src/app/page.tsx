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
    <div className="relative min-h-screen overflow-hidden bg-[#02040a]">
      <LandingScene collapsing={collapsing} />

      <div className="pointer-events-none absolute inset-0 z-[1]">
        <div className="absolute left-6 top-6 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.45em] text-cyan-300/50">
          <span className="inline-block h-1.5 w-1.5 rounded-full bg-cyan-300 jarvis-link-blink" />
          SmartBuy // JARVIS
        </div>
        <div className="absolute right-6 top-6 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.35em] text-cyan-300/40">
          LINK ACTIVE
          <span
            className="inline-block h-1.5 w-1.5 rounded-full bg-emerald-300 jarvis-link-blink"
            style={{ animationDelay: "0.4s" }}
          />
        </div>
        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 font-mono text-[9px] uppercase tracking-[0.5em] text-cyan-500/30">
          Continuous neural link
        </div>
      </div>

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
            whileHover={reduce ? undefined : { scale: 1.05 }}
            whileTap={reduce ? undefined : { scale: 0.97 }}
          >
            <span className="absolute -inset-10 -z-10 rounded-full bg-cyan-400/15 blur-3xl jarvis-orb-pulse" />
            <span className="absolute -inset-3 -z-10 rounded-full border border-cyan-400/40 jarvis-ring-spin jarvis-ring-breathe" />
            <span className="absolute -inset-6 -z-10 rounded-full border border-cyan-300/20 jarvis-ring-spin-rev" />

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

            <span className="relative flex h-[7.5rem] w-[7.5rem] items-center justify-center rounded-full border border-cyan-300/60 bg-[radial-gradient(circle_at_35%_30%,rgba(165,243,252,0.4),rgba(8,47,73,0.85)_55%,rgba(2,6,23,0.95))] shadow-[0_0_40px_rgba(34,211,238,0.5),inset_0_0_30px_rgba(34,211,238,0.3)] transition-shadow group-hover:shadow-[0_0_70px_rgba(34,211,238,0.8),inset_0_0_40px_rgba(34,211,238,0.4)] sm:h-36 sm:w-36">
              <span className="absolute inset-2 rounded-full border border-cyan-200/25" />
              <span className="absolute inset-[18%] rounded-full border border-cyan-100/40 jarvis-core-pulse" />

              {/* orbiting blink dots on button edge */}
              {!reduce &&
                Array.from({ length: 8 }).map((_, i) => {
                  const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
                  const r = 46;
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

              <span className="px-3 text-center font-mono text-[11px] font-semibold uppercase leading-tight tracking-[0.18em] text-cyan-50 drop-shadow-[0_0_12px_rgba(34,211,238,0.9)] sm:text-xs">
                Let’s
                <br />
                Make
                <br />
                Money
              </span>
            </span>
          </motion.button>

          <motion.p
            className="relative z-10 mt-10 font-mono text-[10px] uppercase tracking-[0.55em] text-cyan-200/55"
            animate={reduce ? undefined : { opacity: [0.3, 1, 0.3] }}
            transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
          >
            Engage · Link blinking
          </motion.p>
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
