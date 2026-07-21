import { formatInTimeZone } from "date-fns-tz";

const IST = "Asia/Kolkata";

export function nowIst(): Date {
  return new Date();
}

export function formatIst(
  date: Date | string | number = new Date(),
  pattern = "HH:mm:ss",
): string {
  return formatInTimeZone(date, IST, pattern);
}

export function formatIstDateTime(
  date: Date | string | number = new Date(),
): string {
  return formatInTimeZone(date, IST, "dd MMM yyyy · HH:mm:ss");
}

export function isNearMarketClose(date: Date = new Date()): boolean {
  const hm = formatInTimeZone(date, IST, "HHmm");
  const n = Number(hm);
  return n >= 1520 && n <= 1530;
}

export function isMarketHours(date: Date = new Date()): boolean {
  const hm = Number(formatInTimeZone(date, IST, "HHmm"));
  const day = formatInTimeZone(date, IST, "i"); // 1=Mon .. 7=Sun
  if (day === "6" || day === "7") return false;
  return hm >= 915 && hm <= 1530;
}
