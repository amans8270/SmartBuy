/**
 * Panchang / muhurat computation — pure functions of date + city.
 *
 * Kaal blocks (Rahu Kaal, Yama Ghanta, Gulika Kaal) divide daylight into
 * eighths starting at sunrise, with weekday-fixed octants. Abhijit Muhurat
 * centres on local solar noon. Horas follow the Chaldean planetary order.
 * All times are absolute `Date` objects; the "day" is the IST calendar date.
 */

import { formatInTimeZone, fromZonedTime } from "date-fns-tz";
import { lahiriAyanamsa, moonLongitude, sunriseSunset, sunMoonElongation } from "./solar";
import type {
  BlockKind,
  City,
  Favor,
  Hora,
  MuhuratStatus,
  PanchangDay,
  Planet,
  Span,
  TimeBlock,
} from "./types";

const IST = "Asia/Kolkata";

// ─── Classical tables ───────────────────────────────────────────────────────

/** Weekday (0=Sun … 6=Sat) → 1-indexed day-octant from sunrise. */
const RAHU_OCTANT = [8, 2, 7, 5, 6, 4, 3];
const YAMA_OCTANT = [5, 4, 3, 2, 1, 6, 7];
const GULIKA_OCTANT = [7, 6, 5, 4, 3, 2, 1];

const DAY_LORDS: Planet[] = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"];
const VARA_NAMES = [
  "Ravivara (Sunday)",
  "Somavara (Monday)",
  "Mangalavara (Tuesday)",
  "Budhavara (Wednesday)",
  "Guruvura (Thursday)",
  "Shukravara (Friday)",
  "Shanivara (Saturday)",
];

/** Chaldean order. Hora at sunrise belongs to the day lord. */
const CHALDEAN: Planet[] = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"];

const PLANET_DEV: Record<Planet, string> = {
  Sun: "Surya",
  Moon: "Chandra",
  Mars: "Mangal",
  Mercury: "Budha",
  Jupiter: "Guru",
  Venus: "Shukra",
  Saturn: "Shani",
};

const PLANET_FAVOR: Record<Planet, Favor> = {
  Mercury: "favorable", // Budha — commerce, intellect
  Jupiter: "favorable", // Guru — growth, expansion
  Venus: "favorable", // Shukra — wealth, comfort
  Moon: "neutral", // Chandra — sentiment, fast
  Sun: "neutral", // Surya — authority, mixed
  Mars: "caution", // Mangal — impulsive aggression
  Saturn: "caution", // Shani — delays, pressure
};

const TITHI_NAMES = [
  "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
  "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
  "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi",
];

const NAKSHATRA_NAMES = [
  "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
  "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
  "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
  "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
  "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada",
  "Revati",
];

// ─── Helpers ────────────────────────────────────────────────────────────────

function istDateString(now: Date): string {
  return formatInTimeZone(now, IST, "yyyy-MM-dd");
}

function istZoned(dateStr: string, hhmm: string): Date {
  return fromZonedTime(`${dateStr}T${hhmm}:00`, IST);
}

/** UTC midnights bracket the IST-day solar anchor used by the NOAA equations. */
function utcMidnightOfIstDate(dateStr: string, addDays = 0): Date {
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + addDays));
}

function octantSpan(sunrise: Date, sunset: Date, octant: number): Span {
  const dayMs = sunset.getTime() - sunrise.getTime();
  const partMs = dayMs / 8;
  const start = sunrise.getTime() + (octant - 1) * partMs;
  return { start: new Date(start), end: new Date(start + partMs) };
}

function clip(span: Span, from: Date, to: Date): Span | null {
  const start = span.start > from ? span.start : from;
  const end = span.end < to ? span.end : to;
  return start < end ? { start, end } : null;
}

function overlaps(a: Span, b: Span): boolean {
  return a.start < b.end && b.start < a.end;
}

function subtract(outer: Span, holes: Span[]): Span[] {
  let parts: Span[] = [{ ...outer }];
  for (const hole of holes) {
    const next: Span[] = [];
    for (const p of parts) {
      if (!overlaps(p, hole)) {
        next.push(p);
        continue;
      }
      if (p.start < hole.start) next.push({ start: p.start, end: hole.start });
      if (hole.end < p.end) next.push({ start: hole.end, end: p.end });
    }
    parts = next;
  }
  return parts;
}

function inSpan(now: Date, s: Span): boolean {
  return now >= s.start && now < s.end;
}

// ─── Main computation ───────────────────────────────────────────────────────

export function computePanchang(day: Date, city: City): PanchangDay {
  const dateStr = istDateString(day);
  const anchor = utcMidnightOfIstDate(dateStr); // solar anchor, UTC

  const { sunrise, sunset } = sunriseSunset(anchor, city.lat, city.lng);
  // Next day's sunrise bounds the night horas.
  const { sunrise: nextSunrise } = sunriseSunset(
    utcMidnightOfIstDate(dateStr, 1),
    city.lat,
    city.lng,
  );

  const weekday = Number(formatInTimeZone(sunrise, IST, "i")) % 7; // 1=Mon..7=Sun → 0=Sun..6=Sat
  const dayMs = sunset.getTime() - sunrise.getTime();
  const noon = new Date(sunrise.getTime() + dayMs / 2);
  const muhurtaMs = dayMs / 15; // one day-muhurta ≈ 48 min

  const rahu = octantSpan(sunrise, sunset, RAHU_OCTANT[weekday]);
  const yama = octantSpan(sunrise, sunset, YAMA_OCTANT[weekday]);
  const gulika = octantSpan(sunrise, sunset, GULIKA_OCTANT[weekday]);
  const abhijit: Span = {
    start: new Date(noon.getTime() - muhurtaMs / 2),
    end: new Date(noon.getTime() + muhurtaMs / 2),
  };

  // ── Horas: 12 day parts + 12 night parts from sunrise ──
  const lord = DAY_LORDS[weekday];
  const lordIdx = CHALDEAN.indexOf(lord);
  const horas: Hora[] = [];
  const dayPartMs = dayMs / 12;
  const nightMs = nextSunrise.getTime() - sunset.getTime();
  const nightPartMs = nightMs / 12;
  for (let k = 0; k < 24; k++) {
    const isDay = k < 12;
    const base = isDay ? sunrise.getTime() + k * dayPartMs : sunset.getTime() + (k - 12) * nightPartMs;
    const planet = CHALDEAN[(lordIdx + k) % 7];
    horas.push({
      start: new Date(base),
      end: new Date(base + (isDay ? dayPartMs : nightPartMs)),
      planet,
      favor: PLANET_FAVOR[planet],
    });
  }

  // ── Tithi & nakshatra at sunrise (traditional day basis; approximate) ──
  const elong = sunMoonElongation(sunrise);
  const tithiIndex = Math.min(29, Math.floor(elong / 12)); // 0..29
  const paksha: "Shukla" | "Krishna" = tithiIndex < 15 ? "Shukla" : "Krishna";
  const tithiName =
    tithiIndex === 14 ? "Purnima" : tithiIndex === 29 ? "Amavasya" : TITHI_NAMES[tithiIndex % 15];

  const siderealMoon = (moonLongitude(sunrise) - lahiriAyanamsa(sunrise) + 360) % 360;
  const nakIndex = Math.min(26, Math.floor(siderealMoon / (360 / 27)));

  const marketTimeline = buildMarketTimeline(dateStr, { rahu, yama, gulika, abhijit, horas });

  return {
    date: dateStr,
    city,
    sunrise,
    sunset,
    dayLengthMin: Math.round(dayMs / 60000),
    vara: { weekday, lord, name: VARA_NAMES[weekday] },
    tithi: { index: tithiIndex + 1, name: tithiName, paksha },
    nakshatra: { index: nakIndex + 1, name: NAKSHATRA_NAMES[nakIndex] },
    rahu,
    yama,
    gulika,
    abhijit,
    horas,
    marketTimeline,
  };
}

// ─── Market-session timeline ────────────────────────────────────────────────

type Kaals = Pick<PanchangDay, "rahu" | "yama" | "gulika" | "abhijit" | "horas">;

const KAAL_LABELS: Array<{ key: "rahu" | "yama" | "gulika"; label: string }> = [
  { key: "rahu", label: "Rahu Kaal" },
  { key: "yama", label: "Yama Ghanta" },
  { key: "gulika", label: "Gulika Kaal" },
];

function buildMarketTimeline(dateStr: string, k: Kaals): TimeBlock[] {
  const open = istZoned(dateStr, "09:15");
  const close = istZoned(dateStr, "15:30");

  // Collect boundary timestamps clipped to the session.
  const edges = new Set<number>([open.getTime(), close.getTime()]);
  const clipAll = (s: Span) => {
    const c = clip(s, open, close);
    if (c) {
      edges.add(c.start.getTime());
      edges.add(c.end.getTime());
    }
  };
  clipAll(k.rahu);
  clipAll(k.yama);
  clipAll(k.gulika);
  clipAll(k.abhijit);
  k.horas.forEach((h) => clipAll(h));

  const ordered = [...edges].sort((a, b) => a - b).map((t) => new Date(t));
  const blocks: TimeBlock[] = [];

  for (let i = 0; i < ordered.length - 1; i++) {
    const start = ordered[i];
    const end = ordered[i + 1];
    if (start >= end) continue;
    blocks.push({ start, end, ...classifyAt(new Date((start.getTime() + end.getTime()) / 2), k) });
  }
  return blocks;
}

function classifyAt(at: Date, k: Kaals): { kind: BlockKind; label: string; detail?: string } {
  for (const { key, label } of KAAL_LABELS) {
    if (inSpan(at, k[key])) {
      return { kind: "avoid", label, detail: "Traditionally avoided for new beginnings" };
    }
  }
  if (inSpan(at, k.abhijit)) {
    return { kind: "best", label: "Abhijit Muhurat", detail: "The most auspicious moment of the day" };
  }
  const hora = k.horas.find((h) => inSpan(at, h));
  if (hora) {
    const dev = PLANET_DEV[hora.planet];
    if (hora.favor === "favorable") {
      return { kind: "best", label: `${dev} hora`, detail: "Favorable for clear, measured decisions" };
    }
    if (hora.favor === "caution") {
      return { kind: "caution", label: `${dev} hora`, detail: "Go slow; avoid impulsive entries" };
    }
    return { kind: "ok", label: `${dev} hora`, detail: "Neutral period" };
  }
  return { kind: "ok", label: "Market session", detail: "Neutral period" };
}

// ─── Status queries (for dashboard teaser + hero card) ─────────────────────

/** What's on *right now* — checks kaals, Abhijit and horas in priority order. */
export function currentStatus(p: PanchangDay, now: Date): MuhuratStatus {
  for (const { key, label } of KAAL_LABELS) {
    if (inSpan(now, p[key])) {
      return {
        kind: "avoid",
        label,
        detail: "Traditionally avoided for new beginnings",
        until: p[key].end,
      };
    }
  }
  if (inSpan(now, p.abhijit)) {
    return {
      kind: "best",
      label: "Abhijit Muhurat",
      detail: "The most auspicious moment of the day",
      until: p.abhijit.end,
    };
  }
  const hora = p.horas.find((h) => inSpan(now, h));
  if (hora) {
    const dev = PLANET_DEV[hora.planet];
    if (hora.favor === "favorable") {
      return { kind: "best", label: `${dev} hora`, detail: "Favorable for clear, measured decisions", until: hora.end };
    }
    if (hora.favor === "caution") {
      return { kind: "caution", label: `${dev} hora`, detail: "Go slow; avoid impulsive entries", until: hora.end };
    }
    return { kind: "ok", label: `${dev} hora`, detail: "Neutral period", until: hora.end };
  }
  // Outside today's computed window (pre-sunrise / post-midnight)
  return { kind: "ok", label: "Regular time", detail: "No special muhurat active", until: p.sunrise };
}

/** The next best (non-avoid) window within today's market hours, if any. */
export function nextBestWindow(p: PanchangDay, now: Date): TimeBlock | null {
  return (
    p.marketTimeline.find((b) => b.kind === "best" && b.end > now) ?? null
  );
}

/** Best windows across today's market session (Abhijit + favorable horas, avoid blocks removed). */
export function bestWindows(p: PanchangDay): TimeBlock[] {
  const session: Span = {
    start: istZoned(p.date, "09:15"),
    end: istZoned(p.date, "15:30"),
  };
  const avoidSpans = [p.rahu, p.yama, p.gulika];

  const out: TimeBlock[] = [];

  const ab = clip(p.abhijit, session.start, session.end);
  if (ab) {
    out.push({
      ...ab,
      kind: "best",
      label: "Abhijit Muhurat",
      detail: "The most auspicious moment of the day",
    });
  }

  const abhijitClipped = ab ? [ab] : [];
  for (const h of p.horas.filter((h) => h.favor === "favorable")) {
    const inSession = clip(h, session.start, session.end);
    if (!inSession) continue;
    // Avoid blocks and Abhijit itself are carved out — Abhijit is listed on its own.
    for (const free of subtract(inSession, [...avoidSpans, ...abhijitClipped])) {
      out.push({
        ...free,
        kind: "best",
        label: `${PLANET_DEV[h.planet]} hora`,
        detail: "Favorable for clear, measured decisions",
      });
    }
  }

  return out.sort((a, b) => a.start.getTime() - b.start.getTime());
}
