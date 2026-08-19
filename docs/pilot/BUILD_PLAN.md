# BUILD PLAN — BCH Store Analytics Pilot
Pairs with [PRD.md](PRD.md) / [TRD.md](TRD.md).

## Inputs needed from owner (blockers — send these to start)
1. **Laptop specs:** CPU (i3/i5/i7 / Ryzen), RAM, OS (Windows/Mac/Linux).
2. **Door-cam:** IP address + username + password (to build RTSP URL) + top-down screenshot after re-angle.
3. **Zoho POS:** admin access + API OAuth client id/secret (for conversion).
4. **Alert channel:** WhatsApp or Telegram (which one for phone push).
5. **Cloud host:** OK to use a small VPS/Railway (~₹300–500/mo) for ingest + watchdog?

## Phases (prove each before next)

### Phase 1 — Counting works (Day 1–2)
- Install Python stack on laptop; connect to camera RTSP.
- Run YOLOv8n + ByteTrack + line-cross counter; tune line position + direction.
- Log IN/OUT locally; watch live.
- **Acceptance:** ≥ 90% vs 2-hour manual count.

### Phase 2 — Pipe + armor (Day 3–4)
- Add SQLite buffer + batch push to cloud ingest API.
- Cloud DB stores events; heartbeat every 60s; watchdog alert to phone on 5-min gap.
- Laptop: disable sleep + auto-start on boot.
- **Acceptance:** unplug internet 10 min → 0 data lost after reconnect; kill agent → phone alert fires.

### Phase 3 — Conversion (Day 5)
- Zoho poller (OAuth refresh) pulls invoices → `conversion_daily`.
- EOD push: "In X, Out Y, Bought Z, Conversion %".
- **Acceptance:** daily conversion auto-computed, EOD push received.

### Phase 4 — Dashboard + guard (Day 6–7)
- Web dashboard (per-store + all-stores) on tab.
- Guard PWA: tag group size + bought y/n → calibrate group ratio for 1 week, then drop guard.
- **Acceptance:** dashboard live on tab; group-size factor measured.

### Scale gate
- Green for 1 continuous week → clone edge agent to store 2. Repeat to 4. Then fleet dashboard hardening.

## Ownership (non-negotiable)
- **Named owner** checks the health dashboard daily. Even a system needs one human watching the watchdog. Assign before go-live.

## The 3 that must ship or it dies
1. Heartbeat → phone alert (no silent death).
2. Local buffer (no data loss on net/power cut).
3. Named owner (daily health check).
