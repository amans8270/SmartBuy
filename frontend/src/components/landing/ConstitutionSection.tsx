"use client";

import React from "react";
import { ShinyGoldText } from "@/components/ui/ShinyGoldText";
import { ShieldCheck, Lock, Clock, AlertOctagon, UserCheck, Shield } from "lucide-react";

export const ConstitutionSection: React.FC = () => {
  return (
    <section id="constitution" className="relative py-24 px-6 lg:px-8 bg-slate-950/60">
      <div className="mx-auto max-w-7xl">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/25 text-amber-400 text-xs font-semibold uppercase tracking-wider mb-4">
            <Shield className="h-3.5 w-3.5" /> Immutable Capital Safeguards
          </div>
          <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-slate-100 mb-6">
            The SmartBuy <ShinyGoldText text="Risk Constitution" />
          </h2>
          <p className="text-slate-300 text-base md:text-lg leading-relaxed">
            AI recommendations are strictly bound by immutable risk policies. No signal can violate your capital protection rules, regardless of market euphoria.
          </p>
        </div>

        {/* 4 Constitution Pillars */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="glass-card-warm p-6 rounded-2xl border-amber-500/25 flex flex-col justify-between">
            <div>
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-400 mb-4">
                <Clock className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-slate-100 mb-2">15:20 IST Auto-Exit</h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                Mandatory square-off for all intraday positions at 15:20 IST. Eliminates overnight gap-down risks and unexpected news shocks.
              </p>
            </div>
            <div className="mt-4 pt-3 border-t border-amber-500/10 text-[11px] font-bold text-amber-400">
              POLICY: NON-NEGOTIABLE
            </div>
          </div>

          <div className="glass-card-warm p-6 rounded-2xl border-amber-500/25 flex flex-col justify-between">
            <div>
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 mb-4">
                <AlertOctagon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-slate-100 mb-2">Daily Drawdown Cap</h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                If portfolio daily loss hits your pre-set cap (e.g., -2.0%), trading is automatically locked for the remainder of the session.
              </p>
            </div>
            <div className="mt-4 pt-3 border-t border-amber-500/10 text-[11px] font-bold text-rose-400">
              LOCKOUT: AUTOMATIC
            </div>
          </div>

          <div className="glass-card-warm p-6 rounded-2xl border-amber-500/25 flex flex-col justify-between">
            <div>
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 mb-4">
                <Lock className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-slate-100 mb-2">Option Strike Liquidity</h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                Rejects illiquid option strikes with wide bid-ask spreads. Only trades strikes with proven Open Interest depth to prevent slippage.
              </p>
            </div>
            <div className="mt-4 pt-3 border-t border-amber-500/10 text-[11px] font-bold text-emerald-400">
              SPREAD CHECK: PASSED
            </div>
          </div>

          <div className="glass-card-warm p-6 rounded-2xl border-amber-500/25 flex flex-col justify-between">
            <div>
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-400 mb-4">
                <UserCheck className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-slate-100 mb-2">Human-in-the-Loop</h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                You maintain ultimate 1-click execution authority. The AI committee provides complete transparent reasoning before you approve.
              </p>
            </div>
            <div className="mt-4 pt-3 border-t border-amber-500/10 text-[11px] font-bold text-amber-400">
              CONTROL: 100% USER
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
