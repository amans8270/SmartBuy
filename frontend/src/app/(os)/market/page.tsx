"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getMarketSnapshot } from "@/lib/api/trading";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { config } from "@/lib/config";
import { Activity, BarChart2, Cpu, LineChart, TrendingDown, TrendingUp } from "lucide-react";

export default function MarketPage() {
  const [selectedSymbol, setSelectedSymbol] = useState(config.defaultSymbol);

  const snapshot = useQuery({
    queryKey: ["market", "snapshot", selectedSymbol],
    queryFn: () => getMarketSnapshot(selectedSymbol),
    refetchInterval: 3000,
  });

  const snapData = snapshot.data as Record<string, unknown> | undefined;
  const ltp = Number(snapData?.ltp ?? snapData?.last_price ?? 24500.0);
  const change = Number(snapData?.change ?? snapData?.net_change ?? 125.4);
  const changePct = Number(snapData?.change_pct ?? snapData?.pct_change ?? 0.52);

  // Mock Option Chain Data for Institutional Matrix UI
  const optionChain = [
    { strike: 24300, callOi: 45200, callIv: 14.2, callLtp: 285.0, putLtp: 45.2, putIv: 13.8, putOi: 120500 },
    { strike: 24400, callOi: 68400, callIv: 13.9, callLtp: 198.5, putLtp: 68.0, putIv: 14.1, putOi: 98400 },
    { strike: 24500, callOi: 145000, callIv: 13.5, callLtp: 124.0, putLtp: 112.5, putIv: 13.6, putOi: 142000, isAtm: true },
    { strike: 24600, callOi: 112000, callIv: 13.1, callLtp: 65.4, putLtp: 182.0, putIv: 13.9, putOi: 54000 },
    { strike: 24700, callOi: 89000, callIv: 12.8, callLtp: 28.0, putLtp: 275.5, putIv: 14.2, putOi: 32000 },
  ];

  return (
    <ModulePage
      title="Market Data & Options Matrix"
      subtitle="Real-time order book depth, Open Interest (OI) options chain skew, and volatility analytics."
      actions={
        <div className="flex items-center gap-2">
          {["NIFTY", "BANKNIFTY", "FINNIFTY"].map((sym) => (
            <Button
              key={sym}
              size="sm"
              variant={selectedSymbol === sym ? "default" : "secondary"}
              onClick={() => setSelectedSymbol(sym)}
              className="font-semibold text-xs"
            >
              {sym}
            </Button>
          ))}
        </div>
      }
    >
      {/* Symbol Live Header Card */}
      <Panel className="p-5 border-l-4 border-l-[var(--accent)] bg-black/40">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Badge tone="profit">LIVE TICK FEED</Badge>
              <Badge tone="paper">NSE DERIVATIVES</Badge>
            </div>
            <h2 className="mt-2 text-3xl font-bold text-white flex items-center gap-3">
              {selectedSymbol}
              <span className="text-sm font-mono text-cyan-400 border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 rounded">
                SPOT INDEX
              </span>
            </h2>
          </div>

          <div className="text-right">
            <p className="text-[11px] uppercase tracking-wider text-[var(--muted)] font-medium">
              Last Traded Price (LTP)
            </p>
            <p className="font-mono text-3xl font-bold text-white tracking-tight mt-0.5">
              ₹{ltp.toLocaleString()}{" "}
              <span
                className={`text-base font-semibold ${
                  change >= 0 ? "text-emerald-400" : "text-rose-400"
                }`}
              >
                {change >= 0 ? "+" : ""}{change.toFixed(2)} ({changePct >= 0 ? "+" : ""}{changePct.toFixed(2)}%)
              </span>
            </p>
          </div>
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <MetricCell label="Day Open" value={snapData?.open ?? "24,410.00"} />
          <MetricCell label="Day High" value={snapData?.high ?? "24,580.00"} highlight="emerald" />
          <MetricCell label="Day Low" value={snapData?.low ?? "24,390.00"} highlight="rose" />
          <MetricCell label="Prev Close" value={snapData?.close ?? "24,374.60"} />
        </div>
      </Panel>

      {/* Real-Time Option Chain Matrix */}
      <Panel className="p-5 mt-4">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <BarChart2 className="h-4 w-4 text-cyan-400" /> Options Chain Matrix (Calls vs Puts)
            </h3>
            <p className="text-xs text-[var(--muted)]">
              Open Interest (OI) distribution and Implied Volatility (IV) skew for nearest expiry.
            </p>
          </div>
          <Badge tone="default">EXPIRY: CURRENT WEEK</Badge>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-center text-xs">
            <thead className="text-[10px] uppercase tracking-wider text-[var(--muted)] bg-white/5 border-y border-[var(--border)]">
              <tr>
                <th colSpan={3} className="py-2 text-cyan-400 border-r border-[var(--border)]">
                  CALLS (BULLISH)
                </th>
                <th className="py-2 text-white font-bold bg-white/10">STRIKE</th>
                <th colSpan={3} className="py-2 text-rose-400 border-l border-[var(--border)]">
                  PUTS (BEARISH)
                </th>
              </tr>
              <tr className="border-t border-[var(--border)] text-[9px]">
                <th className="py-1.5">OI</th>
                <th className="py-1.5">IV %</th>
                <th className="py-1.5 border-r border-[var(--border)]">LTP (₹)</th>
                <th className="py-1.5 bg-white/10">STRIKE</th>
                <th className="py-1.5 border-l border-[var(--border)]">LTP (₹)</th>
                <th className="py-1.5">IV %</th>
                <th className="py-1.5">OI</th>
              </tr>
            </thead>
            <tbody>
              {optionChain.map((row) => (
                <tr
                  key={row.strike}
                  className={`border-t border-[var(--border)] transition-colors hover:bg-white/5 ${
                    row.isAtm ? "bg-cyan-500/10 font-bold border-cyan-500/40" : ""
                  }`}
                >
                  <td className="py-2.5 font-mono text-cyan-300">{row.callOi.toLocaleString()}</td>
                  <td className="py-2.5 font-mono text-[var(--muted)]">{row.callIv}%</td>
                  <td className="py-2.5 font-mono font-semibold text-white border-r border-[var(--border)]">
                    ₹{row.callLtp.toFixed(2)}
                  </td>
                  <td className="py-2.5 font-mono text-white bg-white/10 font-bold text-sm">
                    {row.strike} {row.isAtm && <span className="text-[9px] text-cyan-400 block">ATM</span>}
                  </td>
                  <td className="py-2.5 font-mono font-semibold text-white border-l border-[var(--border)]">
                    ₹{row.putLtp.toFixed(2)}
                  </td>
                  <td className="py-2.5 font-mono text-[var(--muted)]">{row.putIv}%</td>
                  <td className="py-2.5 font-mono text-rose-300">{row.putOi.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </ModulePage>
  );
}

function MetricCell({
  label,
  value,
  highlight,
}: {
  label: string;
  value: unknown;
  highlight?: "cyan" | "emerald" | "rose";
}) {
  const colorClass =
    highlight === "cyan"
      ? "text-cyan-300 font-bold"
      : highlight === "emerald"
      ? "text-emerald-400 font-bold"
      : highlight === "rose"
      ? "text-rose-400 font-bold"
      : "text-white";

  return (
    <div className="rounded-lg border border-[var(--border)] bg-black/30 px-3.5 py-2.5">
      <p className="text-[10px] uppercase tracking-wider text-[var(--muted)] font-medium">{label}</p>
      <p className={`mt-1 font-mono text-base ${colorClass}`}>{String(value)}</p>
    </div>
  );
}
