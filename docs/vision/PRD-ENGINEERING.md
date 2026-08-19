# Engineering PRD — BCH Store Intelligence

`BCH-SI-ENG-001` · written 14 August 2026 · **for the developer who takes this over**

---

## 0. Read this first

There are three documents. They do different jobs and you need all three:

| Document | Answers |
|---|---|
| [`PRD-STORE-INTELLIGENCE.md`](PRD-STORE-INTELLIGENCE.md) | **What** Ibrahim wants. 40+ use cases across traffic, heat maps, service, loss and the AI layer |
| [`../pilot/EXISTING_SYSTEM_AUDIT.md`](../pilot/EXISTING_SYSTEM_AUDIT.md) | **What hardware exists**, read off the devices |
| **This document** | **How to build it, and what actually works** — measured on the real store, not assumed |

This one exists because the other two describe intent and inventory. Neither tells you
which parts are solved, which are hard, and which will eat six weeks. That is what a
developer needs on day one.

**The single most important sentence in this document:** the product is not a detector, it
is an *identity system*. Detection is solved and free. Keeping one anonymous person
attached to one identity for long enough to measure something is the entire engineering
problem, and everything Ibrahim wants is gated on how long you can hold it.

---

## 1. Measured reality, 14 August 2026

Everything below was measured on the live store, not estimated. Re-derive rather than trust
if more than a month has passed.

### 1.1 What works

| Thing | Result | How it was proved |
|---|---|---|
| RTSP decode, all 8 NVR channels | Works. H.265+ decodes in OpenCV | `storetest.py` Q2 |
| Cameras serve RTSP directly | `192.168.68.2/.3/.4/.5`, no recorder needed | LAN scan + ISAPI |
| Person detection | YOLOv8n finds real customers and staff | `annot-*.jpg` |
| Cloud ingest | Device key accepted, event stored | `storetest.py` Q7 |
| Idempotent replay | Same event id twice, no double count | `storetest.py` Q7 |
| Auth deny-by-default | Dashboard correctly refuses a device key | `UI-001` |
| Throughput | 21.2 ms/frame → ~3 analysed streams on an M-series laptop | `storetest.py` Q6 |
| Counting rule | 18 unit tests pass, horizontal and vertical | `test_crossing.py` |

### 1.2 What does not work

**Line counting is not accurate.** This is the headline and it is not close.

One person walked back and forth in front of camera D1 for roughly fifteen minutes.
Measured:

```
24 crossings counted        IN 7      OUT 17
18 distinct track IDs       for one human being
id sequence  1,2,2,4,13,29,29,33,34,36,34,44,44,48,48,56,56,57,60,64,81,89,100,99
```

A single person pacing must alternate IN/OUT and must hold one identity. Neither held.
**No count produced by this system has yet been validated against a human count.**

### 1.3 Track persistence, per camera

Measured over 45 s per channel, then again over 90 s clips. Median is dragged down by
short-lived ghosts; `p90` and `best` describe the real customers.

| Camera | View | ids | median life | p90 | best | fragments <2 s |
|---|---|---|---|---|---|---|
| D1 (ch102) | showroom floor, fisheye | 25 | 1.6 s | 12.0 s | 21.5 s | 60 % |
| D2 (ch202) | office desks | 20 | 3.5 s | 7.6 s | 12.0 s | 25 % |
| D3 (ch302) | billing counter | 6 | **19.9 s** | **43.9 s** | 43.9 s | 33 % |
| D4 (ch402) | workshop | 12 | 0.7 s | 25.7 s | 44.0 s | 58 % |

D3 is the best because people sit still at a counter. D1 and D4 are the worst because
people move through a cluttered scene at a wide angle.

Raising the detector confidence does **not** fix this — it trades one failure for another:

| conf | ids | median | p90 | best | frag <2 s |
|---|---|---|---|---|---|
| 0.25 | 38 | 0.6 s | 7.5 s | 52.4 s | 79 % |
| 0.40 | 27 | 0.7 s | 11.1 s | 39.8 s | 78 % |
| 0.50 | 18 | 1.6 s | 10.7 s | 52.3 s | 67 % |

Higher confidence removes ghosts and *increases* fragmentation, because every frame that
dips below threshold severs the track and the next detection gets a new id. Do not tune
this knob expecting to fix identity.

### 1.4 Environment facts that cost time if unknown

| Fact | Consequence |
|---|---|
| Recorder moved `192.168.68.105` → `.107` under DHCP | Every earlier document names the old address. Needs a DHCP reservation |
| Password contains `@` | Breaks RTSP URL parsing; returns 401 identical to a wrong password. Percent-encode |
| Camera clocks read **+2:31 ahead of IST** | Timezone set GMT+08. On the *cameras*, not just the recorder. Any join to a sale is wrong |
| Streams are H.265 with H.265+ on, 2048 Kbps vs 3840–6400 recommended | Decode logs show `PPS id out of range`, `Could not find ref with POC` — real frame corruption |
| Showroom floor is polished and reflective | Reflections generate person detections |
| Bikes hang on racks at torso height | Customers are cut in half; the detector sees two part-people or none |
| `192.168.68.102` | Undocumented non-Hikvision RTSP device. Identify before trusting the network map |

---

## 2. The core problem, stated precisely

Every use case in the vision PRD reduces to one question: **for how long can you keep one
anonymous person attached to one identifier?**

| Capability | Identity must survive | Status today |
|---|---|---|
| Line counting | ~2 s | **failing** — 60–79 % of tracks die inside 2 s |
| Zone dwell, heat maps | ~15 s | not achievable on D1/D4 |
| Salesperson interaction sessions | ~60 s | achievable only at D3 |
| Age bracket, intent, whole-visit | 5–30 min, across cameras | not attempted |

This is not a model-quality problem. YOLOv8n detects people correctly. It is a **tracking
and geometry** problem, and it has four causes, in order of impact:

1. **Camera position.** Wide fisheye at ceiling height for security coverage. Analytics
   wants a narrower field, mounted higher, angled steeper, ideally near top-down at the
   line you care about. Position dominates everything else combined.
2. **Occlusion.** Bike racks sever people mid-frame. ByteTrack has no appearance model, so
   a person re-emerging from behind a rack is a *new object*.
3. **Tracker choice.** ByteTrack is motion-only (IoU + Kalman). It cannot re-attach an
   identity after a gap. This is the single biggest software lever available.
4. **Frame rate.** ~18–22 fps observed. Adequate, not the bottleneck.

### 2.1 What a strong developer should change first

In priority order. Do not skip to 3 without doing 1 and 2.

**1 — Replace the tracker with one that has an appearance model.**
ByteTrack → **BoT-SORT with ReID** (ships in ultralytics as `botsort.yaml`; enable
`with_reid: true`), or OSNet embeddings + your own association. This directly addresses the
"new id after every occlusion" failure. Expect a real cost: ReID roughly doubles per-frame
compute, which halves streams-per-machine. Budget for it in the hardware.

**2 — Fix the geometry.** One camera, aimed at one doorway, mounted high, angled down,
narrow enough that a person occupies a meaningful fraction of the frame. Prove ±5 % there
before generalising. A validated single line beats an unvalidated store-wide heat map.

**3 — Add a short-horizon re-identification layer.** Anonymous embedding per track,
matched within a 60-minute window, edge-local, never leaving the store, never joined to a
name. This is what turns fragments into visits, and visits are what every downstream
metric is actually made of. See §7 for the privacy constraints that bound it — they are
not optional and they are not negotiable.

---

## 3. Architecture

```
camera (RTSP, H.264 analytics profile)
   │
   ▼
edge agent  (store PC, Python)
   ├── decode            OpenCV / FFmpeg
   ├── detect            YOLOv8n, persons only
   ├── track             BoT-SORT + ReID          ← the change that matters
   ├── associate         zone polygons, line crossings
   ├── aggregate         visits, dwell, interactions
   └── buffer            SQLite, idempotency keys
   │
   ▼  outbound HTTPS only. No inbound port, ever.
cloud  (Next.js on Vercel + Neon Postgres)
   ├── ingest            device-key auth, per-store scoping
   ├── store             event + aggregate tables
   └── serve             session-auth dashboard
```

### 3.1 Four invariants

These are not style preferences. Each one exists because breaking it already cost this
project something.

1. **Raw video never leaves the store.** Only events and counts cross the network.
2. **The store comes from the authenticated key, never from the request body.** A device
   key that could write another store's rows was a live hole, found by probing production.
3. **A missing secret denies. It never permits.** No fallback to open.
4. **No number is displayed that cannot be computed.** Absent is honest; a plausible zero
   is a lie that gets acted on.

### 3.2 Why the edge, not the cloud

Uploading 16 streams is ~40 Mbit/s sustained on a retail broadband line, costs real money,
and puts customer video on someone else's disk. Detection at the edge sends ~1 KB per
event. This is not close.

---

## 4. Data model

Current, shipping:

```sql
count_events(id PK, store_id, ts, business_date, direction, adapter, agent_version)
heartbeats(store_id, agent_id, ts, queue_depth, camera_ok, last_frame_ts)
invoices(id PK, store_id, ts, business_date, amount)
```

`id` is an idempotency key. Ingest is `ON CONFLICT DO NOTHING`, which is what makes buffered
replay after a network outage safe.

### 4.1 What must be added, in build order

```sql
-- 1. Zones. Versioned, because cameras get moved and yesterday's polygon
--    must not silently reinterpret yesterday's data.
zones(id PK, store_id, camera_id, name, type, polygon,
      active_from, active_to)
  type ∈ entrance_line | till | service_bay | display | aisle
       | test_ride | staff_station | exterior

-- 2. Zone events. The substrate every metric beyond counting is built on.
zone_events(id PK, store_id, zone_id, track_ref, event, ts, business_date,
            dwell_s, confidence, subject_type, staff_id,
            model_version, quality)
  event   ∈ enter | exit | dwell_tick
  subject_type ∈ customer | staff | unknown

-- 3. Visits. Fragments stitched into one person's time in the store.
--    THIS is the table that does not exist yet and gates most of the PRD.
visits(id PK, store_id, business_date, started_ts, ended_ts,
       duration_s, zones_visited, entry_ref, exit_ref, confidence)

-- 4. Interactions. Staff time invested per customer.
interactions(id PK, store_id, staff_id, customer_track_ref, zone_id,
             started_ts, ended_ts, duration_s, zones_visited,
             outcome, confidence)
  outcome ∈ bill | no_bill | unknown

-- 5. Intent. Two axes, not one scale.
visit_intent(visit_ref PK, store_id, business_date,
             deliberation_score, assistance_score, style,
             confidence, ruleset_version)
  style ∈ impulse | arrived_decided | self_researched
        | consultative | unclassified
```

Two design rules that will save you later:

- **Every derived row carries `model_version` / `ruleset_version` and `confidence`.** When
  the model changes, old rows must remain interpretable rather than silently incomparable.
- **Every zone reference is time-bounded.** Cameras move. Without `active_from/active_to`
  a re-aim retroactively corrupts history.

---

## 5. Use cases, and what each one actually requires

Grouped by the capability that gates them, not by business area. Build top to bottom — each
tier is genuinely blocked on the one above.

### Tier 1 — needs identity for ~2 s

| Use case | Method | Gate |
|---|---|---|
| Footfall in/out | Line crossing with hysteresis band + per-track cooldown | ±5 % vs manual count |
| Conversion | Bills ÷ parties (**not** ÷ people) | Party grouping defined |
| Peak hours | Hourly aggregation of the above | Follows footfall |
| Capture rate | Exterior camera: passers-by vs entrants | Needs a camera facing the street |

**Status: not passing.** This is where all effort should go.

Implementation notes that are already correct and should not be re-derived:
- Hysteresis band + cooldown, not a bare comparison, or a person hesitating on the line
  counts forever (`CAM-005`).
- Media time for recorded clips, wall clock for live. A wall-clock cooldown made the same
  clip score differently on different machines.
- Line axis must match traffic direction. A horizontal line cannot be crossed by
  left-right movement — this looked exactly like a broken counter on 14 Aug.

### Tier 2 — needs identity for ~15 s

| Use case | Method | Blocked on |
|---|---|---|
| Zone dwell | Point-in-polygon + accumulated time | Zone table, ReID |
| Heat maps | Occupancy density per zone per interval | Zone table |
| Dead zones | Inverse of the above | Zone table |
| Queue length at till | Count in till polygon over time | Zone table |
| Crowd management | Occupancy vs a configured threshold | Zone table |

Achievable at D3 today. Not at D1 or D4 without repositioning.

### Tier 3 — needs identity for ~60 s, plus staff identification

| Use case | Method | Blocked on |
|---|---|---|
| Salesperson time per customer | Staff track ∩ customer track proximity over time | Staff enrolment |
| Unattended walk-in | Customer visit with no staff interaction | Tier 3 base |
| Interaction → outcome | Join interaction to a till event by time window | POS integration |
| Staff productivity | Time by zone, aggregated per staff per day | §7 governance |

Staff may be identified. Customers may not. See §7 — this is a hard line, not a preference.

### Tier 4 — needs whole-visit identity, often across cameras

| Use case | Method | Difficulty |
|---|---|---|
| Visit duration | Entry → exit stitching | Hard: multi-camera handoff |
| Path analysis | Ordered zone sequence per visit | Hard |
| Buyer vs user age | Age bracket from **SKU wheel size**, not from faces | Easy once bills join |
| Test-ride age narrowing | A→B ride SOP, bracket refined per observation | Medium |
| Intent (impulse ↔ consultative) | Two-axis scoring: deliberation × assistance | Medium, after visits exist |
| Repeat visitor | Anonymous embedding, **60-minute cap** | Bounded by §7 |

Note the age approach: **age is inferred from what was bought, not from anyone's face.**
A 16-inch bike implies a 4–6 year old rider. This is more accurate than facial age
estimation, needs no biometric data, and sidesteps DPDP §9 entirely. Do not replace it
with face-based age estimation.

### Tier 5 — the AI layer

Anomaly detection, natural-language questions over the metrics, recommendations. **Do not
start this until Tiers 1–3 produce numbers that survive an audit.** An LLM over
unvalidated data manufactures confident nonsense, and it will be believed because it reads
well.

---

## 6. Validation — how anything gets called done

No metric ships without passing its gate. This is the part the project has repeatedly
skipped and repeatedly paid for.

| Gate | Requirement | Tool |
|---|---|---|
| G1 | Pipeline runs end to end on store hardware | `storetest.py` — **passed 14 Aug** |
| G2 | Counting ≥ 90 % vs manual count, 2 h | `score.py --in N --out M` |
| G3 | Counting within ±5 %, sustained over a full trading day | `score.py` |
| G4 | Dwell within ±10 % vs stopwatch on 20 sampled visits | not built |
| G5 | Interaction sessions match a human observer on 20 samples | not built |
| G6 | Six-week pilot with no unexplained gap in coverage | not built |

**Ground truth is a human counting out loud and writing it down.** There is no substitute.
Budget for it; it is the cheapest part of the project and the only thing that makes a
number mean anything.

`score.py --sweep` replays one decode pass across every candidate line position and
direction and ranks them against ground truth. Choose the line by measurement, never by
looking at a still frame.

### 6.1 The three bugs found by testing, as a warning

Each looked like something else. Each was found only by measuring:

1. Cooldown on the wall clock made a recorded clip score differently on a fast machine
   than a slow one. Looked like a tracker problem.
2. A test fixture person-crop that detected at full resolution but not at walker size
   produced 2 IN against a truth of 3. Looked like a counter bug.
3. A crop carrying a sliver of a second person produced two IDs for one walker and a
   phantom OUT. Looked like a counter bug. **It is also a real store failure mode** —
   a showroom is glass and mirrors, and a reflection is a genuine second detection.

The lesson to carry: a plausible explanation is not a diagnosis. Measure.

---

## 7. Privacy — the constraints that bound the design

Not legal decoration. These change what you are allowed to build.

| Rule | Consequence for the code |
|---|---|
| **No customer face recognition, ever** | No face embeddings for customers. Anonymous body embeddings only |
| **Anonymous re-ID capped at 60 minutes** | Embedding store is TTL'd and edge-local. It never reaches the cloud |
| **Staff may be identified** | Employment relationship, written notice, per-employee consent, retention limit, access audit |
| **Children — DPDP Act 2023 §9** | No behavioural tracking of children. No targeted advertising directed at children. Age comes from the SKU, never from a child's face |
| **No audio, ever** | The CP PLUS cameras have built-in mics. Disable them in the camera config, and confirm |
| **Raw video never leaves the store** | Events only, outbound HTTPS only |
| **Never open a port, enable DDNS, or forward RTSP** | Agent is outbound-only. No exceptions |

The line is **who**, not **whether**: staff can be identified because there is an
employment relationship and consent can be obtained. Customers stay anonymous, always.
Read [`PRD-STORE-INTELLIGENCE.md`](PRD-STORE-INTELLIGENCE.md) §7 in full before building
anything in Tier 3.

---

## 8. What the developer needs

### 8.1 Skills

| Area | Level | Why |
|---|---|---|
| Python | Strong | The whole edge agent |
| Computer vision — **tracking, not just detection** | **Strong** | This is the actual job. Detection is a library call; identity is the problem |
| ReID / metric learning | Working | Tier 2+ is blocked without it |
| SQL and data modelling | Strong | Every metric is an aggregation with versioning |
| Next.js / React | Working | Dashboard exists; needs extending |
| Linux/Windows ops | Working | 24×7 unattended process in a shop |

**Hire for the tracking skill.** Someone who has shipped multi-object tracking with
re-identification will move ten times faster here than a strong generalist, because they
will already know that ByteTrack cannot do what this needs.

### 8.2 Effort, honestly

| Phase | Work | Estimate |
|---|---|---|
| A | BoT-SORT+ReID, re-aim one camera, pass G2/G3 on one line | 2–3 weeks |
| B | Zone model, dwell, heat maps, pass G4 | 3–4 weeks |
| C | Staff enrolment, interaction sessions, pass G5 | 4–6 weeks |
| D | Visit stitching, multi-camera handoff, intent, age | 6–10 weeks |
| E | AI layer over validated metrics | 4+ weeks |

Phase A is the whole project's risk. If A cannot be made to work at ±5 %, B–E are not worth
starting, and that is worth knowing in three weeks rather than six months.

### 8.3 Hardware implications from what was measured

- 21.2 ms/frame at ~3 analysed streams on an M-series laptop. **ReID roughly doubles
  that**, so plan ~2 analysed streams per mini PC, or specify a GPU.
- **16 cameras ≠ 16 analysed streams.** Recording is the recorder's job. Only zones that
  produce metrics need computer vision. Size the edge PC to the analysed count.
- Cameras serve RTSP directly, so a full recorder does **not** block adding cameras for
  analytics.
- Every analytics channel needs a **dedicated H.264 profile**. H.265+ decodes but corrupts
  under low motion — observed, not theorised.

---

## 9. Repository map

| Path | What it is |
|---|---|
| `agent/counter.py` | The 24×7 headless agent. Buffers to SQLite, pushes with backoff |
| `agent/crossing.py` | The counting rule. Horizontal and vertical lines. **Test before changing** |
| `agent/test_crossing.py` | 18 tests encoding the release-gate scenarios |
| `agent/storetest.py` | The 7-question hardware diagnostic. Run at any new store |
| `agent/score.py` | Ground-truth scorer and line calibrator. Gates G2/G3 |
| `agent/liveview.py` | Local browser view: boxes, line, live counts, tunable |
| `agent/make_test_clip.py` | Synthetic clip with known truth, for testing without a store |
| `lib/store.js` | Store-scoped data access. Note the store-id-from-key comment |
| `lib/auth.js` | HMAC sessions, device keys, deny-by-default |
| `app/api/v1/` | Ingest and dashboard routes |

---

## 10. Open decisions Ibrahim owes

Work is blocked or guessed until these are answered.

1. Which store is the pilot, and its opening/closing hours
2. What `192.168.68.102` is
3. Where the customer entrance is relative to D1's field of view
4. Whether D1 is re-aimed at the door, or a dedicated entrance camera is added
5. POS/Zoho integration details, for the bill join
6. Staff enrolment: written notice and consent process
7. Who owns the daily health check
8. Rotate the Hik-Connect verification code, and the NVR admin password
9. Party-grouping definition — what counts as one "party" for conversion

---

## 11. If you read only one section

The pipeline works. Video decodes, people are detected, events reach the cloud safely, and
the counting rule is correct and tested.

**Counting is not accurate, because one person becomes eighteen identities.** Fix identity —
tracker with ReID first, camera geometry second — and validate against a human count before
building anything on top. Every use case in the vision PRD is downstream of that one number.

Do not build Tier 2 on an unvalidated Tier 1. That is how a system produces beautiful heat
maps of nothing.
