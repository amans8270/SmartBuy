"use client";

import React from "react";
import Link from "next/link";
import { Shield, Sparkles, ArrowRight } from "lucide-react";
import { MagnetButton } from "@/components/ui/MagnetButton";

export const Footer: React.FC = () => {
  return (
    <footer className="relative bg-slate-950 border-t border-amber-500/15 pt-16 pb-12 px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        {/* Top CTA Banner */}
        <div className="glass-card-warm p-8 md:p-12 rounded-3xl border-amber-500/30 text-center mb-16 relative overflow-hidden">
          <div className="absolute top-0 right-0 w-80 h-80 bg-amber-500/10 rounded-full blur-3xl pointer-events-none" />
          <h2 className="text-2xl md:text-4xl font-extrabold text-slate-100 mb-4">
            Ready to Trade Smarter with <span className="shiny-gold-text">14 AI Agents?</span>
          </h2>
          <p className="text-slate-300 text-sm md:text-base max-w-2xl mx-auto mb-8">
            Start paper trading risk-free today with ₹10,00,000 in virtual capital. No credit card or Upstox live key required for paper mode.
          </p>
          <MagnetButton variant="primary" className="px-8 py-4 text-base font-bold">
            <Link href="#paper-trading" className="flex items-center gap-2">
              Start Paper Trading Free <ArrowRight className="h-4 w-4" />
            </Link>
          </MagnetButton>
        </div>

        {/* Footer Navigation Columns */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-12">
          {/* Brand Info */}
          <div className="md:col-span-1 space-y-4">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500/20 border border-amber-500/40 text-amber-400">
                <Shield className="h-5 w-5" />
              </div>
              <span className="text-xl font-bold text-slate-100">SmartBuy OS</span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              Institutional-grade multi-agent AI operating system for quantitative Indian options trading (NIFTY & BankNIFTY).
            </p>
          </div>

          {/* Core Modules */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400 mb-4">AI Engine</h4>
            <ul className="space-y-2 text-xs text-slate-300">
              <li><a href="#agents" className="hover:text-amber-400 transition-colors">9 Research AI Agents</a></li>
              <li><a href="#debate" className="hover:text-amber-400 transition-colors">3 Adversarial Debate Agents</a></li>
              <li><a href="#agents" className="hover:text-amber-400 transition-colors">AI Governor Synthesizer</a></li>
              <li><a href="#agents" className="hover:text-amber-400 transition-colors">Mentor AI Journal Coach</a></li>
            </ul>
          </div>

          {/* Platform */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400 mb-4">Platform</h4>
            <ul className="space-y-2 text-xs text-slate-300">
              <li><a href="#option-wheel" className="hover:text-amber-400 transition-colors">Option Wheel Visualizer</a></li>
              <li><a href="#paper-trading" className="hover:text-amber-400 transition-colors">Paper Trading Sandbox</a></li>
              <li><a href="#paper-trading" className="hover:text-amber-400 transition-colors">Tick-by-Tick Replay</a></li>
              <li><a href="#constitution" className="hover:text-amber-400 transition-colors">Risk Constitution</a></li>
            </ul>
          </div>

          {/* Broker Integration */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400 mb-4">Integrations</h4>
            <ul className="space-y-2 text-xs text-slate-300">
              <li><span className="text-slate-400">Upstox REST & WS Adapter</span></li>
              <li><span className="text-slate-400">Mock Tick Stream Feed</span></li>
              <li><span className="text-emerald-400 font-semibold">✓ Paper Mode Active</span></li>
              <li><span className="text-slate-400">PostgreSQL + Redis + RabbitMQ</span></li>
            </ul>
          </div>
        </div>

        {/* Disclaimer & Bottom Bar */}
        <div className="pt-8 border-t border-slate-900 flex flex-col md:flex-row items-center justify-between gap-4 text-center md:text-left">
          <p className="text-[11px] text-slate-500 max-w-3xl leading-relaxed">
            <strong>Risk Disclaimer:</strong> Derivatives and options trading involve substantial risk of loss and are not suitable for every investor. SmartBuy OS paper trading operates in a simulated environment. Past paper performance is not indicative of future live results.
          </p>
          <div className="text-xs text-slate-500">
            © 2026 SmartBuy AI Trading OS. All rights reserved.
          </div>
        </div>
      </div>
    </footer>
  );
};
