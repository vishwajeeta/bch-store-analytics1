#!/usr/bin/env python3
"""Preflight for the BCH edge agent. Run this BEFORE counter.py.

    python preflight.py

It tests every link in the chain separately and tells you which one is broken,
instead of counter.py dying with one opaque traceback. Order matters: each check
only makes sense if the one above it passed.

    1  config present
    2  cloud reachable
    3  API key accepted          <- most common failure
    4  camera host reachable
    5  RTSP port open
    6  RTSP stream negotiates    <- second most common (wrong path or credentials)
    7  OpenCV can decode frames  <- H.265+ usually fails here
    8  YOLO model loads

Exit code 0 only if every check passes.
"""
import os
import socket
import subprocess
import sys
import time
from urllib.parse import urlparse

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GREEN, RED, YELL, DIM, RESET = "\033[32m", "\033[31m", "\033[33m", "\033[2m", "\033[0m"
results = []


def report(name, ok, detail="", fix=""):
    mark = f"{GREEN}PASS{RESET}" if ok else f"{RED}FAIL{RESET}"
    print(f"  [{mark}] {name}")
    if detail:
        print(f"         {DIM}{detail}{RESET}")
    if not ok and fix:
        print(f"         {YELL}fix: {fix}{RESET}")
    results.append(ok)
    return ok


print("\nBCH edge agent preflight\n" + "-" * 60)

# 1 ---------------------------------------------------------------- config
RTSP = os.environ.get("RTSP_URL", "")
CLOUD = os.environ.get("CLOUD_URL", "")
API_KEY = os.environ.get("API_KEY", "")
STORE_ID = os.environ.get("STORE_ID", "store-1")

missing = [n for n, v in [("RTSP_URL", RTSP), ("CLOUD_URL", CLOUD), ("API_KEY", API_KEY)] if not v]
if not report(
    "1. config present",
    not missing,
    f"store={STORE_ID} cloud={CLOUD or '(unset)'}",
    f"missing in .env: {', '.join(missing)} - copy .env.example to .env and fill it",
):
    print("\nStopping: nothing else can be tested without config.\n")
    sys.exit(1)

# 2 ------------------------------------------------------------ cloud reach
import requests  # noqa: E402  (after config check so the error is about config first)

try:
    r = requests.get(f"{CLOUD}/login", timeout=15)
    report("2. cloud reachable", r.status_code < 500, f"GET {CLOUD}/login -> {r.status_code}")
except Exception as e:
    report("2. cloud reachable", False, str(e), "check CLOUD_URL and this machine's internet")

# 3 -------------------------------------------------------------- api key
try:
    r = requests.post(
        f"{CLOUD}/api/v1/heartbeat",
        json={"agent_id": "preflight", "queue_depth": 0, "camera_ok": False},
        headers={"x-api-key": API_KEY},
        timeout=20,
    )
    if r.status_code == 200:
        report("3. API key accepted", True, f"heartbeat 200, store={r.json().get('store_id')}")
    elif r.status_code == 401:
        report("3. API key accepted", False, "401 unauthorized", "API_KEY does not match STORE_KEYS in Vercel")
    elif r.status_code == 503:
        report("3. API key accepted", False, "503 not configured", "STORE_KEYS is not set on the server")
    else:
        report("3. API key accepted", False, f"HTTP {r.status_code}: {r.text[:120]}")
except Exception as e:
    report("3. API key accepted", False, str(e))

# ---- camera checks. RTSP_URL may also be a webcam index or a file, for bench tests.
is_stream = RTSP.startswith("rtsp://")
host, port = None, 554
if is_stream:
    u = urlparse(RTSP)
    host, port = u.hostname, u.port or 554

# 4 --------------------------------------------------------- host reachable
if is_stream:
    ok = False
    detail = ""
    try:
        t0 = time.time()
        s = socket.create_connection((host, port), timeout=5)
        s.close()
        ok = True
        detail = f"{host}:{port} answered in {int((time.time()-t0)*1000)} ms"
    except Exception as e:
        detail = f"{host}:{port} - {e}"
    report(
        "4. camera/NVR reachable",
        ok,
        detail,
        "this machine must be on the SAME LAN as the recorder; check the IP and that nothing blocks the port",
    )
else:
    report("4. camera/NVR reachable", True, f"local source '{RTSP}' - skipping network checks")

# 5/6 ------------------------------------------------------- rtsp negotiate
if is_stream:
    ffprobe = subprocess.run(
        ["ffprobe", "-v", "error", "-rtsp_transport", "tcp",
         "-select_streams", "v:0", "-show_entries",
         "stream=codec_name,width,height,avg_frame_rate", "-of", "default=nw=1",
         "-timeout", "8000000", RTSP],
        capture_output=True, text=True,
    )
    out = (ffprobe.stdout or "").strip()
    err = (ffprobe.stderr or "").strip()
    ok = ffprobe.returncode == 0 and "codec_name" in out
    report(
        "5. RTSP stream negotiates",
        ok,
        out.replace("\n", "  ") if ok else err[:200],
        "401 = wrong user/password; 404 = wrong channel path. Hikvision NVR paths are "
        "/Streaming/Channels/101 (ch1 main), 102 (ch1 sub), 201 (ch2 main) ...",
    )
    if ok and "hevc" in out:
        print(f"         {YELL}note: stream is H.265/HEVC. Decoding is heavier and H.265+ often "
              f"stalls OpenCV. Prefer a dedicated H.264 analytics profile.{RESET}")

# 7 ------------------------------------------------------------ opencv read
try:
    import cv2

    src = RTSP
    if RTSP.isdigit():
        src = int(RTSP)
    cap = cv2.VideoCapture(src)
    got, shape, t0 = 0, None, time.time()
    while got < 5 and time.time() - t0 < 20:
        ok_frame, frame = cap.read()
        if not ok_frame:
            break
        got += 1
        shape = frame.shape
    cap.release()
    report(
        "7. OpenCV decodes frames",
        got >= 5,
        f"read {got} frames" + (f", {shape[1]}x{shape[0]}" if shape else ""),
        "stream negotiates but will not decode - almost always H.265+ or a bitrate too low. "
        "Create an H.264 analytics profile on this channel.",
    )
except Exception as e:
    report("7. OpenCV decodes frames", False, str(e))

# 8 ------------------------------------------------------------ model loads
try:
    from ultralytics import YOLO

    t0 = time.time()
    YOLO("yolov8n.pt")
    report("8. YOLO model loads", True, f"yolov8n ready in {time.time()-t0:.1f}s")
except Exception as e:
    report("8. YOLO model loads", False, str(e), "pip install -r requirements.txt")

# ---------------------------------------------------------------- summary
print("-" * 60)
passed, total = sum(results), len(results)
if passed == total:
    print(f"{GREEN}All {total} checks passed. You can start counter.py.{RESET}\n")
    sys.exit(0)
print(f"{RED}{total - passed} of {total} checks failed.{RESET} "
      "Fix the FIRST failure above, then run preflight again.\n")
sys.exit(1)
