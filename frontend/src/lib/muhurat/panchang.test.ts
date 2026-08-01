/**
 * Golden-value tests for the panchang engine.
 *
 * Reference values verified against standard almanac listings for
 * Mumbai on 2026-08-01 (Saturday), 2026-08-03 (Monday) and 2026-08-05 (Wednesday):
 * sunrise ≈ 06:15 IST, sunset ≈ 19:14 IST, daytime ≈ 779 min,
 * Saturday Rahu Kaal ≈ 09:30–11:07, Monday Rahu Kaal ≈ 07:53–09:30,
 * Wednesday Rahu Kaal ≈ 12:44–14:21, Abhijit ≈ 12:18–13:10.
 */
import { describe, expect, it } from "vitest";
import { CITIES } from "./cities";
import { bestWindows, computePanchang, currentStatus, nextBestWindow } from "./panchang";

const mumbai = CITIES[0];

/** Noon IST anchors a stable IST calendar date regardless of host timezone. */
function day(dateStr: string): Date {
  return new Date(`${dateStr}T12:00:00+05:30`);
}

/** "HH:MM" in IST for assertions. */
function hm(d: Date): string {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(d);
}

describe("sunrise/sunset (NOAA)", () => {
  it("matches almanac for Mumbai within 3 minutes", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    expect(hm(p.sunrise)).toBe("06:15");
    expect(hm(p.sunset)).toBe("19:14");
    expect(p.dayLengthMin).toBe(779);
  });
});

describe("kaal octants", () => {
  it("Saturday Rahu Kaal is the 3rd day-part", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    expect(p.vara.lord).toBe("Saturn");
    expect(hm(p.rahu.start)).toBe("09:30");
    expect(hm(p.rahu.end)).toBe("11:07");
  });

  it("Monday Rahu Kaal is the 2nd day-part", () => {
    const p = computePanchang(day("2026-08-03"), mumbai);
    expect(p.vara.lord).toBe("Moon");
    expect(hm(p.rahu.start)).toBe("07:53");
    expect(hm(p.rahu.end)).toBe("09:30");
  });

  it("Wednesday Rahu Kaal is the 5th day-part", () => {
    const p = computePanchang(day("2026-08-05"), mumbai);
    expect(p.vara.lord).toBe("Mercury");
    expect(hm(p.rahu.start)).toBe("12:44");
    expect(hm(p.rahu.end)).toBe("14:21");
  });

  it("Abhijit Muhurat is centred on local solar noon", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    expect(hm(p.abhijit.start)).toBe("12:18");
    expect(hm(p.abhijit.end)).toBe("13:10");
    const mid = new Date((p.abhijit.start.getTime() + p.abhijit.end.getTime()) / 2);
    const noon = new Date((p.sunrise.getTime() + p.sunset.getTime()) / 2);
    expect(Math.abs(mid.getTime() - noon.getTime())).toBeLessThan(60_000);
  });
});

describe("horas (Chaldean order from day lord)", () => {
  it("Saturday starts with Shani hora at sunrise", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    expect(p.horas).toHaveLength(24);
    expect(p.horas[0].planet).toBe("Saturn");
    expect(p.horas[0].favor).toBe("caution");
    expect(p.horas[1].planet).toBe("Jupiter");
    expect(p.horas[7].planet).toBe("Saturn"); // cycles back after 7
  });

  it("Wednesday starts with Budha hora (favorable)", () => {
    const p = computePanchang(day("2026-08-05"), mumbai);
    expect(p.horas[0].planet).toBe("Mercury");
    expect(p.horas[0].favor).toBe("favorable");
  });
});

describe("tithi / nakshatra (approximate, labelled in UI)", () => {
  it("2026-08-01 is Krishna Tritiya, Shatabhisha nakshatra", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    expect(p.tithi.index).toBe(18);
    expect(p.tithi.name).toBe("Tritiya");
    expect(p.tithi.paksha).toBe("Krishna");
    expect(p.nakshatra.name).toBe("Shatabhisha");
  });

  it("always yields valid indices and names", () => {
    for (const d of ["2026-01-01", "2026-04-14", "2026-08-01", "2026-12-25"]) {
      const p = computePanchang(day(d), mumbai);
      expect(p.tithi.index).toBeGreaterThanOrEqual(1);
      expect(p.tithi.index).toBeLessThanOrEqual(30);
      expect(p.nakshatra.index).toBeGreaterThanOrEqual(1);
      expect(p.nakshatra.index).toBeLessThanOrEqual(27);
      expect(p.tithi.name.length).toBeGreaterThan(0);
      expect(p.nakshatra.name.length).toBeGreaterThan(0);
    }
  });
});

describe("market timeline + status queries", () => {
  it("timeline spans exactly the 09:15–15:30 session without gaps", () => {
    const p = computePanchang(day("2026-08-03"), mumbai);
    expect(p.marketTimeline.length).toBeGreaterThan(0);
    expect(hm(p.marketTimeline[0].start)).toBe("09:15");
    expect(hm(p.marketTimeline[p.marketTimeline.length - 1].end)).toBe("15:30");
    for (let i = 1; i < p.marketTimeline.length; i++) {
      expect(p.marketTimeline[i].start.getTime()).toBe(p.marketTimeline[i - 1].end.getTime());
    }
  });

  it("Saturday 10:30 falls inside Rahu Kaal (avoid)", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    const st = currentStatus(p, new Date("2026-08-01T10:30:00+05:30"));
    expect(st.kind).toBe("avoid");
    expect(st.label).toBe("Rahu Kaal");
    expect(st.until.getTime()).toBe(p.rahu.end.getTime());
  });

  it("Abhijit wins over horas at solar noon (Saturday: no kaal overlap)", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    const st = currentStatus(p, new Date("2026-08-01T12:30:00+05:30"));
    expect(st.kind).toBe("best");
    expect(st.label).toBe("Abhijit Muhurat");
  });

  it("Rahu Kaal still suppresses Abhijit when they overlap (Wednesday noon)", () => {
    // Traditional counsel: never begin new ventures inside Rahu Kaal, even in
    // Abhijit. Suppressing a favourable signal is the harmless direction.
    const p = computePanchang(day("2026-08-05"), mumbai);
    const st = currentStatus(p, new Date("2026-08-05T13:00:00+05:30"));
    expect(st.kind).toBe("avoid");
    expect(st.label).toBe("Rahu Kaal");
  });

  it("best windows keep favourable-hora parts outside Abhijit", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    const windows = bestWindows(p);
    const abhijit = `${hm(p.abhijit.start)}-${hm(p.abhijit.end)}`;
    expect(windows.some((w) => w.label === "Abhijit Muhurat")).toBe(true);
    // Budha hora portion before Abhijit must survive trimming
    const budha = windows.filter((w) => w.label === "Budha hora");
    expect(budha.length).toBe(1);
    expect(hm(budha[0].start)).toBe("11:39");
    expect(hm(budha[0].end)).toBe(hm(p.abhijit.start));
    expect(abhijit).toBe("12:18-13:10");
  });

  it("nextBestWindow only looks forward", () => {
    const p = computePanchang(day("2026-08-01"), mumbai);
    const early = new Date("2026-08-01T09:00:00+05:30");
    const nb = nextBestWindow(p, early);
    expect(nb).not.toBeNull();
    expect(nb!.end.getTime()).toBeGreaterThan(early.getTime());
    const late = new Date("2026-08-01T15:29:00+05:30");
    const nbLate = nextBestWindow(p, late);
    expect(nbLate).not.toBeNull();
    expect(nbLate!.label).toBe("Guru hora");
  });
});
