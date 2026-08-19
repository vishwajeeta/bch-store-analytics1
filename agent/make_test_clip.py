#!/usr/bin/env python3
"""Build a synthetic walk-through clip with a KNOWN ground truth.

    python make_test_clip.py

Writes `walk.mp4` and `walk.truth.json` next to this file.

Why this exists: every other test in this repo needs footage, and until a camera
is aimed at a doorway there is none. A synthetic clip cannot prove the store's
lighting or angle works - only real footage does that. What it *can* prove is
that the rig itself is sound: that storetest.py runs, that counter.py counts the
right number, and that the accuracy gate has something to score against. That
has to be true before the store visit, not discovered during it.

The people are real person crops taken out of ultralytics' own bus.jpg, not
rectangles - a box detector will not fire on a grey rectangle, so a rectangle
would prove nothing.

Ground truth written by construction: 3 IN, 1 OUT.
"""
import json
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
W, H, FPS = 640, 360, 12
LINE_Y = 0.5

# One walker: (first frame, last frame, start y-fraction, end y-fraction, x-fraction, scale)
# Down = IN, up = OUT, matching the default IN_DIR in .env.example.
WALKERS = [
    (10, 70, 0.05, 0.95, 0.30, 1.00),    # IN
    (60, 130, 0.05, 0.95, 0.60, 0.85),   # IN
    (140, 205, 0.95, 0.05, 0.45, 0.95),  # OUT
    (215, 300, 0.05, 0.95, 0.70, 0.90),  # IN, slower - crosses the line mid-walk
]
TRUTH = {"in": 3, "out": 1}


def person_crops():
    """Cut real people out of bus.jpg, then KEEP ONLY the ones the detector still
    fires on after being shrunk to walker size and pasted on the floor.

    The first version of this file skipped that second step. One of the four crops
    was a partly occluded figure that detected fine at full resolution and not at
    all at 120 px, so walker 4 was invisible and score.py reported 2 IN against a
    truth of 3. Nothing was wrong with the counting code - the fixture was lying.
    A test fixture that is not itself verified produces false failures, and a false
    failure the day before a store visit is expensive."""
    from ultralytics import YOLO
    import ultralytics

    assets = Path(ultralytics.__file__).resolve().parent / "assets"
    model = YOLO("yolov8n.pt")
    candidates = []
    for name in ("bus.jpg", "zidane.jpg"):
        p = assets / name
        if not p.exists():
            continue
        img = cv2.imread(str(p))
        res = model(img, classes=[0], verbose=False)[0]
        if res.boxes is None:
            continue
        for box in res.boxes.xyxy.cpu().numpy():
            x1, y1, x2, y2 = (int(v) for v in box)
            if (x2 - x1) < 40 or (y2 - y1) < 90:
                continue
            candidates.append(img[y1:y2, x1:x2].copy())

    bg = floor_background()
    good = []
    for crop in candidates:
        # Smallest size any walker is drawn at, i.e. the hardest case in the clip.
        probe = bg.copy()
        paste(probe, crop, W * 0.5, H * 0.3, 90 * 0.85)
        r = model(probe, classes=[0], verbose=False)[0]
        # EXACTLY one, not "at least one". A crop cut from a crowd can carry a
        # sliver of the next person, and YOLO then finds two people in one pasted
        # figure. That gave two track IDs for one walker and a phantom OUT, so the
        # fixture failed a correct counter a second time.
        #
        # The same thing happens for real: a bicycle showroom is mostly glass and
        # mirrors, and a reflected customer is a genuine second detection. That is
        # a camera-aiming problem (keep glass out of frame, or mask it), not a code
        # one, and it is worth checking on tomorrow's annot-*.jpg images.
        if r.boxes is not None and len(r.boxes) == 1:
            good.append(crop)

    if len(good) < 2:
        raise SystemExit(
            f"only {len(good)} usable person crop(s) survived the size check - "
            f"the clip would not exercise the counter"
        )
    print(f"{len(good)} of {len(candidates)} crops detect at walker size")
    return good


def floor_background():
    """A plausible store floor: tiles plus a little noise, so the detector is not
    working against a flat colour it would never see in reality."""
    bg = np.full((H, W, 3), 190, np.uint8)
    for y in range(0, H, 45):
        cv2.line(bg, (0, y), (W, y), (168, 168, 172), 1)
    for x in range(0, W, 45):
        cv2.line(bg, (x, 0), (x, H), (168, 168, 172), 1)
    cv2.rectangle(bg, (0, 0), (W, 40), (150, 150, 155), -1)     # a wall band
    bg = cv2.add(bg, np.random.randint(0, 12, bg.shape, dtype=np.uint8))
    return bg


def paste(frame, crop, cx, cy, target_h):
    scale = target_h / crop.shape[0]
    w = max(8, int(crop.shape[1] * scale))
    h = max(8, int(target_h))
    small = cv2.resize(crop, (w, h))
    x1, y1 = int(cx - w / 2), int(cy - h / 2)
    x2, y2 = x1 + w, y1 + h
    fx1, fy1, fx2, fy2 = max(0, x1), max(0, y1), min(W, x2), min(H, y2)
    if fx1 >= fx2 or fy1 >= fy2:
        return
    frame[fy1:fy2, fx1:fx2] = small[fy1 - y1:fy2 - y1, fx1 - x1:fx2 - x1]


def main():
    crops = person_crops()
    bg = floor_background()
    total = max(w[1] for w in WALKERS) + 20
    out = HERE / "walk.mp4"
    vw = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))

    for f in range(total):
        frame = bg.copy()
        for i, (f0, f1, y0, y1, xf, sc) in enumerate(WALKERS):
            if not (f0 <= f <= f1):
                continue
            t = (f - f0) / max(f1 - f0, 1)
            cy = (y0 + (y1 - y0) * t) * H
            # Perspective: someone further up the frame is further away, so smaller.
            target_h = (90 + 70 * (cy / H)) * sc
            paste(frame, crops[i % len(crops)], xf * W, cy, target_h)
        cv2.line(frame, (0, int(LINE_Y * H)), (W, int(LINE_Y * H)), (0, 0, 255), 1)
        vw.write(frame)
    vw.release()

    truth = {
        "file": out.name, "frames": total, "fps": FPS,
        "width": W, "height": H, "line_y": LINE_Y, "in_dir": "down",
        "expected": TRUTH,
        "note": "counted by construction: each walker crosses line_y exactly once",
    }
    (HERE / "walk.truth.json").write_text(json.dumps(truth, indent=2))
    print(f"wrote {out}  ({total} frames, {total/FPS:.1f}s)")
    print(f"wrote {HERE / 'walk.truth.json'}  expected {TRUTH}")


if __name__ == "__main__":
    main()
