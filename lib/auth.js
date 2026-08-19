// Auth. Two separate doors, both closed by default.
//
//   1. Device auth  — the edge agent posting counts/heartbeats. Per-store API key.
//   2. Human auth   — the dashboard. Password -> HMAC-signed session cookie.
//
// findings-2026-08-01 C1/C2 are the reason this file exists:
//   C1  GET /api/v1/dashboard had no auth at all — anyone with the URL read the business
//   C2  POST /api/v1/counts returned `if (!key) return true` — a forgotten env var
//       silently DISABLED authentication instead of failing closed.
//
// So the rule here is absolute: **a missing secret denies, it never permits.**
// Web Crypto only — this runs in middleware (edge) as well as in route handlers.

export const SESSION_COOKIE = "bch_session";
const SESSION_TTL_MS = 12 * 60 * 60 * 1000;

// ------------------------------------------------------------------ device

/**
 * Per-store device keys.
 *   STORE_KEYS='{"store-1":"<key>","store-2":"<key>"}'   (preferred, multi-store)
 *   STORE_API_KEY='<key>'                                (single store, legacy)
 * Unset => no device may write. Deny by default.
 */
function deviceKeys() {
  const raw = process.env.STORE_KEYS;
  if (raw) {
    try {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object") return parsed;
    } catch {
      return {}; // malformed config denies; it does not fall back to open
    }
  }
  const single = process.env.STORE_API_KEY;
  if (single) return { [process.env.DEFAULT_STORE_ID || "store-1"]: single };
  return {};
}

function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

/**
 * Authenticate a device request. Returns { ok, storeId, error }.
 * The store is derived from the KEY, not from the request body — a device cannot
 * write into another store by changing `store_id` (DAT-002).
 */
export function authDevice(req) {
  const keys = deviceKeys();
  const names = Object.keys(keys);
  if (names.length === 0) {
    return { ok: false, status: 503, error: "device auth not configured: set STORE_KEYS" };
  }
  const presented = req.headers.get("x-api-key");
  if (!presented) return { ok: false, status: 401, error: "missing x-api-key" };
  for (const storeId of names) {
    if (timingSafeEqual(String(keys[storeId]), presented)) return { ok: true, storeId };
  }
  return { ok: false, status: 401, error: "unknown key" };
}

// ------------------------------------------------------------------- human

const enc = new TextEncoder();

function b64url(bytes) {
  let s = "";
  for (const b of new Uint8Array(bytes)) s += String.fromCharCode(b);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function hmac(secret, message) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(await crypto.subtle.sign("HMAC", key, enc.encode(message)));
}

/** Mint a session token. Returns null when SESSION_SECRET is unset — deny by default. */
export async function mintSession(subject = "owner") {
  const secret = process.env.SESSION_SECRET;
  if (!secret) return null;
  const payload = `${subject}.${Date.now() + SESSION_TTL_MS}`;
  return `${payload}.${await hmac(secret, payload)}`;
}

/** Verify a session token. Any missing/!valid/expired input returns null. */
export async function verifySession(token) {
  const secret = process.env.SESSION_SECRET;
  if (!secret || !token) return null;
  const parts = String(token).split(".");
  if (parts.length !== 3) return null;
  const [subject, expiry, sig] = parts;
  const expected = await hmac(secret, `${subject}.${expiry}`);
  if (!timingSafeEqual(sig, expected)) return null;
  if (!Number.isFinite(Number(expiry)) || Number(expiry) < Date.now()) return null;
  return { subject };
}

/** Is human auth usable at all? Both secrets must be present. */
export function humanAuthConfigured() {
  return Boolean(process.env.SESSION_SECRET && process.env.DASHBOARD_PASSWORD);
}

export function checkPassword(candidate) {
  const expected = process.env.DASHBOARD_PASSWORD;
  if (!expected) return false;
  return timingSafeEqual(String(candidate ?? ""), expected);
}
