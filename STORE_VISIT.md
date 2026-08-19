# Store visit — tomorrow morning

One page. Do it in order. Anything that needs a decision is marked **DECIDE**.
Target: 45 minutes, and you leave with the counter running.

Nothing here changes CCTV recording. Steps 1–3 are read-only.

---

## Before you leave the house

- [ ] Know the **NVR `admin` password**. Not in any screenshot — every password field
      in the 58 photos is masked. Without it, nothing below works.
- [ ] Carry the store PC's login, or make sure you can sign into it.
- [ ] The API key (also in `agent/.env.example` instructions, ask if lost):
      `bch_1NimIaZCMfe4UNwJvgzFRxzNRYjhcExi`

---

## 1. Find the entrance — 10 min, camera in hand

This is the real blocker and only you can settle it. None of D1–D4 currently frames a doorway.

- [ ] Stand at the customer entrance. Look up. Is there **any** camera that sees people
      cross the threshold?
- [ ] Open Hik-Connect, view all four, and note what each one covers **now**:
      D1 `192.168.68.5` · D2 `192.168.68.2` · D3 `192.168.68.4` · D4 `192.168.68.3`
- [ ] Photograph: the doorway from inside, the doorway from outside, the ceiling above it,
      and the model label on the body of each camera.
- [ ] Measure and write down: **doorway width**, **ceiling height at the door**,
      and whether the door is backlit at any time of day.

**DECIDE** — one of:
- (a) re-aim D1 at the door (free, loses showroom coverage)
- (b) add one camera over the door (see the buying guide)
- (c) buy a dedicated overhead counter

Do not buy anything today. Photograph first, decide after — see
[`docs/pilot/CAMERA_BUYING_GUIDE.md`](docs/pilot/CAMERA_BUYING_GUIDE.md).

---

## 2. Create a least-privilege NVR user — 5 min

Running the agent as `admin` is the one thing the spec forbids. Today the recorder has
**exactly one account**.

On the NVR (TV + mouse): **System ▸ User ▸ Add**

- [ ] Username: `bchanalytics`
- [ ] Role: **Operator** (not Admin)
- [ ] Permission: allow **Remote: Live View / playback** only. No configuration rights.
- [ ] Strong password. Write it down; you will type it into `.env` in step 4.

---

## 3. Fix the clock — 5 min

Right now every recording is stamped **2 hours 30 minutes ahead of India**. Any join
between a camera event and a Zoho sale is wrong until this is fixed.

On the NVR: **System ▸ General ▸ Basic Settings**

- [ ] Photograph the page *before* changing anything (rollback).
- [ ] Time Zone: `(GMT+05:30) Chennai, Kolkata, Mumbai, New Delhi`
- [ ] Apply, then check the clock on screen matches your phone.
- [ ] **Network ▸ NTP**: Enable, server `time1.google.com`, interval 60.
- [ ] ⚠️ **Network ▸ Platform Access**: "Platform Time Sync" is currently **ON**. It can
      overwrite your timezone. If the clock drifts back to +2:30 within a day, turn that
      toggle off and re-apply the timezone.

---

## 4. Set up the store PC — 15 min

On the Windows PC that will run 24×7, **on the same network as the recorder**
(it must be able to reach `192.168.68.105`).

- [ ] Install Python if absent — in Command Prompt:
      `winget install -e --id Python.Python.3.12`
      (tick **Add python.exe to PATH** if using the installer instead)
- [ ] Get the code:
      `git clone https://github.com/bharathcyclehub-a11y/bch-store-analytics.git`
      No git? Download the ZIP from the same URL and extract it.
- [ ] Open `bch-store-analytics\agent\windows\` and double-click **`1-setup.bat`**.
      It installs everything (~2 GB first time), opens `.env` in Notepad, then runs preflight.

Fill `.env` with:

```
RTSP_URL=rtsp://bchanalytics:YOURPASSWORD@192.168.68.105:554/Streaming/Channels/102
CLOUD_URL=https://bch-store-analytics-sigma.vercel.app
API_KEY=bch_1NimIaZCMfe4UNwJvgzFRxzNRYjhcExi
STORE_ID=store-1
LINE_Y=0.5
IN_DIR=down
```

`Channels/102` = camera 1 sub-stream. Change the first digit for another camera:
`101` ch1 main · `102` ch1 sub · `201` ch2 main · `202` ch2 sub · `301`/`302` · `401`/`402`.

### Preflight tells you exactly what is wrong

| Fails at | Means | Do this |
|---|---|---|
| 3. API key | key does not match the server | check for a typo or a stray space |
| 4. NVR reachable | PC is on a different network | connect the PC to the store LAN |
| 5. RTSP negotiates | `401` wrong password · `404` wrong channel path | re-check step 2 password, or try `101` |
| 7. OpenCV decodes | **most likely failure** — H.265+ is on | see step 5 |
| 8. model loads | install did not finish | re-run `1-setup.bat` |

---

## 5. Only if preflight check 7 fails — make an H.264 stream

The recorder is set to **H.265 with H.265+ enabled**, at 2048 Kbps against its own
recommendation of 3840–6400. OpenCV frequently refuses to decode that.

On the NVR: **Record ▸ Parameter ▸ Sub-Stream**, pick the entrance camera:

- [ ] Video Encoding: **H.264**
- [ ] Resolution: `704*576` or higher
- [ ] Frame Rate: **12** or 15
- [ ] Max Bitrate: **1024** Kbps
- [ ] Apply, then re-run preflight.

Leave **Main Stream alone** — that is what CCTV records.

---

## 6. Start counting — 5 min

- [ ] Double-click **`2-run.bat`**. Leave the window open.
- [ ] Walk through the camera's view a few times. The window prints `IN` / `OUT`.
- [ ] Open https://bch-store-analytics-sigma.vercel.app on your phone.
      Badge turns **● COUNTER ONLINE** within 60 seconds; counts appear within ~1 minute.
- [ ] If IN and OUT are swapped, set `IN_DIR=up` in `.env` and restart.
- [ ] If the line is in the wrong place, adjust `LINE_Y` (0.0 = top of frame, 1.0 = bottom).

Then make it survive a reboot:

- [ ] Double-click **`3-install-autostart.bat`**
- [ ] Windows **Settings ▸ System ▸ Power & sleep** → Screen *Never*, Sleep *Never*
- [ ] Enable automatic sign-in, so a power cut does not need a human to log in

---

## 7. Before you leave

- [ ] Reboot the PC. Confirm counting resumes on its own and the badge goes green again.
- [ ] Note the store's **opening and closing hours** — the dashboard shows
      "Data coverage —" until these are configured.
- [ ] Send me: the doorway photos, the camera model labels, the measurements, and
      whether preflight needed step 5.

**Honest expectation:** pointed at D1 this counts people crossing a line on the showroom
floor, not a doorway. That proves the whole machine works on your hardware. It is not
footfall until the entrance question in step 1 is settled.
