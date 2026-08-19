// Data access for the pilot. Every function is store-scoped — findings-2026-08-01 A1/A2:
// the previous version pooled all stores together and read heartbeats only for "store-1",
// which would have reported store 2 ONLINE while it was dead.

import { isDurable, storageMode, query, mem } from "./db";
import { businessDate, openingHours, elapsedOpenMinutes, STORE_TZ } from "./time";

const HEARTBEAT_STALE_MS = 5 * 60 * 1000;

const isDirection = (d) => d === "in" || d === "out";

/**
 * Ingest a batch of count events. Idempotent by `id` (DAT-001): a retry of an
 * already-accepted event creates one logical row, never two.
 * Returns { accepted, duplicates, rejected } — rejected events are reported, not swallowed.
 */
export async function addCounts(list = [], { storeId }) {
  const rejected = [];
  const valid = [];
  for (const e of list) {
    if (!e || typeof e.id !== "string" || !e.id) { rejected.push({ e, why: "missing id" }); continue; }
    if (!isDirection(e.direction)) { rejected.push({ e, why: "bad direction" }); continue; }
    const ts = Number(e.ts);
    if (!Number.isFinite(ts) || ts <= 0) { rejected.push({ e, why: "bad ts" }); continue; }
    // DAT-002 timestamp bounds: refuse anything more than 48h old or 5 min in the future.
    const skew = Date.now() - ts;
    if (skew < -5 * 60 * 1000 || skew > 48 * 3600 * 1000) { rejected.push({ e, why: "ts out of bounds" }); continue; }
    valid.push({
      id: e.id,
      // The store comes from the authenticated KEY, never from the body. Trusting
      // e.store_id let a store-1 device write rows into store-9 simply by asking
      // (caught by a live cross-store probe, 11 Aug 2026). DAT-002 requires the
      // store/camera assignment to be validated, not accepted.
      store_id: storeId,
      entrance_id: e.entrance_id || "main",
      adapter: e.adapter || "RTSP_CV",
      direction: e.direction,
      ts,
      business_date: businessDate(ts),
      track_id: e.track_id != null ? String(e.track_id) : null,
      confidence: Number.isFinite(Number(e.confidence)) ? Number(e.confidence) : null,
      agent_version: e.agent_version || null,
      config_version: e.config_version || null,
    });
  }

  let accepted = 0;
  let duplicates = 0;

  if (isDurable) {
    for (const v of valid) {
      const r = await query(
        `INSERT INTO count_events
           (id, store_id, entrance_id, adapter, direction, event_ts, business_date,
            track_id, confidence, agent_version, config_version)
         VALUES ($1,$2,$3,$4,$5,to_timestamp($6/1000.0),$7,$8,$9,$10,$11)
         ON CONFLICT (id) DO NOTHING`,
        [v.id, v.store_id, v.entrance_id, v.adapter, v.direction, v.ts, v.business_date,
         v.track_id, v.confidence, v.agent_version, v.config_version]
      );
      if (r.rowCount === 1) accepted++; else duplicates++;
    }
  } else {
    for (const v of valid) {
      if (mem.events.has(v.id)) { duplicates++; continue; }
      mem.events.set(v.id, v);
      accepted++;
    }
  }

  return { accepted, duplicates, rejected };
}

/** Record an agent heartbeat. Kept as a series, not a single value — findings D3. */
export async function beat({ storeId, agentId = "agent-1", queueDepth = null, cameraOk = null, lastFrameTs = null, agentVersion = null }) {
  const now = Date.now();
  if (isDurable) {
    await query(
      `INSERT INTO heartbeats (store_id, agent_id, ts, business_date, queue_depth, camera_ok, last_frame_ts, agent_version)
       VALUES ($1,$2,to_timestamp($3/1000.0),$4,$5,$6,$7,$8)`,
      [storeId, agentId, now, businessDate(now), queueDepth, cameraOk,
       lastFrameTs ? new Date(Number(lastFrameTs)) : null, agentVersion]
    );
  } else {
    mem.beats.push({ store_id: storeId, agent_id: agentId, ts: now, business_date: businessDate(now), queue_depth: queueDepth, camera_ok: cameraOk });
    if (mem.beats.length > 20000) mem.beats.splice(0, mem.beats.length - 20000);
  }
}

/**
 * Upsert Zoho invoices. Idempotent by source id (INT-002).
 *
 * Unlike addCounts, this DOES honour a per-row store_id, because the Zoho connector
 * legitimately imports several stores in one pass and maps them from Zoho's own store
 * field. That makes it a trusted-server-context function only: never call it from a
 * device-authenticated route, or a single store key could write another store's sales.
 */
export async function addInvoices(list = [], { storeId }) {
  let accepted = 0;
  for (const i of list || []) {
    if (!i || !i.id) continue;
    const ts = Number(i.ts);
    if (!Number.isFinite(ts)) continue;
    const row = { id: String(i.id), store_id: i.store_id || storeId, ts, business_date: businessDate(ts), amount: i.amount ?? null, status: i.status ?? null };
    if (isDurable) {
      const r = await query(
        `INSERT INTO invoices (id, store_id, ts, business_date, amount, status)
         VALUES ($1,$2,to_timestamp($3/1000.0),$4,$5,$6)
         ON CONFLICT (id) DO UPDATE SET amount = EXCLUDED.amount, status = EXCLUDED.status`,
        [row.id, row.store_id, row.ts, row.business_date, row.amount, row.status]
      );
      if (r.rowCount) accepted++;
    } else {
      mem.invoices.set(row.id, row);
      accepted++;
    }
  }
  return { accepted };
}

/**
 * One store, one business day.
 *
 * Deliberate omissions, each traceable to a spec line:
 *  - `parties` is not returned. PRD-v1 §10 marks it P1 "until validated"; findings B1 shows
 *    conversion-per-person is wrong for a family. So conversion is returned as null with a
 *    reason rather than as a wrong number.
 *  - `coverage` is null while opening hours are unknown (Q-04). Missing is not zero (UI-004).
 */
export async function dashboard({ storeId, date = businessDate() } = {}) {
  let inC = 0, outC = 0, bills = 0, lastBeat = null, observedMinutes = null;

  if (isDurable) {
    const ev = await query(
      `SELECT direction, COUNT(*)::int AS n FROM count_events
        WHERE store_id = $1 AND business_date = $2 GROUP BY direction`,
      [storeId, date]
    );
    for (const r of ev.rows) {
      if (r.direction === "in") inC = r.n; else if (r.direction === "out") outC = r.n;
    }
    const inv = await query(
      `SELECT COUNT(*)::int AS n FROM invoices WHERE store_id = $1 AND business_date = $2`,
      [storeId, date]
    );
    bills = inv.rows[0]?.n ?? 0;

    const hb = await query(
      `SELECT EXTRACT(EPOCH FROM ts) * 1000 AS ms FROM heartbeats
        WHERE store_id = $1 ORDER BY ts DESC LIMIT 1`,
      [storeId]
    );
    lastBeat = hb.rows[0] ? Number(hb.rows[0].ms) : null;

    // Observed minutes = distinct minutes with a heartbeat on that business day.
    const cov = await query(
      `SELECT COUNT(DISTINCT date_trunc('minute', ts))::int AS n FROM heartbeats
        WHERE store_id = $1 AND business_date = $2`,
      [storeId, date]
    );
    observedMinutes = cov.rows[0]?.n ?? 0;
  } else {
    for (const e of mem.events.values()) {
      if (e.store_id !== storeId || e.business_date !== date) continue;
      if (e.direction === "in") inC++; else outC++;
    }
    for (const i of mem.invoices.values()) {
      if (i.store_id === storeId && i.business_date === date) bills++;
    }
    const beats = mem.beats.filter((b) => b.store_id === storeId);
    lastBeat = beats.length ? beats[beats.length - 1].ts : null;
    observedMinutes = new Set(
      beats.filter((b) => b.business_date === date).map((b) => Math.floor(b.ts / 60000))
    ).size;
  }

  const hours = openingHours();
  const expectedMinutes = elapsedOpenMinutes(date, hours);
  const coverage =
    expectedMinutes == null || expectedMinutes === 0
      ? null
      : Math.min(100, Math.round((observedMinutes / expectedMinutes) * 100));

  const online = lastBeat != null && Date.now() - lastBeat < HEARTBEAT_STALE_MS;

  return {
    store_id: storeId,
    date,
    timezone: STORE_TZ,
    footfall_basis: "in",
    in: inC,
    out: outC,
    bills,
    // Conversion is intentionally withheld until the party denominator exists (PRD-v1 §10,
    // findings B1). A number here would be wrong at every weekend family visit.
    conversion: null,
    conversion_unavailable_reason:
      "denominator not approved: conversion needs parties, not people (PRD-v1 §10, findings B1)",
    coverage_pct: coverage,
    coverage_unavailable_reason: coverage == null ? "store opening hours not configured (Q-04)" : null,
    observed_minutes: observedMinutes,
    expected_minutes: expectedMinutes,
    online,
    last_beat: lastBeat,
    storage: storageMode,
    durable: isDurable,
    generated_at: Date.now(),
  };
}
