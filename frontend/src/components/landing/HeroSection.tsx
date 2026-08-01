"use client";

import React, { useEffect, useRef } from "react";
import Image from "next/image";

/* ─── Splash Cursor — bounded inside Hero only ─── */
function HeroCanvas() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let raf: number;

    const resize = () => {
      canvas.width = canvas.offsetWidth;
      canvas.height = canvas.offsetHeight;
    };
    resize();
    window.addEventListener("resize", resize);

    interface Particle {
      x: number; y: number;
      r: number; maxR: number;
      alpha: number; decay: number;
      vx: number; vy: number;
      color: string;
    }

    const COLORS = ["#B45309", "#D97706", "#92400E", "#047857"];
    const particles: Particle[] = [];

    const spawnAt = (x: number, y: number) => {
      if (Math.random() > 0.18) return; // Only 18% of moves spawn — very sparse
      const angle = Math.random() * Math.PI * 2;
      const speed = Math.random() * 1.2 + 0.3;
      particles.push({
        x, y,
        r: Math.random() * 1.5 + 0.5,
        maxR: Math.random() * 18 + 8,
        alpha: 0.28,
        decay: 0.007 + Math.random() * 0.006,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        color: COLORS[Math.floor(Math.random() * COLORS.length)],
      });
    };

    const onMouseMove = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      spawnAt(e.clientX - rect.left, e.clientY - rect.top);
    };

    canvas.addEventListener("mousemove", onMouseMove);

    const tick = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (let i = particles.length - 1; i >= 0; i--) {
        const p = particles[i];
        p.x += p.vx;
        p.y += p.vy;
        p.r += 0.25;
        p.alpha -= p.decay;
        if (p.alpha <= 0 || p.r >= p.maxR) { particles.splice(i, 1); continue; }
        ctx.save();
        ctx.globalAlpha = p.alpha;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = p.color;
        ctx.fill();
        ctx.restore();
      }
      raf = requestAnimationFrame(tick);
    };
    tick();

    return () => {
      window.removeEventListener("resize", resize);
      canvas.removeEventListener("mousemove", onMouseMove);
      cancelAnimationFrame(raf);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none", // never blocks clicks
        zIndex: 0,
        opacity: 0.5,
      }}
    />
  );
}

/* ─── Trust metric pill ─── */
function TrustPill({
  value,
  label,
  color = "var(--text-primary)",
}: {
  value: string;
  label: string;
  color?: string;
}) {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "2px",
        padding: "14px 20px",
        borderRight: "1px solid var(--lp-border)",
      }}
    >
      <span
        style={{
          fontFamily: "var(--font-mono)",
          fontSize: "20px",
          fontWeight: 600,
          color,
          letterSpacing: "-0.02em",
          lineHeight: 1,
        }}
      >
        {value}
      </span>
      <span
        style={{
          fontFamily: "var(--font-body)",
          fontSize: "11.5px",
          fontWeight: 500,
          color: "var(--text-muted)",
          lineHeight: 1.3,
        }}
      >
        {label}
      </span>
    </div>
  );
}

/* ─── Main HeroSection ─── */
export function HeroSection() {
  return (
    <section
      id="hero"
      style={{
        position: "relative",
        backgroundColor: "var(--bg-primary)",
        overflow: "hidden",
        minHeight: "calc(100vh - 100px)",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
      }}
    >
      {/* Subtle warm dot grid — behind everything */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage:
            "radial-gradient(circle, rgba(180,83,9,0.07) 1px, transparent 1px)",
          backgroundSize: "28px 28px",
          zIndex: 0,
          pointerEvents: "none",
        }}
      />

      {/* Bounded Splash Cursor Canvas — only within Hero */}
      <HeroCanvas />

      {/* Bull & Bear Hero Image — right side, fading left */}
      <div
        style={{
          position: "absolute",
          top: 0,
          right: 0,
          width: "55%",
          height: "100%",
          zIndex: 1,
          pointerEvents: "none",
        }}
      >
        {/* Cream fade gradient overlay — left edge */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            background:
              "linear-gradient(to right, var(--bg-primary) 0%, rgba(250,250,248,0.75) 35%, rgba(250,250,248,0.2) 70%, transparent 100%)",
            zIndex: 2,
          }}
        />
        {/* Bottom fade gradient */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            background:
              "linear-gradient(to top, var(--bg-primary) 0%, transparent 35%)",
            zIndex: 2,
          }}
        />
        <Image
          src="/images/bull_bear_hero.png"
          alt="Bull and Bear market illustration"
          fill
          priority
          style={{
            objectFit: "cover",
            objectPosition: "center",
            opacity: 0.55,
          }}
        />
      </div>

      {/* ── Content ── */}
      <div
        style={{
          position: "relative",
          zIndex: 10,
          maxWidth: "1200px",
          margin: "0 auto",
          padding: "80px 24px 60px",
          width: "100%",
        }}
      >
        {/* Left column — constrained to ~58% so image is visible */}
        <div style={{ maxWidth: "640px" }}>

          {/* Eyebrow badge */}
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "8px",
              padding: "5px 14px 5px 10px",
              borderRadius: "999px",
              background: "var(--lp-accent-light)",
              border: "1px solid rgba(180,83,9,0.2)",
              marginBottom: "28px",
            }}
          >
            <span
              className="animate-subtle-pulse"
              style={{
                width: "7px",
                height: "7px",
                borderRadius: "50%",
                backgroundColor: "var(--lp-accent)",
                flexShrink: 0,
              }}
            />
            <span
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "12px",
                fontWeight: 600,
                color: "var(--lp-accent)",
                letterSpacing: "0.03em",
              }}
            >
              AI-Powered · Institutional Grade · NIFTY & BankNIFTY
            </span>
          </div>

          {/* H1 — Instrument Serif editorial headline */}
          <h1
            style={{
              fontFamily: "var(--font-display)",
              fontSize: "clamp(42px, 5.5vw, 72px)",
              fontWeight: 400, // Instrument Serif looks best at normal weight
              color: "var(--text-primary)",
              lineHeight: 1.1,
              letterSpacing: "-0.02em",
              marginBottom: "24px",
            }}
          >
            The 14-Agent AI Committee
            <br />
            <em
              style={{
                fontStyle: "italic",
                color: "var(--lp-accent)",
              }}
            >
              for Options Trading
            </em>
          </h1>

          {/* Subtext — clean Inter */}
          <p
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "17px",
              fontWeight: 400,
              color: "var(--text-secondary)",
              lineHeight: 1.7,
              marginBottom: "36px",
              maxWidth: "520px",
            }}
          >
            Nine specialist AI research agents, three adversarial debate agents, and one AI Governor synthesize every signal before a trade recommendation reaches you. Human-in-the-loop. Always.
          </p>

          {/* CTA row */}
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: "12px",
              marginBottom: "52px",
            }}
          >
            <a href="#paper-trading" className="btn-primary">
              Start Paper Trading Free
              <svg width="15" height="15" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                <path d="M3 8h10M9 4l4 4-4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </a>

            <a href="#agents" className="btn-outline">
              Explore 14 AI Agents
            </a>
          </div>

          {/* Social proof — small logos / proof text */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "10px",
              marginBottom: "48px",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "4px" }}>
              {["A", "B", "C", "D"].map((_, i) => (
                <span
                  key={i}
                  style={{
                    width: "28px",
                    height: "28px",
                    borderRadius: "50%",
                    background: `hsl(${30 + i * 15}, 60%, ${50 - i * 4}%)`,
                    border: "2px solid var(--bg-surface)",
                    marginLeft: i > 0 ? "-8px" : 0,
                    display: "inline-block",
                  }}
                />
              ))}
            </div>
            <span
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "13px",
                color: "var(--text-muted)",
              }}
            >
              Join{" "}
              <strong style={{ color: "var(--text-secondary)" }}>
                2,400+
              </strong>{" "}
              traders in paper simulation
            </span>
          </div>
        </div>

        {/* ── Trust Metrics Strip ── */}
        <div
          style={{
            display: "inline-flex",
            flexWrap: "wrap",
            alignItems: "stretch",
            background: "var(--bg-surface)",
            border: "1px solid var(--lp-border)",
            borderRadius: "14px",
            boxShadow: "var(--shadow-sm)",
            overflow: "hidden",
          }}
        >
          <TrustPill
            value="14"
            label="Specialized AI Agents"
            color="var(--lp-accent)"
          />
          <TrustPill
            value="78.4%"
            label="Paper Trading Win-Rate"
            color="var(--lp-profit)"
          />
          <TrustPill
            value="1 : 2.6"
            label="Avg Risk-Reward Ratio"
            color="var(--text-primary)"
          />
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "2px",
              padding: "14px 20px",
            }}
          >
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "20px",
                fontWeight: 600,
                color: "var(--lp-profit)",
                letterSpacing: "-0.02em",
                lineHeight: 1,
              }}
            >
              15:20 IST
            </span>
            <span
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "11.5px",
                fontWeight: 500,
                color: "var(--text-muted)",
                lineHeight: 1.3,
              }}
            >
              Auto-Exit Rule
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
