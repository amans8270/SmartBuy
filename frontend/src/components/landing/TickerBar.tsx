"use client";

import React, { useEffect, useRef, useState } from "react";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

interface IndexTick {
  symbol: string;
  label: string;
  value: string;
  change: string;
  changePct: string;
  direction: "up" | "down" | "flat";
}

const INDICES: IndexTick[] = [
  {
    symbol: "NIFTY 50",
    label: "NIFTY 50",
    value: "24,450.30",
    change: "+102.45",
    changePct: "+0.42%",
    direction: "up",
  },
  {
    symbol: "BANKNIFTY",
    label: "BANKNIFTY",
    value: "52,318.75",
    change: "+145.20",
    changePct: "+0.28%",
    direction: "up",
  },
  {
    symbol: "FINNIFTY",
    label: "FINNIFTY",
    value: "23,891.60",
    change: "+67.85",
    changePct: "+0.29%",
    direction: "up",
  },
  {
    symbol: "MIDCPNIFTY",
    label: "MIDCPNIFTY",
    value: "12,203.40",
    change: "-28.15",
    changePct: "-0.23%",
    direction: "down",
  },
  {
    symbol: "INDIAVIX",
    label: "India VIX",
    value: "13.42",
    change: "-0.31",
    changePct: "-2.26%",
    direction: "down",
  },
  {
    symbol: "SENSEX",
    label: "SENSEX",
    value: "80,205.14",
    change: "+312.80",
    changePct: "+0.39%",
    direction: "up",
  },
];

function TickItem({ tick }: { tick: IndexTick }) {
  const isUp = tick.direction === "up";
  const isDown = tick.direction === "down";

  return (
    <span className="inline-flex items-center gap-2 px-5 select-none">
      {/* Symbol */}
      <span
        style={{
          fontFamily: "var(--font-body)",
          fontSize: "11px",
          fontWeight: 600,
          color: "var(--text-secondary)",
          letterSpacing: "0.04em",
          textTransform: "uppercase",
          whiteSpace: "nowrap",
        }}
      >
        {tick.label}
      </span>

      {/* Value */}
      <span
        style={{
          fontFamily: "var(--font-mono)",
          fontSize: "11.5px",
          fontWeight: 600,
          color: "var(--text-primary)",
          whiteSpace: "nowrap",
        }}
      >
        {tick.value}
      </span>

      {/* Change */}
      <span
        className="inline-flex items-center gap-0.5"
        style={{
          fontFamily: "var(--font-mono)",
          fontSize: "10.5px",
          fontWeight: 600,
          color: isUp
            ? "var(--lp-profit)"
            : isDown
            ? "var(--lp-loss)"
            : "var(--text-muted)",
          whiteSpace: "nowrap",
        }}
      >
        {isUp ? (
          <TrendingUp size={10} strokeWidth={2.5} />
        ) : isDown ? (
          <TrendingDown size={10} strokeWidth={2.5} />
        ) : (
          <Minus size={10} strokeWidth={2.5} />
        )}
        {tick.changePct}
      </span>

      {/* Separator dot */}
      <span
        style={{
          width: "3px",
          height: "3px",
          borderRadius: "50%",
          backgroundColor: "var(--lp-border-strong)",
          display: "inline-block",
          flexShrink: 0,
        }}
      />
    </span>
  );
}

export function TickerBar() {
  const trackRef = useRef<HTMLDivElement>(null);
  const [isPaused, setIsPaused] = useState(false);

  // We duplicate the items so the loop appears infinite
  const doubled = [...INDICES, ...INDICES, ...INDICES];

  return (
    <div
      style={{
        width: "100%",
        height: "36px",
        backgroundColor: "var(--bg-surface)",
        borderBottom: "1px solid var(--lp-border)",
        display: "flex",
        alignItems: "center",
        overflow: "hidden",
        position: "relative",
        zIndex: 60,
      }}
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
    >
      {/* Live dot badge */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "6px",
          padding: "0 16px",
          borderRight: "1px solid var(--lp-border)",
          flexShrink: 0,
          height: "100%",
        }}
      >
        <span
          className="animate-subtle-pulse"
          style={{
            width: "6px",
            height: "6px",
            borderRadius: "50%",
            backgroundColor: "var(--lp-profit)",
            display: "inline-block",
          }}
        />
        <span
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "10px",
            fontWeight: 700,
            color: "var(--lp-profit)",
            letterSpacing: "0.06em",
            textTransform: "uppercase",
            whiteSpace: "nowrap",
          }}
        >
          Live
        </span>
      </div>

      {/* Scrolling ticker track */}
      <div
        style={{
          flex: 1,
          overflow: "hidden",
          position: "relative",
          height: "100%",
          display: "flex",
          alignItems: "center",
        }}
      >
        <div
          ref={trackRef}
          className="animate-ticker"
          style={{
            display: "flex",
            alignItems: "center",
            whiteSpace: "nowrap",
            animationPlayState: isPaused ? "paused" : "running",
          }}
        >
          {doubled.map((tick, i) => (
            <TickItem key={`${tick.symbol}-${i}`} tick={tick} />
          ))}
        </div>
      </div>

      {/* Right fade gradient */}
      <div
        style={{
          position: "absolute",
          right: 0,
          top: 0,
          bottom: 0,
          width: "60px",
          background:
            "linear-gradient(to right, transparent, var(--bg-surface))",
          pointerEvents: "none",
        }}
      />
    </div>
  );
}
