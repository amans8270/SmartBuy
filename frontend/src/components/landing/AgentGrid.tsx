"use client";

import React, { useState } from "react";
import { AGENTS_DATA, AgentData } from "@/lib/mockData";
import { X } from "lucide-react";

/* ─── Category filter config ─── */
const CATEGORIES = [
  { id: "all",        label: "All 14 Agents",     count: 14 },
  { id: "research",   label: "Research",           count: 9  },
  { id: "debate",     label: "Debate",             count: 3  },
  { id: "governance", label: "AI Governor",        count: 1  },
  { id: "coaching",   label: "Mentor AI",          count: 1  },
];

/* ─── Category → accent color ─── */
const CATEGORY_STYLE: Record<string, { dot: string; badge: string; badgeText: string }> = {
  research:   { dot: "var(--lp-accent)",  badge: "var(--lp-accent-light)",  badgeText: "var(--lp-accent)"  },
  debate:     { dot: "#7C3AED",        badge: "#EDE9FE",              badgeText: "#7C3AED"        },
  governance: { dot: "var(--lp-profit)",  badge: "var(--lp-profit-bg)",     badgeText: "var(--lp-profit)"  },
  coaching:   { dot: "#0284C7",        badge: "#E0F2FE",              badgeText: "#0284C7"        },
};

/* ─── Individual Agent Card ─── */
function AgentCard({
  agent,
  onClick,
}: {
  agent: AgentData;
  onClick: () => void;
}) {
  const style = CATEGORY_STYLE[agent.category] ?? CATEGORY_STYLE.research;

  return (
    <button
      onClick={onClick}
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 0,
        width: "100%",
        textAlign: "left",
        background: "var(--bg-surface)",
        border: "1px solid var(--lp-border)",
        borderRadius: "16px",
        padding: "22px",
        cursor: "pointer",
        transition: "all 0.2s cubic-bezier(0.4,0,0.2,1)",
        boxShadow: "var(--shadow-sm)",
        position: "relative",
        overflow: "hidden",
      }}
      onMouseEnter={(e) => {
        const el = e.currentTarget;
        el.style.borderColor = style.dot;
        el.style.boxShadow = `0 8px 30px rgba(0,0,0,0.08)`;
        el.style.transform = "translateY(-2px)";
      }}
      onMouseLeave={(e) => {
        const el = e.currentTarget;
        el.style.borderColor = "var(--lp-border)";
        el.style.boxShadow = "var(--shadow-sm)";
        el.style.transform = "translateY(0)";
      }}
    >
      {/* Subtle top-left accent stripe */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: "3px",
          height: "100%",
          background: style.dot,
          borderRadius: "16px 0 0 16px",
          opacity: 0.7,
        }}
      />

      {/* Header row */}
      <div
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          marginBottom: "12px",
          paddingLeft: "8px",
        }}
      >
        {/* Agent number + name */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: "10px",
              fontWeight: 600,
              color: "var(--text-muted)",
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              marginBottom: "4px",
            }}
          >
            Agent {String(AGENTS_DATA.indexOf(agent) + 1).padStart(2, "0")}
          </div>
          <div
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "15px",
              fontWeight: 700,
              color: "var(--text-primary)",
              lineHeight: 1.25,
              letterSpacing: "-0.01em",
            }}
          >
            {agent.name}
          </div>
        </div>

        {/* Category badge */}
        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "4px",
            padding: "3px 9px",
            borderRadius: "999px",
            background: style.badge,
            color: style.badgeText,
            fontFamily: "var(--font-body)",
            fontSize: "10px",
            fontWeight: 700,
            letterSpacing: "0.05em",
            textTransform: "uppercase",
            flexShrink: 0,
            marginLeft: "8px",
          }}
        >
          {agent.badge}
        </span>
      </div>

      {/* Role subtitle */}
      <div
        style={{
          paddingLeft: "8px",
          fontFamily: "var(--font-body)",
          fontSize: "12px",
          fontWeight: 500,
          color: style.badgeText,
          marginBottom: "10px",
          lineHeight: 1.3,
        }}
      >
        {agent.role}
      </div>

      {/* Description */}
      <p
        style={{
          paddingLeft: "8px",
          fontFamily: "var(--font-body)",
          fontSize: "13px",
          fontWeight: 400,
          color: "var(--text-secondary)",
          lineHeight: 1.55,
          marginBottom: "16px",
          display: "-webkit-box",
          WebkitLineClamp: 2,
          WebkitBoxOrient: "vertical",
          overflow: "hidden",
        }}
      >
        {agent.description}
      </p>

      {/* Bottom row — metrics + accuracy */}
      <div
        style={{
          paddingLeft: "8px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          paddingTop: "12px",
          borderTop: "1px solid var(--lp-border)",
          marginTop: "auto",
        }}
      >
        {/* First metric pill */}
        <span
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: "11px",
            color: "var(--text-muted)",
            background: "var(--bg-surface-2)",
            padding: "3px 8px",
            borderRadius: "6px",
            border: "1px solid var(--lp-border)",
          }}
        >
          {agent.metrics[0]}
        </span>

        {/* Accuracy */}
        <div style={{ display: "flex", alignItems: "center", gap: "5px" }}>
          <span
            style={{
              width: "6px",
              height: "6px",
              borderRadius: "50%",
              background: "var(--lp-profit)",
              display: "inline-block",
            }}
          />
          <span
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: "12px",
              fontWeight: 600,
              color: "var(--lp-profit)",
            }}
          >
            {agent.accuracy}% acc.
          </span>
        </div>
      </div>
    </button>
  );
}

/* ─── Slide-over Agent Inspection Panel ─── */
function AgentDrawer({
  agent,
  onClose,
}: {
  agent: AgentData;
  onClose: () => void;
}) {
  const style = CATEGORY_STYLE[agent.category] ?? CATEGORY_STYLE.research;

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={onClose}
        style={{
          position: "fixed",
          inset: 0,
          background: "rgba(17,17,11,0.4)",
          zIndex: 98,
          cursor: "pointer",
        }}
      />

      {/* Drawer panel */}
      <aside
        style={{
          position: "fixed",
          top: 0,
          right: 0,
          bottom: 0,
          width: "min(480px, 100vw)",
          background: "var(--bg-surface)",
          borderLeft: "1px solid var(--lp-border)",
          zIndex: 99,
          display: "flex",
          flexDirection: "column",
          boxShadow: "-8px 0 40px rgba(17,17,11,0.12)",
          overflowY: "auto",
        }}
      >
        {/* Drawer header */}
        <div
          style={{
            display: "flex",
            alignItems: "flex-start",
            justifyContent: "space-between",
            padding: "24px 24px 20px",
            borderBottom: "1px solid var(--lp-border)",
            position: "sticky",
            top: 0,
            background: "var(--bg-surface)",
            zIndex: 10,
          }}
        >
          <div style={{ flex: 1 }}>
            {/* Category badge */}
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "5px",
                padding: "3px 9px",
                borderRadius: "999px",
                background: style.badge,
                color: style.badgeText,
                fontFamily: "var(--font-body)",
                fontSize: "10px",
                fontWeight: 700,
                letterSpacing: "0.05em",
                textTransform: "uppercase",
                marginBottom: "10px",
              }}
            >
              <span
                style={{
                  width: "5px",
                  height: "5px",
                  borderRadius: "50%",
                  background: style.dot,
                  display: "inline-block",
                }}
              />
              {agent.badge}
            </span>

            <h2
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "20px",
                fontWeight: 700,
                color: "var(--text-primary)",
                letterSpacing: "-0.02em",
                lineHeight: 1.2,
                marginBottom: "4px",
              }}
            >
              {agent.name}
            </h2>
            <p
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "13px",
                fontWeight: 500,
                color: style.badgeText,
              }}
            >
              {agent.role}
            </p>
          </div>

          <button
            onClick={onClose}
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              width: "34px",
              height: "34px",
              borderRadius: "8px",
              background: "var(--bg-surface-2)",
              border: "1px solid var(--lp-border)",
              cursor: "pointer",
              color: "var(--text-secondary)",
              flexShrink: 0,
            }}
            aria-label="Close"
          >
            <X size={16} />
          </button>
        </div>

        {/* Drawer body */}
        <div style={{ padding: "24px", display: "flex", flexDirection: "column", gap: "24px" }}>
          {/* Description */}
          <div>
            <SectionLabel>Overview</SectionLabel>
            <p
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "14px",
                color: "var(--text-secondary)",
                lineHeight: 1.65,
              }}
            >
              {agent.description}
            </p>
          </div>

          {/* Accuracy meter */}
          <div>
            <SectionLabel>Historical Accuracy</SectionLabel>
            <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
              <div
                style={{
                  flex: 1,
                  height: "6px",
                  borderRadius: "999px",
                  background: "var(--bg-surface-2)",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${agent.accuracy}%`,
                    height: "100%",
                    background: "var(--lp-profit)",
                    borderRadius: "999px",
                    transition: "width 0.6s ease",
                  }}
                />
              </div>
              <span
                style={{
                  fontFamily: "var(--font-mono)",
                  fontSize: "14px",
                  fontWeight: 600,
                  color: "var(--lp-profit)",
                  flexShrink: 0,
                }}
              >
                {agent.accuracy}%
              </span>
            </div>
          </div>

          {/* System prompt */}
          <div>
            <SectionLabel>System Prompt Directive</SectionLabel>
            <div
              style={{
                background: "var(--bg-surface-2)",
                border: "1px solid var(--lp-border)",
                borderRadius: "12px",
                padding: "16px",
                fontFamily: "var(--font-mono)",
                fontSize: "12.5px",
                color: "var(--text-secondary)",
                lineHeight: 1.65,
              }}
            >
              {agent.systemPrompt}
            </div>
          </div>

          {/* Live sample insight */}
          <div>
            <SectionLabel>Live Sample Output</SectionLabel>
            <blockquote
              style={{
                margin: 0,
                background: style.badge,
                border: `1px solid`,
                borderColor: `${style.dot}30`,
                borderLeft: `3px solid ${style.dot}`,
                borderRadius: "10px",
                padding: "14px 16px",
                fontFamily: "var(--font-body)",
                fontSize: "13.5px",
                fontStyle: "italic",
                color: "var(--text-primary)",
                lineHeight: 1.6,
              }}
            >
              &ldquo;{agent.sampleInsight}&rdquo;
            </blockquote>
          </div>

          {/* Domain metrics */}
          <div>
            <SectionLabel>Domain Metrics Tracked</SectionLabel>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
              {agent.metrics.map((m, i) => (
                <span
                  key={i}
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "11.5px",
                    fontWeight: 500,
                    color: "var(--text-secondary)",
                    background: "var(--bg-surface-2)",
                    border: "1px solid var(--lp-border)",
                    padding: "5px 10px",
                    borderRadius: "8px",
                  }}
                >
                  {m}
                </span>
              ))}
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div
      style={{
        fontFamily: "var(--font-body)",
        fontSize: "11px",
        fontWeight: 700,
        color: "var(--text-muted)",
        letterSpacing: "0.07em",
        textTransform: "uppercase",
        marginBottom: "10px",
      }}
    >
      {children}
    </div>
  );
}

/* ─── Main AgentGrid Section ─── */
export function AgentGrid() {
  const [activeCategory, setActiveCategory] = useState("all");
  const [selectedAgent, setSelectedAgent] = useState<AgentData | null>(null);

  const filtered =
    activeCategory === "all"
      ? AGENTS_DATA
      : AGENTS_DATA.filter((a) => a.category === activeCategory);

  return (
    <section
      id="agents"
      style={{
        backgroundColor: "var(--bg-surface-2)",
        padding: "96px 0",
      }}
    >
      <div
        style={{
          maxWidth: "1200px",
          margin: "0 auto",
          padding: "0 24px",
        }}
      >
        {/* ── Section header ── */}
        <div style={{ maxWidth: "600px", marginBottom: "48px" }}>
          <div className="badge badge-amber" style={{ marginBottom: "16px" }}>
            Neural Committee Architecture
          </div>

          <h2
            style={{
              fontFamily: "var(--font-display)",
              fontSize: "clamp(32px, 4vw, 52px)",
              fontWeight: 400,
              color: "var(--text-primary)",
              letterSpacing: "-0.02em",
              lineHeight: 1.1,
              marginBottom: "16px",
            }}
          >
            Meet the 14{" "}
            <em style={{ fontStyle: "italic", color: "var(--lp-accent)" }}>
              AI Specialists
            </em>
          </h2>

          <p
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "16px",
              color: "var(--text-secondary)",
              lineHeight: 1.65,
            }}
          >
            Every trade is evaluated by a committee of domain-expert agents before
            a recommendation is issued. Click any card to inspect its system prompt
            and live output.
          </p>
        </div>

        {/* ── Filter tabs ── */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "6px",
            marginBottom: "36px",
          }}
        >
          {CATEGORIES.map((cat) => {
            const isActive = activeCategory === cat.id;
            return (
              <button
                key={cat.id}
                onClick={() => setActiveCategory(cat.id)}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "6px",
                  padding: "7px 14px",
                  borderRadius: "999px",
                  fontFamily: "var(--font-body)",
                  fontSize: "13px",
                  fontWeight: 600,
                  cursor: "pointer",
                  border: "1.5px solid",
                  transition: "all 0.15s ease",
                  background: isActive ? "var(--lp-accent)" : "var(--bg-surface)",
                  borderColor: isActive ? "var(--lp-accent)" : "var(--lp-border)",
                  color: isActive ? "#fff" : "var(--text-secondary)",
                  boxShadow: isActive ? "0 2px 8px rgba(180,83,9,0.2)" : "none",
                }}
              >
                {cat.label}
                <span
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "10px",
                    fontWeight: 700,
                    padding: "1px 5px",
                    borderRadius: "999px",
                    background: isActive
                      ? "rgba(255,255,255,0.25)"
                      : "var(--bg-surface-2)",
                    color: isActive ? "#fff" : "var(--text-muted)",
                  }}
                >
                  {cat.count}
                </span>
              </button>
            );
          })}
        </div>

        {/* ── Agent cards grid ── */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))",
            gap: "16px",
          }}
        >
          {filtered.map((agent) => (
            <AgentCard
              key={agent.id}
              agent={agent}
              onClick={() => setSelectedAgent(agent)}
            />
          ))}
        </div>

        {/* ── Count footer ── */}
        <p
          style={{
            fontFamily: "var(--font-body)",
            fontSize: "13px",
            color: "var(--text-muted)",
            marginTop: "24px",
            textAlign: "center",
          }}
        >
          Showing {filtered.length} of 14 agents ·{" "}
          <button
            onClick={() => setActiveCategory("all")}
            style={{
              fontWeight: 600,
              color: "var(--lp-accent)",
              background: "none",
              border: "none",
              cursor: "pointer",
              fontFamily: "var(--font-body)",
              fontSize: "13px",
            }}
          >
            View all
          </button>
        </p>
      </div>

      {/* ── Slide-over drawer ── */}
      {selectedAgent && (
        <AgentDrawer
          agent={selectedAgent}
          onClose={() => setSelectedAgent(null)}
        />
      )}
    </section>
  );
}
