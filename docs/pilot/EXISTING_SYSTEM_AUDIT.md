# Existing-System Audit — BCH Store Analytics pilot site

**Status:** verified from primary evidence · **Date of evidence:** 11 Aug 2026, 20:26–20:43 IST
**Evidence:** 43 photographs of the NVR local UI on the store TV + 15 Hik-Connect Android screenshots
(`~/Downloads/camera details photos/`, `IMG_1449`–`IMG_1491`, `WhatsApp Image 2026-08-11 at 8.35.31–36 PM`).
**Method:** every line below was read off a screen in those images. Nothing here is from memory, a vendor
datasheet, or a handover document. Where a value could not be read with certainty it is marked *unverified*.

This document supersedes the "observed state" tables in the PRD and Roadmap where the two disagree.

## 0. Redaction policy

Deliberately **not** recorded here, per PRD §13 and Roadmap §10: NVR MAC address, full device serial number,
Hik-Connect verification code, Hik-Connect account phone number, Hik-Connect device alias, any password.
They were read during the audit and are held outside version control.

Private RFC1918 LAN addresses **are** recorded — they are required to build the edge agent, they are not
credentials, and the NAT evidence in §3 shows nothing is reachable from the internet. This repository must
stay private.

## 1. Recorder

| Item | Verified value | Source |
|---|---|---|
| Model | `DS-7104NI-Q1/M` | app Basic Information; app Settings header |
| Firmware | `V4.76.105 build 240820` ("You're up to date") | app Settings |
| Device name (NVR UI) | `Network Video Recorder` | System ▸ General ▸ More Settings |
| Device No. | `255` | same |
| Channels | 4, all added, all online, all protocol `HIKVISION` | Camera ▸ Camera |
| Lock screen | 5 minutes | System ▸ General ▸ More Settings |
| Local output | VGA/HDMI, `1920*1080/60Hz`, live view `2 * 2`, audio on, volume 5 | System ▸ General; Live View |
| Users | **exactly one: `admin`, level Admin, "Strong Password"** | System ▸ User |

**Consequence:** there is no least-privilege account. PRD `CAM-002` requires one before the edge agent
connects. Creating it is a prerequisite, not a nice-to-have.

## 2. Time — the P0 defect, quantified

| Item | Verified value |
|---|---|
| Time Zone | `(GMT+08:00) Beijing, Urumqi...` |
| System Date / Time on screen | `08-11-2026` / `22:57:09` |
| Wall-clock when photographed | ~20:26 IST, 11 Aug 2026 (file mtime) |
| Date format | `MM-DD-YYYY`; camera OSD time format 24-hour |
| DST | disabled (would be Apr 1st Sun 02:00 → Oct last Sun 02:00, bias 60 min) |
| NTP | server `time1.google.com`, interval `60` min, port `123` — **fields greyed, toggle reads off** |
| Hik-Connect "Platform Time Sync" | **ON** |

Derived: 20:26 IST + 2:30 = 22:56. The recorder clock matches GMT+08 to within about a minute of real time.
So the clock is not drifting — it is **correctly synchronised to the wrong zone, and it is exactly +2:30
ahead of India**. Every timestamp on every recording and every event is 2 h 30 m ahead of the Zoho sale it
would be joined to.

⚠️ **Platform Time Sync is ON while local NTP is off.** Setting the timezone to Asia/Kolkata may be
re-overwritten by the Hik-Connect platform. Change the zone, then re-check the clock after 24 h before
trusting any timestamp. This risk is not in the PRD.

## 3. Network

| Item | Verified value |
|---|---|
| NIC | 10M/100M self-adaptive |
| DHCP (IPv4) | **enabled** |
| NVR address | `192.168.68.105` / `255.255.255.0`, gateway `192.168.68.1` |
| MTU | 1480 |
| DNS | auto-obtain on; preferred `49.205.72.130`, alternate `183.82.243.66` |
| Service ports | Server `8000`, HTTP `80`, RTSP `554`, HTTPS `443` |
| Alarm host | not set (IP blank, port 0); multicast blank |
| DDNS | **disabled** (type DynDNS, status "DNS not configured"); app also reports `Configure DDNS — Not Set` |
| NAT | enabled, mapping **Manual**; every row external IP `0.0.0.0`, **UPnP status `Inactive`** for 80 / 554 / 8000 / 443 / 9010 / 9020 |
| Log server | upload interval 1 h, server IP blank (not in use) |
| Email / SMTP | **not configured** — server, sender, receiver all blank; port 25; server auth off |
| Link type (app) | Wired Connection |

**Consequence:** nothing is published to the internet today — good, and PRD §13 says keep it that way.
DHCP is on, so `192.168.68.105` can move. A router reservation for the NVR, the four cameras and the edge
computer is required before the agent is installed (PRD risk row "changing DHCP addresses").

## 4. Cameras

| Ch | LAN address | Name on device | Status | Protocol | Security |
|---|---|---|---|---|---|
| D1 | `192.168.68.5` | `Camera 01` | online | HIKVISION | Strong Password |
| D2 | `192.168.68.2` | `Camera 01` | online | HIKVISION | Strong Password |
| D3 | `192.168.68.4` | `Camera 01` | online | HIKVISION | Strong Password |
| D4 | `192.168.68.3` | `Camera 01` | online | HIKVISION | Strong Password |

All four are named `Camera 01` — the name carries no information. Free bandwidth shown: 30 Mbps.
**Individual camera model numbers are still unknown**; the NVR pages photographed do not expose them and
the physical labels were not photographed. Q-01/Q-02 remain open.

### 4.1 What each channel actually sees — from the live 4-up view

Read from the Hik-Connect live grid (`WhatsApp Image ... 8.35.33 PM`), 20:33 IST, D1 streaming 174.51 kB/s:

| Ch | View |
|---|---|
| D1 | Showroom floor: bicycles on racks left and right, wide polished floor down the middle. Strong fisheye/wide barrel distortion. |
| D2 | Office / desk area: white desks, chairs, stock shelving, a roller shutter at the right edge. |
| D3 | Billing / work desks: three staff at laptops, bicycles racked behind. |
| D4 | Service workshop: mechanic working on a bike, tyres and parts on shelves. |

> **⚠️ Finding that changes the plan: none of the four channels shows a customer doorway threshold.**
> D1 is the only plausible candidate and even D1 does not frame a door — it looks along the showroom floor.
> Both the PRD (§3, Q-01 "which D1–D4 channel is the entrance") and the Roadmap (§1 "identify the one camera
> that clearly sees customers cross the entrance threshold") assume an entrance channel exists and only its
> identity is unknown. On this evidence that assumption does not hold.
>
> This also contradicts `docs/pilot/PRD.md` §8, which recorded "existing door cam can be re-angled top-down
> (owner confirmed)". There is no door cam in these four views to re-angle.
>
> Three live options, in cost order: (a) re-aim D1 at the entrance, accepting loss of its current showroom
> coverage; (b) add one cheap IP camera over the door on the existing NVR/LAN; (c) go straight to a dedicated
> overhead counter. This must be settled on site before any accuracy work — see §8.

### 4.2 Per-channel settings verified on D1

| Item | D1 value |
|---|---|
| OSD | display name / date / week all on; `MM-DD-YYYY`; 24-hour; non-transparent, not flashing |
| Privacy mask | disabled |
| Motion detection | **enabled**, sensitivity 60, detection target **Human ✓ and Vehicle ✓**, armed 24×7 all week |
| Video tampering | disabled (sensitivity 1) |
| Video loss | (page present, D1 selected) |
| Alarm input / output | no entries configured |
| Exception | Event Hint on, type HDD Full, no linkage action ticked |

## 5. Streams — the numbers that decide CV feasibility

| | Main stream (Continuous) | Main stream (Event) | Sub-stream |
|---|---|---|---|
| Type | Video & Audio | Video & Audio | Video & Audio |
| Resolution | `1920*1080` | `1920*1080` | `640*360` |
| Bitrate type | Variable | Variable | Variable |
| Quality | Medium | Medium | Medium |
| Frame rate | Full Frame | Full Frame | Full Frame |
| Max bitrate | **2048 Kbps** | 2048 Kbps | **512 Kbps** |
| Device's own recommendation | **3840–6400 Kbps** | 3840–6400 Kbps | **872–1453 Kbps** |
| Encoding | H.265 | H.265 | H.265 |
| H.265+ | **enabled** | — | — |

Two hard consequences the PRD understates:

1. **Both streams run below the recorder's own recommended bitrate** — main at 2048 against a 3840–6400
   recommendation (≈2–3× under), sub at 512 against 872–1453. Under-bitrate H.265 smears exactly the moving
   edges a person detector needs. This is a stronger argument for a dedicated analytics profile than "H.265
   decoding may be awkward".
2. **H.265+ is on.** It is a Hikvision variant with long GOPs and static-region skipping. It is the least
   friendly thing to feed OpenCV/ffmpeg and is the first setting to change when building the analytics
   stream — not H.265 in general.

The pilot needs a third profile: H.264, ~720p–1080p, 10–15 fps, fixed bitrate, on the entrance channel only,
without touching the continuous recording profile.

## 6. Recording and storage

| Item | Verified value |
|---|---|
| Record schedule (D1) | **Continuous, 24×7, all seven days**, enabled |
| Disk | 1 × local, status `R/W`, capacity `3726.03 GB` |
| Free space | **`0 MB` — Free/Total space: `0MB/3726.03GB`** |
| Storage mode | **Quota**; D1 used record capacity `922.00 GB`; **Record Capacity (GB) = `0`** |
| Quota warning on screen | "In quota mode, the videos of channel shares no quota will be overlapped. You need to alloc…" |
| Free quota space | 3726 GB; used picture space 0 B |
| Advanced | Overwrite **on**, Save Camera VCA Data **on**, Alarm Storage **on** |
| Playback | calendar 2026 Aug, day 11 selected, channels D1–D4 |
| App event history | "Event messages can only be kept for 7 days" |

Two pre-existing CCTV problems, outside our scope but worth Ibrahim knowing:

- The disk reports **0 MB free** with overwrite on — the array is full and recycling. Retention depth is
  whatever 3.7 TB buys at these bitrates, not a chosen number.
- **Quota mode with `Record Capacity = 0`** allocated is a misconfiguration; the device itself warns that a
  channel with no quota gets overlapped. D1 has 922 GB used against a 0 GB allocation.

Nothing in the BCH pilot needs to touch either. Do not "fix" them while installing the agent.

## 7. Remote access / Hik-Connect

| Item | Verified value |
|---|---|
| Platform | Hik-Connect, **enabled**, Connection Status **Online**, Bind Status **Yes** |
| Server | `litedev.ind.hik-connect.com` (India region) |
| Stream encryption | on · Sub-stream self-adaptive: on · Platform time sync: on |
| App-side | "Image and Video Encryption" on; 4 cameras in total; Save Device Parameters on |
| App notifications | receive events **and** push notifications; notification schedule disabled; link alarm output 0 |
| Authorization Service | Service Provider **Unselected** — no installer/vendor holds a grant (Live View / Configuration / Playback offered, lifetime validity) |
| Cloud storage | offered in app, not in use |
| App traffic used | Wi-Fi 9.86 GB this month, cellular 2.76 GB this month |
| Hardware decoding preferred (app) | off |
| Intelligent Detection / Intelligent Search | present in app UI (device-side capability, not configured) |

Good news for §13 of the PRD: **no third-party service provider is authorised on this device.**

## 8. Smart events — settled, do not revisit

Event ▸ Perimeter Protection, on **all four** sub-tabs — Line Crossing, Intrusion, Region Entrance,
Region Exiting — the camera selector reads **"No available channel for c…"** and every control is empty.

The recorder cannot produce line-crossing counts on any channel with the cameras currently attached.
The Roadmap's conclusion is confirmed by direct observation: footfall must come from BCH computer vision on
a video stream, or from a dedicated counting sensor with its own API. There is no third path. Motion
detection with a Human/Vehicle filter (§4.2) is an alarm feature and is not a counter.

## 9. Security actions arising

| # | Finding | Action | Priority |
|---|---|---|---|
| S1 | The Hik-Connect verification code was legible on screen in the photographs and is a short, guessable, human-chosen string. It is also the stream-encryption key. | **Rotate it.** Do not reuse anything resembling the business name. | P0 |
| S2 | Single `admin` account is the only credential; the agent would otherwise run as full admin | Create a least-privilege analytics user before agent install (`CAM-002`) | P0 |
| S3 | The photo set contains MAC, serial, verification code, account phone number and device alias | Keep the folder off tickets, off Tickrt, out of this repo, out of any shared doc | P0 |
| S4 | DHCP on for NVR and all four cameras | Router reservations for NVR, D1–D4, edge computer | P0 |
| S5 | Nothing port-forwarded, DDNS off, UPnP inactive, no service-provider authorisation | **Keep it this way.** Agent is outbound HTTPS only | standing |

## 10. What is still unknown after this audit

Answered by this audit: which recorder, which firmware, which addresses, which streams, which time, which
storage, whether NVR counting is possible, whether anything is exposed.

Still open — all require someone standing in the store:

1. Which physical opening do customers actually use, and can any existing camera see it? (§4.1)
2. Exact model number on each of the four camera bodies.
3. Mounting height, angle and doorway width at the chosen opening.
4. Lighting at that opening across the day; whether the entrance is backlit at any hour.
5. Which computer will run the edge agent 24×7, and its CPU/RAM/OS.
6. Store opening hours and the business-day cutoff.
7. Zoho: which product, which organisation, which store field, which invoice statuses count.
8. WhatsApp provider and approved template.

Items 1–4 block accuracy work. Items 5–8 do not block platform development — see the build plan.
