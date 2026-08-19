# Market scan — what the camera-analytics companies actually built

**Date** 1 Aug 2026 · **Purpose** Ibrahim asked: *research the companies already in this segment,
find out what exactly they built in the software, so we can replicate it.*
This is that teardown — features first, marketing last — with a verdict per item on whether BCH
should copy it, and in what order.

Companion docs: [`vendor-kivo-2026-07-31.md`](vendor-kivo-2026-07-31.md) (the Kivo demo),
[`requirements-v2.md`](requirements-v2.md), [`pilot/PRD.md`](pilot/PRD.md).

> **Caveat, stated up front.** Everything below is from vendor websites and comparison articles.
> Vendor accuracy claims are marketing until measured on your own door — every one of these
> companies claims 95–99.8 % and none of them publish the test conditions. Treat the **feature
> lists** as reliable (they are describing shipped software) and the **numbers** as claims.

---

## 1. The headline

There is nothing exotic in this market. Every serious platform is the same four layers:

```
existing IP cameras (RTSP/ONVIF)
        ↓
edge box: detect → track → line-cross → zone dwell        ← commodity, solved
        ↓
anonymous count events pushed to cloud                     ← trivial
        ↓
metrics + dashboard + alerts + POS join                    ← where the actual product is
```

BCH's pilot (`agent/counter.py` + this Next.js app) **already implements layers 1–3**. What the
market has and BCH does not is layer 4 — and layer 4 is ordinary application code, not computer
vision. That is the single most useful finding in this document.

The second finding: **the segment leaders make their money on sensors and per-store SaaS.** Their
software is replicable. Their hardware moat (Xovis stereo, V-Count Nano, RetailNext Aurora,
FootfallCam Pro2) is not worth replicating for 4 stores, and BCH does not need it — the Indian
players prove existing CCTV is enough.

---

## 2. India — the directly comparable set

These matter most: same cameras, same budgets, same DPDP Act, same customers.

### Staqu — JARVIS ★ the closest competitor to what BCH wants

The one Ibrahim nearly found himself. On the Kivo call he asked *"is the name of your product
Jarvis?"* and Shailendra answered *"No, it is not Jarvis, Jarvis is different, we are Kivo."*
**JARVIS is Staqu's product**, and unlike Kivo's retail offering it is shipped and deployed.

Software, as described by them:

| Feature | Detail |
|---|---|
| Unique visitor counting | Distinguishes a new entry from the **same customer returning**, and **filters out staff** |
| Zone dwell | Per-section engagement time |
| Heatmaps | Daily / weekly / monthly movement |
| Demographics | Anonymised, aggregated age + gender |
| Queue monitoring | Wait time by time-of-day, plus **queue abandonment** ("gives up and walks out") |
| Conversion | Computed automatically **by hour, by staff shift, by day of week** |
| POS comparison | Positioned for **loss prevention** — bills vs observed transactions |
| Multi-store | One dashboard, live view of every store at once |
| Alerts | Queue-length threshold, unusual zone footfall, **staff-to-visitor ratio deviation** |
| Deployment | Connects to existing CCTV, no hardware replacement |

Claimed >99 % unique-visitor accuracy. Retail customers named: Metro Brands, Manyavar, Skechers,
Kama Ayurveda, Biba, Rare Rabbit, Titan Eye Plus, Mokobara, Blackberrys, Orra, Libas, Siyarams.
Reported ARR ₹25 M (2022) → ₹400 M (2025).

**Steal:** conversion sliced *by staff shift* — that is the metric that makes footfall
actionable rather than interesting. Also queue abandonment, and staff-to-visitor ratio alerts.
**Skip:** demographics (BCH's own pilot spec rules it out on DPDP grounds — correctly).

### Agrex AI — the best-documented "run on your existing CCTV" playbook

| Feature | Detail |
|---|---|
| Journey tracking | Anonymous path entry → exit, sequential pattern analysis |
| Zone analytics | Dwell by zone / hour / day-of-week; **conversion rate by display**; hot/cold zones; dead-end path detection |
| Queue | Real-time depth + checkout wait; **WhatsApp alert to the floor manager the moment the queue crosses the SLA threshold** |
| Staff | Staff presence in high-dwell zones **correlated with conversion outcomes**; shift-level deployment recommendations |
| POS | API, CSV/JSON file drop, or direct DB; SAP Retail and Oracle MICROS named |
| Hardware | Hikvision, Dahua, CP Plus, Axis via RTSP/ONVIF; analogue DVR bridged with a cheap encoder; **zero new cameras** |
| Processing | Edge AI on-site, **no raw video to cloud**, anonymised by default, DPDP-aligned, metadata-only sync |
| Rollout | Store 1 live in under 10 days; stores 2–5 in 3–5 days each |

**Steal:** the WhatsApp-alert-on-threshold pattern (BCH is a WhatsApp business — this is the right
delivery channel, and it is already ANL-004's shape); the "conversion by display" idea applied to
bike sections; and their rollout cadence as a realistic benchmark for stores 2–4.

### Wobot.ai — adjacent, not a competitor

New Delhi, founded 2017. SaaS on existing CCTV, but the product is **process compliance** —
100+ predefined AI checklists (was the floor mopped, is the uniform worn, is the SOP followed) —
with playback, mobile access and remote alerts. Strong in QSR/food service.

**Verdict:** not footfall analytics. Worth remembering only if BCH later wants service-bay SOP
checks. Not a reference for this build.

### Kivo / W3Villa — evaluated 31 Jul 2026

Attendance product real (v2.14.6); **retail product not built** — the Spykar dashboard was a JPEG
and they said so on the record. Full teardown in
[`vendor-kivo-2026-07-31.md`](vendor-kivo-2026-07-31.md). Their **design** is the best single
reference for what a BCH overview screen should contain; their product is not buyable today.

---

## 3. Global — the feature canon worth mining

### RetailNext

Modules: **Traffic Analytics**, **Insights** (shopper journey + conversion), **Asset Protection**,
plus **Pulse AI** — a conversational layer that answers questions in natural language instead of
making you build a report. Proprietary **Aurora** sensor, "detects ten times per second",
**95 % accuracy guarantee with explicit single-day and three-day variance thresholds** and a
five-tier accuracy framework. Role-based dashboards, mobile app, brand-partner portal, heatmaps,
zone engagement, staffing optimisation, campaign-to-store-visit attribution, POS integration.

**Steal:** two things, and they are the most valuable ideas in this whole document.
1. **A published accuracy guarantee with variance thresholds.** They contractualise what "accurate"
   means. BCH's pilot already sets ≥ 90 % vs manual audit — turn that into a permanent, measured,
   displayed number rather than a one-off pilot gate.
2. **Natural-language querying.** Ibrahim is voice-first. "Which store lost the most walk-ins last
   week?" typed or spoken into a box beats any dashboard he has to navigate. BCH already runs
   Claude/Gemini across its estate — this is cheap here and expensive for everyone else.

### Sensormatic / ShopperTrak

Camera-based, up to 98 % claimed, conversion analytics bundled with EAS anti-theft and loss
prevention. Enterprise sales motion (Johnson Controls master agreements).
**Steal:** nothing specific. **Note:** the loss-prevention bundle is why big chains buy — BCH's
equivalent lever is the warehouse-theft gap already listed as P1 in [`pilot/PRD.md`](pilot/PRD.md).

### Xovis

"People flow" rather than people counting. PF-Series stereo sensor covering up to 8× the area of
the older PC-Series. KPIs: footfall, **conversion per customer and per square metre**, zone dwell,
occupancy, space utilisation. Detects **individual vs group flow**, view direction, apparent age.
Configurable counting lines and zones. **REST API plus data push** on the sensor itself, explicitly
so integrators can build their own analytics on top.

**Steal:** *conversion per square metre* — a genuinely good metric for a bike shop deciding how
much floor to give kids' bikes vs accessories. And **group flow detection**, which is the
parties-vs-people problem BCH's own risk register already flags as Risk #5.

### V-Count

Nano AI sensor: 3D active stereo vision, AI-on-chip, works at 0 Lux, installs in under 5 minutes
over USB-C, claimed 99 %+. **Processing entirely on-device; no video recorded or transmitted; only
anonymised count, direction and timestamp leave the sensor.** Cloud platform **BoostBI**: heatmaps,
demographics, queue, storefront conversion, mobile app, historical trends.

Published formulas worth adopting verbatim:
- **Conversion Rate = (Transactions ÷ Total Foot Traffic) × 100**, with an industry benchmark of
  **20–40 %** and top performers above 40 %.
- **Storefront conversion / capture rate** = entrants ÷ passers-by.

**Steal:** the privacy architecture as a *sentence you can say to a customer* — "the camera
counts, it does not record you." BCH's design already does this; say it out loud on the signage.
Also the 20–40 % benchmark, which gives Ibrahim a yardstick he currently has none of.

### FootfallCam — the most complete feature list in the market

Worth reading as a specification of the mature end state:

- **Counting:** Visitor Count In/Out **excluding staff**, Outside Traffic, Revisit Frequency,
  Visit Duration
- **Engagement:** Dwell Time, Area Counting, Customer Engagement, Path Tracking, Product Engagement
- **Staff:** Staff Count, **Staff Exclusion**, footfall-to-staff ratio, customer–staff
  **interaction frequency and duration**
- **Queue:** Queue Length, Average Queue Waiting Duration, Average Serving Duration,
  **Number of Checkouts Required**
- **Visualisation:** Heatmap, Customer Flow Maps, **Sankey diagram** of the journey, Zone Analytics
- **Comparative:** cross-store engagement comparison, **product placement simulation**, shopper-type
  profiling
- **Platform:** V9, real-time occupancy, occupancy-limit display, POS extraction from ePoS merged
  for conversion / turn-in rate, **AI Annotation Workspace** for locally retraining the model on
  your own footage
- **Interop:** ingests from Brickstream, Irisys, Xovis, V-Count — they treat other vendors'
  counters as data sources
- Hardware: Pro1/Pro2/Extend/ProWave sensors, Pro3 AI Box, Centroid-32/64 and Centroid-DVR16/NVR32
  smart NVRs. Claims up to 99.5 %, 25-year lifespan

**Steal:** *customer–staff interaction frequency and duration.* Combined with dwell, that is the
"unattended walk-in" metric in [`requirements-v2.md`](requirements-v2.md) §6.5 — and FootfallCam
shipping it confirms it is buildable, not a fantasy. Also the **AI Annotation Workspace** idea:
save the frames the counter got wrong and retrain on your own door. That is how you get from 90 %
to 97 % without buying a stereo sensor.

### The rest, briefly

| Vendor | Tech | Claim | Relevance to BCH |
|---|---|---|---|
| **Density** | Overhead depth sensor + radar, "no cameras, ever", sub-1 s latency | — | Workplace utilisation, priced per floor/room. Not retail. Ignore |
| **Milesight** | 16 SKUs: ToF, AI vision, radar, PIR, beam; sensor-recommender tool | 99.8 % (VS125/133/135), 95 % (VS121) | Hardware fallback if the CCTV route fails accuracy |
| **DILAX** | Stereo, ceilings to 20 m, ePrivacyseal certified | 98 % | Acquired by PFM Nov 2025. Ignore |
| **Ariadne** | Hybrid: phone-signal (Wi-Fi APs) + ToF depth, camera-free | 99 % optimal / 95 % typical | **EaseLink reads Aruba/Cisco/Sophos/Ruckus/TP-Link APs** — a zero-camera counting fallback |
| **Crowd Connected** | BLE/UWB, wayfinding | — | Events. Ignore |

---

## 4. The canon — what every serious platform ships

Distilled. If BCH builds these, BCH has the product:

**Tier 1 — table stakes (nobody ships without them)**
1. In/out counting on a line, **staff excluded**
2. Conversion = transactions ÷ traffic, joined to POS
3. Dwell time, overall and per zone
4. Multi-store dashboard with store-vs-store comparison
5. Health/uptime monitoring with alerts
6. Hourly and day-of-week breakdowns

**Tier 2 — what separates good from basic**
7. Unique visitors (new vs returning), de-duplicated re-entry
8. Zone heatmaps and journey/path analysis
9. Queue length, wait time and **abandonment**
10. Conversion sliced **by hour and by staff shift**
11. Threshold alerts pushed to a phone
12. Capture rate (passers-by → entrants)

**Tier 3 — the differentiators**
13. Customer–staff interaction frequency and duration → **unattended walk-ins**
14. Conversion per square metre / per display
15. Group vs individual flow (**parties, not people**)
16. Natural-language querying
17. Local retraining on your own misses
18. Published accuracy guarantee with variance thresholds

BCH today has **part of #1** — a line counter with no staff exclusion — and a stub of #2.
That is an honest statement of where the pilot stands.

---

## 5. What BCH should replicate, in order

Mapped against what is already in this repo and the open tickets.

| # | Build | Why this order | Status |
|---|---|---|---|
| 1 | **Persist the data** | Nothing below is measurable while counts live in memory | **ANL-001**, open |
| 2 | **Run the agent, prove ≥ 90 % vs manual count** | Every other number is a multiple of this one | **ANL-002**, open |
| 3 | **Staff exclusion** | Universal in the market — Staqu, FootfallCam and V-Count all ship it. Without it every metric is inflated by staff walking the floor | **not ticketed** → ANL-006 |
| 4 | **Multi-store correctness** | The current dashboard ignores `store_id` and hardcodes `store-1`. Store 2 would silently corrupt store 1 | **not ticketed** → ANL-006 |
| 5 | **POS join → conversion** | The metric Ibrahim actually asked for. Benchmark against V-Count's 20–40 % | **ANL-003**, open |
| 6 | **Parties vs people** | Own risk register Risk #5. Xovis ships group flow; the pilot planned a guard-refiner week to measure the ratio | partly planned |
| 7 | **Health alerts to WhatsApp** | Agrex's SLA-alert pattern; pilot's own non-negotiable #1 | **ANL-004**, open |
| 8 | **Hourly + day-of-week + shift slicing** | Staqu's most valuable slice — turns a number into an action | **ANL-005** (vague) |
| 9 | **Zone dwell** | Needs a second camera; do after 1–8 hold | later |
| 10 | **Unattended walk-ins** | The differentiator. FootfallCam proves it ships | later |
| 11 | **Natural-language query** | Cheap for BCH, expensive for them | later |

**Do not build:** demographics (DPDP risk, ruled out in the pilot PRD), facial recognition (same),
proprietary sensors, or a 300-store fleet layer. BCH has 4 stores going on 7.

---

## 6. What this means commercially

The Kivo call put a SaaS reference of **~₹4,000 per camera** on the table (period unconfirmed —
see [`requirements-v2.md`](requirements-v2.md) §11). This scan says that price buys software BCH
can largely build, on cameras BCH already owns, using a pipeline BCH has already written.

The honest counter-argument, because it is real: these vendors also sell **installation, tuning,
uptime and someone to call**. Staqu's Metro Brands deployment is not impressive because of the
model — it is impressive because it stays up across hundreds of stores. BCH taking the build route
takes on that burden with one developer. That trade is Ibrahim's to make; the pilot's own
non-negotiable — *"a named owner checks the health dashboard daily"* — is the cheapest insurance
against it, and it is free.

---

## Sources

- [Staqu — Footfall Analytics for Retail Stores (JARVIS)](https://www.staqu.com/blog-footfall-analytics-retail/)
- [Staqu — JARVIS AI Video Analytics platform](https://www.staqu.com/blog-jarvis-ai-video-analytics-platform/)
- [Staqu — Best Video Analytics Software for Shopper Behaviour 2026](https://www.staqu.com/blog-best-video-analytics-software-retail-customer-analytics/)
- [Agrex AI — Retail Footfall Analytics](https://www.agrexai.com/retail-footfall-analytics/)
- [Agrex AI — AI Video Analytics for Retail Stores](https://www.agrexai.com/ai-video-analytics-retail-stores/)
- [Wobot.ai — SaaS launch announcement](https://www.prnewswire.com/in/news-releases/wobot-ai-the-ai-powered-video-analytics-platform-announces-the-launch-of-a-new-saas-based-and-simplified-version-of-its-product-899460543.html)
- [RetailNext — AI Retail Analytics Platform](https://retailnext.net/)
- [Ariadne — Best people counting systems 2026: 10 platforms compared](https://www.ariadne.inc/resources/blogs/best-people-counting-systems-2026/)
- [Xovis — Retail customer counting](https://www.xovis.com/solutions/retail)
- [Xovis — Full-featuring APIs](https://www.xovis.com/insights/full-featuring-apis)
- [V-Count — Retail People Counting & Foot Traffic Analytics 2026 Guide](https://v-count.com/retail-people-counting-foot-traffic-analytics-2026-guide/)
- [V-Count — How to Measure and Improve Retail Conversion Rate](https://v-count.com/how-to-measure-and-improve-retail-conversion-rate/)
- [FootfallCam — In-Store Analytics](https://www.footfallcam.com/Industries/RetailInStoreAnalytics)
- [MRI Software — What is capture rate](https://www.mrisoftware.com/blog/capture-rate-what-is-it/)
- [RetailNext — Retailers shifting focus to Shopper Yield](https://retailnext.net/en/blog/press-coverage/retailers-shifting-focus-to-shopper-yield/)
- [Ultralytics — Object counting guide (open-source line/region counting)](https://docs.ultralytics.com/guides/object-counting)
