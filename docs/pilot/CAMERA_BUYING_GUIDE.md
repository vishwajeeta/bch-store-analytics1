# Camera buying guide — what to ask the market, and what actually decides accuracy

> ## ⚠️ CORRECTION — 12 Aug 2026, from the market
>
> **New Hikvision and Dahua cameras can no longer be bought in India.** A dealer told Ibrahim
> this; it checks out. Since **1 April 2026**, only cameras meeting MeitY's Essential
> Requirements (ER-01) with valid BIS/STQC certification may be sold here, and certification is
> being denied to products using Chinese-origin chipsets. Reported penalties for selling
> non-compliant stock run to 10× the product value and up to two years' imprisonment.
>
> **What this changes:**
>
> - **§3 Option C below — the dedicated Hikvision DS-2CD6825G0 counter — is no longer
>   purchasable in India.** Everything written about it stands as engineering fact and is now
>   commercially moot. Do not order it.
> - **`PRD-v1` Q-09 is closed by regulation**, not by a decision. Same for conflict C3 in
>   [`SPEC_RECONCILIATION.md`](SPEC_RECONCILIATION.md) — both candidate model numbers are dead.
> - **The existing installation is unaffected.** Already-installed cameras carry no penalty and
>   need no certification or replacement. The `DS-7104NI-Q1/M` and its four cameras stay exactly
>   as they are.
> - **This is a net positive for BCH.** The counting is done by our own software over any
>   ONVIF/RTSP stream, so there was never a dependency on one vendor's onboard analytics. What
>   dies is the fallback we were not going to buy first anyway.
>
> Certified model counts as of early 2026: **Prama 58 · CP PLUS 45 · Sparsh 43 · Matrix 36 ·
> Honeywell 9 · Vicon 3 · Equus 2.** CP PLUS holds ER IoTSCS STQC certification across its
> IPC/PTZ range and its cameras expose ONVIF and RTSP — which is all our agent needs.
>
> **Certification is per model, not per brand.** CP PLUS having 45 certified models does not
> make the box in your hand one of them. §4a is the check.
>
> Sources: [MediaNama](https://www.medianama.com/2026/04/223-india-bans-chinese-cctv-makers-april-2026/) ·
> [STQC rules explainer](https://cctvhelpdesk.net/chinese-cctv-ban-india-2026-stqc-rules/) ·
> [CP PLUS STQC certification](https://cpplusworld.com/news/211) ·
> [certified model list by brand](https://fgtechstore.com/blog/bis-stqc-certified-cctv-camera/) ·
> [CP Plus RTSP URLs, 65 models](https://www.ispyconnect.com/camera/cp-plus)

Written 12 Aug 2026, before any quotes exist. Two sources only: what the store's own
recorder reports ([`EXISTING_SYSTEM_AUDIT.md`](EXISTING_SYSTEM_AUDIT.md)) and manufacturer
datasheets read today. Nothing here is from memory. **No model is recommended for purchase
until a distributor confirms the current regional revision, price and warranty** — that is
`PRD-v1` Q-09 and it is still open.

## 1. The constraint nobody has mentioned yet

**The recorder is full.**

| Fact | Source |
|---|---|
| Model `DS-7104NI-Q1/M` — `7104` = **4 channels** | the device's own Basic Information page |
| D1, D2, D3, D4 all added, all online | Camera ▸ Camera page |
| Incoming bandwidth up to **40 Mbps**; the device showed **30 Mbps free** | [Hikvision datasheet](https://www.hikvision.com/content/dam/hikvision/pl/firmware/Datasheet-of-DS-7104NI-Q1_M_Value-7-Series-NVR_V4.73.200_20230404-1_PL.pdf); free figure from the Camera page |
| 1 SATA bay, 3726 GB, **0 MB free**, overwrite on | Record ▸ Storage |

So **camera number five cannot go on this recorder.** Whatever you buy, one of these must happen:

| Option | What it costs | When it makes sense |
|---|---|---|
| **A. Replace the NVR** with an 8- or 16-channel unit | new NVR + reinstall; the existing 4 cameras move across | You are adding several cameras and want everything recorded in one place |
| **B. New camera runs independently** — straight onto the LAN, not through the NVR | nothing extra; the BCH agent pulls RTSP directly from the camera's own IP | You are adding **one** camera for counting and do not need it in the CCTV recording |
| **C. Dedicated counter, no NVR at all** | the counter does its own counting and reports over ISAPI | You skip computer vision entirely for the entrance |

For the pilot, **B is the cheapest correct answer** — the analytics camera does not need to be
recorded, it needs to be *counted*. Do not let a dealer talk you into a new NVR before you
have decided how many cameras you are actually adding.

Also note: the existing four cameras sit on the main LAN (`192.168.68.2`–`.5`, gateway
`.1`), not on an NVR-internal PoE subnet. So they are powered from a switch or injectors
today. Any new camera needs a **PoE port or an injector** at its location — budget for it.

## 2. What actually decides counting accuracy

In order. The first two matter more than the camera brand.

1. **Mounting position.** Overhead, looking straight down at the threshold, beats any
   angled camera at any resolution. An oblique view makes two people side-by-side merge
   into one — the single largest error source in a doorway.
2. **Ceiling height vs doorway width.** A wide door under a low ceiling cannot be covered
   by one lens. Measure both before shopping.
3. **Lighting.** A door with bright daylight behind it silhouettes people. Check the
   entrance at 11 am and at 6 pm.
4. **Codec and bitrate.** Whatever you buy must give a plain **H.264** stream. The current
   recorder runs H.265 with **H.265+ enabled** at 2048 Kbps against its own 3840–6400
   recommendation — under-bitrate H.265 smears exactly the moving edges a detector needs.
5. Resolution. Last. 1080p is already more than enough for one doorway.

## 3. The two real choices

### Option B — an ordinary IP camera over the door, counted by our software

What we already built. The agent runs on the store PC and does detection, tracking and
line-crossing.

Ask the dealer for, and hold them to:

- **True overhead / ceiling mount**, lens pointing straight down
- **H.264 supported** (not H.265-only)
- **RTSP with its own username and password**, ONVIF a plus
- **PoE (802.3af)** so one cable does power and data
- **2.8 mm or wider** lens for a low ceiling; wider covers more floor per metre of height
- Rough budget: this is the low-cost path, and the software is already written and tested

Accuracy expectation: our own gate is ≥90 % on the prototype, ±5 % for the pilot. Achievable
with a good overhead view. Not achievable with an oblique one.

### Option C — a dedicated dual-lens people counter

Purpose-built. It counts onboard and reports numbers, so no computer vision needed on our
side — we already built the `HIKVISION_ISAPI` adapter slot for exactly this.

Verified specifications for the family named in `PRD-v1` §20:

| Spec | Value | Source |
|---|---|---|
| Model family | `DS-2CD6825G0/C-IS` (indoor) · `DS-2CD6825G0/C-IVS` (outdoor); a `(B)` revision exists | [Hikvision Global](https://www.hikvision.com/en/products/IP-Products/Network-Cameras/Special-Series/ds-2cd6825g0-c-i-v--s-/), [Visiotech `(2mm)(B)`](https://www.visiotechsecurity.com/en/products/ip-cctv-1/counting-and-capacity-control-422/people-counting-cameras-424/ds-2cd6825g0_c-is(2mm)(b)-detail) |
| How it counts | dual lens, binocular **stereo vision**, 3D head detection and tracking | [Hikvision](https://www.hikvision.com/en/products/IP-Products/Network-Cameras/Special-Series/ds-2cd6825g0-c-i-v--s-/) |
| Claimed accuracy | **98 %** (vendor's figure, not ours) | [Dipol](https://www.dipolnet.com/ceiling_ip_camera_hikvision_ds-2cd6825g0-c-is_with_counting_function_K01764.htm) |
| Lens / sensor | **2 mm fixed** ×2, 2 MP, 1920×1080 @ 25 fps | [Dipol](https://www.dipolnet.com/ceiling_ip_camera_hikvision_ds-2cd6825g0-c-is_with_counting_function_K01764.htm) |
| Mounting | **2–6 m**, lenses **90° straight down** to the floor; counting width varies with height | [manufacturer install notes](https://www.manualslib.com/manual/1898260/Hikvision-Ds-2cd6825g0.html) |
| Power | **PoE 802.3af**, max 8.3 W (or 12 VDC, 8 W) | [Dipol](https://www.dipolnet.com/ceiling_ip_camera_hikvision_ds-2cd6825g0-c-is_with_counting_function_K01764.htm) |
| Integration | ONVIF (S, G), **ISAPI**, SDK, Ehome; counts entering/leaving onboard with daily/weekly/monthly statistics | [Dipol](https://www.dipolnet.com/ceiling_ip_camera_hikvision_ds-2cd6825g0-c-is_with_counting_function_K01764.htm) |

The 98 % is the vendor's number under their conditions. Our acceptance gate stays ±5 %
measured against a manual count in *your* doorway, whatever the box claims.

`PRD.md` (superseded) named `iDS-2CD6810F/C` instead. That model number is **unverified** —
do not order against it. See [`SPEC_RECONCILIATION.md`](SPEC_RECONCILIATION.md) C3.

## 4a-0. IP or "HD"? — IP, and it is not a close call

Dealers often offer an analog **HD** camera (HDCVI / HDTVI / AHD, over coax to a **DVR**) as the
cheaper option. Per camera it is cheaper. For this project it does not work, for four reasons in
descending order of finality:

1. **The existing recorder physically cannot accept one.** `DS-7104NI-Q1/M` is an **N**VR — network
   only. An analog camera would require buying a separate DVR on top of everything else.
2. **There is no per-camera stream to read.** The agent pulls **RTSP over the network** from each
   camera. Analog cameras have no IP address and no stream; frames exist only after the DVR
   digitises them. Every camera then hangs off one box, and the flexible per-camera analytics
   profile in §5 of the audit stops being available.
3. **PoE is one cable.** IP camera = a single Ethernet run carrying video and power. Analog =
   coax **plus** a separate power cable and adapter at every position.
4. **Growth.** Adding an IP camera means plugging into a spare PoE port. Adding an analog camera
   means running new coax back to the DVR, and the DVR has a fixed channel count.

The honest counter-argument: analog cameras cost roughly ₹1,200–2,000 against ₹2,750–2,900 for
these IP models, and coax tolerates long runs without a switch. But once a DVR, power supplies and
coax are added, the total is comparable — and the architecture is wrong for everything in
[`../vision/PRD-STORE-INTELLIGENCE.md`](../vision/PRD-STORE-INTELLIGENCE.md).

**If a dealer pushes HD, it is a price conversation, not a technical recommendation.** Buy IP.

### How to tell them apart on the box, in two seconds

This came up immediately in the market — a `CP-URC-DC51PL3C-L-V2` was offered as an upgrade
because it is **5 MP for about ₹1,575**, against 2 MP for ₹2,750. It is an **analog HDCVI**
camera: HDCVI/HDTVI/AHD/CVBS over coax, no IP address, no RTSP, no ONVIF. **Unusable here**, and
the existing NVR cannot even accept it.

| Check | IP — buy this | Analog HD — do not |
|---|---|---|
| Model prefix | **`CP-UNC-`** | `CP-URC-`, `CP-USC-`, `CP-GPC-` |
| Label wording | "**Network** Camera" | "Camera" / "HD Camera" |
| On the spec line | PoE, ONVIF, RTSP, IP67 | "hybrid", HDCVI, coax, "illumax" |
| Recorder it needs | NVR (network) | **DVR (coax)** — a second box BCH does not own |

**The megapixel trap:** 5 MP analog looks like more camera than 2 MP IP, and costs less. For
counting people it is worth nothing. Resolution is the *last* factor in §2 — an overhead 2 MP
camera on a network beats a 5 MP one at the wrong angle with no stream to read. Do not trade the
architecture for a bigger number on the box.

## 4a-VERIFIED. The CP PLUS models quoted in the market, 12 Aug 2026

Model numbers came back from the shop and both check out against manufacturer and retailer
datasheets. **Technically approved for this project.**

| | `CP-UNC-TA21L3C-Q` (bullet) | `CP-UNC-DA21L3C-Q` (dome) |
|---|---|---|
| Sensor / res | 1/2.8″ CMOS, **1920×1080 @ 25/30 fps** | same |
| Lens | **3.6 mm fixed — 2.8 mm available as an option** | same |
| Codecs | **H.264**, H.264H, H.264B, H.265, MJPEG, Instastream | same |
| Streams | **Triple stream** | same |
| Network | **ONVIF Profile S/G/T**, RTSP, HTTPS, IPv6 | same |
| Power | **PoE**, 1.6 W idle / 4.2 W max | same |
| Build | IP67, 30 m IR, **built-in mic** | IP67, 30 m IR, built-in mic |
| Certification | STQC approved per retailers | STQC approved per retailers |
| Maker | Aditya Infotech Ltd, **made in India** | same |
| MRP on box | ₹6,500 | — |
| Typical online street price | **₹2,900** | **₹2,750** |

**Why this passes:** H.264 available (not H.265-only), ONVIF/RTSP for the adapter, PoE for one-cable
install, and **triple stream** — meaning a dedicated H.264 analytics stream can be configured
without touching the recording stream. That is exactly the profile §5 of the audit says we need.

### Three things to act on

1. **Ask for the 2.8 mm variant for every indoor camera.** 3.6 mm gives roughly 85–90° horizontal;
   2.8 mm gives roughly 100–110°. At Indian shop ceiling heights that difference decides whether
   floor coverage overlaps or leaves gaps — and every zone, heat-map and interaction metric depends
   on following one person across the floor without losing them. Keep **3.6 mm for the outward-facing
   street camera**, where narrower and longer reach is an advantage.
2. **The ₹6,500 on the box is MRP.** The same models list online at **₹2,750–2,900**. Negotiate
   against that, and buy on the invoice price, not the sticker.
3. **Disable the built-in microphone.** Both models have one. The programme PRD says no audio, ever
   — recording conversations is a materially heavier legal regime in India than video, and nothing
   in §4 of that document needs sound. Turn it off in camera config and confirm it is off.

### BIS on the label is not the STQC certificate

The box shows `IS 13252(Part 1)/IEC 60950-1` and `R-66000299`. That is the **BIS electrical-safety**
registration under the Compulsory Registration Scheme. It is **not** the MeitY ER-01 / STQC
cybersecurity certification that the April 2026 rules require. Retailer listings describe these
models as STQC approved, which is consistent — but the two marks are different things, and only one
of them is the compliance answer. **Get the STQC/ER certificate number written on the invoice.**

### Mapping to the shopping list

| Purpose | Model | Lens |
|---|---|---|
| Entrance, overhead straight down | `CP-UNC-DA21L3C-Q` dome | **2.8 mm** |
| Capture rate, facing the street | `CP-UNC-TA21L3C-Q` bullet | 3.6 mm (IP67 matters here) |
| Floor zones / heat maps ×2–4 | `CP-UNC-DA21L3C-Q` dome | **2.8 mm** |
| Till queue | dome | 2.8 mm |
| Service bay | dome or bullet | 2.8 mm |
| Fixture handling ×2–3 | dome, mounted closer and lower | 3.6 mm is fine at short range |

**Also buy a PoE switch.** The existing 4-channel recorder is full, so these cameras go straight onto
the LAN, and they are PoE-powered. An 8-port PoE switch covers this phase with room to grow. Budget
it now — it is the thing most often forgotten until the day of installation.

## 4a. At the counter — the six things to get before paying

Written 12 Aug 2026 after photographs of CP PLUS retail boxes came back from the market with
**no model number visible on any of them**. Generic "NETWORK CAMERA" packaging, every feature
bullet marked with an asterisk and the footnote *"Supports on specific model — for details
contact CP PLUS support."* Nothing on that box can be verified or specified.

| # | Get this | Why it matters |
|---|---|---|
| 1 | **The exact model number**, written on the invoice | Without it nothing here can be checked. The features on the box are per-model claims, not promises about the unit in the bag |
| 2 | **The STQC / ER-01 certificate number for that model** | Certification is per model. A brand-level claim is not a compliance answer. Ask to see it |
| 3 | **ONVIF and RTSP confirmed**, with the RTSP path | This is the whole integration. No RTSP, no counting |
| 4 | **H.264 available**, not H.265-only | See the warning below — this already cost us once |
| 5 | **PoE (802.3af)**, and whether an injector is included | Existing cameras are LAN-powered; new ones need a port or an injector |
| 6 | **Lens focal length and resolution** | 2.8 mm or wider for a low ceiling. 1080p is enough |

Also **scan the QR code on the box** — CP PLUS prints it for genuineness verification. Do it at
the counter, not at home.

### The one trap to avoid, learned the hard way

The CP PLUS boxes advertise **"AI Instastream to reduce bandwidth/storage cost."** That is a
smart-codec feature in the same family as Hikvision's H.265+ — and H.265+ is exactly what makes
the existing recorder's streams risky to decode ([`EXISTING_SYSTEM_AUDIT.md`](EXISTING_SYSTEM_AUDIT.md) §5).

Ask directly: **"Can this camera give a plain H.264 sub-stream with the smart codec turned off?"**
If the dealer cannot answer, that is the question for CP PLUS support before buying several.
Preflight check 7 is the test that will catch it either way, but catching it before payment is
cheaper than after.

### What to buy, given all of the above

The counting runs on our software, so no onboard people-counting feature is needed. Requirements
are ordinary and cheap:

| Purpose | Form | Key specs |
|---|---|---|
| Entrance count | dome/turret, ceiling, straight down | 2.8 mm or wider, PoE, ONVIF, H.264 |
| **Capture rate** (people passing outside) | bullet, weatherproof | H.264, PoE, IP66 |
| Floor zones / heat maps | domes, high, **overlapping views** | wide lens; continuity beats count |
| Till queue | dome covering the approach | ordinary |
| Service bay | dome per bay | ordinary |
| Fixture handling (2–3 only) | dome/turret, closer and lower | must see the product move |

## 4b. Full bill of materials — 16-camera build

Scoped 12 Aug 2026 when Ibrahim moved from "one entrance camera" to a full 16-channel build.
**Cameras are roughly half the spend.** Everything below is needed for the system to work.

### The thing to decide before ordering anything

**Not every camera needs computer vision, and one PC cannot do sixteen.**

YOLO person-detection with tracking needs roughly 10 fps per stream to track reliably. A normal
desktop CPU manages **2–4 streams** at that rate. Sixteen would need a GPU and would still be
wasteful, because most cameras are there to *record*, which is the NVR's job and needs no CV.

| Role | Cameras | Needs CV? |
|---|---|---|
| Entrance counting | 1 | **yes** |
| Outward / capture rate | 1 | **yes** |
| Floor zones, heat maps | 3–4 | yes, Tier 2 |
| Till queue, service bay | 2 | yes, Tier 2–3 |
| General security coverage | remainder | **no — recording only** |

So the edge PC is sized for **2 streams now, 6–8 later** — not sixteen. That decision alone is the
difference between a ₹30,000 mini PC and a ₹1,00,000+ GPU workstation.

### A. Recorder

| Item | Qty | Notes |
|---|---|---|
| 16-ch NVR, STQC certified | 1 | `CP-UNR-4K4162-V4` (no PoE) or `CP-UNR-4K4162-P16V4` (16 PoE ports built in). Both 4K, 2 SATA bays, 160 Mbps incoming |

**Which variant matters more than it looks.** An NVR with built-in PoE usually puts its cameras on
its own isolated internal subnet, where the edge agent **cannot reach them directly** — every
analytics stream would then have to be pulled through the NVR, making it a bottleneck and a single
point of failure for the analytics as well as the recording.

**Recommended: the non-PoE NVR plus a separate PoE switch.** Cameras sit on the store LAN,
directly addressable, exactly as the four existing cameras are today (`192.168.68.2`–`.5`). The
agent takes a dedicated H.264 sub-stream per camera without touching the recorder. Slightly more
cabling, considerably more freedom.

### B. Storage

16 × 2 MP at roughly 2 Mbps continuous ≈ **345 GB/day** ≈ **10.4 TB for 30 days**. Smart codec and
motion-based recording reduce that, often by half.

| Item | Qty | Notes |
|---|---|---|
| Surveillance-grade HDD, 8 TB | 2 | WD Purple or Seagate SkyHawk. **Not** desktop drives — these run 24×7 with constant writes |

Two 8 TB drives give roughly 30–45 days at these settings. For reference the current recorder has
one 3.7 TB disk, **already full and overwriting**, for only four cameras.

### C. Network

| Item | Qty | Notes |
|---|---|---|
| PoE switch, 16–24 port | 1 | Budget ≥ 130 W. Sixteen of these cameras draw ~67 W max total, so headroom is comfortable |
| Cat6 cable, 305 m box | 1–2 | Depends on run lengths. Measure before buying |
| RJ45 connectors + crimping tool | — | Buy spares; field terminations fail |
| Junction / mounting box per camera | 16 | Usually sold alongside the cameras |

### D. Compute

| Item | Qty | Notes |
|---|---|---|
| Edge PC | 1 | **Phase 1:** modern i5/Ryzen 5 mini PC, 16 GB RAM, 512 GB SSD — handles 2–4 CV streams. **Phase 2:** add an NVIDIA GPU when going past ~4 streams |

Must run 24×7, sleep disabled, auto-login enabled. See [`../../STORE_VISIT.md`](../../STORE_VISIT.md) §4.

### E. Power — do not skip this

| Item | Qty | Notes |
|---|---|---|
| UPS, ≥ 1 kVA | 1 | Must carry NVR + PoE switch + edge PC |

Every power cut without a UPS is a hole in the data, and coverage % will show it honestly as
missing. In Bangalore that is not a rare event.

### F. What about the four existing Hikvision cameras?

They remain perfectly legal and functional — only *new* Hikvision purchases are blocked. Two routes:

1. **Add them to the new NVR over ONVIF.** Usually works across brands, but is not guaranteed —
   **test one before assuming all four**.
2. **Leave the old 4-channel NVR running alongside.** Zero risk, no migration, costs nothing. The
   agent reads cameras over the LAN regardless of which recorder owns them.

Route 2 is the safer default. Consolidate later if it proves worthwhile.

## 4c. Two sites — buy one now, defer the other

Confirmed 12 Aug 2026: the 16 cameras go to **one store, fully covered**, and "centre" is a
**second BCH store** currently on an 8-channel setup.

### Store A — the pilot. Buy the whole §4b list now.

Full coverage in one store is the right call. Every use case in
[`../vision/PRD-STORE-INTELLIGENCE.md`](../vision/PRD-STORE-INTELLIGENCE.md) — heat maps,
interaction sessions, decision style — depends on **continuous overlapping coverage**. Split
across two stores, neither would have enough overlap to make any of it reliable, and the project
would have spent twice to prove nothing.

### Store B ("centre") — do not buy for it yet

**First, a five-second check that decides everything.** Look at the cable at any camera there:

| Cable | What it is | Consequence |
|---|---|---|
| **Round coax with a BNC twist connector** | analog on a **DVR** | those 8 cameras **cannot be reused** on an NVR. Upgrading means replacing all 8 with IP cameras plus an NVR |
| **Flat Ethernet with an RJ45 clip** | already IP | the cameras stay; only the recorder changes |

The phrase "upgrade to NVR" suggests the first case. If so, the cost is 8 new cameras, not just a
recorder — worth knowing before committing.

**The recommendation is to leave store B alone until store A passes its accuracy gate.** The risk
register in the programme PRD names this exactly: *scope runs ahead of proof*. Nothing has yet
counted a single real customer. Store A's Tier 1 exit criterion is ±5 % against a manual count;
until that is signed, a second site multiplies cost and operational load without adding evidence.

The exception is operational rather than analytical: if store B's recorder is failing or its
retention is inadequate **for security reasons**, replace it on that basis. That is a CCTV
decision and does not need this project's approval — just do not buy analytics hardware for it yet.

### When store B does come, what it needs

Multi-store is already built and tested in the software: every event is scoped by `store_id`, and
a device key can only write to its own store. Adding a site is configuration, not development.

Per additional site: its own NVR, PoE switch, UPS, **its own edge PC** (the agent runs in the
store, so it cannot be shared across locations), and its own `STORE_KEYS` entry.

## 4. Take these photographs in the market

For each camera you are considering:

1. The **full model number** on the box — the whole string including the suffix and any
   `(B)`/`(C)`/`(D)` revision letter. `DS-2CD1343G2-I` and `DS-2CD1343G2-LIU` are different cameras.
2. The **spec label** on the back of the box.
3. The **price**, and whether it includes GST.
4. Whether the box says **PoE**.
5. The **lens focal length** (e.g. 2.8 mm / 4 mm) and whether it is fixed or varifocal.
6. Ask and note: *"Is there an India warranty, and who honours it?"*

Send those and I will check each one against its manufacturer datasheet and tell you which
fits your doorway measurements.

## 5. Questions to ask every dealer

1. Is this the **current** revision for India, or old stock? Which revision letter?
2. Does it output **H.264**, or H.265 only?
3. Does it stream **RTSP** with its own credentials, and is ONVIF supported?
4. For a counter: what is the **counting width at my ceiling height** — with the table, not a number from memory?
5. Warranty period, and where is service done?
6. Price with and without installation.

## 6. What I would not do yet

- **Do not buy a new NVR** until the number of new cameras is fixed. It may be unnecessary.
- **Do not buy the ₹45k counter first.** The audit shows the cheap paths have not been tried:
  no camera has ever been aimed at the door, and no H.264 analytics profile has been created.
  Prove the software fails on a proper overhead view before spending that.
- **Do not buy on resolution.** 4 MP over an oblique doorway counts worse than 2 MP straight down.

Sources: [Hikvision DS-2CD6825G0/C-I(V)(S)](https://www.hikvision.com/en/products/IP-Products/Network-Cameras/Special-Series/ds-2cd6825g0-c-i-v--s-/) ·
[Hikvision DS-7104NI-Q1/M datasheet](https://www.hikvision.com/content/dam/hikvision/pl/firmware/Datasheet-of-DS-7104NI-Q1_M_Value-7-Series-NVR_V4.73.200_20230404-1_PL.pdf) ·
[Dipol product page](https://www.dipolnet.com/ceiling_ip_camera_hikvision_ds-2cd6825g0-c-is_with_counting_function_K01764.htm) ·
[Visiotech (B) revision](https://www.visiotechsecurity.com/en/products/ip-cctv-1/counting-and-capacity-control-422/people-counting-cameras-424/ds-2cd6825g0_c-is(2mm)(b)-detail) ·
[Install manual](https://www.manualslib.com/manual/1898260/Hikvision-Ds-2cd6825g0.html)
