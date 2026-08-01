"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";

const NAV_LINKS = [
  { label: "AI Agents", href: "#agents" },
  { label: "Option Wheel", href: "#option-wheel" },
  { label: "Debate Arena", href: "#debate" },
  { label: "Paper Trading", href: "#paper-trading" },
  { label: "How It Works", href: "#pipeline" },
];

export function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      style={{
        position: "sticky",
        top: 0,
        left: 0,
        right: 0,
        zIndex: 50,
        backgroundColor: "var(--bg-surface)",
        borderBottom: scrolled
          ? "1px solid var(--lp-border)"
          : "1px solid transparent",
        boxShadow: scrolled
          ? "0 1px 12px rgba(17,17,11,0.07)"
          : "none",
        transition: "border-color 0.2s ease, box-shadow 0.2s ease",
      }}
    >
      <div
        style={{
          maxWidth: "1200px",
          margin: "0 auto",
          padding: "0 24px",
          height: "64px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "24px",
        }}
      >
        {/* ── Brand Wordmark ── */}
        <a
          href="#"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "10px",
            textDecoration: "none",
            flexShrink: 0,
          }}
        >
          {/* Logo mark — stylised SB monogram */}
          <span
            style={{
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              width: "34px",
              height: "34px",
              borderRadius: "9px",
              background:
                "linear-gradient(135deg, #B45309 0%, #92400E 100%)",
              boxShadow: "0 2px 8px rgba(180,83,9,0.28)",
              flexShrink: 0,
            }}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 20 20"
              fill="none"
              aria-hidden="true"
            >
              {/* Stylised upward arrow / bull horn shape */}
              <path
                d="M4 14 L10 4 L16 14"
                stroke="#fff"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path
                d="M7 14 L13 14"
                stroke="#fff"
                strokeWidth="2.2"
                strokeLinecap="round"
              />
            </svg>
          </span>

          <span
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "17px",
              fontWeight: 700,
              color: "var(--text-primary)",
              letterSpacing: "-0.02em",
            }}
          >
            SmartBuy{" "}
            <span
              style={{
                fontSize: "10px",
                fontWeight: 600,
                letterSpacing: "0.08em",
                textTransform: "uppercase",
                color: "var(--lp-accent)",
                padding: "2px 6px",
                borderRadius: "4px",
                background: "var(--lp-accent-light)",
                border: "1px solid rgba(180,83,9,0.18)",
                verticalAlign: "middle",
              }}
            >
              OS
            </span>
          </span>
        </a>

        {/* ── Desktop Nav Links ── */}
        <nav
          style={{
            display: "flex",
            alignItems: "center",
            gap: "2px",
          }}
          className="hidden md:flex"
        >
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "13.5px",
                fontWeight: 500,
                color: "var(--text-secondary)",
                textDecoration: "none",
                padding: "6px 12px",
                borderRadius: "8px",
                transition: "color 0.15s ease, background 0.15s ease",
                whiteSpace: "nowrap",
              }}
              onMouseEnter={(e) => {
                (e.currentTarget as HTMLAnchorElement).style.color =
                  "var(--text-primary)";
                (e.currentTarget as HTMLAnchorElement).style.background =
                  "var(--bg-surface-2)";
              }}
              onMouseLeave={(e) => {
                (e.currentTarget as HTMLAnchorElement).style.color =
                  "var(--text-secondary)";
                (e.currentTarget as HTMLAnchorElement).style.background =
                  "transparent";
              }}
            >
              {link.label}
            </a>
          ))}
        </nav>

        {/* ── Right Actions ── */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "10px",
            flexShrink: 0,
          }}
        >
          {/* Paper Mode live badge */}
          <span
            style={{
              display: "none",
            }}
            className="hidden sm:inline-flex"
          >
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "6px",
                padding: "4px 10px",
                borderRadius: "999px",
                background: "var(--lp-profit-bg)",
                border: "1px solid rgba(4,120,87,0.2)",
                fontFamily: "var(--font-body)",
                fontSize: "11px",
                fontWeight: 600,
                color: "var(--lp-profit)",
                letterSpacing: "0.02em",
                whiteSpace: "nowrap",
              }}
              className="sm:inline-flex"
            >
              <span
                className="animate-subtle-pulse"
                style={{
                  width: "6px",
                  height: "6px",
                  borderRadius: "50%",
                  backgroundColor: "var(--lp-profit)",
                  flexShrink: 0,
                }}
              />
              Paper Mode
            </span>
          </span>

          {/* Login link */}
          <a
            href="/login"
            style={{
              fontFamily: "var(--font-body)",
              fontSize: "13.5px",
              fontWeight: 500,
              color: "var(--text-secondary)",
              textDecoration: "none",
              padding: "7px 14px",
              borderRadius: "8px",
              transition: "color 0.15s ease",
              whiteSpace: "nowrap",
            }}
            className="hidden sm:block"
            onMouseEnter={(e) =>
              ((e.currentTarget as HTMLAnchorElement).style.color =
                "var(--text-primary)")
            }
            onMouseLeave={(e) =>
              ((e.currentTarget as HTMLAnchorElement).style.color =
                "var(--text-secondary)")
            }
          >
            Log in
          </a>

          {/* Primary CTA */}
          <a
            href="#paper-trading"
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              fontFamily: "var(--font-body)",
              fontSize: "13.5px",
              fontWeight: 600,
              color: "#fff",
              textDecoration: "none",
              padding: "8px 18px",
              borderRadius: "9px",
              background: "var(--lp-accent)",
              boxShadow: "0 1px 4px rgba(180,83,9,0.25)",
              transition: "background 0.15s ease, box-shadow 0.15s ease, transform 0.15s ease",
              whiteSpace: "nowrap",
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLAnchorElement).style.background =
                "var(--lp-accent-dark)";
              (e.currentTarget as HTMLAnchorElement).style.boxShadow =
                "0 4px 14px rgba(180,83,9,0.32)";
              (e.currentTarget as HTMLAnchorElement).style.transform =
                "translateY(-1px)";
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLAnchorElement).style.background =
                "var(--lp-accent)";
              (e.currentTarget as HTMLAnchorElement).style.boxShadow =
                "0 1px 4px rgba(180,83,9,0.25)";
              (e.currentTarget as HTMLAnchorElement).style.transform =
                "translateY(0)";
            }}
          >
            Start Free
            {/* Right arrow */}
            <svg
              width="14"
              height="14"
              viewBox="0 0 16 16"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M3 8h10M9 4l4 4-4 4"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </a>

          {/* Hamburger — mobile */}
          <button
            onClick={() => setMenuOpen((v) => !v)}
            className="md:hidden"
            style={{
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              gap: "4px",
              width: "36px",
              height: "36px",
              background: "transparent",
              border: "1px solid var(--lp-border)",
              borderRadius: "8px",
              cursor: "pointer",
              padding: "8px",
            }}
            aria-label="Open navigation menu"
          >
            <span
              style={{
                height: "2px",
                background: "var(--text-primary)",
                borderRadius: "2px",
                transition: "transform 0.2s ease",
                transform: menuOpen ? "rotate(45deg) translate(4px, 4px)" : "none",
              }}
            />
            <span
              style={{
                height: "2px",
                background: "var(--text-primary)",
                borderRadius: "2px",
                opacity: menuOpen ? 0 : 1,
                transition: "opacity 0.2s ease",
              }}
            />
            <span
              style={{
                height: "2px",
                background: "var(--text-primary)",
                borderRadius: "2px",
                transition: "transform 0.2s ease",
                transform: menuOpen ? "rotate(-45deg) translate(4px, -4px)" : "none",
              }}
            />
          </button>
        </div>
      </div>

      {/* ── Mobile Menu Drawer ── */}
      {menuOpen && (
        <div
          style={{
            backgroundColor: "var(--bg-surface)",
            borderTop: "1px solid var(--lp-border)",
            padding: "16px 24px 20px",
          }}
          className="md:hidden"
        >
          <nav
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "2px",
            }}
          >
            {NAV_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => setMenuOpen(false)}
                style={{
                  fontFamily: "var(--font-body)",
                  fontSize: "15px",
                  fontWeight: 500,
                  color: "var(--text-secondary)",
                  textDecoration: "none",
                  padding: "10px 12px",
                  borderRadius: "8px",
                  transition: "color 0.15s ease, background 0.15s ease",
                }}
              >
                {link.label}
              </a>
            ))}
            <div style={{ height: "1px", background: "var(--lp-border)", margin: "8px 0" }} />
            <a
              href="/login"
              style={{
                fontFamily: "var(--font-body)",
                fontSize: "15px",
                fontWeight: 500,
                color: "var(--text-secondary)",
                textDecoration: "none",
                padding: "10px 12px",
                borderRadius: "8px",
              }}
            >
              Log in
            </a>
            <a
              href="#paper-trading"
              onClick={() => setMenuOpen(false)}
              style={{
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                fontFamily: "var(--font-body)",
                fontSize: "15px",
                fontWeight: 600,
                color: "#fff",
                textDecoration: "none",
                padding: "12px",
                borderRadius: "9px",
                background: "var(--lp-accent)",
                marginTop: "4px",
              }}
            >
              Start Paper Trading Free
            </a>
          </nav>
        </div>
      )}
    </header>
  );
}
