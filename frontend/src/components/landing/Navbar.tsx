"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { Shield, Sparkles, Activity, Layers, PlayCircle, Lock } from "lucide-react";
import { MagnetButton } from "@/components/ui/MagnetButton";

export const Navbar: React.FC = () => {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);
    };
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <header
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        scrolled ? "glass-header shadow-2xl shadow-black/40 py-3" : "bg-transparent py-5"
      }`}
    >
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 lg:px-8">
        {/* Brand Logo */}
        <Link href="/" className="group flex items-center gap-3">
          <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-500/20 via-slate-900 to-amber-600/30 p-0.5 border border-amber-500/40 shadow-lg shadow-amber-500/10 group-hover:border-amber-400">
            <Shield className="h-5 w-5 text-amber-400 transition-transform duration-300 group-hover:scale-110" />
          </div>
          <div className="flex flex-col">
            <span className="text-xl font-bold tracking-tight text-slate-100 flex items-center gap-1.5">
              SmartBuy <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400 border border-amber-500/30">OS</span>
            </span>
            <span className="text-[10px] font-medium tracking-wider text-amber-400/80 uppercase">AI Trading OS</span>
          </div>
        </Link>

        {/* Navigation Links */}
        <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-300">
          <a href="#option-wheel" className="hover:text-amber-400 transition-colors flex items-center gap-1.5">
            <Activity className="h-4 w-4 text-amber-500/80" /> Option Wheel
          </a>
          <a href="#agents" className="hover:text-amber-400 transition-colors flex items-center gap-1.5">
            <Sparkles className="h-4 w-4 text-amber-500/80" /> 14 AI Agents
          </a>
          <a href="#debate" className="hover:text-amber-400 transition-colors flex items-center gap-1.5">
            <Layers className="h-4 w-4 text-amber-500/80" /> Adversarial Debate
          </a>
          <a href="#paper-trading" className="hover:text-amber-400 transition-colors flex items-center gap-1.5">
            <PlayCircle className="h-4 w-4 text-emerald-400" /> Paper Trading
          </a>
          <a href="#constitution" className="hover:text-amber-400 transition-colors flex items-center gap-1.5">
            <Lock className="h-4 w-4 text-amber-500/80" /> Constitution
          </a>
        </nav>

        {/* Right CTA Actions */}
        <div className="flex items-center gap-4">
          <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-950/40 border border-emerald-500/30 text-emerald-400 text-xs font-medium">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            Paper Mode Ready
          </div>
          <MagnetButton variant="primary" className="px-4 py-2 text-xs md:text-sm">
            <Link href="#paper-trading">Start Paper Trading Free</Link>
          </MagnetButton>
        </div>
      </div>
    </header>
  );
};
