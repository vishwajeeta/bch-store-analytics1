# Start here — BCH Store Analytics

Written for Chetan. Everything you need to pick this up without asking a question first.

---

## 1. What this app is, in five lines

Bharath Cycle Hub has 4 stores and no idea how many people walk in. This app counts them.

A **camera** over the shop door feeds a **laptop in the store**, which runs a small Python program
(`agent/counter.py`) that detects people, watches them cross a line, and pushes `IN` / `OUT` events
to **this Next.js app on Vercel**, which shows the count and — once Zoho POS is connected —
conversion: *of everyone who walked in, how many bought.*

Live: **https://bch-store-analytics-sigma.vercel.app**

---

## 2. Current state — what works and what does not

| Piece | State |
|---|---|
| Dashboard + API on Vercel | **Live**, returns 200 |
| Edge agent (`agent/counter.py`) | **Written, not running anywhere** — that is ANL-002 |
| Data storage | **In memory** — wipes on every cold start. That is ANL-001, and it blocks everything |
| Zoho POS / conversion | **Not connected** — `bought` is always 0. That is ANL-003 |
| Offline alerts | **Not built** — that is ANL-004 |

So today the dashboard honestly shows zeros. That is not a bug, it is the agent not running.

---

## 3. Get it running locally

```bash
# the cloud side
git clone https://github.com/bharathcyclehub-a11y/bch-store-analytics.git
cd bch-store-analytics
npm install
npm run dev            # http://localhost:3000
```

Repo lives at `~/Desktop/app files/bch-store-analytics` on Ibrahim's machine.
*(The path recorded in Tickrt says `~/Desktop/bch-store-analytics` — that record is wrong, only
Ibrahim can correct it. Use `app files/`.)*

```bash
# the store side (needs a camera on the LAN)
cd agent
pip install -r requirements.txt
cp .env.example .env      # set RTSP_URL and CLOUD_URL
python counter.py         # prints IN / OUT as people cross the line
```

Two settings do all the work: `LINE_Y` (where the door line sits, as a fraction of frame height)
and `IN_DIR` (flip it if in/out come out backwards).

**Send a fake count without a camera:**

```bash
curl -X POST http://localhost:3000/api/v1/counts \
  -H 'content-type: application/json' \
  -d '[{"id":"test-1","ts":'"$(date +%s000)"',"direction":"in","store_id":"store-1"}]'
curl http://localhost:3000/api/v1/dashboard
```

---

## 4. How the work is tracked

**Board: https://tickrt-issue-app.vercel.app** → app **BCH Store Analytics**. Ticket codes are
`ANL-###`.

```
open  →  in-progress  →  done          →  verified
        you pick it up   you finished it   IBRAHIM ONLY
```

- Move a ticket to **in-progress** when you start it. One at a time, finished.
- Move it to **done** when it is genuinely done (see §5). Then stop.
- **Only Ibrahim sets `verified`.** The server returns 403 for anyone else, by design. A developer
  signing off their own work is not a check.
- **Read the full description, not the title.** Several of these tickets carry the real spec below
  the first line.
- If a ticket comes back it will show `SENT BACK` with Ibrahim's reason on the card. Read that
  before touching anything.
- Don't open your own tickets — Ibrahim opens them. If you find something, tell him.

**Open tickets right now**

| Code | Pri | What |
|---|---|---|
| ANL-001 | HIGH | Wire Postgres so data stops resetting. **Blocks everything else** |
| ANL-002 | HIGH | Get the agent running on the store laptop, auto-start on boot |
| ANL-003 | MED | Connect Zoho POS so conversion works |
| ANL-004 | MED | WhatsApp/Telegram alert when a store goes offline |
| ANL-005 | MED | Connected dashboard of the whole business |
| ANL-006 | HIGH | Correctness defects — see [`docs/findings-2026-08-01.md`](docs/findings-2026-08-01.md) |

Suggested order: **ANL-001 → ANL-002 → ANL-006 → ANL-003 → ANL-004 → ANL-005.**
001 first because nothing can be measured while the data evaporates. 006 before store 2 is cloned,
because those defects corrupt multi-store data.

---

## 5. Definition of done in this repo

`npm run build` passing is the floor, not the finish line. Done means all four:

1. `npm run build` exits 0 — report the exit code, not an impression of it.
2. The behaviour is observed where it matters — load the real URL, POST the real event, watch the
   number move. A green build is not proof.
3. Counts reconcile against the source of truth. If you claim 40 walk-ins, something must be able
   to confirm 40.
4. Say plainly what you did **not** do.

Two rules that have cost this project real money elsewhere:

- **No placeholder ever reaches a commit.** If a value is not real yet it throws, or it is absent.
  It never renders as though it were true. A hardcoded `0` once sat on a BCH dashboard as a real
  statistic for weeks.
- **Never commit a credential.** Camera passwords, Zoho tokens and API keys go in `.env` (already
  gitignored). A live payment secret once sat in a public repo in this org from its first commit —
  deleting the file does not fix it, only rotation does.

---

## 6. Read the docs in this order

[`docs/README.md`](docs/README.md) is the index. Short version:

1. [`docs/pilot/PRD.md`](docs/pilot/PRD.md) — what we're building and the pilot exit criteria
2. [`docs/pilot/TRD.md`](docs/pilot/TRD.md) — the original architecture
3. [`docs/findings-2026-08-01.md`](docs/findings-2026-08-01.md) — **what is wrong with the code
   today, file and line**. This is what ANL-006 is
4. [`docs/market-scan.md`](docs/market-scan.md) — what Staqu, RetailNext, V-Count, FootfallCam,
   Xovis and Agrex actually built, and what we should copy in what order
5. [`docs/requirements-v2.md`](docs/requirements-v2.md) — how each metric is defined, precisely

---

## 7. Do not do these

- **No facial recognition, no age/gender demographics.** Ruled out deliberately for DPDP Act 2023
  risk. Counting is anonymous — a line crossing, not a person. Repeat customers are identified by
  the phone number on the Zoho invoice, never by face.
- **Do not rebuild the cloud on Railway/Render.** The old TRD says to; ANL-001 supersedes it by
  putting Postgres behind Vercel. See [`docs/findings-2026-08-01.md`](docs/findings-2026-08-01.md) §E.
- **Do not buy or spec hardware** without Ibrahim. The whole design reuses the existing camera and
  a spare laptop on purpose — recurring cost is what kills this at 4 stores and beyond.
- **Do not touch a `verified` ticket.** That work is closed and signed off.

---

## 8. Questions Ibrahim still owes answers to

Do not guess these — ask:

1. Which of the 4 stores is the pilot? (The spec says Yelahanka.)
2. Door camera IP, username, password — and can it be re-angled top-down?
3. Zoho POS API access (OAuth client id + secret).
4. WhatsApp or Telegram for alerts?
5. Which laptop is the brain, and what are its specs?
