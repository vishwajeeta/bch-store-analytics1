#!/usr/bin/env python3
"""Live analytics in a browser tab, on this machine. No cloud, no deploy.

    python liveview.py                 D1 (channel 102) by default
    python liveview.py --channel 202   another camera
    python liveview.py --port 8800

Then open  http://localhost:8000

Shows the camera with detection boxes drawn, the counting line, and IN/OUT
counts that tick up as people cross. The line can be dragged in the browser and
the direction flipped, so the camera can be calibrated by watching rather than
by editing .env and restarting.

This is deliberately separate from counter.py:

    counter.py   headless, 24x7, buffers to SQLite, pushes to the cloud. What
                 actually runs the pilot.
    liveview.py  a window into the same pipeline, for a human standing in the
                 store. Counts nothing to the cloud and stores nothing.

Both use the SAME CrossingCounter, so what is seen here is what would be
counted for real - a viewer with its own counting rule would prove nothing.

Nothing is written anywhere. Close the terminal and it is gone.
"""
import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import cv2
from dotenv import load_dotenv
from ultralytics import YOLO

from crossing import CrossingCounter

HERE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(HERE, ".env"))

state = {
    "frame": None,          # latest annotated JPEG bytes
    "in": 0,
    "out": 0,
    "line_y": float(os.environ.get("LINE_Y", "0.5")),
    "in_dir": os.environ.get("IN_DIR", "down"),
    "conf": 0.35,
    "persons": 0,
    "tracks": {},           # tid -> [first_seen, last_seen]
    "fps": 0.0,
    "started": time.time(),
    "events": [],           # recent crossings, newest first
    "source": "",
}
lock = threading.Lock()


def pipeline(url):
    """Decode, detect, track, count. Redraws the line every frame so the browser
    slider takes effect immediately."""
    model = YOLO("yolov8n.pt")
    counter = CrossingCounter(
        line_y=state["line_y"],
        band=float(os.environ.get("CROSS_BAND", "0.04")),
        cooldown_s=float(os.environ.get("CROSS_COOLDOWN_S", "2.0")),
        in_dir=state["in_dir"],
        evict_s=float(os.environ.get("TRACK_EVICT_S", "30")),
    )
    last, frames = time.time(), 0

    while True:
        try:
            for res in model.track(url, stream=True, persist=True, classes=[0],
                                   tracker="bytetrack.yaml", verbose=False,
                                   conf=state["conf"]):
                now = time.time()
                frames += 1
                if now - last >= 1.0:
                    with lock:
                        state["fps"] = round(frames / (now - last), 1)
                    frames, last = 0, now

                # The browser can move the line and flip direction mid-run. Push
                # those into the counter rather than rebuilding it, so track state
                # survives a calibration tweak.
                counter.line_y = state["line_y"]
                counter.in_dir = state["in_dir"]
                counter.evict(now)

                img = res.plot()
                h, w = img.shape[:2]
                y = int(state["line_y"] * h)
                cv2.line(img, (0, y), (w, y), (0, 0, 255), 2)
                arrow = 30 if state["in_dir"] == "down" else -30
                cv2.arrowedLine(img, (w - 40, y), (w - 40, y + arrow),
                                (0, 0, 255), 2, tipLength=0.4)
                cv2.putText(img, "IN", (w - 70, y + arrow),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

                n = 0
                if res.boxes is not None and res.boxes.id is not None:
                    ids = res.boxes.id.cpu().numpy().astype(int)
                    n = len(ids)
                    for box, tid in zip(res.boxes.xyxy.cpu().numpy(), ids):
                        cy = float((box[1] + box[3]) / 2) / h
                        with lock:
                            e = state["tracks"].setdefault(int(tid), [now, now])
                            e[1] = now
                        d = counter.update(int(tid), cy, now)
                        if d:
                            with lock:
                                state[d] += 1
                                state["events"].insert(0, {
                                    "dir": d, "tid": int(tid),
                                    "at": time.strftime("%H:%M:%S"),
                                })
                                del state["events"][12:]
                            print(f"{d.upper():4} track {tid}  "
                                  f"(in={state['in']} out={state['out']})", flush=True)

                good, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 75])
                if good:
                    with lock:
                        state["frame"] = buf.tobytes()
                        state["persons"] = n
                        # Drop tracks unseen for 30s so the "live identities"
                        # figure means what it says.
                        for tid in [k for k, v in state["tracks"].items()
                                    if now - v[1] > 30]:
                            del state["tracks"][tid]
        except Exception as e:
            print(f"stream error: {e} - reconnecting in 5s", flush=True)
            time.sleep(5)


PAGE = """<!doctype html><meta charset=utf-8>
<title>BCH live</title>
<style>
 :root{--bg:#0d1117;--fg:#e6edf3;--dim:#8b949e;--in:#3fb950;--out:#f85149;--card:#161b22}
 *{box-sizing:border-box}
 body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,system-ui,sans-serif}
 header{padding:12px 18px;border-bottom:1px solid #21262d;display:flex;
   justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px}
 h1{font-size:15px;margin:0;font-weight:600}
 .src{color:var(--dim);font-size:12px;font-family:ui-monospace,monospace}
 main{display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:16px;padding:16px;
   align-items:start}
 @media(max-width:820px){main{grid-template-columns:1fr}}
 img{width:100%;border-radius:8px;display:block;background:#000}
 .card{background:var(--card);border:1px solid #21262d;border-radius:8px;padding:14px;
   margin-bottom:12px}
 .n{font-size:40px;font-weight:700;line-height:1;font-variant-numeric:tabular-nums}
 .in{color:var(--in)} .out{color:var(--out)}
 .row{display:flex;gap:12px}
 .row>div{flex:1}
 label{display:block;color:var(--dim);font-size:11px;text-transform:uppercase;
   letter-spacing:.06em;margin-bottom:6px}
 input[type=range]{width:100%}
 button{background:#21262d;color:var(--fg);border:1px solid #30363d;border-radius:6px;
   padding:7px 10px;cursor:pointer;font-size:13px;width:100%}
 button:hover{background:#30363d}
 table{width:100%;border-collapse:collapse;font-size:12px}
 td{padding:3px 0;border-bottom:1px solid #21262d}
 td:last-child{text-align:right;color:var(--dim);font-family:ui-monospace,monospace}
 .k{color:var(--dim)}
 .v{text-align:right;font-family:ui-monospace,monospace}
</style>
<header>
  <h1>BCH store analytics — live</h1>
  <span class=src id=src></span>
</header>
<main>
  <img src="/stream.mjpg" alt="live camera">
  <div>
    <div class=card>
      <div class=row>
        <div><label>In</label><div class="n in" id=in>0</div></div>
        <div><label>Out</label><div class="n out" id=out>0</div></div>
      </div>
    </div>
    <div class=card>
      <label>Counting line — <span id=ly>0.50</span></label>
      <input type=range id=line min=5 max=95 value=50>
      <div style="height:8px"></div>
      <button id=flip>Flip direction (<span id=dir>down</span> = in)</button>
      <div style="height:8px"></div>
      <label>Detector confidence — <span id=cf>0.35</span></label>
      <input type=range id=conf min=15 max=70 value=35>
    </div>
    <div class=card>
      <table>
        <tr><td class=k>People in view</td><td class=v id=persons>0</td></tr>
        <tr><td class=k>Live identities</td><td class=v id=tracks>0</td></tr>
        <tr><td class=k>Frames / sec</td><td class=v id=fps>0</td></tr>
        <tr><td class=k>Running</td><td class=v id=up>0s</td></tr>
      </table>
    </div>
    <div class=card>
      <label>Recent crossings</label>
      <table id=ev></table>
    </div>
  </div>
</main>
<script>
const $=id=>document.getElementById(id);
async function poll(){
  try{
    const s=await (await fetch('/stats')).json();
    $('in').textContent=s.in; $('out').textContent=s.out;
    $('persons').textContent=s.persons; $('tracks').textContent=s.tracks;
    $('fps').textContent=s.fps; $('up').textContent=s.uptime;
    $('src').textContent=s.source; $('dir').textContent=s.in_dir;
    $('ev').innerHTML=s.events.map(e=>
      `<tr><td style="color:${e.dir=='in'?'#3fb950':'#f85149'}">${e.dir.toUpperCase()}</td>`+
      `<td>#${e.tid}</td><td>${e.at}</td></tr>`).join('')||
      '<tr><td class=k>nothing yet</td></tr>';
  }catch(e){}
}
setInterval(poll,700); poll();
$('line').oninput=e=>{const v=e.target.value/100;$('ly').textContent=v.toFixed(2);
  fetch('/set?line_y='+v)};
$('conf').oninput=e=>{const v=e.target.value/100;$('cf').textContent=v.toFixed(2);
  fetch('/set?conf='+v)};
$('flip').onclick=()=>fetch('/set?flip=1');
</script>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass  # the console is for IN/OUT lines, not HTTP noise

    def do_GET(self):
        u = urlparse(self.path)

        if u.path == "/":
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("content-type", "text/html; charset=utf-8")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if u.path == "/set":
            q = parse_qs(u.query)
            with lock:
                if "line_y" in q:
                    state["line_y"] = max(0.02, min(0.98, float(q["line_y"][0])))
                if "conf" in q:
                    state["conf"] = max(0.05, min(0.9, float(q["conf"][0])))
                if "flip" in q:
                    state["in_dir"] = "up" if state["in_dir"] == "down" else "down"
            self.send_response(204)
            self.end_headers()
            return

        if u.path == "/stats":
            with lock:
                up = int(time.time() - state["started"])
                body = json.dumps({
                    "in": state["in"], "out": state["out"],
                    "persons": state["persons"], "tracks": len(state["tracks"]),
                    "fps": state["fps"], "line_y": round(state["line_y"], 2),
                    "in_dir": state["in_dir"], "conf": round(state["conf"], 2),
                    "events": state["events"], "source": state["source"],
                    "uptime": f"{up//60}m {up%60}s" if up >= 60 else f"{up}s",
                }).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if u.path == "/stream.mjpg":
            self.send_response(200)
            self.send_header("content-type",
                             "multipart/x-mixed-replace; boundary=f")
            self.end_headers()
            try:
                while True:
                    with lock:
                        f = state["frame"]
                    if f:
                        self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\n"
                                         b"Content-Length: " + str(len(f)).encode()
                                         + b"\r\n\r\n" + f + b"\r\n")
                    time.sleep(0.05)
            except (BrokenPipeError, ConnectionResetError):
                return
            return

        self.send_response(404)
        self.end_headers()


def main():
    ap = argparse.ArgumentParser(description="live analytics viewer")
    ap.add_argument("--channel", default="102",
                    help="NVR channel: 102=D1 sub, 202=D2, 302=D3, 402=D4")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--source", help="override with any RTSP URL or video file")
    a = ap.parse_args()

    if a.source:
        url = a.source
    else:
        base = os.environ["RTSP_URL"].rsplit("/", 1)[0]
        url = f"{base}/{a.channel}"

    # The URL carries the password; show the channel, never the credential.
    state["source"] = a.source or f"NVR channel {a.channel}"

    threading.Thread(target=pipeline, args=(url,), daemon=True).start()

    print(f"\n  BCH live analytics — {state['source']}")
    print(f"  open  http://localhost:{a.port}\n")
    print("  Local only. Nothing is sent to the cloud and nothing is saved.")
    print("  Ctrl-C to stop.\n")
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nstopped")
