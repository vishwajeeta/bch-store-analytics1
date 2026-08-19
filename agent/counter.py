#!/usr/bin/env python3
"""BCH edge agent: RTSP -> YOLOv8n person detect -> ByteTrack -> line-cross IN/OUT.

Buffers to SQLite, pushes to cloud with retry+backoff, heartbeats with queue depth.
Runs on the store computer 24x7.

Setup: pip install -r requirements.txt ; copy .env.example -> .env ; python counter.py

Fixed in this version (see docs/findings-2026-08-01.md + docs/pilot/PRD-v1.md):
  CAM-005  hesitation at the line no longer counts repeatedly - a track must clear a
           hysteresis band and serve a cooldown before it can count again
  D1       last-seen track state is evicted, so the dict stops growing over weeks
  D2       acked rows are purged, so buffer.db stops growing without bound
  CAM-007  push retries use exponential backoff instead of a flat 10s
  CAM-006  heartbeat reports queue depth, camera health and frame freshness
"""
import os
import time
import uuid
import sqlite3
import threading
import cv2
import requests
from ultralytics import YOLO
from dotenv import load_dotenv

from crossing import CrossingCounter

AGENT_VERSION = "0.2.0"

load_dotenv()
# Normally an RTSP URL. Also accepts a webcam index ("0") or a video file path, so the whole
# pipeline can be proved on a bench before anyone stands in the store.
RTSP = os.environ["RTSP_URL"]                              # rtsp://user:pass@ip:554/Streaming/Channels/102
SOURCE = int(RTSP) if RTSP.isdigit() else RTSP
CLOUD = os.environ.get("CLOUD_URL", "http://localhost:3000")
API_KEY = os.environ.get("API_KEY", "")
STORE_ID = os.environ.get("STORE_ID", "store-1")
LINE_Y = float(os.environ.get("LINE_Y", "0.5"))            # horizontal line, fraction of frame height
IN_DIR = os.environ.get("IN_DIR", "down")                  # crossing 'down' = entering (flip if reversed)

# CAM-005. A person who stops on the line and shuffles used to emit IN/OUT/IN/OUT forever.
# BAND    - how far past the line (in frame fractions) a track must travel before the crossing
#           is confirmed. Hysteresis, not a bare comparison.
# COOLDOWN- minimum seconds between two counted crossings of the SAME track.
BAND = float(os.environ.get("CROSS_BAND", "0.04"))
COOLDOWN_S = float(os.environ.get("CROSS_COOLDOWN_S", "2.0"))
EVICT_S = float(os.environ.get("TRACK_EVICT_S", "30"))     # D1: forget tracks unseen this long
PURGE_DAYS = int(os.environ.get("BUFFER_PURGE_DAYS", "3")) # D2: delete acked rows older than this

if not API_KEY:
    raise SystemExit("API_KEY is required - the cloud rejects unauthenticated agents (findings C2)")

db = sqlite3.connect("buffer.db", check_same_thread=False)
db.execute(
    "CREATE TABLE IF NOT EXISTS q ("
    "  id TEXT PRIMARY KEY, ts INTEGER, direction TEXT, sent INTEGER DEFAULT 0, acked_at INTEGER)"
)
db.commit()
lock = threading.Lock()

state = {"last_frame_ts": 0, "camera_ok": False}


def queue_depth():
    with lock:
        return db.execute("SELECT COUNT(*) FROM q WHERE sent=0").fetchone()[0]


def enqueue(direction):
    with lock:
        db.execute(
            "INSERT OR IGNORE INTO q (id, ts, direction) VALUES (?,?,?)",
            (str(uuid.uuid4()), int(time.time() * 1000), direction),
        )
        db.commit()
    print(f"{direction.upper()}  ({int(time.time())})", flush=True)


def push_once():
    """Send one batch. Returns (sent_count, more_waiting). Raises on network failure."""
    headers = {"x-api-key": API_KEY}
    with lock:
        rows = db.execute("SELECT id, ts, direction FROM q WHERE sent=0 ORDER BY ts LIMIT 200").fetchall()
    if not rows:
        return 0, False
    payload = [
        {"id": r[0], "ts": r[1], "direction": r[2], "store_id": STORE_ID,
         "adapter": "RTSP_CV", "agent_version": AGENT_VERSION}
        for r in rows
    ]
    res = requests.post(f"{CLOUD}/api/v1/counts", json=payload, headers=headers, timeout=15)
    if not res.ok:
        raise RuntimeError(f"HTTP {res.status_code}: {res.text[:120]}")
    ack = int(time.time())
    with lock:
        db.executemany("UPDATE q SET sent=1, acked_at=? WHERE id=?", [(ack, r[0]) for r in rows])
        db.commit()
    return len(rows), len(rows) == 200


def flush(timeout_s=30):
    """Drain the queue before exiting. Matters when the source is a finite video file:
    the pusher sleeps between rounds, so a short clip would otherwise end with events
    still sitting unsent in buffer.db."""
    deadline = time.time() + timeout_s
    total = 0
    while time.time() < deadline:
        try:
            n, more = push_once()
        except Exception as e:
            print("flush retry:", e, flush=True)
            time.sleep(2)
            continue
        total += n
        if not more:
            break
    print(f"flushed {total} event(s) to cloud", flush=True)
    return total


def pusher():
    headers = {"x-api-key": API_KEY}
    backoff = 5
    while True:
        try:
            with lock:
                rows = db.execute("SELECT id, ts, direction FROM q WHERE sent=0 ORDER BY ts LIMIT 200").fetchall()
            if rows:
                payload = [
                    {
                        "id": r[0],
                        "ts": r[1],
                        "direction": r[2],
                        "store_id": STORE_ID,
                        "adapter": "RTSP_CV",
                        "agent_version": AGENT_VERSION,
                    }
                    for r in rows
                ]
                res = requests.post(f"{CLOUD}/api/v1/counts", json=payload, headers=headers, timeout=15)
                if res.ok:
                    now = int(time.time())
                    with lock:
                        db.executemany(
                            "UPDATE q SET sent=1, acked_at=? WHERE id=?", [(now, r[0]) for r in rows]
                        )
                        db.commit()
                    backoff = 5
                elif res.status_code in (401, 403):
                    # Config error, not a transient one. Keep the events, stop hammering.
                    print(f"push rejected {res.status_code}: check API_KEY", flush=True)
                    backoff = min(backoff * 2, 300)
                else:
                    backoff = min(backoff * 2, 300)
        except Exception as e:  # network down, DNS, TLS - keep the queue, retry later
            print("push retry:", e, flush=True)
            backoff = min(backoff * 2, 300)
        time.sleep(backoff if backoff > 5 else 10)


def purger():
    """D2: buffer.db grew forever because acked rows were only marked, never deleted."""
    while True:
        cutoff = int(time.time()) - PURGE_DAYS * 86400
        try:
            with lock:
                db.execute("DELETE FROM q WHERE sent=1 AND acked_at IS NOT NULL AND acked_at < ?", (cutoff,))
                db.commit()
        except Exception as e:
            print("purge failed:", e, flush=True)
        time.sleep(6 * 3600)


def heartbeat():
    headers = {"x-api-key": API_KEY}
    while True:
        try:
            fresh = state["last_frame_ts"] and (time.time() - state["last_frame_ts"] < 10)
            requests.post(
                f"{CLOUD}/api/v1/heartbeat",
                json={
                    "store_id": STORE_ID,
                    "agent_id": os.environ.get("AGENT_ID", "edge-1"),
                    "queue_depth": queue_depth(),
                    "camera_ok": bool(fresh),
                    "last_frame_ts": int(state["last_frame_ts"] * 1000) or None,
                    "agent_version": AGENT_VERSION,
                },
                headers=headers,
                timeout=15,
            )
        except Exception:
            pass  # the cloud noticing the gap IS the alert; a failed heartbeat must not crash counting
        time.sleep(60)


def main():
    threading.Thread(target=pusher, daemon=True).start()
    threading.Thread(target=heartbeat, daemon=True).start()
    threading.Thread(target=purger, daemon=True).start()

    model = YOLO("yolov8n.pt")
    # The counting rule lives in crossing.py so it can be tested without a camera.
    # Run those tests with: python3 agent/test_crossing.py
    counter = CrossingCounter(
        line_y=LINE_Y, band=BAND, cooldown_s=COOLDOWN_S, in_dir=IN_DIR, evict_s=EVICT_S
    )

    # Which clock drives the cooldown and the track eviction?
    #
    # Live stream  -> wall clock. One frame arrives per real second, so they agree.
    # Video file   -> MEDIA time (frame index / fps), because a file replays as fast as the
    #                 machine can decode. This clip runs 2.8x faster than real time here, and
    #                 with a wall-clock cooldown the second genuine crossing was silently
    #                 dropped. The roadmap's accuracy gate replays recorded ground-truth
    #                 clips, so counts must not depend on decode speed.
    fps = None
    if not str(SOURCE).startswith("rtsp://"):
        probe = cv2.VideoCapture(SOURCE)
        fps = probe.get(cv2.CAP_PROP_FPS) or None
        probe.release()
        if fps and fps > 0:
            print(f"file source: using media time at {fps:.2f} fps", flush=True)
        else:
            fps = None

    print(f"source={SOURCE!r}  line_y={LINE_Y}  in_dir={IN_DIR}  store={STORE_ID}", flush=True)
    frame_no = 0
    for res in model.track(SOURCE, stream=True, persist=True, classes=[0], tracker="bytetrack.yaml", verbose=False):
        frame_no += 1
        now = (frame_no / fps) if fps else time.time()
        # Health telemetry stays on the WALL clock even when counting uses media time,
        # or "camera is fresh" would be judged against a clip's internal timeline.
        state["last_frame_ts"] = time.time()
        state["camera_ok"] = True
        counter.evict(now)

        if res.boxes is None or res.boxes.id is None:
            continue

        h = res.orig_shape[0]
        for box, tid in zip(res.boxes.xyxy.cpu().numpy(), res.boxes.id.cpu().numpy().astype(int)):
            cy = ((box[1] + box[3]) / 2) / h
            direction = counter.update(int(tid), cy, now)
            if direction:
                enqueue(direction)

    # Reached only when the source ends (a video file). A live RTSP stream never gets here.
    flush()


if __name__ == "__main__":
    main()
