# PRD — BCH Store Intelligence Platform

**Document ID** `BCH-SI-PRD-001` · **Version** 1.0 · **Date** 12 August 2026
**Status** Draft for owner approval
**Owner** Syed Ibrahim (decisions) · **Build owner** Supreet (delivery)
**Scope** The whole programme. The pilot spec [`../pilot/PRD-v1.md`](../pilot/PRD-v1.md) remains
the contract for what ships *first*; this document says what it is the first brick of.

---

## 0. Read this first

Ibrahim's stated objective, verbatim (12 Aug 2026):

> "The end objective is to be the most advanced AI intellectual bicycle retail store."

He is buying cameras for the whole store, not just the door, and he will not be building any
of it. So this document has two jobs: describe a system worth building, and describe it well
enough that a developer can take control without asking him a question first.

**One rule governs everything below.** Cameras produce a lot of things that are technically
possible and commercially useless. Every capability here must terminate in a decision someone
actually makes — a roster change, a layout change, a stock order, a coaching conversation.
Anything that ends in a chart nobody acts on is cut, however impressive the demo.

### The state of reality, 12 Aug 2026

Written down because three earlier documents were built on assumptions that turned out false.

| | Status |
|---|---|
| Cloud platform (auth, Postgres, IST business day, store isolation, coverage) | **Live and verified** at `bch-store-analytics-sigma.vercel.app` |
| Edge counting agent | Written, unit-tested, proven end-to-end on a bench clip. **Not running in a store** |
| Cameras that see a doorway | **None.** D1 showroom floor, D2 office, D3 billing, D4 workshop |
| Recorder capacity | `DS-7104NI-Q1/M`, **4 channels, all 4 used**. Camera five will not fit |
| New Hikvision/Dahua purchases | **Not possible in India** since 1 April 2026 (MeitY ER-01 / STQC). Existing kit is unaffected and stays. New cameras will be Indian-certified brands on ONVIF/RTSP — which is all the agent needs |
| Recorder clock | **+2:30 ahead of IST**, and Hik-Connect Platform Time Sync can overwrite a manual fix |
| Streams | H.265 with **H.265+ on**, 2048 Kbps against the device's own 3840–6400 recommendation |
| Zoho / POS join | Not built |
| Staff identity | Exists already — BCH runs face-recognition attendance today |

Full evidence: [`../pilot/EXISTING_SYSTEM_AUDIT.md`](../pilot/EXISTING_SYSTEM_AUDIT.md).

---

## 1. The business case, stated honestly

BCH runs 4 stores in North Bangalore and intends to open in South and Central. Ibrahim's own
words from the 31 Jul recording: expansion is gated on being able to run a store without
standing in it. That is the actual product requirement. Everything else is instrumentation.

Three questions the business cannot answer today:

1. **How many people came in, and how many left without buying?** Sales are judged against
   last month, never against opportunity. A 20 % traffic fall and a 20 % selling failure look
   identical on the P&L.
2. **Where does the store lose people?** Which zone, which hour, which staff member, which
   fixture. The largest and cheapest lever in retail is the customer already inside the shop.
3. **Is the team productive, and at what?** Service is a real revenue line and is entirely
   unmeasured.

A fourth, which nobody has asked yet and which is worth more than all of them:

4. **How many people walk past and do not come in?** If 400 walk past and 90 enter, the
   problem is the window, not the staff. No amount of internal analytics can see this. It
   needs one camera looking outward and it reframes every other number.

---

## 2. Users

| User | Surface | Frequency | The one question |
|---|---|---|---|
| **Ibrahim** — owner | WhatsApp digest; web only when a number looks wrong | daily, 2 min | "Which store lost the most customers yesterday, and in which hour?" |
| **Store manager** | Web/tablet, own store | twice daily | "Am I covered for the 6 pm rush, and which zone is dead?" |
| **Service manager** | Web, service view | daily | "What is the bay throughput, and where does a job stall?" |
| **Supreet** — developer | Admin, all stores | continuous | "Is every camera up, and does yesterday reconcile?" |
| **Staff** | A visible, honest summary of their own numbers | weekly | "What am I being measured on?" |

Ibrahim is Android-only, voice-first, WhatsApp-centric. **The digest is the product; the
dashboard is the appendix.** A dashboard he must remember to open will not be opened.

The staff row is not decoration. A productivity system people cannot see their own numbers in
is a surveillance system, and it will be gamed. See §7.

---

## 3. Architecture — how it all connects

The reason this scales from one counting line to thirty use cases is that everything becomes
the same shape: **a typed, anonymous-or-identified event with a store, a zone, a timestamp
and a confidence.** Add a camera, add an event type; the storage, the metrics layer and the
surfaces do not change.

```
  CAMERAS (per store)                 EDGE (one PC per store)              CLOUD
  ┌──────────────────┐               ┌───────────────────────┐         ┌──────────────────┐
  │ entrance (down)  │──RTSP────────►│ adapter layer         │         │ ingest API       │
  │ outward-facing   │               │  RTSP_CV │ ISAPI      │         │  auth, validate, │
  │ zone cams x N    │               ├───────────────────────┤         │  dedupe          │
  │ service bay      │               │ detect → track → rules│         ├──────────────────┤
  │ dedicated counter│──ISAPI───────►│  line cross           │         │ Postgres         │
  └──────────────────┘               │  zone enter/dwell     │──HTTPS─►│  events, zones,  │
                                     │  staff match (opt-in) │ outbound│  staff, config   │
   ▲ video NEVER leaves the store    │  proximity            │  only   ├──────────────────┤
                                     ├───────────────────────┤         │ metrics layer    │
                                     │ durable SQLite queue  │         │  (definitions)   │
                                     └───────────────────────┘         ├──────────────────┤
                                                                        │ AI layer         │
   Zoho POS ──────────────scheduled connector───────────────────────────►│  narrative,      │
   BCH Service job cards ─────────────────────────────────────────────── │  anomaly, advice │
   Staff attendance roster ──────────────────────────────────────────────┤                  │
                                                                        └────────┬─────────┘
                                                                                 │
                                              WhatsApp digest ◄──────────────────┤
                                              Web dashboard  ◄──────────────────┘
```

**Four invariants. Break any one and the system stops being trustworthy.**

1. **Video stays in the store.** The cloud receives events and health, never a continuous
   stream. This is a privacy posture, a bandwidth decision and a cost decision at once.
   *Also now a procurement advantage:* because counting runs on our own software over any
   ONVIF/RTSP stream, the April 2026 ban on Chinese-origin cameras costs BCH nothing. A
   vendor-analytics design would have had to be rebuilt.
2. **Every event carries an idempotency key.** Retries and reconnections must never
   double-count. Already implemented and proven.
3. **Every number carries its coverage.** If a camera was down 40 minutes, the day's figure
   says so. Missing is never rendered as zero. Already implemented.
4. **Identity is a property of the subject, not the camera.** A staff match attaches to a
   track; a customer track never gets one. §7.

### The zone model — the piece that unlocks the rest

Everything beyond IN/OUT needs one new concept the current system does not have: a **zone**.
A zone is a named polygon on one camera's frame, belonging to a store, with a type.

```
zones(id, store_id, camera_id, name, type, polygon, active_from, active_to)
   type ∈ entrance_line | till | service_bay | display | aisle | test_ride | staff_station | exterior
```

Zone-scoped events then cover almost every use case in §4:

```
zone_events(id, store_id, zone_id, track_ref, event, ts, business_date,
            dwell_s, confidence, subject_type, staff_id, model_version, quality)
   event   ∈ enter | exit | dwell_tick | proximity | queue_sample
   subject_type ∈ customer_anon | staff_identified
```

Design notes that will save a rewrite:

- **Version the zone, do not edit it.** `active_from`/`active_to` mean a layout change in
  October does not silently corrupt September's comparison. This is the single most common
  mistake in retail analytics.
- **`track_ref` is store-local and short-lived.** It links events within one visit. It is
  never a person identifier and never leaves the edge as anything durable.
- **`model_version` on every row.** When detection improves, you must be able to say whether
  a change in the numbers was the store or the software.

---

## 4. The use cases

Grouped by what they do for the business. **Tier** = build order, defined in §6.
"Needs" names the physical prerequisite, because most of these are blocked by camera
placement rather than by software.

### 4.1 Traffic and conversion — is the funnel working

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| T1 | **Footfall IN/OUT** | How many came in | overhead entrance cam | 1 |
| T2 | **Conversion** | Of those, how many bought | T1 + Zoho | 1 |
| T3 | **Walkouts** | How many left without buying | T1 + T2 | 1 |
| T4 | **Hourly traffic curve** | When the rush actually is, vs when we are staffed | T1 | 1 |
| T5 | **Party estimation** | Family of four = one buying decision, not four | T1 | 2 |
| T6 | **Passer-by capture rate** | Of everyone who walked past, what share came in | **outward-facing camera** | 2 |
| T7 | **Window display A/B test** | Did changing the display change capture rate | T6 | 3 |
| T8 | **Bounce rate** | Entered, under 45 s, left — window shoppers vs intent | T1 + zones | 2 |
| T9 | **Repeat visit rate** | Considering vs passing by, without identifying anyone | anonymous re-ID, ≤60 min edge-local | 3 |

**T6 is the highest-value idea in this document and the cheapest to add.** One camera facing
the street, counting passers-by, converts "we had 90 walk-ins" into "we captured 22 % of the
street". It is the only metric that tells Ibrahim whether to fix the window, the signage, or
the selling. Every other metric in this table assumes the customer already decided to come in.

### 4.2 Layout and merchandising — is the space working

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| L1 | **Zone dwell heat map** | Where people actually stand, per hour | zone cams | 2 |
| L2 | **Dead zone detection** | Which corners nobody enters — and what is stocked there | zone cams | 2 |
| L3 | **Fixture attention** | Which display pulls dwell, and does it convert | zones + Zoho by SKU | 3 |
| L4 | **Path flow** | Where people go first, and what they walk past | multi-zone tracking | 3 |
| L5 | **Congestion / crowd management** | Which zone jams, when, and what to do about it | zone cams | 2 |
| L6 | **Layout change measurement** | Did moving the kids' range actually help | L1 + versioned zones | 3 |
| L7 | **Kids' zone safety watch** | Children unattended near stock or the door | zone cams | 3 |

On **L5, crowd management**, which Ibrahim named directly: congestion is only actionable if
the alert arrives while it is happening. A heat map read next morning is a layout tool, not a
crowd tool. Both are worth building, and they are different products: a **live threshold
alert** ("3+ people waiting at the till for over 4 minutes") and a **historical heat map**.

On **L3**: dwell without conversion is a trap. A fixture with high dwell and no sales is not
a winner, it is confusing. Always pair a dwell metric with the till.

### 4.3 Service and selling behaviour — is the team working

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| S1 | **Unattended walk-in** | Customer present over 90 s, no staff within ~2 m | zones + staff presence | 2 |
| S2 | **Time to first approach** | Seconds from entry to first staff contact | S1 | 2 |
| S3 | **Floor coverage gaps** | Moments when nobody was on the floor at all | staff zones | 2 |
| S4 | **Staff-to-traffic ratio** | Are we staffed to the actual hourly curve | T4 + S3 | 2 |
| S5 | **Till queue length** | When to open a second counter | till zone | 2 |
| S6 | **Test-ride count** | The strongest purchase signal in cycle retail | exterior/test-ride zone | 3 |
| S7 | **Service bay throughput** | Jobs per day, and time per job type | bay zone + job cards | 3 |
| S8 | **Mechanic time-at-station** | Productive time vs job cards completed | staff ID + job cards | 3 |
| S9 | **Idle time analysis** | Hours spent where no work happens | staff ID + zones | 4 |

**S1 is the most actionable number in the entire system.** It converts "we lost sales" into a
specific hour, a specific zone and a specific missed customer. It is also the metric most
likely to be resisted by staff, which is exactly why §7 matters.

### 4.4 Assets, safety and loss

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| A1 | **After-hours motion** | Warehouse and shop-floor intrusion | existing cams | 2 |
| A2 | **Bike leaving without a bill** | Correlate a bike crossing the exit with a till event | entrance + Zoho | 3 |
| A3 | **High-value fixture watch** | Unusual handling near premium stock | zone cams | 4 |
| A4 | **Exit obstruction / safety** | Fire exits blocked, aisles impassable | zone cams | 4 |
| A5 | **Stock-out on display** | An empty hook or rack, detected visually | fixture cams | 4 |
| A6 | **Opening/closing compliance** | Was the store open on time, shutters up | entrance cam | 3 |

**A2 is a genuinely strong idea for a bicycle shop specifically.** A bicycle is large, slow
and leaves through one door. A bike crossing the exit line with no bill in the preceding
minutes is a high-signal, low-false-positive shrinkage alert — far more tractable than
generic shoplifting detection, which needs small-object tracking and does not work well.

### 4.5 The AI layer — what reads all of this

This is what makes it "intelligent" rather than "instrumented". These sit on top of the event
store and the POS join; they need no new cameras.

| # | Use case | What it does | Tier |
|---|---|---|---|
| I1 | **Daily narrative digest** | WhatsApp message in plain language: what changed, why it probably changed, what to do today | 2 |
| I2 | **Anomaly detection** | "Thanisandra footfall is 40 % below its four-week same-day median" — before anyone notices | 2 |
| I3 | **Weekly action list** | Three ranked, specific actions with the evidence attached | 3 |
| I4 | **Root-cause attribution** | Split a sales fall into traffic, capture, conversion and ticket size, and name which moved | 3 |
| I5 | **Demand forecast** | Footfall by hour from history + weather + local events → roster and stock | 4 |
| I6 | **Ask the store** | Natural-language questions over the metrics: "which hour did we lose most walk-ins last month?" | 4 |
| I7 | **Store benchmarking** | Rank 4 stores on the same definitions, find what the best one does differently | 3 |
| I8 | **New-site evidence** | Real footfall and capture data to argue for the store-5 location | 4 |
| I9 | **Campaign attribution** | Did the Instagram push move footfall, or only impressions | 3 |
| I10 | **Layout simulator** | Test a rearrangement against historical path data before moving fixtures | 5 |

**I4 is the one that changes decisions.** Sales fell 12 % — was it fewer people past the door
(marketing), fewer coming in (window), fewer buying (selling), or smaller baskets (pricing)?
Those are four different problems with four different owners. Today they are indistinguishable.

**On I1 and I6, a warning worth heeding:** an LLM must be allowed to *narrate* numbers, never
to *produce* them. Every figure in a digest comes from a SQL query against the metrics layer;
the model writes the sentence around it. The moment a model is asked to estimate a number, the
whole system's credibility is gone, and it will be gone silently.

### 4.6 Interaction quality and customer interest

Two capabilities Ibrahim added on 12 Aug: **how much time a salesperson invested in a client**,
and **what the customer's movement says about their interest**. Both are buildable. One of them
is the best coaching data in the system. The other has a hard ceiling that must be stated before
anyone builds on it.

#### Salesperson interaction — solid, high value

An **interaction session** is created when an identified staff track and an anonymous customer
track stay within ~2 m for longer than a threshold (start at 20 s, calibrate). It ends when they
separate for longer than a re-join window (start at 60 s). It produces a row:

```
interactions(id, store_id, staff_id, customer_track_ref, zone_id,
             started_ts, ended_ts, duration_s, zones_visited, outcome, confidence)
   outcome ∈ bill | no_bill | unknown     -- resolved from the till within the visit window
```

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| S10 | **Time invested per client** | How long this salesperson actually spent with this customer | staff ID + zones | 3 |
| S11 | **Interactions per staff per hour** | Who is engaging customers and who is not | S10 | 3 |
| S12 | **Conversion per interaction** | Of the customers X spoke to, how many bought | S10 + Zoho | 3 |
| S13 | **Sales per selling hour** | Revenue ÷ hours actually spent with customers | S10 + Zoho | 3 |
| S14 | **Interaction depth by outcome** | Do longer conversations sell more, or waste time | S10 + Zoho | 3 |

**S12 and S13 are the honest metrics; S10 alone is the dangerous one.** Measuring "time invested"
by itself rewards the salesperson who stands next to a customer for twenty minutes and sells
nothing. It is a denominator, not a score. The number that matters is *conversion per interaction*
and *sales per selling hour* — the same hours, judged by what came out of them.

S14 is worth building early because it settles an argument with data rather than opinion: for a
bicycle, is the long consultative sale actually more likely to close, or is it a sign of a customer
who was never going to buy? Nobody in the business currently knows.

#### Customer interest — real, but bounded

What movement genuinely reveals, in descending order of reliability:

| Signal | Reliability | What it means |
|---|---|---|
| **Handling** — customer stops, and the bike/product moves | **Highest** | Strong purchase intent. The closest thing to a click-through in physical retail |
| **Test ride taken** | **Highest** | The strongest purchase signal in cycle retail |
| **Repeat approach** — returns to the same fixture 2+ times in one visit | **High** | Considering. Often a price or spec hesitation |
| **Dwell** at a fixture beyond the bounce floor | **Good** | Interest, or confusion. Ambiguous alone — see below |
| **Approach and immediate departure** | **Good** | Rejected on sight. Price tag, colour, or size |
| **Path order** — which category they went to first | **Good** | What brought them in |
| **Body pose / "engagement" scoring** | **Low** | Do not build a metric on it |
| **Gaze direction** at retail distance and ceiling angles | **Low** | Marketing claims exist; accuracy at these mounting heights does not support decisions |
| **Emotion / sentiment from face** | **Not usable** | Excluded in §4.7, and it would require customer face capture, which is excluded anyway |

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| C1 | **Product interest score** | Per fixture: dwell + repeat approach + handling, combined | zone cams | 3 |
| C2 | **Consideration funnel** | passed → paused → engaged → handled → test-rode → bought, per category | zones + Zoho | 3 |
| C3 | **Cross-shopping paths** | Which categories get looked at together — where to place what | multi-zone | 4 |
| C4 | **High interest, no purchase** | The fixtures that attract and fail to close, ranked | C1 + Zoho | 3 |
| C5 | **First-stop analysis** | What customers walk toward before anything else | multi-zone | 3 |
| C6 | **Wait time before service** | How long a customer waited before anyone came | S1/S2 | 2 |
| C7 | **Service return cadence** | When a customer is due back, from the bill, not from a face | Zoho + BCH Service | 3 |

**C4 is the sharpest of these.** A fixture with high handling and low conversion is not a failing
product — it is a pricing, spec or staffing problem at a known spot in the shop, and it is fixable
this week.

**The dwell trap, stated plainly:** high dwell with low conversion is usually *confusion*, not
interest. A customer who cannot find the price, the size or a staff member dwells for a long time
and leaves. Never report a dwell metric without its conversion beside it, or the store will be
re-merchandised toward the most confusing fixture in it.

#### Where customer identity legitimately comes from

Ibrahim wants to know *whom* to sell to. That is a real requirement, and it is answered without
ever identifying a face:

```
anonymous camera track  ──►  interaction  ──►  till  ──►  bill  ──►  phone number  ──►  Zoho / 2XG CRM
        (in-store behaviour)                    ^
                                                └── the identity join happens HERE, at the till,
                                                    with a customer who chose to transact
```

Behaviour is anonymous while the customer is browsing. The moment they buy, they hand over a phone
number at the counter — lawfully, knowingly, and already happening today. That is where behaviour
joins identity. Everything downstream — segmentation, service reminders, repeat-purchase campaigns
— runs off the CRM, not off the cameras.

The practical consequence: **do not build customer re-identification to answer "whom".** The till
already answers it better, and for the people who matter most — the ones who bought.

### 4.7 Age, fit, and the buyer/user split

Ibrahim's question on 12 Aug: can we know the age of people entering, and separate the **buyer**
(the parent, who pays) from the **user** (the child, who rides)? And can a test-ride SOP —
child rides position A to position B — narrow an age bracket over time?

The business question is exactly right. The camera is the wrong instrument for it, and the right
instrument is already in the till.

#### The signal that is already there: wheel size

Children's bicycles are sized by wheel diameter, and that sizing **is** an age-and-height bracket.
It is the industry's own standard, it is on every invoice, and it is more accurate than any
camera-based age estimate will ever be.

| Wheel | Typical rider | What the invoice already tells you |
|---|---|---|
| 12″ / 14″ | ~2–5 yrs | user is a small child, buyer is a parent |
| 16″ | ~4–7 yrs | " |
| 20″ | ~6–10 yrs | " |
| 24″ | ~9–13 yrs | " |
| 26″ / adult frames by size | ~12+ / adult | buyer may be the user |

So: **user age bracket = f(SKU).** No inference, no camera, no privacy exposure, and it works
**retroactively across every invoice BCH has ever raised**. Before a single new camera is
installed, the entire purchase history can be re-read as "who was this bike actually for".

Deriving buyer-vs-user from the basket is equally cheap: a 20″ bike plus an adult helmet on one
bill is a parent buying for a child. That is a rule over Zoho line items, not a vision problem.

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| G1 | **User age bracket from SKU** | Who each bike was really for | Zoho SKU mapping | **1** |
| G2 | **Buyer vs user split** | Which sales are parent-buying-for-child | Zoho basket rules | **1** |
| G3 | **Upgrade-cycle prediction** | Which child has outgrown their bike, and when | G1 + purchase date | **2** |
| G4 | **Fit calibration** | Does observed height match the size actually bought | test-ride SOP + G1 | 4 |
| G5 | **Adult/child footfall split** | Share of visitors who are children, in aggregate | height filtering at the door | 3 |

#### G3 is the one worth building — it is a revenue line, not a report

A child who bought a 16″ bike 24 months ago now needs a 20″. That is not a guess; it is the most
predictable repeat-purchase cycle in the whole catalogue, and it runs entirely off invoice data
already in Zoho. It needs **no cameras and no age inference at all**.

```
bill date + wheel size  →  expected outgrow window  →  WhatsApp to the PARENT's number
                                                        (already collected at the till)
```

This answers "how to keep a customer happy" better than any in-store metric, and it is buildable
in Tier 2 without waiting for a single camera. Calibrate the window from BCH's own repeat-purchase
history rather than a generic chart — the data to do that already exists.

#### The test-ride SOP — keep it, for a different reason

The A → B ride Ibrahim described is worth making a standard procedure, but not as an age sensor.
What it actually produces:

1. **Fit confirmation** — the child handled this size, in front of the parent. That reduces returns
   and complaints more than any analytics.
2. **A strong purchase signal** — test rides are the best predictor of a close in cycle retail (S6).
3. **Over time, a calibration set** — observed height (from the counting camera's height filter)
   against the wheel size actually purchased. That improves the *fitting recommendation* the staff
   give, which is a better outcome than knowing a child's age.

So: run the SOP, log it as an event, and let it improve fitting advice. Do not build an age model
on top of it.

#### What is not being built, and why

**Face-based age estimation is excluded** — on three independent grounds, any one of which is
sufficient:

1. **Accuracy.** Commercial face-age models are typically ±5 years or worse, and are least accurate
   on children — precisely the population in question. A bracket that wide answers nothing that the
   wheel size does not answer exactly.
2. **Law.** See §7.3. Under the DPDP Act 2023 a "child" is anyone **under 18**, and inferring age in
   order to change marketing is the definition of profiling.
3. **It is unnecessary.** The invoice already holds the answer, with more precision, for free, and
   for the whole of history.

**Aggregate adult/child footfall (G5) is acceptable**, and is a different thing entirely: an
anonymous height threshold at the entrance, producing a count, attached to no individual and stored
against no profile. The dedicated counter Hikvision sells does this natively as "height filtering".
It answers "what share of our visitors are children" without observing any particular child.

### 4.8 Purchase intent and decision style

Ibrahim's question: was a purchase **impulsive** or **decisive**? How is the customer actually
deciding? This is buildable from signals already specified in §4.1–4.6, and it is one of the more
commercially useful things in this document — but only if it is modelled honestly.

#### One scale is the wrong shape. Use two.

The instinct is a single axis from impulsive to considered. That fails immediately, because
**"impulsive" and "arrived already decided" both look like short visits**, and they are opposite
customers. One bought on a whim; the other researched online for two weeks and walked in to
collect. Treating them the same would give exactly the wrong marketing conclusion.

What separates them is **comparison behaviour**, which is directly observable:

|  | **Low deliberation** | **High deliberation** |
|---|---|---|
| **Low assistance** | **Impulse** — wandered, then bought. Usually accessories, low ticket, near the till | **Self-researched** — long visit, many fixtures compared, little staff contact. Often loses to online if not helped |
| **High assistance** | **Arrived decided** — went straight to one product, brief confirming conversation with staff, bought | **Consultative** — long visit, several fixtures, test ride, sustained staff interaction. The premium-bike sale |

Deliberation is measured from: dwell before purchase, number of distinct fixtures visited, repeat
approaches to the same fixture, test rides taken, and total visit length.
Assistance is measured from: share of visit time inside an interaction session (§4.6).

`Arrived decided` vs `Impulse` is separated by **path directness** — did they walk to one product,
or wander across many? That single feature carries most of the signal.

| # | Use case | What it answers | Needs | Tier |
|---|---|---|---|---|
| D1 | **Decision style per sale** | Which of the four quadrants this purchase was | zones + interactions + Zoho | 3 |
| D2 | **Style mix by category** | Are helmets impulse and bikes consultative — with numbers | D1 + SKU | 3 |
| D3 | **Style mix by hour and day** | Weekend consultative, weekday impulse? Roster accordingly | D1 | 3 |
| D4 | **Deliberation without assistance** | High-consideration visits nobody helped — the ranked loss list | D1 + S1 | 3 |
| D5 | **Time-to-decide distribution** | How long a bike sale actually takes, by price band | D1 | 3 |
| D6 | **Multi-visit purchases** | Share of sales that took more than one visit | till question, not cameras | 4 |

**D4 is the money.** A visit with high deliberation, high dwell, several fixtures compared — and
no staff interaction — is a customer who was ready to be sold to and was left alone. That list,
ranked by hour and zone, is directly actionable next week.

**D2 changes merchandising and content.** If accessories are 80 % impulse, they belong near the
till at sharp price points and the content should be offers. If premium bikes are 90 %
consultative averaging 25 minutes, the content should be comparison guides and fit advice, and the
store needs somewhere to sit down. Ibrahim asked what content to make; this is the metric that
answers it with evidence rather than instinct.

#### How to build it without fooling yourself

Decision style is an **inference**, not an observation. Three rules keep it honest:

1. **Ship it as rules first, not a model.** Thresholds on dwell, fixture count and interaction
   share, tuned against real visits. A transparent rule that a manager can argue with beats a
   classifier nobody can inspect, and it is a fortnight of work rather than a quarter.
2. **Get ground truth from the till.** For two weeks, staff ask one question at billing: *"Had you
   already decided before coming in today?"* Three buttons — decided / comparing / spur of the
   moment. A few hundred labelled visits is enough to check whether the rules agree with reality,
   and to fix them if they do not. **Do not publish D1 to anyone until this has been done.**
3. **Only classify visits that ended in a bill.** For a non-buyer there is no outcome, so any label
   is unfalsifiable. Non-buyers are covered by D4 and by walkouts, which do not require guessing
   intent.

Store it on the visit, versioned, so a later change to the rules does not silently rewrite history:

```
visit_intent(visit_ref, store_id, business_date, deliberation_score, assistance_score,
             style, confidence, ruleset_version)
   style ∈ impulse | arrived_decided | self_researched | consultative | unclassified
```

`unclassified` must be a real, frequently-used value. A visit with poor coverage, or one that
crossed a camera blind spot, gets no label — never a guessed one.

#### The honest limits

- **Multi-visit journeys are largely invisible.** A bicycle is often bought on the second or third
  visit, and customers stay anonymous between visits by design (§4.7). A "considered" purchase may
  look brief because the deliberation happened last Saturday. D6 handles this through the till
  question, not the cameras.
- **Online research is invisible.** Someone who spent a week on YouTube arrives looking decisive.
  The store sees the last five minutes of a three-week decision.
- **Group dynamics distort duration.** A parent with two restless children makes a fast decision
  because of the children, not because of low deliberation. Expect family visits to skew short.
- **This is a property of a visit, never of a person.** There is no "impulsive customer" record,
  and there will not be one — see §4.7 and §7.3.

### 4.9 Deliberately not doing

| Not doing | Why |
|---|---|
| Customer face recognition or identity | §7, and §4.6 — the till answers "whom" better and lawfully |
| Customer age / gender / emotion inference | Low accuracy, high DPDP exposure, changes no decision BCH makes |
| Continuous video to the cloud | Bandwidth, cost and privacy, for no metric gain |
| Emotion or "attention" scoring | Not reliable enough to act on. Do not sell it internally as if it were |
| Automated disciplinary action | A camera produces evidence for a conversation, never a verdict |
| Generic shoplifting detection | Small-object tracking, high false-positive rate. A2 is the tractable version |
| Building for 300 stores | BCH has 4, going on 7. Building for 300 is how this dies |

### 4.10 The five questions, mapped

Ibrahim's framing on 12 Aug: *"with more reading of data, we get better at what to sell, how to
sell, whom to sell, why to sell, and how to keep a customer happy."* Each of those maps to
specific metrics, and each has an honest limit.

| Question | Answered by | Honest limit |
|---|---|---|
| **What to sell** | C1 interest score · C2 consideration funnel · C4 high-interest-no-purchase · L3 fixture attention · Zoho sales by category | Cameras show interest in **what is already on the floor**. They can never show demand for a product you do not stock. Pair with search/enquiry data and staff-logged requests |
| **How to sell** | S14 interaction depth vs outcome · S2 time to first approach · S12 conversion per interaction · S6 test rides | Tells you what the best sellers *do differently* in measurable terms — approach speed, interaction length, test-ride rate. It cannot tell you what they *said* |
| **Whom to sell** | The till join (§4.6) → Zoho phone number → CRM segments, plus behaviour of the visit that produced the bill | Only reliable for people who **bought**. Non-buyers stay anonymous by design. Aggregate behaviour is available; individuals are not |
| **Why to sell / why not** | I4 root-cause attribution · T6 capture rate · C4 · S1 unattended walk-ins · C6 wait time | Cameras give the *where and when* of a loss with high confidence. The *why* is inference — always present it as a hypothesis to check, never a conclusion |
| **How to keep a customer happy** | C6 wait time · S2 approach speed · L5 congestion · C7 service return cadence · **G3 upgrade-cycle reminder** · T9 repeat visit rate | Satisfaction is being inferred from friction, not measured. A customer can be served fast and still leave unhappy. Combine with actual feedback — reviews, complaints, service follow-up calls |
| **How they decide** | D1–D5 decision style · D4 deliberation-without-assistance · S14 interaction depth vs outcome | An inference validated against a till question, not an observation. Blind to online research and to deliberation that happened on a previous visit |

**The pattern across all five:** cameras are excellent at *what happened, where, and when*, good
at *who did it* on the staff side, and weak at *why*. Build the first two, and use the third as a
prompt for a human to investigate — not as an answer.

### 4.11 What this system will never tell you

Worth writing down so nobody promises it to Ibrahim later:

- **What a customer wanted that you did not stock.** The biggest lost-sales category is invisible
  to cameras. Only a staff-logged enquiry captures it — a 10-second form on the tablet is worth
  more here than another camera.
- **What was said in a conversation.** No audio. Ever. That is a different legal regime.
- **Whether a customer was satisfied.** Only whether they were kept waiting.
- **Why a specific person did not buy.** Aggregate patterns, yes. Individual intent, no.
- **Anything about a customer's identity, income, or demographics.** Excluded by design, §4.7.

---

## 5. Metric definitions

Every metric states its formula, its exclusions and its known failure mode. A definition
nobody can dispute is a definition nobody can audit.

| Metric | Definition | Guardrail / failure mode |
|---|---|---|
| **Footfall** | Confirmed customer track crossings of the entrance line, inward | Excludes staff and re-entry within 30 min. Two people shoulder-to-shoulder read as one — the reason overhead placement matters |
| **Passers-by** | Distinct person tracks crossing the exterior frontage zone | Counts the same pedestrian twice if they walk back. Cap by direction |
| **Capture rate** | Footfall ÷ passers-by | Only meaningful if both cameras were up. Suppress when either coverage < 90 % |
| **Parties** | Estimated groups arriving together | Report people and parties separately, always. Never silently switch the denominator |
| **Conversion** | Eligible bills ÷ parties | Segment by Sale / Service / Accessory. A single blended figure for a cycle store is close to meaningless |
| **Walkouts** | Parties − eligible bills | Inherits every error above it. Publish it last, not first |
| **Dwell** | Seconds between first and last detection within a zone, per visit | Floor at 45 s: below that it is a bounce, reported separately and excluded from the mean |
| **Engager** | Visit with dwell above the per-store threshold | Start at 5 min for a cycle store, calibrate against actual bills |
| **Unattended walk-in** | Customer dwell > 90 s with no staff within ~2 m | Depends on staff presence detection being right; report its own confidence |
| **Time to first approach** | Entry to first staff proximity | Median, not mean. One outlier ruins a mean |
| **Staff active time** | Time in a work zone with corroborating work evidence | Presence alone is not work. §7 |
| **Interaction** | Identified staff within ~2 m of a customer track for ≥20 s, ending after ≥60 s apart | A staff member walking past a customer is not an interaction. Tune both thresholds against observed reality before publishing any figure built on them |
| **Time invested per client** | Sum of interaction durations for one customer visit | **A denominator, never a score.** Long and unsold is worse than short and sold |
| **Conversion per interaction** | Bills ÷ interactions, per staff member | Attribution is ambiguous when two staff serve one customer. Credit the longest interaction, and say so on screen |
| **Sales per selling hour** | Eligible net sales ÷ hours in interactions | The fairest single staff metric. Still not a verdict — §7.2 |
| **Product interest score** | Weighted: handling > repeat approach > dwell, per fixture per period | Composite scores hide their inputs. Always show the three components separately beside it |
| **Handling event** | Product displaced from its resting position while a customer is adjacent | Needs a fixture-level camera view. Low confidence at wide angles — label it |
| **Deliberation score** | Composite of dwell before purchase, distinct fixtures visited, repeat approaches, test rides, visit length | Skews low for family visits, where children compress the decision. Skews low again when research happened online or on a previous visit |
| **Assistance score** | Share of visit duration inside an interaction session | Undercounts when an interaction crosses a camera blind spot. Report alongside coverage |
| **Decision style** | Quadrant of deliberation × assistance, per completed sale | Rule-based and versioned. Only for visits ending in a bill; `unclassified` where coverage is poor. Validate against the till question before publishing |
| **Path directness** | Distinct fixtures visited before purchase ÷ shortest route to the purchased item | The one feature separating "impulse" from "arrived decided". Needs continuous zone coverage |
| **Bay throughput** | Job cards completed per bay per day | Join to BCH Service, not to camera data alone |
| **Data coverage** | Observed analytics minutes ÷ expected open minutes | Missing data is not zero traffic. Already enforced |

---

## 6. Delivery tiers

Sequenced so each tier is independently useful and each proves the assumptions the next one
depends on. **Nothing in Tier 2 starts before Tier 1 passes its accuracy gate**, because every
later metric inherits the counting error.

### Tier 1 — The counter is trustworthy *(in progress)*
Entrance camera resolved · Zoho join · party estimation · WhatsApp digest.
**Exit:** ±5 % vs manual count across a representative validation set; 7-day shadow passed;
Zoho reconciles to a signed sample.

### Tier 2 — The store is visible
Zone model · dwell heat maps · dead zones · congestion alerts · capture rate (T6) ·
unattended walk-ins · till queue · after-hours motion · narrative digest · anomaly alerts.
**Exit:** Ibrahim can name the worst zone and the worst hour of last week without opening a
spreadsheet, and the action he took from it.

Tier 2 also carries two items that need **no cameras at all** and should not wait for them:
**G1/G2** (user age bracket and buyer-vs-user, derived from the wheel size on every invoice
already in Zoho) and **G3** (the kids' upgrade-cycle reminder). G1 can be run over the entire
purchase history the day the Zoho connector lands.

### Tier 3 — The team and the catalogue are visible
Staff productivity (§7 gates all of it) · **interaction sessions S10–S14** · **product interest
C1–C5** · **decision style D1–D5** · adult/child footfall split (G5) · service bay throughput ·
test rides · fixture attention · bike-without-bill · store benchmarking · root-cause attribution.
**Exit:** one store improves a named metric because of something this system said.

Sequencing note within Tier 3: build **S12/S13 (conversion and sales per selling hour) in the same
sprint as S10 (time invested)**. Shipping the duration metric alone, even for a week, sets the
expectation that longer is better — and that expectation is very hard to withdraw once a manager
has seen a leaderboard built on it.

### Tier 4 — The system advises
Demand forecast · rostering suggestions · ask-the-store · idle analysis · stock-out detection.
**Exit:** a forecast beats the manager's own estimate over four consecutive weeks.

### Tier 5 — Scale
Multi-store fleet · new-site evidence · layout simulation · per-store playbook.
**Exit:** store 5 opens without Ibrahim standing in it. *This is the actual goal.*

---

## 7. Staff monitoring — the section to read twice

Ibrahim has asked to enrol staff faces and bodies to measure productivity. This is a
legitimate, lawful business requirement and this document specifies it. It also carries the
highest risk of any capability here, in two separate ways.

### 7.1 The legal position

Earlier BCH documents banned face recognition outright. That ban was written about
**customers** and should not be read across to staff. The correct line is **who**, not
**whether**:

- **Staff may be identified.** They are in a contractual relationship, can be given written
  notice and asked for consent, and BCH already runs face-recognition attendance today — this
  reuses an existing capability rather than introducing a new one.
- **Customers are anonymous, always.** No template, no identity, no demographics. Anonymous
  re-identification is capped at 60 minutes, held on the edge, never uploaded.

Under the DPDP Act 2023, staff processing needs, at minimum:

1. **Written notice** to each employee: what is captured, why, how long it is kept, who sees it.
2. **Consent recorded per employee**, and a stated process if someone declines.
3. **Purpose limitation** — collected for productivity and attendance, not repurposed later.
4. **Retention limits** — face templates while employed plus a defined tail; raw footage ≤ 7
   days; aggregates may persist.
5. **Access control and an audit trail** — who viewed what, when.
6. **A named grievance contact** and a route for an employee to see and dispute their own data.
7. **Signage** at every entrance stating that anonymous counting is in use.

**None of these are optional, and none are the developer's decision.** Tier 3 does not start
until they exist as documents. Get them reviewed by someone qualified in Indian employment and
data law — this document is engineering guidance, not legal advice.

### 7.2 The behavioural risk, which is the bigger one

Presence-based productivity metrics get gamed. Reliably. A mechanic measured on time-at-station
will stand at the station. A salesperson measured on proximity to customers will hover. You
will have optimised the metric and damaged the job.

Design rules that make this survivable:

- **Measure outcomes, corroborate with presence — never presence alone.** Bay throughput is
  job cards completed; time-at-station is context for it, not the number itself.
- **Show every employee their own numbers**, on the same day, in the same form the manager
  sees. A metric someone cannot see is a metric they cannot improve and will resent.
- **Report teams by default, individuals by exception.** Most decisions are rostering
  decisions, and rostering needs the shift, not the person.
- **Never let the system produce a verdict.** It produces evidence for a conversation. Write
  that into the manager's operating procedure, not just into the code.
- **Publish the metric definitions to the staff.** If they can argue with the definition, it
  is a fair definition.

Blunt version: this capability can make BCH measurably better at coaching, or it can cost the
best mechanic in the group. The difference is entirely in how it is introduced, and that part
is Ibrahim's job, not Supreet's.

---

### 7.3 Children — a stricter regime, and it lands on this business

BCH sells to children. That makes §9 of the DPDP Act 2023 a first-class design constraint, not a
footnote. Three provisions matter, and all three are stricter than the rules for adults:

1. **A "child" is anyone under 18 in India.** Not 13, not 16. A 17-year-old buying a road bike is
   legally a child for this purpose.
2. **Verifiable parental consent is required before processing a child's personal data.**
3. **Tracking or behavioural monitoring of children, and targeted advertising directed at children,
   are prohibited** — including profiling on observed or inferred characteristics.

Read that third one against the original proposal: observe a child in the store, infer an age
bracket, and change the marketing message accordingly. That is the prohibited pattern almost
exactly. Which is why §4.7 routes around it rather than through it.

**What stays clearly lawful, and loses nothing:**

| Do | Instead of |
|---|---|
| Derive the user's age bracket from the **wheel size on the invoice** | Inferring a child's age from camera footage |
| Market to the **parent**, who is an adult, gave a phone number at the till, and can consent | Advertising directed at the child |
| Count **adults vs children in aggregate** with an anonymous height threshold | Building a profile of any individual child |
| Log a test ride as a **fitting event on the sale** | Tracking a named child's movement through the store |

The distinction that makes all of it work: **a bicycle size is product data, not personal data.**
Knowing that BCH sold sixty 20″ bikes last quarter tells Ibrahim everything he needs for stock,
content and campaign planning, and observes no child at all.

Two operational consequences for Supreet:

- The customer-anonymity rule in §4.7 is not merely good practice here; for anyone under 18 it is
  the law. There is no "identified customer" mode to build later.
- If a future feature would attach any camera-derived attribute to an individual minor, it stops
  and goes to Ibrahim and a lawyer before it goes into a sprint.

Sources: [DPDP Act 2023 §9 (Indian Kanoon)](https://indiankanoon.org/doc/98869575/) ·
[Section 9 with interpretation](https://www.dpdpa.com/dpdpa2023/chapter-2/section9.html) ·
[CyberPeace on the behavioural-tracking prohibition](https://cyberpeace.org/resources/blogs/prohibition-of-behavioral-tracking-and-targeted-advertising-for-children-under-the-dpdp-act-2023).
Engineering guidance, not legal advice — have it reviewed.

## 8. What this means for what gets built next

The current schema serves IN/OUT only. Three changes make it serve the whole of §4, and they
are much cheaper now than after Tier 1 data exists.

1. **Add the zone model** (§3) — `zones` and `zone_events`, with `active_from`/`active_to`
   versioning. Do this before the second camera is installed.
2. **Generalise the event envelope** — `subject_type`, `staff_id` (nullable), `zone_id`,
   `model_version`, `confidence` on every event. The counting event becomes one event type
   among several instead of the only one.
3. **Separate the metrics layer from the API** — every definition in §5 as one named,
   versioned SQL view. Both the dashboard and the AI layer read the same views, so a number
   cannot differ between the digest and the screen.
4. **Reserve the `interactions` table** (§4.6) now, even empty. It is the join between the staff
   side and the customer side, and retro-fitting it after `zone_events` is in production means
   reprocessing history that no longer exists — the edge does not keep video.

Not yet, and deliberately: no re-identification model, no face pipeline, no forecasting.
Those are Tier 3+ and each needs its own design once the data they learn from exists.

### Hardware implications of §4

Because these decide what Ibrahim buys, and he is buying tomorrow:

| Need | Camera | Why |
|---|---|---|
| Entrance count | 1 overhead, straight down, H.264 | Angled views merge people. The single biggest accuracy factor |
| **Capture rate (T6)** | 1 facing the street | Cheapest camera with the highest analytical return in this document |
| Zone heat maps | 2–4 wide, high, covering the floor | Corners matter; overlapping coverage helps tracking continuity |
| **Staff interaction (S10–S14)** | the same floor cameras | No extra hardware — but coverage must be **continuous**, with overlapping fields of view. An interaction that crosses a blind spot is recorded as two short ones, which understates every selling metric |
| **Product interest / handling (C1)** | 1 per key fixture, closer and lower | Handling detection needs to see the product move. A ceiling camera 4 m away cannot. Start with the 2–3 fixtures that matter commercially, not all of them |
| Till queue | 1 covering the counter approach | Queue is about the approach, not the till itself |
| Service bay | 1 per bay | Throughput and time-per-job |
| After-hours | reuse existing | No new hardware |

**Coverage continuity matters more than camera count.** Four cameras with overlapping views beat
six with gaps between them, because every metric past IN/OUT depends on following one person across
the floor without losing them. When placing cameras tomorrow, walk the customer's likely path and
check that no step of it falls between two views.

**Every one of these needs the recorder problem solved first** — 4 channels, all used. See
[`../pilot/CAMERA_BUYING_GUIDE.md`](../pilot/CAMERA_BUYING_GUIDE.md).

---

## 9. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Cameras go in before the entrance question is settled | **High** | High | The entrance camera is Tier 1's only hardware blocker. Fix it first, whatever else gets installed |
| Counting is wrong and nobody notices | Medium | **Critical** | Manual-count reconciliation; coverage on every metric; both already enforced |
| Zone polygons edited in place, destroying comparability | **High** | High | Versioned zones from day one. §3 |
| Staff monitoring damages morale or triggers a complaint | Medium | **High** | §7 in full, before Tier 3 starts |
| Metrics multiply, decisions do not | **High** | Medium | Every use case names its decision. Cut the ones that cannot |
| The AI layer invents a number | Medium | **Critical** | LLM narrates, SQL computes. Never the other way round |
| Scope runs ahead of proof | **High** | High | Tier gates. Nothing in Tier N+1 starts until Tier N's exit criterion is signed |
| One person holds all the context | Medium | High | This document, plus [`../../SUPREET.md`](../../SUPREET.md) and the audit, exist for that reason |

---

## 10. Open decisions for Ibrahim

Numbered so they can be answered one line at a time.

1. **Entrance** — re-aim D1, add a door camera, or buy a dedicated counter?
2. **Recorder** — bigger NVR, or new cameras direct on the LAN outside the NVR?
3. **Outward camera** — is T6 (capture rate) in scope? *Recommended: yes, Tier 2.*
4. **Pilot store** — which of the 4, and is it the one this NVR is in?
5. **Opening hours and business-day cutoff** — coverage % is blank until these are set.
6. **Zoho** — which product, organisation, store field, and which invoice statuses count?
7. **Staff monitoring** — approved to proceed to §7.1 documentation? Who drafts the notice?
8. **Definitions** — visitor, party, staff crossing, re-entry, delivery, child, eligible bill.
9. **WhatsApp** — which provider and template?
10. **Who owns the daily health check?** A system nobody watches dies quietly.
11. **Staff metrics — team-level or individual-level to start?** *Recommended: team first, individual
    only after the definitions have been shown to staff and argued with.*
12. **Which 2–3 fixtures deserve a close camera** for handling detection (C1)? Commercially most
    important, not most numerous.

---

## 11. How this document relates to the others

| Document | Role |
|---|---|
| **This document** | The programme. Where it is going, in what order, and why |
| [`../pilot/PRD-v1.md`](../pilot/PRD-v1.md) | The pilot contract. Tier 1 only. Still authoritative for what ships first |
| [`../pilot/EXISTING_SYSTEM_AUDIT.md`](../pilot/EXISTING_SYSTEM_AUDIT.md) | Hardware truth. Beats every document including this one on observed state |
| [`../pilot/SPEC_RECONCILIATION.md`](../pilot/SPEC_RECONCILIATION.md) | Precedence between the specs |
| [`../pilot/CAMERA_BUYING_GUIDE.md`](../pilot/CAMERA_BUYING_GUIDE.md) | What to buy and what to ask |
| [`../requirements-v2.md`](../requirements-v2.md) | Deeper metric definitions and the vendor cost analysis |
| [`../../SUPREET.md`](../../SUPREET.md) | Developer onboarding and current state |
| [`../../STORE_VISIT.md`](../../STORE_VISIT.md) | The physical checklist |

**If this document and the audit disagree, the audit is right.** It was read off the device.
