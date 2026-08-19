# Store test — proving there is no bottleneck, before spending money

**Purpose.** You asked, before buying sixteen cameras: *can this software actually be built
by us, or is there a bottleneck?* This page is how tomorrow answers that. Everything needed
is already written and already rehearsed — the only thing missing is your store's real
video.

Run one command. It produces a verdict and a folder of evidence.

---

## What this settles, and what it cannot

**It settles:**

| # | Question | Why it could kill the project |
|---|---|---|
| 1 | What is on the store network? | Nothing works if the recorder is unreachable from the PC |
| 2 | Can we get pixels at all? | Streams are H.265 with **H.265+ on** at 2048 Kbps against a 3840–6400 device recommendation (audit §5). Under-bitrate H.265+ often negotiates fine and then decodes nothing |
| 3 | What does each camera see? | The entrance blocker (audit §4.1) — settled with a picture, not an argument |
| 4 | Does the detector find people **in this store**? | Your light, your angles, your mounting height |
| 5 | **Do track IDs hold?** | See below. This is the real one |
| 6 | How many streams can one PC analyse? | Decides the edge PC in the BOM, and whether 16 cameras is even coherent |
| 7 | Does the full loop close? | Camera → agent → cloud → dashboard, over the store's own internet |

**It cannot settle:** how accurate counting is over a full trading day, whether a camera
survives six weeks, or anything about staff, age or intent — those need weeks of real data
and cameras that do not exist yet. Do not read a green verdict as "the programme works".
Read it as "nothing blocks us from building it".

### Q5 is the question that decides the programme

Everything in the vision PRD beyond the footfall counter depends on one thing: a person's
identity surviving long enough to measure something about them.

| What you want | Track ID must survive |
|---|---|
| Line counting (the pilot) | **2 seconds** |
| Zone dwell, heat maps | **15 seconds** |
| Salesperson interaction sessions | **60 seconds** |
| Age bracket, intent, whole-visit metrics | the whole visit |

No earlier document tested this. The test now measures it per camera and prints, for each
threshold, yes or no. If IDs churn every three seconds at your ceiling height, most of the
programme is not buildable *from those camera positions* — and that is worth knowing
before the invoice, not after.

That is a **positioning** answer, not a code answer. Which is why the fix is yours: mount
higher, angle down more, overlap the views.

---

## Which machine

**Best: bring the MacBook.** Join the store Wi-Fi, tell me you are there, and I run
everything from this session and iterate live while you move a camera. Fastest by far.

**Also fine: the store's Windows PC.** You double-click a file and send me the output
folder. Slower, because every adjustment needs a round trip.

Both run the same code.

---

## The command

### On the MacBook, at the store

```bash
cd "/Users/syedibrahim/Desktop/app files/bch-store-analytics/agent"
./store-test.sh
```

First run creates `.env` if it is missing and tells you exactly what to put in it. You need
three values — the NVR user and password from [STORE_VISIT.md](STORE_VISIT.md) step 2, the
cloud URL, and the device key.

### On the store Windows PC

Run `1-setup.bat` once (as in STORE_VISIT.md step 4), then double-click:

```
agent\windows\4-store-test.bat
```

Takes about 10 minutes. **It reads only** — it changes nothing on any camera or recorder,
and no password is written into anything it produces.

---

## The order to do things in

Do this alongside [STORE_VISIT.md](STORE_VISIT.md), not instead of it. That page fixes the
clock and creates the least-privilege user; this one proves the software.

**1 — Baseline, before touching any camera.**

```bash
./store-test.sh
```

This is the honest before-picture. It tells us whether the streams decode at all and what
the current four cameras see. Even pointed at the showroom floor rather than a door, it
answers the bottleneck question.

**2 — Move the camera. Watch the numbers while you do it.**

```bash
./store-test.sh --aim 102
```

(`102` = camera 1's sub-stream. `202`, `302`, `402` for cameras 2–4.)

Prints once a second: how many people it sees, where they sit vertically in frame, and how
long identities are lasting. Move the camera, watch the line change, stop when it is good.
Aim for: person count matches reality, median ID life above 15 s, and someone walking
sweeps through the middle of the frame rather than clinging to the top or bottom edge.

Ctrl-C to stop. It saves the last annotated frame so you can check the framing without a
monitor at the camera.

**3 — Full run again, with recording.**

```bash
./store-test.sh
```

**4 — Ground truth. Five minutes, and it is the difference between a number and a guess.**

While a clip is recording, stand where you can see the door and **count out loud**: how
many people in, how many out. Write it down with the clock time. That hand count is the
only thing that can score the software. There is no substitute and no shortcut.

**5 — Send me `agent/storetest-out/`.** Or if you are on the MacBook, just say so and I
read it directly.

---

## What comes out

Everything lands in `agent/storetest-out/`:

| File | What it is |
|---|---|
| `report.md` | The verdict and every number. Paste it to me |
| `report.json` | The same, machine-readable |
| `frame-<ch>.jpg` | What each camera sees right now — settles the entrance question |
| `annot-<ch>.jpg` | The same frame with the detector's boxes drawn on |
| `clip-<ch>.mp4` | **Recorded footage** |

**The clips are the most valuable thing the visit produces.** With real footage in hand,
zones, dwell, heat maps, the line calibration and the accuracy gate can all be built and
re-run at a desk — no further store visit needed for any of that work. Without them, every
change needs you standing in the store again.

Give me ten minutes of footage per camera at a busy time rather than two minutes at a quiet
one. Empty footage proves nothing.

---

## Reading the verdict

**BUILDABLE** — no blocker found in the chain that was tested. The pipeline runs on your
hardware, on your network, end to end.

**BLOCKED** — it names each blocker and what to do. The likely ones:

| Blocker | Meaning | Fix |
|---|---|---|
| No channel decodes | H.265+ | STORE_VISIT.md step 5 — build an H.264 sub-stream. **Not fatal**, a settings change |
| Recorder unreachable | PC on a different network | Put the PC on the store LAN |
| Cloud rejected the device key | Key does not match `STORE_KEYS` | Typo, or key was rotated |
| Storage is not postgres | `DATABASE_URL` unset | Counts would vanish on the next deploy |
| Median track life under 2 s | Camera angle or frame rate | Position, not code — re-aim and re-run |

Only one of those is a real project risk. The rest are configuration.

---

## Scoring the footage afterwards

Once there is a clip and a hand count:

```bash
.venv/bin/python score.py storetest-out/clip-102.mp4 --in 14 --out 11
```

Reports absolute error against the two gates — ≥90 % prototype (G2) and ±5 % pilot (G3).
This scorer is what `findings-2026-08-01.md` B5 said was missing on 1 August, so neither
gate could be scored at all. It exists now.

To pick the counting line by measurement instead of by eye:

```bash
.venv/bin/python score.py storetest-out/clip-102.mp4 --in 14 --out 11 --sweep
```

Replays the clip once, then scores every candidate line position and direction offline and
ranks them. Put the winning `LINE_Y` and `IN_DIR` in `.env`.

---

## Proof this rig works before you leave the house

The test rig itself has been run end to end here, against a synthetic clip with a known
answer, so tomorrow is not spent debugging the tester:

```bash
cd agent
.venv/bin/python make_test_clip.py     # builds walk.mp4, ground truth 3 IN / 1 OUT
.venv/bin/python score.py walk.mp4     # scores it
.venv/bin/python storetest.py --rehearse walk.mp4 --quick
```

Current result on this machine: **3 IN, 1 OUT, 0.0 % error, PASS gate G3**, 4 track
identities for 4 walkers, median ID life 5.2 s, 60 fps on one stream.

A synthetic clip proves the machinery, not your store. Only real footage does that. But it
means that if tomorrow fails, the failure is information about the store — not a bug in the
thing measuring it.

---

## One security item, unrelated but overdue

The device API key is written in plain text in `STORE_VISIT.md`, which is committed to
GitHub. Its blast radius is small — it can write count events for `store-1` and read that
store's dashboard, nothing else — but it should be rotated and kept in `.env` only.
Separately, the Hik-Connect verification code that was legible in one of the 58 photographs
is still unrotated; that one also serves as the stream-encryption key and matters more.
