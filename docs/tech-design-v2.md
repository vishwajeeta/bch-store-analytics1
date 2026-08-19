# TRD — BCH Store Intelligence

**Status** Draft 1
**Date** 31 Jul 2026
**Companion** [`PRD.md`](requirements-v2.md) · [`vendor-kivo-2026-07-31.md`](vendor-kivo-2026-07-31.md)
**Scope** the technical design behind PRD §7, written so it can be (a) built by BCH, or (b) used
as the acceptance bar for a W3Villa/Kivo proposal. Every architectural choice states what it costs
and what it rules out.

---

## 1. Design position

The Kivo Eye demo settles one thing conclusively: **the hard part of this system is not the
computer vision.** Counting anonymous people across a doorway is mature, commodity technology —
the vendor already does it, and so do a dozen open implementations. The parts that actually
decide whether this product is useful are:

1. **The POS join.** Conversion is `bills ÷ parties`. Cameras cannot produce the numerator.
   The vendor's dashboard shows "Total Bills (Conversions) 62,842" with **no visible source** —
   that is the unbuilt half of their product, and it is the half BCH already owns the data for.
2. **Trustworthiness of the count.** A dashboard nobody believes is worse than no dashboard,
   because it burns the one chance to make Ibrahim data-driven. §9 is the whole answer here.
3. **Delivery to a phone.** §8.

So the architecture optimises for those three, and deliberately treats the vision layer as a
replaceable component — bought or built — behind a fixed event contract (§5). That contract is the
single most important artefact in this document: it is what stops BCH being locked to whoever
builds v1.

---

## 2. Architecture

```
  ┌──────────── PER STORE (×4, →7) ───────────┐
  │                                            │
  │  IP cam ×4 ──RTSP/PoE──┐                   │
  │   IN · OUT · ZONE ×2   │                   │
  │                        ▼                   │
  │              ┌───────────────────┐         │
  │              │   EDGE DEVICE     │         │
  │              │  detect → track   │         │
  │              │  → re-ID → count  │         │
  │              │  ring buffer 7d   │         │
  │              └─────────┬─────────┘         │
  │                        │  events only      │
  │                        │  (no video,       │
  │                        │   no faces)       │
  └────────────────────────┼───────────────────┘
                           │  HTTPS, batched, store-and-forward
                           ▼
              ┌────────────────────────┐        ┌──────────────┐
              │   INGEST API           │◄───────│ Zakya /      │
              │   Postgres             │  bills │ Zoho POS     │
              │   metric rollups       │        └──────────────┘
              └───────────┬────────────┘
                          │
            ┌─────────────┼──────────────┐
            ▼             ▼              ▼
      Web dashboard  WhatsApp digest   Read API
      (Next.js)      (07:30 daily)     (BCH owns its data)
```

**Why edge-heavy.** Not ideology — three concrete reasons, two of which the vendor stated himself:

- **Bandwidth.** 4 cameras × 2 Mbps × 12 h/day ≈ **43 GB per store per day** if raw video is
  streamed to a cloud. Events instead are a few hundred KB. The vendor's own objection at 3:00 —
  *"to send it to the cloud you need to expose the video feed… there is packet drop"* — is correct.
- **Outage tolerance.** A retail shop's broadband will drop. Counting must not. The edge buffers
  and backfills; the cloud is a sink, never a dependency.
- **Privacy.** If face embeddings never leave the premises, the DPDP surface collapses to near
  zero at no functional cost (PRD §N2, §9).

**Why a cloud layer at all.** Because the deliverable is *cross-store comparison* and *a message on
Ibrahim's phone*. An edge-only system gives four disconnected boxes and no answer to "which store
is worst". This is where the vendor's on-prem/cloud contradiction (3:00 vs 12:40) actually
resolves: **it is not either/or — inference on-prem, aggregation in cloud.** That is the
recommendation, and it is what a good proposal should have said.

---

## 3. Camera plan

Kivo's role model — **IN / OUT / ACTIVITY**, each with its own ROI polygon, assignable per camera —
is well-designed and should be adopted directly. Their UI even separates ROI Setup into IN/OUT/
ACTIVITY tabs with an `Assign` action. Copy that.

Per store, minimum viable (4 cameras, matching the vendor's assumption at 7:47):

| # | Role | Placement | Feeds |
|---|---|---|---|
| 1 | **IN** | Above the entrance, angled down the threshold, 2.5–3 m | Footfall, party grouping, demographics |
| 2 | **OUT** | Same doorway, opposite direction, or a single bidirectional line | Exits, dwell close-out |
| 3 | **ZONE-A** | Main display floor | Zone dwell, staff proximity, unattended walk-ins |
| 4 | **ZONE-B** | Service desk / cash counter | Service throughput, counter queue, conversion corroboration |

Hard requirements, learned directly from the demo's failures:

- **Overhead-ish angle at the door.** A camera looking horizontally at head height merges people
  who enter together. The door camera decides the accuracy of every downstream metric.
- **≥ 1080p, ≥ 15 fps** on the IN camera. The vendor's preview offered a 20 FPS selector; below
  ~12 fps a fast walker crosses the line between frames.
- **NTP on every camera, verified at install.** The demo's previews showed burned-in timestamps of
  `2023-12-05` and `2024-04-07` during a call on `31 Jul 2026` (vendor-kivo-2026-07-31.md). If a camera's clock
  is wrong, every hourly metric and the entire POS join are wrong, silently. **This is an install
  checklist item and a monitored alert (FR-24), not an assumption.**
- **PoE + a small UPS.** "Power Issue" is 11.5 % of downtime in the vendor's own Spykar numbers.
- **No credentials in URLs surfaced to any UI.** The demo's ROI table rendered
  `rtsp://admin:<password>@192.168.29.16:554/…` in plaintext (masked in the modal, not in the
  table). Store camera credentials in the edge device's secret store; the UI shows host and path
  only.

---

## 4. Vision pipeline (edge)

```
RTSP → decode → person detect → multi-object track → line crossing → visit assembly
                        │                                    │
                        └──► short-term re-ID embedding ◄─────┘
                             (volatile, ≤ 60 min TTL, never leaves the box)
```

| Stage | Job | Notes |
|---|---|---|
| **Detect** | Person bounding boxes per frame | Any current-generation detector; this is commodity. Run at 10–15 fps, not full rate |
| **Track** | Maintain identity across frames within a camera | ByteTrack-class tracker; IoU + motion |
| **Re-ID** | Re-associate the same person across cameras and across short gaps | Appearance embedding. **Volatile only.** This is what turns four independent counters into one visit |
| **Line crossing** | Directional IN/OUT against the ROI polygon | Direction from the track vector, not from which half of the frame the box is in |
| **Visit assembly** | Bind entry → zone dwells → exit into one visit record | Emits the `visit` event (§5) |
| **Attributes** | Adult/child, apparent gender, per PRD FR-7 | **Store-level aggregate only.** Never per-visit in the cloud. Low confidence — report with a confidence band or not at all |
| **Staff filter** | Drop tracks matching an enrolled staff embedding | Runs on the edge against the existing attendance roster. Without this every metric is inflated |

**Deliberately not built:** customer face identification, cross-day person linking by face,
any persistent biometric store. PRD §N2.

**The known-hard cases**, which any vendor must be asked about and any build must test:

| Case | Failure | Mitigation |
|---|---|---|
| Group entry, 4+ abreast | Undercount | Overhead angle; group-aware detection; measured in §9 |
| Doorway loitering (staff at the door) | Repeated false crossings | Staff exclusion + a minimum-transit-velocity gate |
| Customer exits through the service bay | Dwell never closes | 90-min visit timeout, flagged as "unclosed", never silently dropped |
| Reflections and glass doors | Phantom people | ROI tuned to exclude the glass line; validated at install |
| Evening low light | Detection collapse | IR-capable cameras; per-hour accuracy tracked separately in §9 |

---

## 5. The event contract

This is the interface. **Whoever supplies the vision layer — W3Villa, an open-source build, or a
replacement in year 3 — emits exactly this.** Nothing downstream knows or cares which.

```jsonc
// POST /v1/events   — batched, gzip, idempotent on event_id
{
  "store_id": "blr-kammanahalli",
  "device_id": "edge-01",
  "schema": "1.0",
  "events": [
    {
      "event_id": "01J...ULID",          // idempotency key; replay-safe
      "type": "visit",
      "entered_at": "2026-07-30T18:04:11+05:30",
      "exited_at":  "2026-07-30T18:21:47+05:30",
      "dwell_s": 1056,
      "party_id": "01J...",              // shared by people who arrived together; null if unknown
      "party_size": 3,
      "is_staff": false,
      "zones": [
        {"zone": "kids",        "dwell_s": 402},
        {"zone": "service",     "dwell_s": 190}
      ],
      "staff_contact": {                 // null if never approached
        "first_contact_s": 143,          // seconds from entry
        "total_contact_s": 260
      },
      "attributes": {"age_band": "adult", "gender": "m", "confidence": 0.71},
      "quality": {"track_complete": true, "occlusion_ratio": 0.08}
    },
    {
      "event_id": "01J...",
      "type": "health",
      "at": "2026-07-30T18:00:00+05:30",
      "camera_id": "cam-in-01",
      "state": "online",                 // online | offline | degraded
      "cause": null,                     // camera_offline | network | system | power
      "fps_actual": 14.6,
      "clock_skew_s": 2                  // vs NTP — the 2023/2024-timestamp guard
    }
  ]
}
```

Rules that make this contract worth having:

- **Idempotent.** `event_id` is a ULID; re-POST after a reconnect is a no-op. Backfill is just
  replay, which is what makes outage tolerance cheap.
- **No image, no embedding, no track geometry** crosses this boundary. Ever.
- **`quality` travels with the data.** A visit with `track_complete: false` is counted but
  attributable, so a bad day can be explained instead of argued about.
- **Health is an event, not a side channel.** Downtime is computed from the same stream as
  footfall, which is why coverage % (PRD §6.6) can be exact rather than estimated.

---

## 6. Data model

```sql
store        (store_id pk, name, city, opened_on, tz, open_time, close_time)
camera       (camera_id pk, store_id fk, role, rtsp_secret_ref, installed_on, last_seen_at)
zone         (zone_id pk, store_id fk, name, camera_id fk, polygon jsonb)

visit        (visit_id pk, store_id fk, entered_at, exited_at, dwell_s,
              party_id, party_size, is_staff, first_contact_s, total_contact_s,
              age_band, gender, attr_confidence, track_complete, occlusion_ratio)
visit_zone   (visit_id fk, zone_id fk, dwell_s)

bill         (bill_id pk, store_id fk, billed_at, amount, bill_type,   -- sale|service|accessory
              line_count, source_ref)                                  -- Zakya/Zoho id
health       (id pk, camera_id fk, at, state, cause, fps_actual, clock_skew_s)

-- rollups, rebuilt nightly + incrementally through the day
metric_hour  (store_id, hour_start, footfall, parties, bounces, engagers,
              dwell_p50_s, dwell_mean_s, unattended, bills, bill_amount,
              coverage_pct, pk(store_id, hour_start))
metric_day   (store_id, date, ... same shape ..., pk(store_id, date))
```

Notes that matter:

- **`metric_hour` is the unit of truth.** Every dashboard number and every digest line is a sum or
  ratio over this table. One definition, one place, no widget computing its own version.
- **`coverage_pct` is stored, not derived at read time** — so a number can never be re-rendered
  later as though it had full coverage.
- **`bill_type` is mandatory.** PRD §6.4: a blended conversion number for a bicycle store is close
  to meaningless when a puncture repair and a ₹13,800 sale are the same row.
- All timestamps are `timestamptz`; all bucketing is in the store's local timezone. India is single
  timezone today, which is exactly when this bug gets written and not noticed.

---

## 7. The POS join

The load-bearing integration, and the one the vendor has not built.

**Source.** Zakya / Zoho POS — both appear in Ibrahim's own browser bookmark bar in the recording
(`Dashboard | Zakya`, `Dashboard | Zoho POS`, `Zoho Books`). Zoho exposes REST APIs with OAuth.
*To confirm with Ibrahim: whether Zakya is live at the counter in all 4 stores (PRD §15 Q3).*

**Mechanism.** Pull, every 15 min, per store: bill id, timestamp, amount, type, line count.
Never push. Ledgers/Zoho remain the system of record for money (PRD §10).

**Join.** `bill.billed_at` → `metric_hour(store_id, hour_start)` in store-local time.

**The party problem.** Conversion must be `bills ÷ parties`, not `bills ÷ people`. A family of four
buying one bike is 4 footfall, 1 party, 1 bill:

```
conversion_people  = 1/4 = 25%   ← wrong, and always understates
conversion_parties = 1/1 = 100%  ← right
```

Party estimation comes from co-arrival clustering at the door (entering within ~5 s with
overlapping tracks). It is an estimate, so **both numerators are stored and the dashboard labels
which is shown.** The Spykar design shows only the people-based rate; that is a defect BCH should
not inherit.

**Reconciliation.** Nightly: total bills pulled vs total bills in Zakya for that store-day. Any
mismatch raises an alert. A silently under-pulled bill day looks exactly like a bad sales day.

---

## 8. Surfaces

### Ingest and API

```
POST /v1/events                        edge → cloud, batched, idempotent
GET  /v1/metrics/daily?from&to&store   the read API of PRD FR-13
GET  /v1/metrics/hourly?date&store
GET  /v1/stores/:id/health
GET  /v1/exceptions?week
```

Auth: per-device tokens for ingest, session auth for the dashboard, a scoped key for the read API.
Every route authenticated — **including GETs.** A prior BCH app shipped an auth hole precisely
because `POST` and `DELETE` were protected and a single `GET` was not; the fix is to enumerate the
routes and reconcile the count, not to eyeball it.

### Web dashboard

Next.js on Vercel, matching the rest of the BCH estate. Two views only, per PRD §8: Overview and
Store detail, plus Exceptions. Server components for the rollup reads; no client-side metric math.

### WhatsApp digest — the primary surface

07:30 IST daily, per PRD §8. Built on the same rollups. This is not a nice-to-have: it is the only
surface with a realistic chance of being read every day, because Ibrahim is Android- and
WhatsApp-first. If the digest works and the dashboard is never opened, the project has still
succeeded.

Alerts (FR-20) ride the same channel, immediately rather than at 07:30:
camera down > 15 min · store footfall < 50 % of its 4-week same-day median · POS pull failed.

---

## 9. Proving the numbers — the part most vendors skip

**No metric is published until it has been measured against a human.** This section is the
acceptance test for a vendor proposal and the definition of done for a build.

### 9.1 Manual reconciliation harness

- **Method** a person with a tally counter stands at the door for a 2-hour block and counts
  entering customers, excluding staff.
- **Cadence** 3 blocks in pilot week 2–3 across different day-parts (weekday morning, weekday
  evening, weekend afternoon); then 1 block per store per quarter, forever.
- **Bar** `|system − human| / human ≤ 5 %` on footfall, `≤ 15 %` on mean dwell.
- **Failing the bar is a blocker**, not a note. PRD §13 makes it the pilot's stop condition.

### 9.2 Continuous self-checks, running in production

| Check | Catches |
|---|---|
| `entries − exits` per store-day should trend to ~0 | A dead OUT line, or systematic exit loss |
| `clock_skew_s > 60` on any camera | The 2023/2024-timestamp class of bug, before it corrupts a day |
| `coverage_pct < 95 %` on a published day | Metrics quietly computed over a partial day |
| Bills pulled vs bills in Zakya | Silent POS under-pull |
| Footfall = 0 during open hours | A camera that is "online" but seeing nothing |
| Staff-excluded share outside 5–20 % | Staff enrolment drift — the most likely cause of a slow, invisible inflation |

### 9.3 Rules of publication

- A metric over degraded coverage is **labelled**, never hidden (PRD §6.6).
- **No placeholder ever renders as a real number.** If it is not computable it is absent or it
  throws. A hardcoded zero once shipped a fake statistic to a BCH dashboard and sat there for
  weeks; that must not repeat here.
- Every KPI tile links to the definition in PRD §6. A number nobody can audit is a number nobody
  should act on.

---

## 10. Security and privacy

| Control | Implementation |
|---|---|
| No biometric leaves the store | Re-ID embeddings volatile, ≤ 60 min TTL, never serialised to disk or network |
| Raw video | Edge ring buffer, ≤ 7 days, local only, encrypted at rest |
| Camera credentials | Edge secret store; never rendered in any UI (the demo rendered them in a table — do not copy that) |
| Transport | TLS, per-device tokens, rotatable |
| Access | Ibrahim + Chethan admin; managers scoped to one store |
| Notice | Signage at each entrance stating anonymous counting is in use |
| DPDP Act 2023 | Anonymous aggregates are not personal data. The compliance posture is achieved by **not collecting**, which also costs nothing |
| Secrets in git | Never. A live Razorpay secret once sat in a public repo in this org from its first commit; rotation was the only fix |

---

## 11. Operations

**Downtime taxonomy** — adopt the vendor's four buckets exactly; they are correct and they map to
different fixes: `camera_offline` (40.6 % of their downtime) · `network` (28.0 %) ·
`system_down` (19.9 %) · `power` (11.5 %).

**Health cadence** edge → cloud heartbeat every 60 s; a camera is `offline` after 3 misses.
**Coverage** computed per camera-hour from the health stream, then rolled into `metric_hour`.
**Edge recovery** watchdog restarts the pipeline; the store-and-forward buffer holds ≥ 72 h of
events, so a weekend outage backfills on Monday with no data loss.

---

## 12. Build phases

| Phase | Deliverable | Proves |
|---|---|---|
| **0** | Camera + network survey of all 4 stores | What actually exists — PRD §15 Q2 |
| **1** | One store: IN/OUT counting → events → `metric_hour` → a number | The count is real (§9.1) |
| **2** | Zakya join, conversion by bill type | The metric Ibrahim asked for |
| **3** | WhatsApp digest | It reaches him |
| **4** | Zones, dwell, unattended walk-ins | The metric that changes behaviour |
| **5** | Roll to stores 2–4; Overview + Exceptions | Cross-store comparison |
| **6** | Demographics, test-ride ROI, repeat-visit | Nice-to-have, only if 1–5 hold |

**Phase 1 is not "install cameras". Phase 1 is "produce a footfall number that survives §9.1."**
Everything else is reporting on top of that one fact.

---

## 13. Build option — what it would actually take

Included because PRD §11 recommends scoping it in parallel, and because a build estimate is the
only thing that makes a vendor quote legible.

**Per store, hardware** — 1 edge device with a GPU/NPU capable of 4 streams at ~12 fps,
4 PoE IP cameras (1080p, IR), a PoE switch, a small UPS. **Estimate ₹40–60 k per store — to be
verified against actual quotes, not treated as a fact.**

**Software** — the vision pipeline is assembly of mature components, not research (§4). The genuine
build effort sits in the parts nobody sells: the POS join, party estimation, the reconciliation
harness, the digest, and the rollup layer. That is ordinary application work of the kind Chethan
already does across the BCH estate.

**What Option C buys.** BCH owns the data, the schema and the roadmap; cost is capex not a rising
annuity; store 5 costs hardware only.

**What Option C costs — state it plainly.** BCH becomes responsible for camera uptime in four
shops. A camera dying on a Sunday is BCH's problem, with no vendor SLA behind it. Price a local
AMC before choosing this path. That is a real trade, and it is Ibrahim's to make — the job of this
document is to make sure he makes it with the numbers in front of him rather than after signing.

---

## 14. Acceptance criteria — for any vendor, including a BCH build

A proposal or a build is accepted only when all of these are demonstrated on real BCH premises:

1. Footfall within **±5 %** of a human count over 3 sessions at different day-parts (§9.1).
2. Staff **provably excluded** — a staff member walking in and out 10 times moves footfall by 0.
3. Conversion computed from **actual Zakya bills**, reconciling to the unit for 7 straight days.
4. **Party-based** conversion available alongside people-based, and labelled.
5. Every metric shows **coverage %**; a camera unplugged for 30 min is visible in the number.
6. Camera **clock skew** monitored and alerted (`> 60 s`).
7. Counting **survives a 4-hour internet outage** and backfills completely.
8. No face image or embedding is present anywhere in the cloud tier — verified by inspection.
9. The **read API** returns every metric the dashboard shows (FR-13). No data hostage.
10. The **WhatsApp digest** arrives daily, unattended, for 14 consecutive days.
11. On termination, BCH keeps all historical data in an open format and on-prem hardware keeps
    functioning.

Criteria 1, 2, 3 and 9 are the ones that separate a working system from a convincing demo. On the
evidence of 31 Jul, the vendor has not yet demonstrated any of the four for retail — which is not
a criticism of them, since they said as much themselves. It is simply where the bar sits.
