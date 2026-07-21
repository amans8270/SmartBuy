"use client";

import { cn } from "@/lib/utils";

const RINGS = [
  { size: 168, duration: 7, reverse: false, dash: "6 10", nodes: 8, delay: 0 },
  { size: 220, duration: 11, reverse: true, dash: "3 14", nodes: 12, delay: 0.2 },
  { size: 280, duration: 15, reverse: false, dash: "2 18", nodes: 16, delay: 0.4 },
  { size: 340, duration: 20, reverse: true, dash: "1 22", nodes: 20, delay: 0.15 },
] as const;

export function CircularLinks({
  className,
  active = true,
}: {
  className?: string;
  active?: boolean;
}) {
  if (!active) return null;

  return (
    <div
      className={cn(
        "pointer-events-none absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2",
        className,
      )}
      aria-hidden
    >
      {/* outer radar sweep */}
      <div
        className="absolute left-1/2 top-1/2 h-[360px] w-[360px] -translate-x-1/2 -translate-y-1/2 rounded-full jarvis-sweep"
        style={{
          background:
            "conic-gradient(from 0deg, transparent 0deg, rgba 300deg, rgba(34,211,238,0.35) 340deg, transparent 360deg)",
          maskImage: "radial-gradient(circle, transparent 42%, black 48%, black 49.5%, transparent 50%)",
          WebkitMaskImage:
            "radial-gradient(circle, transparent 42%, black 48%, black 49.5%, transparent 50%)",
        }}
      />

      {RINGS.map((ring, ri) => {
        const r = ring.size / 2;
        return (
          <div
            key={ring.size}
            className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2"
            style={{ width: ring.size, height: ring.size }}
          >
            {/* dashed orbital track */}
            <svg
              className={cn(
                "absolute inset-0 h-full w-full",
                ring.reverse ? "jarvis-ring-spin-rev" : "jarvis-ring-spin",
              )}
              style={{
                animationDuration: `${ring.duration}s`,
              }}
              viewBox={`0 0 ${ring.size} ${ring.size}`}
            >
              <circle
                cx={r}
                cy={r}
                r={r - 1}
                fill="none"
                stroke="rgba(34,211,238,0.22)"
                strokeWidth="1"
                strokeDasharray={ring.dash}
                className="jarvis-dash-orbit"
                style={{ animationDuration: `${ring.duration * 0.35}s` }}
              />
              <circle
                cx={r}
                cy={r}
                r={r - 1}
                fill="none"
                stroke="rgba(103,232,249,0.55)"
                strokeWidth="1.5"
                strokeDasharray="28 200"
                strokeLinecap="round"
                className="jarvis-dash-orbit"
                style={{
                  animationDuration: `${ring.duration * 0.45}s`,
                  animationDelay: `${ri * 0.3}s`,
                  filter: "drop-shadow(0 0 6px rgba(34,211,238,0.8))",
                }}
              />
            </svg>

            {/* breathing glow ring */}
            <div
              className="absolute inset-0 rounded-full border border-cyan-400/20 jarvis-ring-breathe"
              style={{ animationDelay: `${ring.delay}s` }}
            />

            {/* blinking link nodes on the circle */}
            <div
              className={cn(
                "absolute inset-0",
                ring.reverse ? "jarvis-ring-spin-rev" : "jarvis-ring-spin",
              )}
              style={{ animationDuration: `${ring.duration}s` }}
            >
              {Array.from({ length: ring.nodes }).map((_, i) => {
                const angle = (i / ring.nodes) * Math.PI * 2 - Math.PI / 2;
                const x = r + Math.cos(angle) * (r - 2);
                const y = r + Math.sin(angle) * (r - 2);
                const blinkDelay = (i / ring.nodes) * 1.4 + ri * 0.18;
                const isHub = i % 4 === 0;
                return (
                  <span
                    key={i}
                    className={cn(
                      "absolute rounded-full bg-cyan-300 jarvis-link-blink",
                      isHub ? "h-2 w-2 bg-emerald-300" : "h-1.5 w-1.5",
                    )}
                    style={{
                      left: x,
                      top: y,
                      transform: "translate(-50%, -50%)",
                      animationDelay: `${blinkDelay}s`,
                      animationDuration: isHub ? "1.1s" : "1.55s",
                    }}
                  />
                );
              })}
            </div>

            {/* traveling packet on path */}
            {Array.from({ length: 2 }).map((_, pi) => (
              <span
                key={`pkt-${pi}`}
                className="absolute h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white jarvis-node-travel"
                style={{
                  offsetPath: `path("M ${r},2 A ${r - 2},${r - 2} 0 1,1 ${r - 0.01},2")`,
                  offsetRotate: "0deg",
                  animationDuration: `${ring.duration * 0.55}s`,
                  animationDelay: `${pi * (ring.duration * 0.28) + ri * 0.2}s`,
                  boxShadow: "0 0 10px rgba(255,255,255,0.95), 0 0 20px rgba(34,211,238,0.9)",
                }}
              />
            ))}
          </div>
        );
      })}

      {/* inner arc ticks */}
      <div
        className="absolute left-1/2 top-1/2 h-[140px] w-[140px] -translate-x-1/2 -translate-y-1/2 jarvis-ring-spin"
        style={{ animationDuration: "9s" }}
      >
        {Array.from({ length: 24 }).map((_, i) => (
          <span
            key={i}
            className="absolute left-1/2 top-0 h-2 w-px origin-[50%_70px] bg-cyan-300/40"
            style={{
              transform: `translateX(-50%) rotate(${(i / 24) * 360}deg)`,
              opacity: i % 3 === 0 ? 0.9 : 0.35,
            }}
          />
        ))}
      </div>
    </div>
  );
}
