# Evidence log — Kivo Eye vendor call, 31 Jul 2026

Every fact in `PRD.md` and `TRD.md` traces to a row here. Nothing in those documents was
written from memory or from a vendor claim that is not recorded below.

## Source

| | |
|---|---|
| File | `~/Desktop/Screen Recording 2026-07-31 at 2.36.25 PM.mov` (note: the space before `PM` is U+202F, a narrow no-break space — plain `"...2.36.25 PM.mov"` will not resolve) |
| Size | 4,022,786,179 bytes |
| Video | H.264, 2940×1912, 28.56 fps, 26,598 frames |
| Audio | AAC, mono-mixed to 16 kHz PCM for transcription |
| Duration | 929.70 s (15 min 29 s) |
| Wall-clock | Recording starts 2:36 PM IST; Meet clock in-frame confirms 2:37 → 2:48 PM |

## Method

```bash
V=$(find ~/Desktop -maxdepth 1 -name "Screen Recording*.mov" | head -1)
ffprobe -v error -show_format -show_streams "$V"                    # container facts
ffmpeg -i "$V" -vn -ac 1 -ar 16000 -c:a pcm_s16le audio.wav          # audio
ffmpeg -i "$V" -vf "fps=1/10,scale=1400:-1" frames/t%03d.jpg         # 93 whole-screen frames
ffmpeg -ss 280 -to 520 -i "$V" \
       -vf "fps=1/4,crop=2010:1310:80:430" share/s%03d.jpg           # 60 shared-screen crops
ffmpeg -ss 484 -to 545 -i "$V" \
       -vf "fps=1/2,crop=2010:1310:80:430" spykar/p%03d.jpg          # 31 dashboard crops
whisper audio.wav --model small  --language en --output_format srt   # full transcript
whisper segA.wav segB.wav --model medium --language en               # decision-critical segments
```

Crop geometry: the shared screen occupies x 80–2090, y 430–1740 of the 2940×1912 source while
Shailendra is presenting. Read at native resolution — downscaled frames are not legible.

## Timeline

| Wall | Offset | Frame | What is on screen |
|---|---|---|---|
| 2:36 | 0–20 s | t001–t003 | Google Meet lobby, `meet.google.com/dqg-sohj-kdm` |
| 2:37 | 20–100 s | t005–t011 | 3 participants: Shailendra Singh, Anurag Saxena, syed ibrahim |
| 2:38–2:40 | 100–290 s | t013–t029 | Faces only — **the requirements conversation**, no screen share |
| 2:41 | 290–300 s | s003 | Presenter's Google Drive — "Kivo Eyes – Proposals and…" folder |
| 2:41 | 300–330 s | s005–s007 | `w3villa-noida-eye.kivo.ai` Dashboard loading → Camera & Configuration |
| 2:41–2:42 | 330–360 s | s009–s013 | Camera 1 live preview with green ROI polygon; cameras flip Checking → Online |
| 2:42–2:43 | 360–420 s | s015–s021 | Attendance Dashboard with real numbers |
| 2:43 | 420–450 s | s023–s027 | Attendance → Present, person cards, per-person Daily Timeline modal |
| 2:44 | 450–480 s | s029–s035 | More person cards; live toast "Sanjay Joshi Checked In" |
| 2:44 | 480–490 s | s037–s051 | Back to Camera & Configuration; Camera 3 preview |
| 2:44–2:46 | 488–545 s | p007–p031 | **Drive → Client Directory → SPYKAR → the Retail Intelligence dashboard JPEGs** |
| 2:45 | ~545 s | t055 | "You lost your network connection. Trying to reconnect." Share ends |
| 2:46–2:48 | 545–660 s | t057–t063 | Faces; closing — proposal agreed |
| 2:48 → end | 660–930 s | t067–t093 | Meeting over. Ibrahim's own browser: claude.ai magic-link, Zoho POS |

## People

| Name | Role | Source |
|---|---|---|
| syed ibrahim | Buyer, Bharath Cycle Hub | Meet tile; BCH logo avatar |
| Shailendra Singh | Presenter, W3Villa / Kivo | Meet tile "(Presenting)" |
| Anurag Saxena | W3Villa, second attendee | Meet tile |
| Siddharth | Created 4 of 4 cameras | "Created By" column, Camera Config |
| Anuj Gupta | Updated Cameras 3 & 4 | "Updated By" column |

## Product A — Kivo Eye Attendance (live, in production at the vendor's own office)

Tenant `w3villa-noida-eye.kivo.ai`, footer build string **`kivo eye v2.14.6`**.

Navigation, read from the sidebar:
`Dashboard` · `Attendance` ▸ (Present, Activity, Unavailable, Export to Kivo) · `Logs` ▸ ·
`Unmatched Groups` · `People` ▸ · `User Management` · `Recordings` ·
`Settings` ▸ (API Keys, Connect with Kivo, Camera Configuration, System Health Check,
Detection Setting, Face Embedding Config, Late Entry Config, Banner Setting,
Notification Settings) · `Test` · `Logout`

Header controls: `Go Live` toggle · `Search people` · `ATTENDANCE WEBVIEW` button · bell.

**Today's Attendance, 31 Jul 2026** — Present/Total **50/66** · Vendor 0/0 · Visitor 0/0 ·
In premises **21** · Out premises **29** · Late entries **8** · SSD storage **64 %**.
These reconcile: 21 + 29 = 50 present of 66 enrolled.

**Employee Presence Over Time** — Peak 42, Current 21; 6H / 12H / 24H toggle; the curve rises
from 0 at 09:00, plateaus ~40 through 12:00, collapses to ~15 at 13:00, settles ~21.

**Face Recognition Statistics** — Total Recognitions **494**: Known Match **384** (78 %),
Unknown Match **58** (12 %), Possible Match **52** (11 %). 384 + 58 + 52 = 494 ✓.
**22 % of recognitions were not a confident known match.** That is the accuracy signal.

**Present page** — chip "21 Present". Filters: Search by Name · Attendance Type · Select Action
(Check-In) · Premises Status · Late Filter · Attendance Sync · Sort By (Time: Latest to Earliest)
· date. Actions: `Clear All Filters`, `Export ▾`, `Mark Attendance`.
Cards carry photo, name, employee code (`WT/SD/122021/102`, `WT/QA/122024/101`,
`WT/Intern/072026/101`, `WTGD062026101`), `Late Entry` badge, `In Premises` badge, In/Out times,
and a `RECENT ACTIVITY` carousel of cropped face captures tagged IN/OUT with timestamps.
Unpaired events render as a dashed **"Missing Out"** placeholder. Footer: "Showing 1–21 of 21
people, Cards per page 100."

**Person modal** (Pawan Sharma, `WT/SD/122021/102`) — In: 6 · Out: 5 · Presence **2h 51m**;
DAILY TIMELINE 8 AM → 12 AM with legend Present / Away / In / Out / Missing; hovering a marker
pops the face crop + "Check Out 10:38:35 AM"; zoom control at 100 %. Second modal
(Nirbhaya Kumar, `WT/Intern/072026/101`) — In: 3 · Out: 1 · Presence 4h 10m, "3 in / 1 out".

**Live behaviour** — a green toast "Sanjay Joshi Checked In" appeared unprompted at ~470 s.

**Camera & Configuration — "Configured RTSP Cameras"**

| Label | Description | Streams | Role | Camera ID |
|---|---|---|---|---|
| Camera 1 | at reception area near washrooms | 2 Streams | IN Camera | `539fb7a3-4214-4480-8c71-12f607ad5584` |
| Camera 2 | at reception table | 2 Streams | OUT (assigned) | — |
| Camera 3 | at Security Gate | 2 Streams | ACTIVITY Camera | `a456a5bd-950a-47f5-a9a9-148607f21447` |
| Camera 4 | at Back side entry near Pantry Room | 2 Streams | — | — |

Status column cycles `Checking` → `Online`. Below the table: **`ROI Setup & Configuration`** with
three tabs **IN / OUT / ACTIVITY**, an `Assign` button, and a per-role assigned-camera list with a
`Manage ▾` action. Preview modal offers an **FPS selector (20 FPS)**, `REFRESH`, a live frame with
a **green ROI polygon** drawn over the floor, watermarks `w3villa.com` and `kivo.ai`, and
`Delete` / `Close`.

Two observations that belong in the acceptance tests, not in the sales deck:

1. **RTSP URLs render with plaintext admin credentials** in the ROI table
   (`rtsp://admin:<password>@192.168.29.16:554/live/0/MAIN`, and `.15`). Masked with `****` in the
   modal header but not in the table. Vendor's own LAN, vendor's own choice to screen-share it —
   recorded here as a security-hygiene question to put to them, credential deliberately not
   reproduced.
2. **The camera preview burned-in timestamps read `2023-12-05 16:42:07` and `2024-04-07 00:21:07`**
   while the call was 31 Jul 2026. Either the camera RTCs are unsynced or the "live view" is a
   loop. Must be resolved before any count is trusted.
3. Preview took roughly 8 s of "Loading preview…" before rendering a frame.

## Product B — Kivo Eye Retail Intelligence, the "Spykar" dashboard

**Not a live application.** The presenter navigated
`drive.google.com` → *Shared with me* → *Kivo Eyes – Proposals a…* → *Client Directory* → *SPYKAR*
and opened **`WhatsApp Image 2026-07-27 at 15.39.10.jpeg`** (401–511 KB, five images, all dated
Jul 30) in the Google Drive image viewer. No `kivo.ai` URL was loaded. This is a design comp.

Reproduced from `p025` / `p027` at native resolution:

Branding "spykar — Retail Intelligence Dashboard"; persona chip **"IT Head, Spykar India"**;
period **Jul 16 – Jul 22, 2026**; `Compare: Week on Week`; `Filters`;
footer "Last Updated 22 Jul 2026 10:24 AM", "kivo eye — Retail Intelligence for Smarter Decisions",
"All data shown in this dashboard is real-time and subject to system availability",
**"300 Stores • 100 % Coverage"**.

Sidebar: `Overview` · `Stores` · `Footfall Analytics` ▸ · `Conversion Analytics` ▸ ·
`Dwell & Engagers` · `Demographics` · `System & Downtime` · `Reports` ▸ · `Exceptions` ▸ ·
`Alerts` · `Settings`.

KPI strip, all "vs Jul 09 – Jul 15, 2026":

| KPI | Value | Δ |
|---|---|---|
| Total Footfall | 5,48,672 | ▲ 12.6 % |
| Total Bills (Conversions) | 62,842 | ▲ 8.3 % |
| Conversion Rate | 11.46 % | ▼ 3.7 % |
| Avg Dwell Time | 06:42 | ▲ 0:48 |
| Engagers (>10 min) | 1,24,318 | ▲ 10.2 % |
| Engager Conversion | 32.76 % | ▲ 2.1 % |
| System Downtime | 02:18:45 | ▲ 18.4 % |

Widgets:

- **Footfall Trend (National)** — daily line, current week solid vs prior week dotted.
- **Footfall by Time Slot (National)** — hourly bars, `10 AM–11 AM` … `09 PM Close` (12 buckets).
  Peak is the `03–04 PM` bucket at ~68 K.
- **Demographics (National)** — donut over 5,48,672: Men **59.3 %** (3,25,658),
  Women **31.1 %** (1,70,678), Kids **9.6 %** (52,336).
- **Conversion Funnel (National)** — Total Footfall 5,48,672 → Engagers (>10 min) 1,24,318
  (**22.66 %**) → Total Bills (Conversions) 62,842 (**11.46 %**) → Engager Conversion **32.76 %**.
- **Footfall vs Conversion Trend** — bars + conversion-rate line on a second axis.
- **Top / Bottom Stores by Footfall** — Phoenix Marketcity Mumbai 18,432 (+14.2 %) · Select
  Citywalk Delhi 16,987 (+11.3 %) · Forum Mall Bengaluru 15,672 (+9.8 %) · Palladium Mumbai
  14,901 (+8.7 %) · Lulu Mall Kochi 13,256 (+7.6 %).
- **Conversion Rate by Store (Top/Bottom)** — Quest Mall Kolkata 16.82 % · Select CITY Delhi
  15.91 % · Phoenix Mall Pune 15.23 % · VR Chennai 14.87 % · Inorbit Mall Hyderabad 14.10 %.
- **Downtime Overview** — total **02:18:45** split Camera Offline 00:56:12 (40.6 %) ·
  Network Issue 00:38:44 (28.0 %) · System Down 00:27:31 (19.9 %) · Power Issue 00:16:18 (11.5 %).
- **Exceptions (This Week)** — Stores with Lowest Footfall **12** · Highest Footfall **12** ·
  Lowest Conversion Rate **14** · Highest Conversion Rate **14** · High Downtime **9**.

The vendor's pipeline is visible in the same Drive listing — proposals for Mehsana
(CNC machine SOP monitoring), UltraTech (PPE and confined-space), EuroKids, KLA Foods,
PP3Wheels (conveyor hanger wheel counting), Jindal Steels, Vikas Packtech, Agrograde, Tata Steel,
SSWL, Techasso. Kivo is a general vision-AI platform; retail is one vertical among many.

## Transcript

`whisper small`, forced `--language en` over Hindi–English code-switching. Reliable on intent,
unreliable on proper nouns — it renders *attendance* as "tenderness", *Spykar* as "spiker",
*dwell time* as "dull time". Quotes below are the two segments re-run on `whisper medium`
(`segA` = 55–205 s, `segB` = 520–625 s) or, where marked ~, are the `small` output paraphrased.

**Ibrahim's problem, 1:06–2:07**

> "Currently we are only in north Bangalore, so we have to expand to south and central. That is in
> our pipeline. So before moving forward, I want to have a stronger system. That should not happen
> that we have expanded and then we are burning more, or then we take a step back again… I was
> already looking for a tracking facility — how many walk-ins are going, how many walk-ins are
> going back, what is going on at the store. Because after expanding to more than 4 stores it will
> become highly difficult for us to track the conversion, manage. So we need some sort of AI."

**How he found them, 2:01–2:11** — ~"Recently I am using a little more ChatGPT, so I checked which
are the best solutions, I told them this is my problem — it first gave me your company name."

**Vendor's reference client, 2:33–2:54** — ~"We are talking to a client similar to this, it has
about 300 retail stores… Spykar, the jeans brand. The same requirement is there in their stores."

**Deployment models, 2:54–3:48** — ~"There are two ways of deployment. In-prem: the analytics we do
at your shop, you don't need to send it to the cloud. Second is on the cloud — to send it to the
cloud you need to expose the video feed to the cloud, there is packet drop… we don't have software
like the others where you simply do the onboarding, because our expertise is on-prem. We have done
it for manufacturing industries."

**The honest admission, 3:48–4:44** — ~"We can build up a software from scratch… but they have a
custom solution, we can do the same system for you also, a custom solution."
Ibrahim: *"But do you already have this solution, or do you have to do it?"*
Vendor: **"We are developing now. It's not like I don't have something that I can deploy right
away for you. I am very honest."**

**Attendance is not the ask, 6:49–7:24** — Ibrahim: ~"My major requirement will not be this,
because we already have attendance. But you are saying you can do the same thing for the
customer?" Vendor: ~"Your IP camera is installed here — you have to know the number of people who
are coming. **Nobody is required to be registered in the system.** You have to check their footfall."

**Retail capability claim, 7:32–8:10** — ~"I can simply count the number of people. I can count
their dwell time, how much time they have spent. There are 4 cameras in your store — which
customer, because we will track their face, which customer, how much time is spent in which
section. If 100 people are walking in, then how many go to cash counter."

**Commercials, 8:55–9:41** — re-derived, see the note below:

> "The point is that I have to do **custom development** for you. It can be a **one-time cost**
> also, because it is not possible for us to go to SaaS — and if we go to SaaS, then we will be
> charging around **4,000 rupees per camera**, which might not work out for you. So that's the
> thing — if you feel like this is something that can solve your problem, then I can ask my people
> to prepare a proposal for you and share it with you."

> ⚠️ **The billing period is NOT established by the audio.** This passage is quiet and was
> transcribed four ways:
>
> | Run | Output |
> |---|---|
> | `small`, full file | "4000 rupees per camera **per month**" |
> | `medium`, 525–560 s, +6 dB + highpass | "4000 rupees **per camera**" |
> | `medium`, 538–552 s, +10 dB + dynaudnorm | "Rs.4,000 **per camera**" |
> | `medium`, same clip, with a leading prompt containing "per month" | "per camera **per month**" — discarded, the prompt supplied the answer |
>
> Two unbiased `medium` runs agree on **"per camera"** with no period. Only the weaker `small`
> model and the contaminated run produce "per month". **Treat ₹4,000/camera as the figure and the
> period as unknown** — it must be asked, not assumed. The SaaS framing implies recurring, but
> implication is not evidence.

Ibrahim: *"You can send me a proposal. Write what is the requirement from me, and what are you
providing me with. And also write the cost — I have **4 locations**. Tell me the cost of the 4
locations, so we will plan accordingly."*

**Close, 12:30–13:00** — Vendor asks which model Ibrahim wants; Ibrahim: ~"You tell me which is
more effective in terms of functionality and cost." Vendor: ~"I think **cloud one will work better
for you**" — the opposite of his own 3:00 pitch. Ibrahim's last requirement:
**"It should be a reasonable cost. For me, that's the priority."**

Anurag, 13:11 — ~"Is API exposure possible?" Answered ambiguously.

**Aside, 9:50–11:21** — Ibrahim served a walk-in customer mid-call: a ₹13,800 top-end model
negotiated to ₹11,500, "Hero/Hercules is the basic brand, this is the imported German brand."
Incidental, but it is the exact transaction the conversion metric has to capture.

## What was never shown

- Any **live** retail/footfall product. Only the attendance app is real.
- Any store-level Spykar screen — only the National Overview JPEG was opened.
- Any accuracy figure for people-counting, dwell, or demographics.
- Any POS integration. "Total Bills (Conversions)" has no visible source.
- Any price other than the ₹4,000/camera/month SaaS reference.
- Any hardware specification, camera specification, or installation scope.
