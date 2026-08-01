"use client";

import { useEffect, useMemo, useState } from "react";
import { Clock, MapPin, Star, Sun, ShieldAlert } from "lucide-react";
import { Panel } from "@/components/ui/panel";
import {
  bestWindows,
  CITIES,
  computePanchang,
  currentStatus,
  MURAT_DISCLAIMER,
  type BlockKind,
} from "@/lib/muhurat";
import { useMuhuratCity } from "@/lib/muhurat/use-city";
import { formatIst } from "@/lib/time/ist";
import { cn } from "@/lib/utils";

const KIND_STYLES: Record<
  BlockKind,
  { chip: string; bar: string; text: string }
> = {
  best: {
    chip: "border-emerald-500/40 text-emerald-300 bg-emerald-500/10",
    bar: "bg-emerald-500/70",
    text: "text-emerald-300",
  },
  ok: {
    chip: "border-cyan-500/30 text-cyan-200 bg-cyan-500/10",
    bar: "bg-cyan-500/40",
    text: "text-cyan-200",
  },
  caution: {
    chip: "border-amber-500/40 text-amber-300 bg-amber-500/10",
    bar: "bg-amber-500/60",
    text: "text-amber-300",
  },
  avoid: {
    chip: "border-rose-500/40 text-rose-300 bg-rose-500/10",
    bar: "bg-rose-500/60",
    text: "text-rose-300",
  },
};

function fmtLeft(ms: number): string {
  if (ms <= 0) return "0m";
  const mins = Math.floor(ms / 60000);
  const h = Math.floor(mins / 60);
  return h > 0 ? `${h}h ${mins % 60}m` : `${mins}m`;
}

const hm = (d: Date) => formatIst(d, "h:mm a");

export default function MuhuratPage() {
  const [city, setCity] = useMuhuratCity();
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 30_000);
    return () => clearInterval(id);
  }, []);

  const dayKey = formatIst(now, "yyyy-MM-dd");
  const p = useMemo(
    () => computePanchang(now, city),
    // dayKey intentionally pins the IST calendar date; city changes re-compute too.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [dayKey, city],
  );

  const status = currentStatus(p, now);
  const windows = bestWindows(p);
  const styles = KIND_STYLES[status.kind];

  const sessionStart = p.marketTimeline[0]?.start;
  const sessionEnd = p.marketTimeline[p.marketTimeline.length - 1]?.end;
  const sessionMs =
    sessionStart && sessionEnd ? sessionEnd.getTime() - sessionStart.getTime() : 0;
  const nowPos =
    sessionStart && sessionMs > 0
      ? Math.min(100, Math.max(0, ((now.getTime() - sessionStart.getTime()) / sessionMs) * 100))
      : null;

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      {/* Header + city */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Muhurat</h1>
          <p className="mt-1 text-sm text-[var(--muted)]">
            Auspicious timing for {formatIst(now, "EEEE, d MMMM yyyy")} — a quiet companion to your
            trading day.
          </p>
        </div>
        <label className="flex items-center gap-2 text-sm text-[var(--muted)]">
          <MapPin className="h-4 w-4 text-cyan-300" />
          <select
            aria-label="City for sunrise timing"
            value={city.id}
            onChange={(e) => setCity(CITIES.find((c) => c.id === e.target.value) ?? CITIES[0])}
            className="rounded-lg border border-[var(--border)] bg-[var(--panel)] px-3 py-2 text-sm text-white focus:border-cyan-400 focus:outline-none"
          >
            {CITIES.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      {/* Non-interference disclaimer */}
      <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-xs text-amber-200/80">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
        <p>
          {MURAT_DISCLAIMER} Tithi and nakshatra shown here are{" "}
          <em>approximate</em> — treat them as gentle guidance, not rules.
        </p>
      </div>

      {/* Hero status */}
      <Panel className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div
              className={cn(
                "flex h-12 w-12 items-center justify-center rounded-xl border",
                styles.chip,
              )}
            >
              {status.kind === "best" ? (
                <Star className="h-6 w-6" />
              ) : (
                <Sun className="h-6 w-6" />
              )}
            </div>
            <div>
              <p className={cn("text-xl font-bold", styles.text)}>{status.label}</p>
              <p className="text-sm text-[var(--muted)]">{status.detail}</p>
            </div>
          </div>
          <div className="text-right">
            <p className={`font-mono text-lg font-semibold ${styles.text}`}>
              ends in {fmtLeft(status.until.getTime() - now.getTime())}
            </p>
            <p className="text-xs text-[var(--muted)]">until {hm(status.until)}</p>
          </div>
        </div>
      </Panel>

      {/* Market-day timeline */}
      <Panel className="p-5">
        <div className="flex flex-wrap items-center justify-between border-b border-[var(--border)] pb-3">
          <h3 className="text-sm font-bold text-white">Today&rsquo;s market session</h3>
          <span className="text-xs text-[var(--muted)]">9:15 AM – 3:30 PM IST · {city.name}</span>
        </div>

        <div className="relative mt-4">
          <div className="flex h-9 w-full overflow-hidden rounded-lg border border-[var(--border)] bg-black/40">
            {p.marketTimeline.map((b, i) => {
              const pct = sessionMs > 0 ? ((b.end.getTime() - b.start.getTime()) / sessionMs) * 100 : 0;
              return (
                <div
                  key={i}
                  title={`${b.label} · ${hm(b.start)} – ${hm(b.end)}`}
                  className={cn("h-full border-r border-black/40 last:border-r-0", KIND_STYLES[b.kind].bar)}
                  style={{ width: `${pct}%` }}
                />
              );
            })}
          </div>
          {/* Now marker */}
          {nowPos !== null && nowPos > 0 && nowPos < 100 && (
            <div
              className="absolute -top-1 bottom-0 w-px bg-white/90"
              style={{ left: `${nowPos}%`, height: "calc(100% + 8px)" }}
              aria-hidden
            >
              <span className="absolute -top-4 left-1/2 -translate-x-1/2 text-[9px] text-white/70">
                now
              </span>
            </div>
          )}
          {/* Hour ticks */}
          <div className="mt-1.5 flex justify-between text-[10px] text-[var(--muted)]">
            {["9:15", "10:30", "12:00", "1:30", "3:30"].map((t) => (
              <span key={t}>{t}</span>
            ))}
          </div>
        </div>

        {/* Legend */}
        <div className="mt-3 flex flex-wrap gap-4 text-xs text-[var(--muted)]">
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500/70" /> Auspicious
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-cyan-500/40" /> Neutral
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-amber-500/60" /> Go slow
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-rose-500/60" /> Avoid (Rahu / Yama / Gulika)
          </span>
        </div>
      </Panel>

      {/* Best windows + panchang */}
      <div className="grid gap-4 md:grid-cols-2">
        <Panel className="p-4">
          <h3 className="flex items-center gap-2 text-sm font-bold text-white">
            <Star className="h-4 w-4 text-emerald-300" />
            Best windows today
          </h3>
          <div className="mt-3 space-y-2">
            {windows.length === 0 && (
              <p className="py-2 text-sm text-[var(--muted)]">
                No distinctly auspicious windows inside market hours today.
              </p>
            )}
            {windows.map((w, i) => (
              <div
                key={i}
                className="flex items-center justify-between rounded-lg border border-emerald-500/25 bg-emerald-500/5 px-3.5 py-2.5"
              >
                <span className="font-mono text-sm text-emerald-200">
                  {hm(w.start)} – {hm(w.end)}
                </span>
                <span className="text-sm text-white">{w.label}</span>
              </div>
            ))}
          </div>
        </Panel>

        <Panel className="p-4">
          <h3 className="flex items-center gap-2 text-sm font-bold text-white">
            <Clock className="h-4 w-4 text-cyan-300" />
            Panchang summary
          </h3>
          <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2.5 text-sm">
            <dt className="text-[var(--muted)]">Day (Vara)</dt>
            <dd className="text-white">{p.vara.name}</dd>
            <dt className="text-[var(--muted)]">Tithi</dt>
            <dd className="text-white">
              {p.tithi.paksha} {p.tithi.name}
            </dd>
            <dt className="text-[var(--muted)]">Nakshatra</dt>
            <dd className="text-white">{p.nakshatra.name}</dd>
            <dt className="text-[var(--muted)]">Sunrise / Sunset</dt>
            <dd className="text-white">
              {hm(p.sunrise)} / {hm(p.sunset)}
            </dd>
            <dt className="text-[var(--muted)]">Rahu Kaal</dt>
            <dd className="text-rose-300">
              {hm(p.rahu.start)} – {hm(p.rahu.end)}
            </dd>
            <dt className="text-[var(--muted)]">Abhijit Muhurat</dt>
            <dd className="text-emerald-300">
              {hm(p.abhijit.start)} – {hm(p.abhijit.end)}
            </dd>
            <dt className="text-[var(--muted)]">Yama Ghanta</dt>
            <dd className="text-rose-300/80">
              {hm(p.yama.start)} – {hm(p.yama.end)}
            </dd>
            <dt className="text-[var(--muted)]">Gulika Kaal</dt>
            <dd className="text-rose-300/80">
              {hm(p.gulika.start)} – {hm(p.gulika.end)}
            </dd>
          </dl>
        </Panel>
      </div>
    </div>
  );
}
