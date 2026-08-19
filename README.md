# BCH Store Analytics — Pilot

Footfall + conversion for Bharath Cycle Hub. **Cloud** (this Next.js app on Vercel) = ingest API + live dashboard. **Edge** (`/agent`, runs on the store laptop) = camera → YOLOv8n person-count → line-cross IN/OUT → pushes to cloud. Docs: see `Desktop/Store Analytics Pilot/` (PRD, TRD, BUILD_PLAN, RISK_REGISTER).

## Cloud (dashboard + API)
```
npm install
npm run dev        # http://localhost:3000  → live dashboard
```
API routes:
- `POST /api/v1/counts`   body: `[{id,ts,direction,store_id}]` (idempotent by id)
- `POST /api/v1/heartbeat` body: `{store_id,agent_id}`
- `GET  /api/v1/dashboard` → `{in,out,bought,walkouts,conversion,online}`

Env (optional): `STORE_API_KEY` (if set, edge must send `x-api-key`).

## Edge agent (store laptop)
```
cd agent
pip install -r requirements.txt
cp .env.example .env      # set RTSP_URL + CLOUD_URL
python counter.py         # watch it print IN / OUT
```
Tune `LINE_Y` (door line height) and `IN_DIR` (flip if in/out reversed).
Laptop: disable sleep, auto-start `counter.py` on boot (Task Scheduler / systemd).

## Deploy (Vercel)
```
npx vercel --prod
```

## TODO before production
1. **Wire a database** — current store (`lib/store.js`) is in-memory (resets on serverless cold start). Add Vercel KV or Postgres: `vercel kv create` then swap `lib/store.js` reads/writes to KV. Data won't persist reliably until this is done.
2. **Zoho POS** — add a poller that pulls invoices → `addInvoices()` (OAuth refresh token). Currently `bought` = 0 until wired.
3. **Phone alerts** — watchdog (Vercel Cron) checks `online`; if offline, send WhatsApp/Telegram push.
4. **Guard PWA** — tag group size + bought y/n.

Pilot exit: counting ≥90% vs manual, uptime ≥95%, auto EOD push. Then clone agent to store 2.
"# bch-store-analytics1" 
