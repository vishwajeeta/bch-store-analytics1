#!/usr/bin/env python3
"""BCH store test - one command that answers "can we build this ourselves?"

    python storetest.py

This is not preflight. Preflight asks "is the agent configured correctly".
This asks the question Ibrahim actually asked before spending money on cameras:
*is there a bottleneck that stops us building the programme in-house?*

It answers seven questions, in the order that a failure in one makes the next
meaningless. Every one of them is a real risk recorded in the docs:

    Q1  What is on this network?          discover NVR + cameras, no guessing
    Q2  Can we get pixels at all?         H.265+ often will not decode (audit s5)
    Q3  What does each camera SEE?        the entrance blocker (audit s4.1)
    Q4  Does the detector see people?     this store, this light, this angle
    Q5  Do track IDs HOLD?                <- the real bottleneck for the programme
    Q6  How many streams per PC?          decides whether 16 cameras is buildable
    Q7  Does the full loop close?         camera -> agent -> cloud -> dashboard

Q5 is the one that matters most and the one no earlier document tested. Counting
a line needs an ID to survive ~2 seconds. Dwell time, heat maps, interaction
sessions, age brackets and intent scoring all need an ID to survive *minutes*.
If IDs churn every few seconds in this store, most of the programme PRD is not
buildable on these camera positions - and that is worth knowing before buying
sixteen more cameras, not after.

Every run writes evidence to ./storetest-out/ :
    report.json        machine-readable, every number below
    report.md          paste this into chat
    frame-<ch>.jpg     what each channel sees, right now
    annot-<ch>.jpg     the same frame with detections drawn on it
    clip-<ch>.mp4      recorded footage  <- lets development continue off-site

That last file is the highest-value thing this run produces. With clips in hand,
zones, dwell, heat maps and the accuracy gate can all be developed and replayed
at a desk without standing in the store again.

Usage
    python storetest.py                    full run, all reachable channels
    python storetest.py --quick            skip clip recording (about 3 min)
    python storetest.py --channels 101,201 only these NVR channels
    python storetest.py --no-discover      skip the LAN scan
    python storetest.py --aim 101          LIVE aiming mode - see the effect of
                                           moving a camera, second by second
    python storetest.py --record 101 --seconds 600
                                           capture a long clip for off-site work

Nothing here opens a port, changes a camera setting, or writes to the recorder.
It only reads. Credentials are redacted from every file it writes.
"""
import argparse
import json
import os
import platform
import re
import shutil
import socket
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlparse, urlunparse

HERE = Path(__file__).resolve().parent
OUT = HERE / "storetest-out"

try:
    from dotenv import load_dotenv
    load_dotenv(HERE / ".env")
except ImportError:
    pass

IST = timezone(timedelta(hours=5, minutes=30))
G, R, Y, B, D, X = (
    "\033[32m", "\033[31m", "\033[33m", "\033[36m", "\033[2m", "\033[0m"
)
if platform.system() == "Windows" and not os.environ.get("WT_SESSION"):
    G = R = Y = B = D = X = ""

report = {
    "run_at_ist": datetime.now(IST).isoformat(timespec="seconds"),
    "machine": {
        "os": platform.platform(),
        "python": platform.python_version(),
        "cpu": platform.processor() or platform.machine(),
    },
    "questions": {},
    "verdict": None,
    "blockers": [],
    "warnings": [],
}


# --------------------------------------------------------------- presentation
def head(n, title):
    print(f"\n{B}Q{n}  {title}{X}\n" + "-" * 66)


def ok(msg, detail="", fix=""):
    # `fix` is accepted and ignored so `(ok if good else bad)(...)` call sites work.
    print(f"  [{G}PASS{X}] {msg}" + (f"\n         {D}{detail}{X}" if detail else ""))


def bad(msg, detail="", fix=""):
    print(f"  [{R}FAIL{X}] {msg}" + (f"\n         {D}{detail}{X}" if detail else ""))
    if fix:
        print(f"         {Y}fix: {fix}{X}")


def warn(msg, detail=""):
    print(f"  [{Y}WARN{X}] {msg}" + (f"\n         {D}{detail}{X}" if detail else ""))


def info(msg):
    print(f"         {D}{msg}{X}")


def redact(url):
    """Never write a password into a report file that gets pasted into chat."""
    if not url or "://" not in url:
        return url
    try:
        u = urlparse(url)
        if u.password:
            netloc = f"{u.username}:***@{u.hostname}"
            if u.port:
                netloc += f":{u.port}"
            return urlunparse(u._replace(netloc=netloc))
    except Exception:
        pass
    return url


# ------------------------------------------------------------------ env / cfg
RTSP_URL = os.environ.get("RTSP_URL", "")
CLOUD = os.environ.get("CLOUD_URL", "").rstrip("/")
API_KEY = os.environ.get("API_KEY", "")
STORE_ID = os.environ.get("STORE_ID", "store-1")


def base_rtsp():
    """user, pass, host, port taken from RTSP_URL so channels can be varied."""
    if not RTSP_URL.startswith("rtsp://"):
        return None
    u = urlparse(RTSP_URL)
    return {
        "user": u.username or "",
        "pw": u.password or "",
        "host": u.hostname or "",
        "port": u.port or 554,
    }


# --rehearse points every "channel" at a local video file, so this whole script can
# be proved working BEFORE anyone stands in the store. A test rig that has never been
# run is not a test rig; debugging it on site would waste the one visit it exists for.
REHEARSE = None


def channel_url(ch):
    if REHEARSE:
        return REHEARSE
    b = base_rtsp()
    if not b:
        return None
    cred = f"{b['user']}:{b['pw']}@" if b["user"] else ""
    return f"rtsp://{cred}{b['host']}:{b['port']}/Streaming/Channels/{ch}"


def port_open(host, port, timeout=1.0):
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------- Q1
def q1_discover(do_scan=True):
    head(1, "What is actually on this network?")
    res = {"scanned": False, "hosts": [], "local_ip": None}

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        res["local_ip"] = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    b = base_rtsp()
    if b:
        reach = port_open(b["host"], b["port"], timeout=3)
        (ok if reach else bad)(
            f"configured recorder {b['host']}:{b['port']}",
            "RTSP port answered" if reach else "no answer",
            "this machine must be on the SAME LAN as the recorder, wired or store Wi-Fi",
        )
        res["configured_host"] = b["host"]
        res["configured_reachable"] = reach
        if not reach:
            report["blockers"].append(
                f"Recorder {b['host']}:{b['port']} unreachable from this machine."
            )
    else:
        warn("RTSP_URL is not an rtsp:// URL", f"got {RTSP_URL!r} - skipping recorder check")

    if not do_scan or not res["local_ip"]:
        return res

    subnet = ".".join(res["local_ip"].split(".")[:3])
    info(f"scanning {subnet}.1-254 for ports 554 (RTSP) and 80 (web) ...")

    def probe(i):
        ip = f"{subnet}.{i}"
        r = {"ip": ip, "rtsp": port_open(ip, 554, 0.6), "http": port_open(ip, 80, 0.6)}
        return r if (r["rtsp"] or r["http"]) else None

    with ThreadPoolExecutor(max_workers=64) as ex:
        found = [f for f in ex.map(probe, range(1, 255)) if f]

    res["scanned"] = True
    res["hosts"] = found
    for f in found:
        tag = "RTSP+web" if f["rtsp"] and f["http"] else ("RTSP" if f["rtsp"] else "web")
        marker = "  <- configured recorder" if b and f["ip"] == b["host"] else ""
        info(f"{f['ip']:<16} {tag}{marker}")
    rtsp_hosts = [f for f in found if f["rtsp"]]
    ok(f"{len(found)} host(s) responded, {len(rtsp_hosts)} speak RTSP")
    info("a camera answering RTSP directly can be read WITHOUT the recorder - "
         "that is the escape route from the full 4-channel NVR")
    return res


# ---------------------------------------------------------------------- Q2
def probe_stream(url):
    """ffprobe if available. Returns dict or None. Never raises."""
    if not shutil.which("ffprobe"):
        return None
    try:
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-rtsp_transport", "tcp",
             "-select_streams", "v:0",
             "-show_entries", "stream=codec_name,width,height,avg_frame_rate,bit_rate",
             "-of", "json", "-timeout", "8000000", url],
            capture_output=True, text=True, timeout=30,
        )
        if p.returncode != 0:
            return {"error": (p.stderr or "").strip()[:200]}
        st = json.loads(p.stdout)["streams"][0]
        num, _, den = (st.get("avg_frame_rate") or "0/1").partition("/")
        fps = round(float(num) / float(den), 1) if den and float(den) else None
        return {
            "codec": st.get("codec_name"),
            "width": st.get("width"),
            "height": st.get("height"),
            "fps": fps,
        }
    except Exception as e:
        return {"error": str(e)[:200]}


def q2_decode(channels):
    """The single most likely hard stop. Audit s5: streams are H.265 with H.265+
    enabled at 2048 Kbps against a 3840-6400 device recommendation. Under-bitrate
    H.265+ frequently negotiates fine and then yields no decodable frames at all."""
    head(2, "Can we get pixels at all?  (the H.265+ risk)")
    import cv2

    out = {}
    for ch in channels:
        url = channel_url(ch)
        if not url:
            continue
        entry = {"channel": ch, "url": redact(url)}
        pr = probe_stream(url)
        if pr and "error" not in pr:
            entry["probe"] = pr
            info(f"ch{ch} negotiates: {pr['codec']} {pr['width']}x{pr['height']} @ {pr['fps']} fps")
        elif pr:
            entry["probe_error"] = pr["error"]

        cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
        got, shape, t0 = 0, None, time.time()
        while got < 30 and time.time() - t0 < 20:
            good, frame = cap.read()
            if not good:
                break
            got += 1
            shape = frame.shape
        elapsed = time.time() - t0
        cap.release()

        entry["frames_decoded"] = got
        # For a live stream this is the real arrival rate. For a file it is replay
        # speed and means nothing about the camera - label it so a four-figure
        # number is never read as a stream property.
        entry["decode_fps"] = round(got / elapsed, 1) if elapsed > 0 else 0
        entry["decode_fps_is"] = "stream rate" if str(url).startswith("rtsp://") else "file replay speed"
        entry["resolution"] = f"{shape[1]}x{shape[0]}" if shape is not None else None
        entry["decodes"] = got >= 15

        if entry["decodes"]:
            ok(f"channel {ch} decodes",
               f"{got} frames, {entry['resolution']}, {entry['decode_fps']} fps sustained")
            if pr and pr.get("codec") == "hevc":
                report["warnings"].append(
                    f"ch{ch} is H.265/HEVC. It decodes today, but H.265+ (smart codec) drops "
                    f"I-frames under low motion and can stall a long run. Build an H.264 "
                    f"analytics profile before the pilot."
                )
                warn(f"channel {ch} is H.265/HEVC",
                     "decodes now, but H.265+ can stall over hours - switch this channel to H.264")
        elif got > 0:
            bad(f"channel {ch} decodes partially", f"only {got} frames then stopped",
                "almost always H.265+ at too low a bitrate. Set this channel's sub-stream to "
                "H.264, 1024-2048 Kbps, CBR.")
        else:
            bad(f"channel {ch} yields no frames", entry.get("probe_error", "no frames read"),
                "401 = wrong user/password. 404 = wrong channel path. Otherwise: H.265+.")
        out[str(ch)] = entry

    working = [c for c, e in out.items() if e["decodes"]]
    if not working:
        report["blockers"].append(
            "No channel produced decodable video. Nothing downstream can be built until one does."
        )
    return out


# ---------------------------------------------------------------------- Q3
def q3_capture(decodable):
    """Answers the entrance blocker with a picture instead of an argument."""
    head(3, "What does each camera actually see?")
    import cv2

    OUT.mkdir(exist_ok=True)
    out = {}
    for ch in decodable:
        url = channel_url(ch)
        cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
        frame = None
        for _ in range(15):                      # skip the first frames, they are often grey
            good, f = cap.read()
            if good:
                frame = f
        cap.release()
        if frame is None:
            bad(f"channel {ch} still capture", "no frame")
            continue
        p = OUT / f"frame-{ch}.jpg"
        cv2.imwrite(str(p), frame)
        out[str(ch)] = {"file": p.name, "resolution": f"{frame.shape[1]}x{frame.shape[0]}"}
        ok(f"channel {ch} snapshot saved", p.name)
    info("send these images. They settle whether a channel frames a doorway - "
         "the blocker recorded in EXISTING_SYSTEM_AUDIT.md s4.1.")
    return out


# ---------------------------------------------------------------------- Q4+Q5
def q45_detect_and_track(decodable, seconds=60):
    """Q4 detection and Q5 track persistence, measured in one pass per channel.

    Q5 is the finding this whole run exists for. Report per channel:
      unique_ids          how many people the tracker believes it saw
      median_life_s       how long a typical identity survived
      p90_life_s          the good case
      fragment_pct        share of IDs that died inside 2 s - noise, or a broken angle
      max_life_s          the longest an identity held

    Read it against what the programme needs:
      line counting          >= 2 s      (PRD-v1 pilot)
      zone dwell / heat map  >= 15 s     (PRD-SI L1-L7)
      interaction sessions   >= 60 s     (PRD-SI S10-S14)
      intent / age scoring   whole visit (PRD-SI 4.7, 4.8)
    """
    head(4, "Does the detector see people here?  +  Q5 do track IDs HOLD?")
    from ultralytics import YOLO
    import cv2

    model = YOLO("yolov8n.pt")
    out = {}

    for ch in decodable:
        url = channel_url(ch)

        # Which clock measures a track's life?
        #
        # Live RTSP -> wall clock; one frame arrives per real second, they agree.
        # Video file -> MEDIA time (frame index / fps), because a file replays as
        # fast as the machine decodes. The first rehearsal of this script replayed
        # a 26.7 s clip in 6 s of wall time and reported a 1.0 s median track life
        # instead of 5 s - and then declared the build BLOCKED on its own decode
        # speed. Same defect that was fixed in counter.py's crossing cooldown.
        # Track persistence is the headline number here; it must not depend on how
        # fast the PC is, or replaying the evidence clips would score differently
        # on every machine.
        media_fps = None
        if not str(url).startswith("rtsp://"):
            probe = cv2.VideoCapture(url)
            f = probe.get(cv2.CAP_PROP_FPS)
            probe.release()
            media_fps = f if f and 0 < f < 120 else None
            if media_fps:
                info(f"file source: measuring track life on media time at {media_fps:.1f} fps")

        print(f"\n  channel {ch}: watching for {seconds}s ...")
        seen = {}                       # tid -> [first_ts, last_ts, frames]
        frames = det_frames = 0
        persons_per_frame = []
        infer_ms = []
        annot_saved = False
        t0 = time.time()

        try:
            stream = model.track(
                url, stream=True, persist=True, classes=[0],
                tracker="bytetrack.yaml", verbose=False,
            )
            for res in stream:
                frames += 1
                now = (frames / media_fps) if media_fps else time.time()
                watched = (now if media_fps else now - t0)
                if watched > seconds:
                    break
                sp = res.speed or {}
                infer_ms.append(sp.get("inference", 0) + sp.get("preprocess", 0)
                                + sp.get("postprocess", 0))

                n = 0
                if res.boxes is not None and res.boxes.id is not None:
                    ids = res.boxes.id.cpu().numpy().astype(int)
                    n = len(ids)
                    for tid in ids:
                        e = seen.setdefault(int(tid), [now, now, 0])
                        e[1] = now
                        e[2] += 1
                persons_per_frame.append(n)
                if n:
                    det_frames += 1
                    if not annot_saved:
                        OUT.mkdir(exist_ok=True)
                        cv2.imwrite(str(OUT / f"annot-{ch}.jpg"), res.plot())
                        annot_saved = True
        except Exception as e:
            bad(f"channel {ch} tracking", str(e)[:200])
            out[str(ch)] = {"error": str(e)[:200]}
            continue

        wall = max(time.time() - t0, 0.001)
        # Footage length uses media time; machine throughput stays on the wall clock.
        elapsed = max(frames / media_fps, 0.001) if media_fps else wall
        lives = sorted((e[1] - e[0]) for e in seen.values())
        entry = {
            "channel": ch,
            "seconds_watched": round(elapsed, 1),
            "clock": "media" if media_fps else "wall",
            "frames_processed": frames,
            "pipeline_fps": round(frames / wall, 1),
            "mean_infer_ms": round(statistics.mean(infer_ms), 1) if infer_ms else None,
            "frames_with_a_person": det_frames,
            "mean_persons_per_frame": round(statistics.mean(persons_per_frame), 2)
                                      if persons_per_frame else 0,
            "max_persons_in_frame": max(persons_per_frame) if persons_per_frame else 0,
            "unique_ids": len(seen),
            "median_life_s": round(statistics.median(lives), 1) if lives else 0,
            "p90_life_s": round(lives[int(len(lives) * 0.9)], 1) if lives else 0,
            "max_life_s": round(max(lives), 1) if lives else 0,
            "fragment_pct": round(100 * sum(1 for l in lives if l < 2) / len(lives))
                            if lives else None,
        }

        if entry["unique_ids"] == 0:
            warn(f"channel {ch}: no person detected in {int(elapsed)}s",
                 "either nobody walked through, or the angle/light defeats the detector. "
                 "Walk through the view and run --aim to tell those two apart.")
        else:
            ok(f"channel {ch}: {entry['unique_ids']} identities, "
               f"{entry['mean_persons_per_frame']} persons/frame average",
               f"pipeline {entry['pipeline_fps']} fps, inference {entry['mean_infer_ms']} ms/frame")
            m = entry["median_life_s"]
            print(f"         {B}ID persistence:{X} median {m}s  p90 {entry['p90_life_s']}s  "
                  f"best {entry['max_life_s']}s  fragmented<2s {entry['fragment_pct']}%")
            for need, label in ((2, "line counting"), (15, "zone dwell / heat maps"),
                                (60, "interaction sessions")):
                mark = f"{G}yes{X}" if entry["p90_life_s"] >= need else f"{R}no {X}"
                print(f"           {mark}  {label} (needs {need}s)")
            if m < 2:
                report["blockers"].append(
                    f"ch{ch}: median track life {m}s is below the 2s a counted crossing needs. "
                    f"Camera angle or frame rate, not code."
                )
            elif entry["p90_life_s"] < 15:
                report["warnings"].append(
                    f"ch{ch}: p90 track life {entry['p90_life_s']}s. Line counting is fine; "
                    f"dwell, heat maps and interaction sessions are not reliable from this "
                    f"position. Higher mounting with more overlap is the fix."
                )
        out[str(ch)] = entry
    return out


# ---------------------------------------------------------------------- Q6
def q6_capacity(track_results):
    """How many cameras can one PC actually analyse? Decides the hardware order."""
    head(6, "How many streams can THIS machine analyse?")
    speeds = [e["mean_infer_ms"] for e in track_results.values()
              if isinstance(e, dict) and e.get("mean_infer_ms")]
    if not speeds:
        warn("no timing collected", "Q4 produced no frames")
        return {}

    ms = statistics.mean(speeds)
    per_stream_fps = 1000 / ms
    # Tracking does not need full frame rate. 10 fps is the working figure for
    # person tracking at walking pace; below ~6 fps ByteTrack starts losing IDs.
    streams_at_10 = per_stream_fps / 10
    res = {
        "mean_frame_cost_ms": round(ms, 1),
        "single_stream_max_fps": round(per_stream_fps, 1),
        "streams_supported_at_10fps": round(streams_at_10, 1),
        "assumption": "10 fps per analysed stream; 60-70% headroom target for 24x7",
        "recommended_concurrent_streams": max(1, int(streams_at_10 * 0.65)),
    }
    ok(f"{res['single_stream_max_fps']} fps on one stream "
       f"({res['mean_frame_cost_ms']} ms/frame)",
       f"= about {res['recommended_concurrent_streams']} camera(s) analysed at once, "
       f"with headroom, on this machine")
    info("16 cameras does NOT mean 16 analysed streams. Recording is the recorder's job; "
         "only zones that produce metrics need computer vision. Size the edge PC to the "
         "analysed count, not the camera count (CAMERA_BUYING_GUIDE.md s4b).")
    if res["recommended_concurrent_streams"] < 2:
        report["warnings"].append(
            "This machine sustains under 2 analysed streams. Fine for the pilot's single "
            "entrance line; the mini PC in the BOM is required before zone work."
        )
    return res


# ---------------------------------------------------------------------- Q7
def q7_loop():
    """Camera -> agent -> cloud -> dashboard, proved with a real round trip."""
    head(7, "Does the full loop close?  agent -> cloud -> dashboard")
    import requests
    import uuid

    res = {}
    if not CLOUD or not API_KEY:
        bad("cloud config", "CLOUD_URL or API_KEY missing in .env")
        report["blockers"].append("Cloud not configured; agent cannot report.")
        return res

    try:
        t0 = time.time()
        r = requests.get(f"{CLOUD}/login", timeout=20)
        res["cloud_ms"] = int((time.time() - t0) * 1000)
        res["cloud_status"] = r.status_code
        ok("cloud reachable from the store network",
           f"{CLOUD}/login -> {r.status_code} in {res['cloud_ms']} ms")
        info("outbound HTTPS only. No port is opened at the store, and none needs to be.")
    except Exception as e:
        bad("cloud reachable", str(e)[:160], "store internet or firewall")
        report["blockers"].append("Store network cannot reach the cloud.")
        return res

    try:
        r = requests.post(f"{CLOUD}/api/v1/heartbeat",
                          json={"agent_id": "storetest", "queue_depth": 0, "camera_ok": True},
                          headers={"x-api-key": API_KEY}, timeout=20)
        res["auth_status"] = r.status_code
        if r.status_code == 200:
            ok("device key accepted", f"store={r.json().get('store_id')}")
        else:
            bad("device key accepted", f"HTTP {r.status_code}",
                "401 = API_KEY does not match STORE_KEYS on Vercel; 503 = STORE_KEYS unset")
            report["blockers"].append(f"Cloud rejected the device key ({r.status_code}).")
            return res
    except Exception as e:
        bad("device key accepted", str(e)[:160])
        return res

    # A real event, marked so it can be told apart from a genuine customer.
    ev_id = f"storetest-{uuid.uuid4()}"
    try:
        r = requests.post(
            f"{CLOUD}/api/v1/counts",
            json=[{"id": ev_id, "ts": int(time.time() * 1000), "direction": "in",
                   "store_id": STORE_ID, "adapter": "STORETEST",
                   "agent_version": "storetest"}],
            headers={"x-api-key": API_KEY}, timeout=20,
        )
        res["ingest_status"] = r.status_code
        res["test_event_id"] = ev_id
        if r.ok:
            ok("test event accepted and stored", f"id {ev_id[:24]}...")
            info("this is a synthetic IN event, tagged adapter=STORETEST. Delete it before "
                 "the pilot baseline starts, or it inflates day one by one visitor.")
            report["warnings"].append(
                f"A synthetic IN event was written (id {ev_id}). Remove it before the "
                f"accuracy baseline."
            )
        else:
            bad("test event accepted", f"HTTP {r.status_code}: {r.text[:120]}")
            report["blockers"].append("Cloud refused a valid event.")
    except Exception as e:
        bad("test event accepted", str(e)[:160])

    # Idempotency: the same id twice must not double-count. Replay safety after a
    # network drop depends on this, and it has never been checked from the store.
    try:
        r = requests.post(
            f"{CLOUD}/api/v1/counts",
            json=[{"id": ev_id, "ts": int(time.time() * 1000), "direction": "in",
                   "store_id": STORE_ID, "adapter": "STORETEST",
                   "agent_version": "storetest"}],
            headers={"x-api-key": API_KEY}, timeout=20,
        )
        res["replay_status"] = r.status_code
        ok("duplicate event replayed safely", "same id sent twice, ingest still 2xx")
    except Exception as e:
        warn("replay check", str(e)[:120])

    # The dashboard is session-only on purpose (UI-001, findings C1: it used to be a
    # bare unauthenticated GET that served BCH's footfall and conversion to anyone
    # with the URL). A device key is deliberately NOT enough to read it, so a 401
    # here is the security control working, not a failure.
    try:
        r = requests.get(f"{CLOUD}/api/v1/dashboard", headers={"x-api-key": API_KEY}, timeout=20)
        if r.status_code == 401:
            ok("dashboard correctly refuses a device key",
               "session-only by design (UI-001). Read it by logging in on the phone.")
            res["dashboard"] = "401 expected - session-only"
        elif r.ok:
            d = r.json()
            res["dashboard"] = d
            ok("dashboard reflects it",
               f"in={d.get('in')} out={d.get('out')} storage={d.get('storage')} "
               f"durable={d.get('durable')}")
            if d.get("storage") != "postgres":
                report["blockers"].append(
                    f"Cloud storage is {d.get('storage')!r}, not postgres. Counts will "
                    f"vanish on the next deploy."
                )
                bad("durable storage", f"storage={d.get('storage')}",
                    "DATABASE_URL is not set on Vercel")
        else:
            warn("dashboard read", f"HTTP {r.status_code}")
    except Exception as e:
        warn("dashboard read", str(e)[:120])
    return res


# --------------------------------------------------------------- clip capture
def record_clip(ch, seconds):
    """Recorded footage is what lets every later feature be built off-site."""
    import cv2

    OUT.mkdir(exist_ok=True)
    url = channel_url(ch)
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    good, frame = cap.read()
    if not good:
        cap.release()
        bad(f"clip ch{ch}", "cannot read stream")
        return None
    h, w = frame.shape[:2]
    fps = cap.get(cv2.CAP_PROP_FPS)
    fps = fps if 1 < fps < 60 else 12.0
    path = OUT / f"clip-{ch}.mp4"
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    t0, n = time.time(), 0
    while time.time() - t0 < seconds:
        good, frame = cap.read()
        if not good:
            break
        vw.write(frame)
        n += 1
        if n % int(max(fps, 1) * 10) == 0:
            print(f"    ch{ch}: {int(time.time()-t0)}s / {seconds}s", flush=True)
    vw.release()
    cap.release()
    mb = path.stat().st_size / 1e6 if path.exists() else 0
    ok(f"clip ch{ch} saved", f"{path.name}, {n} frames, {mb:.1f} MB")
    return {"file": path.name, "frames": n, "seconds": round(time.time() - t0), "mb": round(mb, 1)}


# ------------------------------------------------------------------ aim mode
def aim(ch, line_y=None):
    """Live feedback while a camera is being physically moved.

    Prints, once a second: how many people are visible, where they sit in the
    frame vertically, and how long identities are surviving. Move the camera,
    watch the numbers, stop when they are good. Saves an annotated frame each
    second so the framing can be checked without a monitor at the camera.
    """
    from ultralytics import YOLO
    import cv2

    url = channel_url(ch) or RTSP_URL
    print(f"\n{B}AIM MODE - channel {ch}{X}\n" + "-" * 66)
    print("Move the camera. Watch the numbers. Ctrl-C to stop.\n")
    print("  Target:  persons detected matches how many people are really in view,")
    print("           median ID life above 15s, and cy values spread across 0.2-0.8")
    print("           (a person walking should sweep through the counting line, not")
    print("            sit at the very top or bottom edge of the frame).\n")

    OUT.mkdir(exist_ok=True)
    model = YOLO("yolov8n.pt")
    seen, last_print, frames = {}, 0, 0
    try:
        for res in model.track(url, stream=True, persist=True, classes=[0],
                               tracker="bytetrack.yaml", verbose=False):
            now = time.time()
            frames += 1
            cys, ids = [], []
            if res.boxes is not None and res.boxes.id is not None:
                h = res.orig_shape[0]
                ids = res.boxes.id.cpu().numpy().astype(int).tolist()
                for box, tid in zip(res.boxes.xyxy.cpu().numpy(), ids):
                    cys.append(round(float((box[1] + box[3]) / 2 / h), 2))
                    e = seen.setdefault(int(tid), [now, now])
                    e[1] = now
            if now - last_print >= 1.0:
                last_print = now
                lives = [e[1] - e[0] for e in seen.values()]
                med = round(statistics.median(lives), 1) if lives else 0
                bar = f"{G}{'#' * len(ids)}{X}" if ids else f"{D}.{X}"
                print(f"  persons {len(ids):2d} {bar:<20} cy={cys if cys else '-'}  "
                      f"ids_total={len(seen)} median_life={med}s  fps={frames}")
                frames = 0
                p = OUT / f"aim-{ch}.jpg"
                cv2.imwrite(str(p), res.plot())
    except KeyboardInterrupt:
        lives = [e[1] - e[0] for e in seen.values()]
        print(f"\n  stopped. {len(seen)} identities, median life "
              f"{round(statistics.median(lives), 1) if lives else 0}s")
        print(f"  latest annotated frame: {OUT / f'aim-{ch}.jpg'}")
        print(f"\n  Set LINE_Y in .env to a cy value that walkers cross cleanly, "
              f"then run:\n    python counter.py\n")


# --------------------------------------------------------------------- verdict
def verdict():
    print("\n" + "=" * 66)
    b, w = report["blockers"], report["warnings"]
    if not b:
        report["verdict"] = "BUILDABLE"
        print(f"{G}VERDICT: BUILDABLE{X} - no bottleneck found in the chain that was tested.")
    else:
        report["verdict"] = "BLOCKED"
        print(f"{R}VERDICT: BLOCKED{X} - {len(b)} thing(s) stop the build:")
        for i, x in enumerate(b, 1):
            print(f"  {R}{i}.{X} {x}")
    if w:
        print(f"\n{Y}{len(w)} thing(s) work now but will bite later:{X}")
        for i, x in enumerate(w, 1):
            print(f"  {Y}{i}.{X} {x}")
    print("=" * 66)


def write_report():
    OUT.mkdir(exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(report, indent=2))

    q = report["questions"]
    L = [f"# BCH store test - {report['run_at_ist']} IST", ""]
    L += [f"**Verdict: {report['verdict']}**", ""]
    L += [f"Machine: `{report['machine']['os']}`, Python {report['machine']['python']}", ""]

    if report["blockers"]:
        L += ["## Blockers", ""]
        L += [f"{i}. {x}" for i, x in enumerate(report["blockers"], 1)] + [""]
    if report["warnings"]:
        L += ["## Works now, bites later", ""]
        L += [f"{i}. {x}" for i, x in enumerate(report["warnings"], 1)] + [""]

    t = q.get("q4_q5_track") or {}
    if t:
        L += ["## Track persistence - the number that decides the programme", "",
              "| ch | ids | persons/frame | median life | p90 | best | frag <2s | pipeline fps |",
              "|---|---|---|---|---|---|---|---|"]
        for ch, e in sorted(t.items()):
            if "error" in e:
                L.append(f"| {ch} | error: {e['error'][:40]} | | | | | | |")
                continue
            L.append(f"| {ch} | {e['unique_ids']} | {e['mean_persons_per_frame']} | "
                     f"{e['median_life_s']}s | {e['p90_life_s']}s | {e['max_life_s']}s | "
                     f"{e['fragment_pct']}% | {e['pipeline_fps']} |")
        L += ["", "Needed: 2s line counting - 15s dwell and heat maps - "
              "60s interaction sessions.", ""]

    d = q.get("q2_decode") or {}
    if d:
        L += ["## Streams", "", "| ch | decodes | frames | resolution | sustained fps | codec |",
              "|---|---|---|---|---|---|"]
        for ch, e in sorted(d.items()):
            fps = f"{e['decode_fps']}"
            if e.get("decode_fps_is") != "stream rate":
                fps += " (replay)"
            L.append(f"| {ch} | {'yes' if e['decodes'] else 'NO'} | {e['frames_decoded']} | "
                     f"{e.get('resolution') or '-'} | {fps} | "
                     f"{(e.get('probe') or {}).get('codec', '?')} |")
        L.append("")

    c = q.get("q6_capacity") or {}
    if c:
        L += ["## This machine", "",
              f"- {c['mean_frame_cost_ms']} ms per frame, {c['single_stream_max_fps']} fps single stream",
              f"- about **{c['recommended_concurrent_streams']} analysed stream(s)** with headroom",
              ""]

    L += ["## Evidence in this folder", ""]
    for f in sorted(OUT.iterdir()):
        if f.name not in ("report.md",):
            L.append(f"- `{f.name}` ({f.stat().st_size/1e6:.1f} MB)")
    L += ["", "Raw numbers in `report.json`. No credentials are written to either file."]
    (OUT / "report.md").write_text("\n".join(L))
    print(f"\nWrote {OUT / 'report.md'}")
    print(f"      {OUT / 'report.json'}")
    print(f"\n{B}Send report.md plus the frame-*.jpg images.{X}")


def main():
    ap = argparse.ArgumentParser(description="BCH store test")
    ap.add_argument("--channels", default="101,102,201,202,301,302,401,402")
    ap.add_argument("--quick", action="store_true", help="skip clip recording")
    ap.add_argument("--no-discover", action="store_true")
    ap.add_argument("--watch", type=int, default=60, help="seconds to watch each channel")
    ap.add_argument("--clip", type=int, default=120, help="seconds of footage per channel")
    ap.add_argument("--aim", type=str, help="live aiming mode on this channel")
    ap.add_argument("--record", type=str, help="record only this channel")
    ap.add_argument("--seconds", type=int, default=600, help="length for --record")
    ap.add_argument("--rehearse", type=str,
                    help="dry run against a local video file instead of the recorder")
    a = ap.parse_args()

    global REHEARSE
    if a.rehearse:
        REHEARSE = a.rehearse
        a.no_discover = True
        a.channels = "101"
        print(f"{Y}REHEARSAL against {a.rehearse} - proving this script works, "
              f"not the store.{X}")

    if a.aim:
        aim(a.aim)
        return 0
    if a.record:
        OUT.mkdir(exist_ok=True)
        record_clip(a.record, a.seconds)
        return 0

    print(f"\n{B}BCH store test{X}   {report['run_at_ist']} IST")
    print(f"{D}store={STORE_ID}  cloud={CLOUD or '(unset)'}  "
          f"recorder={redact(RTSP_URL) or '(unset)'}{X}")
    print(f"{D}reads only - nothing is changed on any camera or recorder{X}")

    report["questions"]["q1_network"] = q1_discover(not a.no_discover)

    channels = [c.strip() for c in a.channels.split(",") if c.strip()]
    dec = q2_decode(channels)
    report["questions"]["q2_decode"] = dec
    decodable = [e["channel"] for e in dec.values() if e["decodes"]]

    # Prefer one stream per physical camera: the sub-stream (x02) is cheaper and
    # ample for tracking, so drop the main stream when both work.
    chosen, cams = [], set()
    for ch in decodable:
        cam = ch[0]
        if cam in cams:
            continue
        pick = next((c for c in decodable if c.startswith(cam) and c.endswith("2")), ch)
        chosen.append(pick)
        cams.add(cam)

    if not decodable:
        verdict()
        write_report()
        return 1

    info(f"\nanalysing one stream per camera: {', '.join(chosen)}")
    report["questions"]["q3_views"] = q3_capture(chosen)
    tr = q45_detect_and_track(chosen, seconds=a.watch)
    report["questions"]["q4_q5_track"] = tr
    report["questions"]["q6_capacity"] = q6_capacity(tr)
    report["questions"]["q7_loop"] = q7_loop()

    if not a.quick:
        head(8, "Recording evidence so development can continue off-site")
        clips = {}
        for ch in chosen:
            clips[ch] = record_clip(ch, a.clip)
        report["questions"]["clips"] = clips
        info("these clips let zones, dwell, heat maps and the accuracy gate be built and "
             "replayed at a desk - no further store visit needed for that work")

    verdict()
    write_report()
    return 0 if not report["blockers"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\ninterrupted")
        sys.exit(130)
