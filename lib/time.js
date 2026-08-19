// Business time for the pilot. PRD-v1 DAT-004: aggregation uses the STORE timezone,
// never the server's. Vercel runs UTC, so `new Date().toISOString().slice(0,10)` is wrong
// for every event after 18:30 UTC = 00:00 IST. That bug is what this file exists to stop.

export const STORE_TZ = "Asia/Kolkata";

const dateFmt = new Intl.DateTimeFormat("en-CA", {
  timeZone: STORE_TZ,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});

const partsFmt = new Intl.DateTimeFormat("en-GB", {
  timeZone: STORE_TZ,
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

/** Business date (YYYY-MM-DD) in store-local time for a ms epoch / Date. */
export function businessDate(ts = Date.now()) {
  return dateFmt.format(new Date(ts)); // en-CA gives YYYY-MM-DD
}

/** Store-local hour 0–23 for a ms epoch. */
export function storeHour(ts = Date.now()) {
  return Number(partsFmt.format(new Date(ts)).slice(0, 2));
}

/** Store-local "HH:MM" for a ms epoch. */
export function storeClock(ts = Date.now()) {
  return partsFmt.format(new Date(ts));
}

/**
 * Store opening hours, if configured. Returns null when unknown — deliberately.
 * PRD-v1 Q-04/Roadmap §9 leave opening hours open, and DAT-005 coverage cannot be
 * computed without them. A guessed 10:00–21:00 would render as a real coverage %,
 * which is exactly the failure the docs forbid.
 */
export function openingHours() {
  const open = process.env.STORE_OPEN_HOUR;
  const close = process.env.STORE_CLOSE_HOUR;
  if (open == null || close == null) return null;
  const o = Number(open);
  const c = Number(close);
  if (!Number.isFinite(o) || !Number.isFinite(c) || c <= o) return null;
  return { openHour: o, closeHour: c, expectedMinutes: (c - o) * 60 };
}

/** Minutes of the business day elapsed so far, bounded to opening hours. */
export function elapsedOpenMinutes(date, hours, now = Date.now()) {
  if (!hours) return null;
  if (date !== businessDate(now)) return hours.expectedMinutes; // a past day is complete
  const [h, m] = storeClock(now).split(":").map(Number);
  const mins = h * 60 + m - hours.openHour * 60;
  return Math.max(0, Math.min(hours.expectedMinutes, mins));
}
