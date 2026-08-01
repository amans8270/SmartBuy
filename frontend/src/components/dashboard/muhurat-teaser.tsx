"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Sun } from "lucide-react";
import { Panel } from "@/components/ui/panel";
import { computePanchang, currentStatus, nextBestWindow } from "@/lib/muhurat";
import { useMuhuratCity } from "@/lib/muhurat/use-city";
import { formatIst } from "@/lib/time/ist";
import { cn } from "@/lib/utils";
import type { BlockKind } from "@/lib/muhurat";

const KIND_STYLES: Record<BlockKind, string> = {
  best: "border-emerald-500/40 text-emerald-300 bg-emerald-500/10",
  ok: "border-cyan-500/30 text-cyan-200 bg-cyan-500/10",
  caution: "border-amber-500/40 text-amber-300 bg-amber-500/10",
  avoid: "border-rose-500/40 text-rose-300 bg-rose-500/10",
};

/** Compact auspicious-timing teaser for the dashboard; full view at /muhurat. */
export function MuhuratTeaser() {
  const [city] = useMuhuratCity();
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 30_000);
    return () => clearInterval(id);
  }, []);

  const dayKey = formatIst(now, "yyyy-MM-dd");
  const panchang = useMemo(
    () => computePanchang(now, city),
    // dayKey intentionally pins the IST calendar date; city changes re-compute too.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [dayKey, city],
  );

  const status = currentStatus(panchang, now);
  const upcoming = status.kind === "best" ? null : nextBestWindow(panchang, now);

  return (
    <Panel className="p-4">
      <div className="flex items-center justify-between border-b border-[var(--border)] pb-2.5">
        <h3 className="flex items-center gap-2 text-sm font-bold text-white">
          <Sun className="h-4 w-4 text-amber-300" />
          Auspicious timing
        </h3>
        <Link href="/muhurat" className="text-xs text-cyan-300 hover:underline">
          Full muhurat →
        </Link>
      </div>

      <div className="mt-3 space-y-2">
        <span
          className={cn(
            "inline-flex items-center rounded-full border px-3 py-1 text-xs font-semibold",
            KIND_STYLES[status.kind],
          )}
        >
          {status.label} · until {formatIst(status.until, "h:mm a")}
        </span>
        <p className="text-xs text-[var(--muted)]">{status.detail}</p>
        {upcoming && (
          <p className="text-xs text-white/70">
            Next good window: <strong className="text-emerald-300">{upcoming.label}</strong> at{" "}
            {formatIst(upcoming.start, "h:mm a")}
          </p>
        )}
        <p className="text-[10px] text-[var(--muted)]/70">
          Insight only — trades are taken by the engine, on its own logic.
        </p>
      </div>
    </Panel>
  );
}
