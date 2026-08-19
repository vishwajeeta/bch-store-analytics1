# TRD — BCH Store Analytics Pilot
Technical design. Pairs with [PRD.md](PRD.md).

## 1. Architecture
```
STORE LAN                                   CLOUD                         CLIENTS
┌──────────────────────────┐   HTTPS      ┌────────────────────────┐
│ Camera (RTSP, top-down)  │  outbound    │ Ingest API             │     Owner phone
│        │                 │  push only   │  → DB (Postgres)       │ ──► (WhatsApp/Telegram)
│        ▼                 │═════════════►│ Watchdog (heartbeat)   │
│ Laptop = Edge Agent      │◄─ ack ──      │ Zoho poller (OAuth)    │     Tab (guard PWA
│  • CV counting (YOLO)    │              │ Dashboard API          │ ──► + dashboard, web)
│  • SQLite buffer/queue   │              └────────────────────────┘
│  • heartbeat 60s         │
│  • auto-start on boot    │
└──────────────────────────┘
```
Principle: **push not pull, buffer not hope, heartbeat not trust.** No inbound ports; no static IP; NAT-safe.

## 2. Components
**Edge Agent (laptop, Python 3.11)**
- Capture: OpenCV reads camera **sub-stream** (~640px) for speed.
- Detect: `ultralytics` YOLOv8n (person class only).
- Track: ByteTrack (via `supervision`) → stable track IDs.
- Count: virtual line across doorway; when a track crosses, emit `IN` or `OUT` by cross direction; debounce so one person = one event.
- Buffer: write events to local **SQLite** queue; push batch to cloud every 10s; keep until acked (idempotent).
- Heartbeat: `POST /heartbeat` every 60s.
- Resilience: runs as service, auto-start on boot; laptop sleep disabled.

**Cloud (small always-on service — Railway/Render/Fly/VPS, NOT Vercel serverless)**
- Ingest API, Postgres DB, watchdog cron, Zoho poller, dashboard API, push sender.

**Front-ends**
- Owner phone: push messages (EOD summary + health alerts).
- Tab: web dashboard (per-store + all-stores) + guard tagging PWA.

## 3. Data Model (Postgres)
```
stores(id, name, tz)
count_events(id uuid, store_id, ts, direction[in|out], track_id, confidence)   -- idempotent by id
hourly_counts(store_id, hour, in, out)                                          -- rollup
invoices(id, store_id, ts, amount, phone)                                       -- from Zoho
conversion_daily(store_id, date, footfall_in, groups_est, invoices, conv_pct, walkouts)
guard_tags(id, store_id, ts, group_size, bought bool, note)                     -- pilot only
heartbeats(store_id, agent_id, ts, status)
```
Repeat customer = same `invoices.phone` (free, no face).

## 4. Interfaces
**Camera → laptop (RTSP)**
- Hik: `rtsp://user:pass@IP:554/Streaming/Channels/102` (102 = sub-stream)
- CP Plus/Dahua: `rtsp://user:pass@IP:554/cam/realmonitor?channel=1&subtype=1`

**Edge → Cloud (HTTPS, API key per store)**
- `POST /api/v1/counts`  body: `[{id,ts,direction,track_id,confidence}]` (batch, idempotent)
- `POST /api/v1/heartbeat` body: `{store_id,agent_id,ts}`

**Cloud reads**
- `GET /api/v1/dashboard?store=&date=` → counts + conversion.

**Zoho POS**
- OAuth2 with **refresh token** (auto-renew). Poll invoices since last cursor. Map to `invoices`.

**Push**
- WhatsApp Cloud API or Telegram bot. EOD summary + health alerts.

## 5. Reliability (failure-kills)
- **Net/power drop:** SQLite buffer holds events, syncs on reconnect. Laptop battery = UPS.
- **Silent death:** heartbeat gap > 5 min → watchdog pushes "Store-X counter offline" to owner phone.
- **Restart:** agent auto-starts on boot → counting resumes, buffer flushes.
- **Dup/replay:** every event has UUID; ingest upsert = no double count.

## 6. Security
- Outbound HTTPS only; no inbound ports/port-forward.
- Per-store API key; TLS everywhere.
- Camera creds in local `.env`; change camera default passwords; camera on isolated VLAN if possible.
- No biometric/face data stored (DPDP compliance).

## 7. Tech Stack
- Edge: Python 3.11, ultralytics (YOLOv8n), supervision (ByteTrack), opencv-python, sqlite3, requests. Windows Task Scheduler / systemd for auto-start.
- Cloud: Node or Python service on Railway/Render/Fly/VPS; Postgres; cron watchdog.
- Dashboard: Next.js (on existing KB app / Vercel), reads cloud API.
- Guard app: mobile-web PWA.
- Push: WhatsApp Cloud API or Telegram.

## 8. Scale Design (1 → 2,000)
- One identical edge-agent package per store; store_id + API key = config.
- Agent auto-registers to cloud; fleet dashboard shows every store's health + data.
- Config-as-code; no per-store custom work. New store = install agent, point at its camera.
