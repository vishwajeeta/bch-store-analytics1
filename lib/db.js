// Persistence. PRD-v1 DAT-003: "dashboard values shall not depend on process memory;
// restart does not reset metrics." findings-2026-08-01 §E is the same point.
//
// Two modes, and the API always says which one it is in, because the old failure here was
// a volatile store that looked exactly like a real one:
//
//   DATABASE_URL set    -> Postgres. Durable. mode = "postgres".
//   DATABASE_URL unset  -> in-process memory. mode = "memory-volatile". Dev only.
//                          Every response carries the flag; nothing silently pretends.

import pg from "pg";

const MEMORY = "memory-volatile";
const POSTGRES = "postgres";

export const storageMode = process.env.DATABASE_URL ? POSTGRES : MEMORY;
export const isDurable = storageMode === POSTGRES;

// ---------------------------------------------------------------- postgres

let pool = null;
let schemaReady = null;

function getPool() {
  if (!pool) {
    pool = new pg.Pool({
      connectionString: process.env.DATABASE_URL,
      max: 3,
      ssl: process.env.PGSSL === "disable" ? false : { rejectUnauthorized: false },
    });
  }
  return pool;
}

const SCHEMA = `
CREATE TABLE IF NOT EXISTS count_events (
  id              TEXT PRIMARY KEY,          -- idempotency key from the agent (DAT-001)
  store_id        TEXT NOT NULL,
  entrance_id     TEXT NOT NULL DEFAULT 'main',
  adapter         TEXT NOT NULL DEFAULT 'RTSP_CV',
  direction       TEXT NOT NULL CHECK (direction IN ('in','out')),
  event_ts        TIMESTAMPTZ NOT NULL,      -- when the crossing happened
  received_ts     TIMESTAMPTZ NOT NULL DEFAULT now(),
  business_date   DATE NOT NULL,             -- store-local, computed on ingest (DAT-004)
  count           INTEGER NOT NULL DEFAULT 1,
  track_id        TEXT,
  confidence      REAL,
  agent_version   TEXT,
  config_version  TEXT,
  quality         TEXT NOT NULL DEFAULT 'ok'
);
CREATE INDEX IF NOT EXISTS count_events_store_date ON count_events (store_id, business_date);

CREATE TABLE IF NOT EXISTS heartbeats (
  id            BIGSERIAL PRIMARY KEY,
  store_id      TEXT NOT NULL,
  agent_id      TEXT NOT NULL,
  ts            TIMESTAMPTZ NOT NULL DEFAULT now(),
  business_date DATE NOT NULL,
  queue_depth   INTEGER,
  camera_ok     BOOLEAN,
  last_frame_ts TIMESTAMPTZ,
  agent_version TEXT
);
CREATE INDEX IF NOT EXISTS heartbeats_store_ts ON heartbeats (store_id, ts DESC);
CREATE INDEX IF NOT EXISTS heartbeats_store_date ON heartbeats (store_id, business_date);

CREATE TABLE IF NOT EXISTS invoices (
  id            TEXT PRIMARY KEY,            -- Zoho invoice id, preserved (INT-002)
  store_id      TEXT NOT NULL,
  ts            TIMESTAMPTZ NOT NULL,
  business_date DATE NOT NULL,
  amount        NUMERIC(12,2),
  status        TEXT,
  source        TEXT NOT NULL DEFAULT 'zoho'
);
CREATE INDEX IF NOT EXISTS invoices_store_date ON invoices (store_id, business_date);
`;

async function ensureSchema() {
  if (!schemaReady) schemaReady = getPool().query(SCHEMA);
  await schemaReady;
}

export async function query(text, params) {
  await ensureSchema();
  return getPool().query(text, params);
}

// ---------------------------------------------------------------- memory

const g = globalThis;
if (!g.__bchMem) g.__bchMem = { events: new Map(), beats: [], invoices: new Map() };
export const mem = g.__bchMem;
