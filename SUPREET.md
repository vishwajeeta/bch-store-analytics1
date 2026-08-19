# Start here — BCH Store Analytics

Written for Supreet, 11 Aug 2026. Everything needed to take this over without asking a question first.
If you read nothing else, read §2 — there is one physical blocker and it decides the first week.

---

## 1. What this is, in five lines

Bharath Cycle Hub has 4 stores and no idea how many people walk in. This counts them.

A **camera over the shop door** feeds a **computer in the store** running a small Python program
(`agent/counter.py`). It detects people, watches them cross a line, and pushes `IN` / `OUT` events over
outbound HTTPS to **this Next.js app on Vercel**, which stores them and shows footfall — and, once Zoho
POS is connected, conversion: *of everyone who walked in, how many bought.*

No faces, no demographics, no video leaves the store. That is a deliberate DPDP Act 2023 posture, not an
oversight.

---

## 2. The blocker — read this before planning anything

**There is no entrance camera.** The store has a 4-channel Hikvision NVR with four working cameras, and
on 11 Aug 2026 all four were photographed live:

| Channel | What it actually sees |
|---|---|
| D1 | showroom floor, bikes on racks |
| D2 | office desks |
| D3 | billing desks |
| D4 | service workshop |

**None of them frames a doorway.** Every document written before this date assumed one of D1–D4 was the
entrance camera and that only its identity was unknown. That assumption is false — see
[`docs/pilot/EXISTING_SYSTEM_AUDIT.md`](docs/pilot/EXISTING_SYSTEM_AUDIT.md) §4.1 for the evidence.

Nothing about counting accuracy can be tested until this is resolved. The three options, in cost order:

1. **Re-aim D1** at the entrance — free, but loses its current showroom coverage.
2. **Add one cheap IP camera** over the door onto the existing NVR and LAN — a few thousand rupees.
3. **Buy a dedicated overhead people counter** — ~₹45k, and only justified if 1 and 2 fail the gate.

This is Ibrahim's decision, not a developer's. **Everything in §5 can be built while it is pending.**

---

## 3. Current state

Deployed and verified in production on 11 Aug 2026 — **https://bch-store-analytics-sigma.vercel.app**

| Piece | State |
|---|---|
| Dashboard + API on Vercel | **Live and behind a password.** Anonymous `/` redirects to `/login`; anonymous API returns 401 |
| Auth on every route | **Live.** Device API key for the agent, HMAC session cookie for humans, deny by default. Verified against production |
| Durable storage | **Live.** Neon Postgres (free plan, Singapore region), provisioned and connected. `DATABASE_URL` is set by the integration. Verified: counts survive a process restart |
| India-local business day | **Live.** Was UTC, so every evening sale landed on the wrong date |
| Multi-store isolation | **Live.** A device key writes only to its own store — the event's store comes from the key, never the request body |
| Hesitation double-counting | **Fixed, 13 unit tests** — was the single biggest accuracy risk |
| Edge agent | Written and unit-tested, **not running anywhere** — needs §2 resolved first |
| Zoho POS / conversion | **Not built.** Conversion returns `null` with a reason, never a fake number |
| WhatsApp digest + offline alerts | **Not built** |
| Coverage % | Returns `null` until `STORE_OPEN_HOUR` / `STORE_CLOSE_HOUR` are set — nobody has confirmed the store's hours yet |

The live dashboard currently shows **0 in, 0 out**. That is honest: the agent is not running
anywhere, and the test rows used to verify the deployment were purged afterwards.

**Credentials are in Vercel project environment variables** (`SESSION_SECRET`,
`DASHBOARD_PASSWORD`, `STORE_KEYS`, `DEFAULT_STORE_ID`) for production, preview and development.
Ibrahim holds the dashboard password. Pull them with `vercel env pull`; note that `env pull`
masks sensitive values as `[SENSITIVE]`, so use your own values locally.

---

## 4. Get it running

```bash
git clone https://github.com/bharathcyclehub-a11y/bch-store-analytics.git
cd bch-store-analytics
npm install
```

Create `.env.local`:

```bash
SESSION_SECRET=<32+ random characters>       # required, or the dashboard refuses to serve
DASHBOARD_PASSWORD=<owner password>          # required
STORE_KEYS={"store-1":"<random api key>"}    # required, or the agent cannot post
DEFAULT_STORE_ID=store-1
STORE_OPEN_HOUR=10                           # optional; without these, coverage % shows "—"
STORE_CLOSE_HOUR=21
DATABASE_URL=postgres://...                  # optional; without it, storage is volatile
```

```bash
npm run dev        # http://localhost:3000  -> redirects to /login
```

**Every one of those is deny-by-default on purpose.** A missing secret produces a locked app, never an
open one. The previous version had `if (!key) return true` in the ingest route — a forgotten environment
variable silently switched authentication *off*. That is the mistake this design exists to prevent.

All four are already set in Vercel for production, preview and development, so a deploy works as-is.

Send a fake count without a camera:

```bash
curl -X POST http://localhost:3000/api/v1/counts \
  -H 'x-api-key: <your STORE_KEYS value>' -H 'content-type: application/json' \
  -d '[{"id":"test-1","ts":'"$(date +%s000)"',"direction":"in"}]'
```

Run the counting tests (no camera, no GPU needed):

```bash
python3 agent/test_crossing.py
```

Run the agent on the store computer:

```bash
cd agent && pip install -r requirements.txt && cp .env.example .env   # then fill it
python counter.py
```

---

## 5. Build order

Numbers 1–4 need nothing from the store and can start today.

| # | Work | Why this order |
|---|---|---|
| ~~1~~ | ~~Provision Postgres~~ (ANL-001) | **Done 11 Aug** — Neon free plan, Singapore, connected and verified |
| 2 | **Zoho connector** (ANL-003) | Read invoices → the `invoices` table that already exists, idempotent by Zoho id, aligned to the IST business day. Needs Ibrahim's OAuth credentials. Call `addInvoices` from a server job only, never a device route |
| 3 | **Party estimation** | Conversion is deliberately `null` until this exists. A family of four buying one bike currently reads as 25 % conversion and 3 walkouts — [`docs/findings-2026-08-01.md`](docs/findings-2026-08-01.md) B1/B2 |
| 4 | **WhatsApp digest + offline alert** (ANL-004) | The digest is the product; the dashboard is the appendix. Ibrahim is WhatsApp-first |
| 5 | **Fix the entrance** (§2) | Ibrahim's decision. Blocks everything below |
| 6 | **Prepare the feed** | Least-privilege NVR account, router reservations, timezone → Asia/Kolkata, and a dedicated **H.264** analytics profile. Do not use the 640×360 substream or the H.265+ main stream — audit §5 |
| 7 | **Ground truth + accuracy** | Manual count sessions: 15 min quiet, 30 min normal, 30 min busy. Gate: ≥90 % prototype, ±5 % pilot |
| 8 | **Shadow week, then 6-week pilot** | Counts visible but not acted on for 7 days first |

---

## 6. Read the docs in this order

1. [`docs/pilot/SPEC_RECONCILIATION.md`](docs/pilot/SPEC_RECONCILIATION.md) — **which document wins.**
   There are three overlapping specs; this one page stops you building from the wrong one
2. [`docs/pilot/EXISTING_SYSTEM_AUDIT.md`](docs/pilot/EXISTING_SYSTEM_AUDIT.md) — the hardware, as
   verified off the device, not from a datasheet
3. [`docs/pilot/PRD-v1.md`](docs/pilot/PRD-v1.md) — canonical scope and the requirement IDs (`CAM-`,
   `DAT-`, `UI-`, `INT-`) that the code comments refer to
4. [`docs/pilot/ROADMAP-v1.md`](docs/pilot/ROADMAP-v1.md) — delivery phases and gates G1–G6
5. [`docs/findings-2026-08-01.md`](docs/findings-2026-08-01.md) — the code defect list. Most of §A–§D
   was fixed on 11 Aug; B1–B4 (parties, staff, re-entry) are still open
6. [`docs/requirements-v2.md`](docs/requirements-v2.md) — deeper metric definitions and the vendor cost
   arithmetic

---

## 7. How work is tracked

Board: **https://tickrt-issue-app.vercel.app** → app **BCH Store Analytics**. Tickets are `ANL-###`.

```
open  →  in-progress  →  done          →  verified
        you pick it up   you finished it   IBRAHIM ONLY
```

Only Ibrahim sets `verified`; the server returns 403 for anyone else, by design. Read the full ticket
description, not the title — several carry the real spec below the first line.

---

## 8. Definition of done here

`npm run build` passing is the floor, not the finish line. Done means all four:

1. `npm run build` exits 0 — report the exit code, not an impression of it.
2. The behaviour is observed where it matters. Load the URL, POST the event, watch the number move.
   *A green build is not proof* — today's login route compiled perfectly and returned HTTP 500 on the
   first real request, because `Response.redirect()` returns immutable headers.
3. Counts reconcile. If you claim 40 walk-ins, something must be able to confirm 40.
4. Say plainly what you did **not** do.

---

## 9. Do not do these

- **No facial recognition, no age/gender demographics.** Ruled out for DPDP Act 2023 risk. Repeat
  customers are identified by the phone number on the Zoho invoice, never by a face.
- **No placeholder ever renders as a real number.** If a value is not computable it shows "—" with the
  reason. A hardcoded `0` once sat on a BCH dashboard as a real statistic for weeks.
- **Never open a port, enable DDNS, or forward RTSP.** The agent is outbound HTTPS only. The audit
  confirmed nothing is currently exposed; keep it that way.
- **Do not rebuild the cloud on Railway/Render.** The old TRD says to; that is superseded — Vercel plus
  Postgres.
- **Do not put the camera photographs into tickets, docs or chat.** They contain the MAC, serial,
  Hik-Connect verification code and the account phone number.
- **Do not buy hardware without Ibrahim.**

---

## 10. What Ibrahim still owes an answer on

1. **The entrance** (§2) — re-aim D1, add a door camera, or buy a counter?
2. Which of the 4 stores is the pilot, and is that the store this NVR is in?
3. Store opening hours and the business-day cutoff (coverage % cannot be computed without them).
4. Which computer runs the agent 24×7 — CPU, RAM, OS?
5. Zoho: which product, organisation, store field, and which invoice statuses count as a sale?
6. WhatsApp provider and approved template.
7. Staff, deliveries, children, re-entry — how should each be treated in the numbers?
8. **Rotate the Hik-Connect verification code** — it was legible in the photographs and is a short,
   guessable string that also serves as the stream-encryption key.
9. **`bch-store-analytics.vercel.app` is not ours.** That hostname serves an old, *unauthenticated*
   copy of this app — `GET /api/v1/dashboard` returns 200 with the pre-auth response shape. It is not
   in the `bharathcyclehub-5499s-projects` team (only `bch-store-analytics-sigma.vercel.app` is), so
   it cannot be deleted from here. It leaks nothing today because no agent posts to it, but it should
   be found and removed. Whoever set it up has the account.
