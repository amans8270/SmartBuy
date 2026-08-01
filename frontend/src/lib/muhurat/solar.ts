/**
 * Sunrise/sunset + solar/lunar longitude — deterministic astronomy, no network.
 *
 * Sunrise/sunset use the NOAA Solar Calculator equations (zenith 90.833°),
 * accurate to ~1–2 minutes. Sun/Moon ecliptic longitudes use Paul Schlyter's
 * low-precision algorithm (~0.3° typical), which is sufficient for tithi /
 * nakshatra *insight* (labelled approximate in the UI).
 */

const RAD = Math.PI / 180;
const DEG = 180 / Math.PI;

function norm360(deg: number): number {
  const d = deg % 360;
  return d < 0 ? d + 360 : d;
}

function julianDay(date: Date): number {
  return date.getTime() / 86400000 - 0.5 + 2440588;
}

// ─── NOAA solar position ────────────────────────────────────────────────────

function sunGeomMeanLong(t: number): number {
  return norm360(280.46646 + t * (36000.76983 + t * 0.0003032));
}

function sunGeomMeanAnom(t: number): number {
  return 357.52911 + t * (35999.05029 - 0.0001537 * t);
}

function earthOrbitEccentricity(t: number): number {
  return 0.016708634 - t * (0.000042037 + 0.0000001267 * t);
}

function sunEqOfCenter(t: number): number {
  const m = sunGeomMeanAnom(t) * RAD;
  return (
    Math.sin(m) * (1.914602 - t * (0.004817 + 0.000014 * t)) +
    Math.sin(2 * m) * (0.019993 - 0.000101 * t) +
    Math.sin(3 * m) * 0.000289
  );
}

export function sunTrueLongitude(date: Date): number {
  const t = (julianDay(date) - 2451545.0) / 36525;
  return norm360(sunGeomMeanLong(t) + sunEqOfCenter(t));
}

function sunDeclination(t: number): number {
  const l = norm360(sunGeomMeanLong(t) + sunEqOfCenter(t)) * RAD;
  const meanObliq =
    23 +
    (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60;
  const obliqCorr = (meanObliq + 0.00256 * Math.cos((125.04 - 1934.136 * t) * RAD)) * RAD;
  return Math.asin(Math.sin(obliqCorr) * Math.sin(l));
}

function equationOfTime(t: number): number {
  const e = earthOrbitEccentricity(t);
  const l0 = sunGeomMeanLong(t) * RAD;
  const m = sunGeomMeanAnom(t) * RAD;
  const meanObliq =
    (23 +
      (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60 +
      0.00256 * Math.cos((125.04 - 1934.136 * t) * RAD)) * RAD;
  const y = Math.tan(meanObliq / 2) ** 2;
  return (
    4 *
    DEG *
    (y * Math.sin(2 * l0) -
      2 * e * Math.sin(m) +
      4 * e * y * Math.sin(m) * Math.cos(2 * l0) -
      0.5 * y * y * Math.sin(4 * l0) -
      1.25 * e * e * Math.sin(2 * m))
  );
}

function hourAngleSunrise(lat: number, decl: number): number {
  const latR = lat * RAD;
  const cosH =
    Math.cos(90.833 * RAD) / (Math.cos(latR) * Math.cos(decl)) -
    Math.tan(latR) * Math.tan(decl);
  // Clamp for edge cases (never triggers for Indian latitudes).
  return Math.acos(Math.min(1, Math.max(-1, cosH))) * DEG;
}

/**
 * Sunrise and sunset (absolute Date values) for the given UTC-midnight date
 * and location. Lng is decimal degrees, positive east.
 */
export function sunriseSunset(dateUtcMidnight: Date, lat: number, lng: number): { sunrise: Date; sunset: Date } {
  const jd = julianDay(dateUtcMidnight);
  const t = (jd - 2451545.0) / 36525;
  const decl = sunDeclination(t);
  const eqTime = equationOfTime(t);
  const ha = hourAngleSunrise(lat, decl);

  const sunriseMin = 720 - 4 * (lng + ha) - eqTime; // minutes past UTC midnight
  const sunsetMin = 720 - 4 * (lng - ha) - eqTime;

  return {
    sunrise: new Date(dateUtcMidnight.getTime() + sunriseMin * 60000),
    sunset: new Date(dateUtcMidnight.getTime() + sunsetMin * 60000),
  };
}

// ─── Moon position (Schlyter low-precision) ─────────────────────────────────

export function moonLongitude(date: Date): number {
  const d = julianDay(date) - 2451543.5;

  // Orbital elements
  const N = norm360(125.1228 - 0.0529538083 * d);
  const i = 5.1454 * RAD;
  const w = norm360(318.0634 + 0.1643573223 * d);
  const a = 60.2666;
  const e = 0.0549;
  const M = norm360(115.3654 + 13.0649929509 * d) * RAD;

  // Eccentric anomaly (2 iterations is plenty at e=0.055)
  let E = M + e * Math.sin(M) * (1 + e * Math.cos(M));
  E = E - (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));

  const xv = a * (Math.cos(E) - e);
  const yv = a * Math.sqrt(1 - e * e) * Math.sin(E);
  const r = Math.sqrt(xv * xv + yv * yv);
  const v = Math.atan2(yv, xv) + w * RAD;

  // Geocentric ecliptic longitude
  const Nr = N * RAD;
  const xh = r * (Math.cos(Nr) * Math.cos(v) - Math.sin(Nr) * Math.sin(v) * Math.cos(i));
  const yh = r * (Math.sin(Nr) * Math.cos(v) + Math.cos(Nr) * Math.sin(v) * Math.cos(i));
  let lon = norm360(Math.atan2(yh, xh) * DEG);

  // Major perturbation terms (degrees)
  const Ms = norm360(356.047 + 0.9856002585 * d); // sun mean anomaly
  const Mm = norm360(M * DEG); // moon mean anomaly
  const Ls = norm360(282.9404 + 4.70935e-5 * d) + Ms; // sun mean longitude
  const Lm = norm360(N + w + Mm); // moon mean longitude
  const D = Lm - Ls; // mean elongation
  const F = Lm - N; // argument of latitude
  const s = (x: number) => Math.sin(x * RAD);

  lon +=
    -1.274 * s(Mm - 2 * D) + // evection
    0.658 * s(2 * D) + // variation
    -0.186 * s(Ms) + // yearly inequality
    -0.059 * s(2 * Mm - 2 * D) +
    -0.057 * s(Mm - 2 * D - Ms) +
    0.053 * s(Mm + 2 * D) +
    0.046 * s(2 * D - Ms) +
    0.041 * s(Mm - Ms);

  return norm360(lon);
}

/** Lahiri ayanamsa (sidereal correction), ≈23.853° at J2000, +50.29"/yr. */
export function lahiriAyanamsa(date: Date): number {
  const yearsSince2000 = (julianDay(date) - 2451545.0) / 365.25;
  return 23.853 + 0.01397 * yearsSince2000;
}

/** Sun–Moon elongation in degrees (0–360), basis of tithi. */
export function sunMoonElongation(date: Date): number {
  return norm360(moonLongitude(date) - sunTrueLongitude(date));
}
