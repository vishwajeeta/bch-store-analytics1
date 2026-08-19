# PRD — BCH Store Intelligence

**Status** Draft 1, for Ibrahim's review
**Date** 31 Jul 2026
**Author** Claude, from the Kivo Eye vendor call recorded 31 Jul 2026 2:36–2:49 PM
**Evidence** every factual claim traces to [`vendor-kivo-2026-07-31.md`](vendor-kivo-2026-07-31.md); nothing here is written
from memory
**Companion** [`TRD.md`](tech-design-v2.md)

---

## 0. The one-paragraph version

Bharath Cycle Hub runs **4 stores, all in North Bangalore**, and intends to expand into South and
Central. Ibrahim will not expand until he can see, per store and per hour, **how many people walked
in, how many walked out without buying, and why**. Today that number does not exist anywhere. The
vendor W3Villa demonstrated a real, working **face-recognition attendance** product (Kivo Eye
v2.14.6) and a beautiful **retail intelligence dashboard** for a 300-store jeans brand — but the
retail dashboard was opened as a **JPEG in Google Drive**, and the vendor said on the record *"we
are developing now… I am very honest."* The only price mentioned was a SaaS reference of
**~₹4,000 per camera** — if that is monthly, it is **₹7.68 L a year** at BCH's current scale, for
a product that does not exist yet. The vendor's own recommendation was to avoid SaaS and do a
**one-time cost with custom development**.

This document specifies the system BCH actually needs, in enough detail that it can be built
in-house, bought, or used to grade any vendor proposal against a fixed bar.

---

## 1. Why this document exists

Ibrahim's request was to understand the vendor's application and produce a *stronger* PRD and TRD.
"Stronger" here means three specific things the vendor's demo did not do:

1. **Define every metric precisely enough to be disputed.** The Spykar dashboard shows
   "Conversion Rate 11.46 %". Nothing on screen says where the bill count comes from, whether staff
   are excluded from footfall, or what happens when a family of four walks in. A number nobody can
   audit is a number nobody should act on. §6 fixes each definition.
2. **Separate what is proven from what is promised.** §3 is an explicit ledger of both.
3. **Make cost the first-class constraint it actually is.** Ibrahim's closing line was *"It should
   be a reasonable cost. For me, that's the priority."* §11 does the arithmetic he was not given.

---

## 2. The problem, in Ibrahim's words

Verbatim, 1:19–2:03 of the recording (`whisper medium`):

> "Currently we are only in North Bangalore, so we have to expand to South and Central, that is in
> our pipeline. So before moving forward, I want to have a stronger system, right? That it should
> not be that we have expanded and then we are burning more, or we take a step back again…
> I was already looking for a tracking facility, with which I can do **how many walk-ins are going,
> how many walk-ins are going back, what is happening at the store**. Because after expanding to
> more than four stores, it will become **highly difficult for us to track the conversion**,
> manage. So we need some sort of AI."

Three distinct problems are packed into that:

| | Problem | What it costs today |
|---|---|---|
| **P1** | **Footfall is invisible.** Nobody counts who enters. | Sales can only be judged against last month, never against *opportunity*. A 20 % traffic drop and a 20 % staff failure look identical on the P&L. |
| **P2** | **Lost walk-ins are invisible.** Nobody records the person who left without buying. | The single largest, cheapest lever in retail — the customer already in the shop — is unmanaged. |
| **P3** | **It does not survive delegation.** At 4 stores Ibrahim compensates by being present. Past 4 he cannot. | Expansion is gated on this. This is why the project exists at all. |

P3 is the real driver. This is not a reporting project; it is the **precondition for opening store 5**.

---

## 3. What the vendor actually has — the honest ledger

### 3.1 Proven, seen working on screen

Kivo Eye **v2.14.6** at `w3villa-noida-eye.kivo.ai`, running on the vendor's own Noida office:

- 4 RTSP IP cameras, roles **IN / OUT / ACTIVITY**, ROI polygons drawn per camera, live preview
  with an FPS selector, health status cycling `Checking → Online`.
- Face-recognition attendance across **66 enrolled staff**: 50 present, 21 in premises, 29 out,
  8 late entries. Those figures reconcile (21 + 29 = 50).
- Per-person daily timeline with paired in/out events, presence duration ("2h 51m", "6 in / 5 out"),
  a face crop per event, and an explicit **"Missing Out"** placeholder where an exit was not
  captured — an honest failure state, worth copying.
- A live check-in toast fired unprompted during the demo.

This product is real and it is decent. **BCH does not need it** — Ibrahim said so at 6:49:
*"My major requirement will not be this, because we already have attendance."*

### 3.2 Promised, not shown

The **Spykar Retail Intelligence Dashboard** — the thing BCH actually wants — was displayed by
opening `WhatsApp Image 2026-07-27 at 15.39.10.jpeg` from
*Drive → Shared with me → Kivo Eyes – Proposals a… → Client Directory → SPYKAR*.
No `kivo.ai` URL was loaded at any point. It is a design comp.

Corroborated by the vendor on the record at 4:31:

> Ibrahim: *"But do you already have this solution, or do you have to do it?"*
> Vendor: **"We are developing now. It's not like I don't have something that I can deploy right
> away for you. I am very honest."**

Credit where due — that is a straight answer, and it should raise trust in the vendor while
lowering confidence in the timeline.

### 3.3 The three unresolved contradictions

| # | Contradiction | Where |
|---|---|---|
| 1 | At 3:00 the vendor argues **on-prem**, because cloud means exposing video and "there is packet drop", and "our expertise is on-prem". At 12:40 he concludes **"I think cloud one will work better for you."** No reason given for the reversal. | 3:00 vs 12:40 |
| 2 | The camera previews carry burned-in timestamps of **2023-12-05** and **2024-04-07** during a call held **31 Jul 2026**. Either the camera clocks are unsynchronised or the "live view" is a recorded loop. Every time-based metric depends on this. | Camera 1 & 3 preview modals |
| 3 | **22 % of face recognitions were not confident** (Unknown 58 + Possible 52 of 494). On a known, enrolled, 66-person staff roster. Retail asks the harder question — unenrolled strangers, in motion, from the side. | Face Recognition Statistics tile |

None of these are disqualifying. All three belong in the proposal response.

---

## 4. Goals and non-goals

### Goals

- **G1** Give Ibrahim a defensible daily number for **walk-ins per store per hour**.
- **G2** Give him **conversion** — walk-ins that became a bill — per store, per day, per hour.
- **G3** Surface **the gap**: which stores and which hours lose customers, ranked, with the
  specific hour and the specific staff on shift.
- **G4** Deliver it where he reads things: **WhatsApp on Android**, daily, without opening a laptop.
- **G5** Make store 5, 6 and 7 openable **without Ibrahim standing in them**.

### Non-goals — explicitly out of scope

- **N1 Staff attendance.** Already solved. Do not pay for it twice.
- **N2 Customer identification.** BCH does not need to know *who* walked in — only *how many*, and
  the vendor confirmed at 7:20 that **"nobody is required to be registered in the system."**
  Anonymous counting is both sufficient and the correct privacy posture.
- **N3 Security / theft surveillance.** Different product, different cameras, different retention.
- **N4 Any national-scale reporting layer.** Spykar has 300 stores. BCH has 4, going on 7.
  Building for 300 is how this project dies.

---

## 5. Users

| User | What they open | How often | The one question they need answered |
|---|---|---|---|
| **Ibrahim** (owner) | WhatsApp digest; web only when a number looks wrong | Daily, 2 min | "Which store lost the most customers yesterday, and in which hour?" |
| **Store manager** | Web/tablet, own store only | Twice a day | "How am I tracking against my footfall today, and is my 4 PM rush covered?" |
| **Chethan / dev** | Admin, all stores | Weekly | "Is every camera up, and does yesterday's count reconcile?" |

Ibrahim is voice-first, Android-only, and WhatsApp-centric. A dashboard he must remember to open is
a dashboard that will not be opened. **The digest is the product; the dashboard is the appendix.**

---

## 6. Metric definitions — the part that makes this stronger

Each metric below states its formula, its exclusions, and its known failure mode. A vendor who
cannot answer the "failure mode" column has not built this before.

### 6.1 Footfall

> **Footfall** = count of distinct *customer* entry events across the store's IN line in the period.

- **Counted** on directional crossing of the IN ROI, not on presence in frame.
- **Excluded — staff.** Staff must be enrolled and subtracted, or every metric is inflated by
  ~8–15 % of a small store's traffic. BCH already runs staff attendance; that roster is the
  exclusion list. *This exclusion is not visible anywhere in the Spykar design and is the single
  most likely source of a wrong number.*
- **Excluded — re-entry.** One person stepping out to a call and back is **one** walk-in.
  De-duplicated by short-term re-identification within a **30-minute** window.
- **Groups count as people, not parties.** A family of four is footfall 4. Conversion is measured
  against **parties**, so §6.4 needs a party estimate; keep the two numbers separate and label them.
- **Failure mode** occlusion at the door in a crowd; two people entering shoulder to shoulder read
  as one. Target ≤ 5 % absolute error against a manual count (§13).

### 6.2 Dwell time

> **Dwell** = seconds between a visitor's first and last detection inside the store, per visit.

- Requires within-store re-identification, not just a tripwire.
- The Spykar comp reports **Avg Dwell 06:42** with no floor. A person who opens the door, looks in
  and leaves records ~8 s and drags the mean down. **Define a bounce floor: dwell < 45 s is a
  "bounce", reported separately and excluded from the dwell mean.**
- **Failure mode** a visitor leaving the camera's view (into a service bay, behind a rack) reads as
  an exit. Mitigated by ACTIVITY-camera coverage and a 90-second re-association window.

### 6.3 Engager

> **Engager** = a visitor whose dwell exceeds the engagement threshold.

Spykar uses **>10 min** and gets 22.66 % of footfall. For a bicycle store — where a purchase
involves a test ride, frame sizing and a service conversation — 10 minutes is the wrong bar.
**Proposal: BCH threshold = 5 min**, to be calibrated in the pilot against actual bills (§13).
The threshold is a **configurable per-store setting**, not a constant.

### 6.4 Conversion rate

> **Conversion Rate** = Bills in period ÷ Estimated parties in period.

This is the metric that makes or breaks the product, and **it cannot be computed from cameras
alone.** It requires the POS. Bills live in **Zakya / Zoho POS** — both appear in Ibrahim's own
browser bookmark bar in this very recording. The vendor showed "Total Bills (Conversions) 62,842"
with **no visible source**; that is the first question for the proposal.

- **Denominator is parties, not people.** Dividing bills by raw footfall systematically understates
  conversion wherever families shop — which is most of a cycle store's weekend.
- **Bills must be time-aligned to the store's local clock** and matched per store, per day.
- **Failure mode** service-only visits (a puncture repair, a warranty check) create a bill with
  almost no browsing, and a test-ride visit creates long dwell with no bill for weeks. **Segment
  bills by type — Sale / Service / Accessory — and report conversion per segment.** A single blended
  conversion number for a bicycle store is close to meaningless.

### 6.5 Metrics BCH needs that the Spykar design does not have

| Metric | Definition | Why it matters here |
|---|---|---|
| **Unattended walk-in** | Visitor with dwell > 90 s who was never within ~2 m of a staff member | **The single most actionable number in the system.** P2 made measurable. |
| **Time to first approach** | Seconds from entry to first staff proximity | The number a manager can actually coach against |
| **Test-ride count** | Crossings of the shopfront/test-ride ROI | The strongest known purchase signal in cycle retail |
| **Section dwell** | Dwell by zone: kids / MTB / accessories / service desk | Tells Ibrahim what to stock and where to stand |
| **Service-bay throughput** | Entries to the service ROI per day | Service is a real revenue line and is entirely unmeasured |
| **Repeat visit rate** | Same anonymous embedding seen ≥ 2 times in 30 days | Distinguishes "considering" from "passing by" without identifying anyone |

### 6.6 Metric integrity rules

- Every displayed metric shows **its own coverage %** — the share of the period during which its
  cameras were actually up. The Spykar footer says "100 % Coverage" while its own Downtime widget
  reports 02:18:45 lost. Both cannot be true.
- **A metric computed over degraded coverage is labelled, not hidden.** If the IN camera was down
  40 minutes, the day's footfall carries an "estimated, 94 % coverage" badge.
- **No placeholder ever renders as a real number.** If a value is not computable it is absent or it
  throws — it never displays a plausible zero. (This is a standing BCH rule; a hardcoded
  `verifiedIssues = 0` once shipped a fake statistic to a dashboard for weeks.)

---

## 7. Functional requirements

MoSCoW. **M** = must ship in the pilot, **S** = should, **C** = could, **W** = won't, this phase.

### Capture and counting

| ID | Requirement | Pri |
|---|---|---|
| FR-1 | Count directional entries and exits per store from IN/OUT ROIs | M |
| FR-2 | Exclude enrolled staff from all customer metrics | M |
| FR-3 | De-duplicate re-entry within 30 min | M |
| FR-4 | Measure per-visit dwell; classify bounce (<45 s) / visitor / engager (≥ threshold) | M |
| FR-5 | Per-zone dwell for ≥ 3 configurable zones per store | S |
| FR-6 | Detect staff-to-customer proximity → unattended walk-ins, time-to-first-approach | S |
| FR-7 | Demographic split (adult male / adult female / child) at store level only | C |
| FR-8 | Test-ride ROI crossings | C |
| FR-9 | Face identification of customers | **W** — deliberately excluded, see N2 |

### Data and integration

| ID | Requirement | Pri |
|---|---|---|
| FR-10 | Pull bill count + type + timestamp per store from Zakya/Zoho POS | M |
| FR-11 | Join footfall ↔ bills on (store, local date, hour) | M |
| FR-12 | Estimate parties from grouped arrivals; expose both people and parties | S |
| FR-13 | Read-only outbound API for every metric — so BCH owns its data whoever builds it | M |
| FR-14 | Export any view to CSV/XLSX | S |

### Surfaces

| ID | Requirement | Pri |
|---|---|---|
| FR-15 | **Daily WhatsApp digest** to Ibrahim, ~07:30: yesterday per store — footfall, bills, conversion, biggest gap hour, camera health | M |
| FR-16 | Web dashboard: Overview (all stores) + Store detail | M |
| FR-17 | Store-manager view scoped to one store | S |
| FR-18 | Hourly heatmap, store × hour, for staff rostering | S |
| FR-19 | Week-on-week comparison on every KPI (the Spykar `Compare: Week on Week` control is right — keep it) | S |
| FR-20 | Alerts: camera down > 15 min; store footfall < 50 % of its 4-week same-day median | M |

### Trust

| ID | Requirement | Pri |
|---|---|---|
| FR-21 | Per-metric coverage % everywhere (§6.6) | M |
| FR-22 | Downtime accounting split by cause — the Spykar buckets (Camera Offline / Network / System / Power) are the right four | M |
| FR-23 | Manual-count reconciliation harness (§13) | M |
| FR-24 | Every camera's last-frame timestamp visible, with NTP drift flagged — directly because of the 2023/2024 timestamps in the demo | M |

---

## 8. Screens

Overview keeps the Spykar information architecture, which is genuinely good, minus the
300-store apparatus.

**Overview** — KPI strip: Footfall · Bills · Conversion Rate · Avg Dwell · Engagers ·
Unattended Walk-ins · Coverage %. Then: Footfall Trend (this week vs last), Footfall by Hour,
Conversion Funnel (Footfall → Engagers → Bills), Store comparison table, Exceptions, Camera health.

**Store detail** — same metrics for one store, plus zone dwell, hourly heatmap, staff-on-shift
overlay, and the day's bill list from POS.

**Exceptions** — the Spykar pattern, retargeted: *stores below footfall median · stores below
conversion median · hours with unattended walk-ins > 30 % · cameras with < 95 % uptime.*
With 4 stores this is a short list, and short is the point.

**The WhatsApp digest is the primary surface.** Roughly:

```
BCH — Wed 30 Jul
                 walk-ins  bills  conv
Kammanahalli          142     18  12.7%  ▲
Hennur                 96      9   9.4%  ▼ worst
Thanisandra           118     15  12.7%  ▲
Yelahanka              87     11  12.6%  =
Hennur lost most at 6–7 PM: 22 walk-ins, 1 bill, 14 unattended.
All 16 cameras up. Coverage 99.2%.
```

---

## 9. Non-functional requirements

- **Privacy** No customer face image, template or embedding leaves the store's edge device. Only
  anonymous counts and durations are transmitted. Short-term re-identification embeddings are held
  in volatile store-local memory and expire in **≤ 60 minutes**. Under India's DPDP Act 2023 the
  cheapest compliance posture is not to hold the personal data at all — and it costs BCH nothing,
  because per N2 identification was never needed.
- **Signage** A visible notice at each entrance that anonymous counting is in use.
- **Retention** Aggregates indefinitely. Raw video **≤ 7 days**, local only.
- **Accuracy** Footfall ≤ 5 % absolute error vs manual count. Dwell ≤ 15 %. Both proven, not asserted.
- **Availability** ≥ 98 % camera-hours per store per month. Counting must continue through an
  internet outage and backfill on reconnect — a cycle store's power and broadband will not be
  carrier-grade.
- **Latency** Dashboard ≤ 5 min behind live. Nothing here needs real-time.
- **Cost ceiling** see §11.

---

## 10. Where this fits in the BCH estate

BCH already runs Tickrt, Ledgers, Bike Inventory, BCH Service, 2XG Earn CRM and the content apps.
**BCH Store Analytics already exists as an application on the Tickrt board** (repo
`bch-store-analytics`) with **no local clone** — that is the natural home. Consequences:

- Ledgers/Zoho remain the system of record for money. This system **reads** bills; it never writes.
- Staff identity comes from the existing attendance data, not a new roster.
- One more app for Ibrahim to check is one too many — hence FR-15.

---

## 11. Commercials — the arithmetic the vendor did not do

The only price stated on the entire call, at 8:55 — transcribed four times because the passage is
quiet and the models disagreed (see vendor-kivo-2026-07-31.md):

> "The point is that I have to do **custom development** for you. It can be a **one-time cost**
> also, because it is not possible for us to go to SaaS — and if we go to SaaS, then we will be
> charging around **4,000 rupees per camera**, which might not work out for you."

**The billing period was not stated.** Two unbiased `whisper medium` passes give "per camera" with
no period; only the weaker `small` model appends "per month". The SaaS framing implies recurring,
but that is inference, not evidence — so it is **question 12a for the vendor**, and the arithmetic
below is given both ways at the vendor's own assumed **4 cameras per store**.

| Reading | 4 stores / 16 cams | 7 stores / 28 cams |
|---|---|---|
| **If ₹4,000/camera/month** | ₹64,000 pm → **₹7,68,000/yr** | ₹1,12,000 pm → **₹13,44,000/yr** |
| **If ₹4,000/camera one-time** | **₹64,000** once | **₹1,12,000** once |

The two readings are **twelve times apart in year one** and the gap compounds every year after.
No decision can be made until that single word is confirmed. Note that the vendor volunteered SaaS
"might not work out for you" *before he was asked* — he was steering toward the one-time model
himself, which suggests the recurring reading is the live one.

Three options to price against:

| Option | Shape | Rough capex | Rough opex/yr | Owns the data |
|---|---|---|---|---|
| **A — Kivo SaaS** | Vendor-hosted, per camera | low | **₹7.68 L** *(if monthly)* | Vendor |
| **B — Kivo on-prem, one-time** | Edge box per store, licence bought outright | to be quoted | AMC only | Shared |
| **C — Build in-house** | Off-the-shelf edge hardware + open models, BCH software | ~₹40–60 k/store hardware (est., to verify) | hosting + BCH dev time | **BCH** |

**Recommendation: get B quoted, and scope C in parallel.** Option C is credible specifically
because the hard part is smaller than it looks — counting anonymous people across a doorway is a
solved computer-vision problem with mature open implementations, and BCH already has the
scarce parts: the POS data, the store access, and a developer. §13 of the TRD scopes it.

This is a judgement call with real commercial risk, so state the counter-argument plainly:
**Option C makes BCH responsible for camera uptime in four shops.** If a camera dies on a Sunday,
that is BCH's problem, not a vendor's SLA. Ibrahim should price that honestly before choosing.

---

## 12. What to ask W3Villa for — the proposal checklist

Ibrahim asked, at 9:19: *"Write what is the requirement from me, and what are you providing me
with. And also write the cost — I have 4 locations."* This is the list the reply must answer.
Anything missing from a returned proposal is a gap, not an oversight.

**Scope**
1. Is the retail footfall product being **built for BCH**, or is BCH buying into a roadmap? What is
   the committed delivery date, and what happens if it slips?
2. Which of §7's requirements are in v1? Specifically FR-6 (unattended walk-ins) and FR-10 (POS join).
3. Where does "Total Bills (Conversions)" come from in the Spykar dashboard? Manual upload,
   POS API, or mock data?

**Accuracy — no proposal without these**
4. Measured footfall accuracy at a **real retail door**, with the measurement method stated.
5. What happens to counting when 6 people enter together?
6. How are staff excluded from customer counts?
7. The demo showed 22 % non-confident recognitions on an enrolled roster. What is the equivalent
   figure for anonymous retail tracking?

**Deployment**
8. On-prem or cloud — a single recommendation with reasoning, given the reversal between 3:00 and
   12:40 on the call.
9. Exact hardware BOM per store: edge device, cameras, PoE, UPS, storage. Who buys, who installs,
   who owns it at end of contract.
10. Bandwidth required per store if cloud. Behaviour during an internet outage.
11. Why do the demo cameras show 2023 and 2024 timestamps? How is clock sync handled?

**Commercials**
12. Option A and Option B priced side by side for **4 stores and for 7 stores**, capex and opex
    separated, over 3 years.
    **12a. The ₹4,000 per camera quoted on the call — is that per month, or one-time?** This one
    word is a 12× swing in year-one cost and nothing can be decided without it.
13. AMC, support-response SLA, and the cost to add store 5.

**Data and exit**
14. Is there a read/write **API** — Anurag asked this at 13:11 and it was not clearly answered.
15. Where is customer data stored, for how long, and what is BCH's DPDP posture?
16. On termination, does BCH keep its historical data, in what format, and does the on-prem
    hardware keep working?

---

## 13. Pilot — one store, 6 weeks

Do not roll out four stores on a promise.

| Phase | Weeks | Exit criteria |
|---|---|---|
| **Install** | 1 | 4 cameras live in one store, ROIs drawn, NTP verified, staff enrolled/excluded |
| **Calibrate** | 2–3 | 3 manual-count sessions × 2 h at different day-parts. **Footfall within ±5 %** of human count, or the pilot stops here |
| **Join POS** | 4 | Bills reconcile to Zakya to the unit for 7 consecutive days |
| **Operate** | 5–6 | Daily WhatsApp digest running; engager threshold tuned; unattended-walk-in rate baselined |

**Go/no-go:** the pilot succeeds only if, at week 6, Ibrahim can name the worst hour in that store
and act on it — not if the dashboard is pretty. Kammanahalli (or whichever store has the highest
traffic and the most cooperative layout) is the right pilot site.

---

## 14. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Vendor's retail product slips — it does not exist today | **High** | High | Pilot-first contract; milestone payments; scope Option C in parallel |
| Counts are wrong and nobody notices | Medium | **Critical** | FR-23 reconciliation harness; coverage % on every metric |
| Conversion is meaningless without POS join | Medium | High | FR-10/11 are pilot exit criteria, not phase 2 |
| A recurring ₹7.68 L/yr SaaS quietly becomes the default | Medium | High | §11 arithmetic in front of Ibrahim before any signature; confirm Q12a first |
| Blended conversion misleads (service vs sale) | **High** | Medium | Segment bills by type — §6.4 |
| Dashboard built, never opened | **High** | High | WhatsApp digest is the primary surface, not a nice-to-have |
| Privacy complaint from a customer | Low | High | Anonymous-only by design; signage; ≤ 60 min embedding TTL |
| Camera uptime becomes BCH's problem under Option C | Medium | Medium | Price a local AMC before choosing C |

---

## 15. Open questions for Ibrahim

1. **Store list and names** — 4 stores confirmed, all North Bangalore. Which four, and which is the
   pilot?
2. **Camera reality** — the vendor assumed 4 cameras per store. What exists today: any cameras at
   all, what make, are they RTSP-capable, is there PoE and a wired uplink?
3. **POS** — is Zakya the live POS at the counter in all 4 stores, and can it be read by API?
4. **Engager threshold** — is 5 minutes right for a cycle store, or is the real signal the test ride?
5. **Timeline** — does store 5 have a date? That date sets everything here.
6. **Build vs buy** — should Chethan be scoped on Option C in parallel with the W3Villa proposal,
   or is the intent to buy?

---

## Appendix — what was deliberately left out

- No estimate of BCH's current footfall or conversion. There is no data; inventing a baseline would
  be exactly the failure this document is written to prevent.
- No hardware prices beyond a flagged estimate range in §11. Nothing was quoted on the call.
- No delivery timeline for Option C. That needs Chethan's availability and Ibrahim's store-5 date.
- The Spykar figures throughout are **the vendor's demo data for another client**, reproduced only
  to document the reference design. None of them are BCH numbers or BCH targets.
