#!/usr/bin/env python3
"""Score a recorded clip against a manual count, and pick the counting line.

    python score.py walk.mp4                       score against walk.truth.json
    python score.py clip-102.mp4 --in 14 --out 11  score against a hand count
    python score.py clip-102.mp4 --sweep           try every line position, rank them
    python score.py clip-102.mp4 --line-y 0.42 --in-dir up

Gate G2/G3 in ROADMAP-v1 requires counts to be scored against ground truth.
`findings-2026-08-01.md` B5 recorded on 1 Aug that no ground-truth sheet or
scorer existed, so neither gate could be scored at all. This is that scorer.

Two jobs:

1. **Score.** Replay a clip through the exact CrossingCounter that runs live and
   compare with a human count of the same footage. Absolute error, not a vibe.

2. **Calibrate.** `--sweep` replays once, caches every track's path, then scores
   every candidate line position and direction offline. Choosing LINE_Y by
   staring at a still frame is guesswork; this measures it.

Media time is used throughout, so a clip scores identically on a fast laptop and
a slow store PC. A wall clock made the same clip score differently on different
machines - the defect this file's twin in counter.py was fixed for.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

import cv2
from ultralytics import YOLO

from crossing import CrossingCounter

HERE = Path(__file__).resolve().parent


def trace(video, conf=0.25):
    """One decode pass. Returns fps and {track_id: [(t_seconds, cy_fraction), ...]}."""
    probe = cv2.VideoCapture(video)
    fps = probe.get(cv2.CAP_PROP_FPS)
    probe.release()
    fps = fps if fps and 0 < fps < 120 else 12.0

    model = YOLO("yolov8n.pt")
    paths, n = {}, 0
    for res in model.track(video, stream=True, persist=True, classes=[0],
                           tracker="bytetrack.yaml", verbose=False, conf=conf):
        n += 1
        t = n / fps
        if res.boxes is None or res.boxes.id is None:
            continue
        h, w = res.orig_shape[0], res.orig_shape[1]
        ids = res.boxes.id.cpu().numpy().astype(int)
        for box, tid in zip(res.boxes.xyxy.cpu().numpy(), ids):
            cy = float((box[1] + box[3]) / 2) / h
            cx = float((box[0] + box[2]) / 2) / w
            paths.setdefault(int(tid), []).append((t, cy, cx))
    return fps, n, paths


def replay(paths, line_y, in_dir, band=0.04, cooldown=2.0, evict=30.0,
           axis="horizontal"):
    """Feed cached paths through the live counting rule. No decoding, so a sweep
    of 40 line positions costs one video pass, not 40."""
    counter = CrossingCounter(line_y=line_y, band=band, cooldown_s=cooldown,
                              in_dir=in_dir, evict_s=evict, axis=axis)
    i = 1 if axis == "horizontal" else 2
    events = [(t, tid, pt[i]) for tid, pts in paths.items() for pt in pts
              for t in (pt[0],)]
    events.sort()
    ins = outs = 0
    last_evict = 0.0
    for t, tid, cy in events:
        if t - last_evict > 5:
            counter.evict(t)
            last_evict = t
        d = counter.update(tid, cy, t)
        if d == "in":
            ins += 1
        elif d == "out":
            outs += 1
    return ins, outs


def main():
    ap = argparse.ArgumentParser(description="score a clip against ground truth")
    ap.add_argument("video")
    ap.add_argument("--in", dest="truth_in", type=int, help="true IN count")
    ap.add_argument("--out", dest="truth_out", type=int, help="true OUT count")
    ap.add_argument("--line-y", type=float, default=0.5)
    ap.add_argument("--in-dir", default="down", choices=["down", "up"])
    ap.add_argument("--band", type=float, default=0.04)
    ap.add_argument("--cooldown", type=float, default=2.0)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--sweep", action="store_true",
                    help="score every line position and direction, best first")
    a = ap.parse_args()

    video = a.video if Path(a.video).exists() else str(HERE / a.video)
    if not Path(video).exists():
        sys.exit(f"no such clip: {a.video}")

    truth = {}
    tf = Path(video).with_suffix("").as_posix() + ".truth.json"
    if a.truth_in is not None or a.truth_out is not None:
        truth = {"in": a.truth_in, "out": a.truth_out}
    elif Path(tf).exists():
        truth = json.loads(Path(tf).read_text()).get("expected", {})
        print(f"ground truth from {Path(tf).name}: {truth}")

    print(f"decoding {Path(video).name} ...")
    fps, frames, paths = trace(video, conf=a.conf)
    lives = sorted(p[-1][0] - p[0][0] for p in paths.values() if len(p) > 1)
    print(f"  {frames} frames at {fps:.1f} fps = {frames/fps:.1f}s of footage")
    print(f"  {len(paths)} track identities, median life "
          f"{statistics.median(lives):.1f}s" if lives else "  no tracks")

    if a.sweep:
        print("\nline sweep - every candidate position, best first")
        print("  line_y  in_dir   IN  OUT   error")
        rows = []
        for i in range(10, 91, 2):
            ly = i / 100
            for d in ("down", "up"):
                ins, outs = replay(paths, ly, d, a.band, a.cooldown)
                err = None
                if truth.get("in") is not None:
                    err = abs(ins - truth["in"]) + abs(outs - (truth.get("out") or 0))
                rows.append((err if err is not None else 999, ly, d, ins, outs))
        rows.sort(key=lambda r: (r[0], abs(r[1] - 0.5)))
        for err, ly, d, ins, outs in rows[:12]:
            e = "-" if err == 999 else f"{err} off"
            print(f"   {ly:.2f}   {d:<5}  {ins:3d}  {outs:3d}   {e}")
        best = rows[0]
        print(f"\nbest: LINE_Y={best[1]:.2f}  IN_DIR={best[2]}")
        print("Put those two in .env, then run counter.py.")
        if truth.get("in") is None:
            print("No ground truth given, so 'best' here only means 'closest to "
                  "centre'. Hand-count the clip and pass --in/--out to make it mean "
                  "something.")
        return 0

    ins, outs = replay(paths, a.line_y, a.in_dir, a.band, a.cooldown)
    print(f"\ncounted at line_y={a.line_y} in_dir={a.in_dir}:  IN {ins}   OUT {outs}")
    if truth.get("in") is None:
        print("No ground truth supplied - this is a count, not a score. "
              "Watch the clip, count the people, pass --in/--out.")
        return 0

    ti, to = truth.get("in") or 0, truth.get("out") or 0
    err_in = abs(ins - ti) / ti * 100 if ti else (0 if ins == 0 else 100)
    total_t, total_c = ti + to, ins + outs
    err_tot = abs(total_c - total_t) / total_t * 100 if total_t else 0
    print(f"truth:  IN {ti}   OUT {to}")
    print(f"error:  IN {err_in:.1f}%   overall {err_tot:.1f}%")
    print()
    if err_tot <= 5:
        print("PASS gate G3 - within the +/-5% pilot target (PRD-v1 s5).")
    elif err_tot <= 10:
        print("PASS gate G2 (>=90% prototype) but NOT G3. Sweep the line, then "
              "re-score before calling the pilot ready.")
    else:
        print("FAIL both gates. Sweep the line first; if the best line is still "
              "outside 10%, the camera position is wrong, not the code.")
    return 0 if err_tot <= 10 else 1


if __name__ == "__main__":
    sys.exit(main())
