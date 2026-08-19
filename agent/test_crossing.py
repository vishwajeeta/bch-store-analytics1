"""Tests for the crossing state machine. Run: python3 agent/test_crossing.py

These encode the scenarios PRD-v1 section 14 names as release gates -- hesitation,
re-entry, side-by-side, staff -- for the part that can be tested without a camera.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crossing import CrossingCounter  # noqa: E402

failures = []


def check(name, got, want):
    if got == want:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}: got {got!r}, want {want!r}")
        failures.append(name)


def walk(counter, tid, ys, t0=0.0, dt=0.1):
    """Feed a track along a path of y positions; return the events emitted."""
    out = []
    t = t0
    for y in ys:
        e = counter.update(tid, y, t)
        if e:
            out.append(e)
        t += dt
    return out


print("straightforward crossings")
c = CrossingCounter()
check("walks down = one IN", walk(c, 1, [0.20, 0.35, 0.50, 0.65, 0.80]), ["in"])
c = CrossingCounter()
check("walks up = one OUT", walk(c, 1, [0.80, 0.65, 0.50, 0.35, 0.20]), ["out"])

print("\nhesitation (CAM-005) -- the bug this replaced")
c = CrossingCounter()
# Someone stops on the line and shuffles: y oscillates across 0.5 inside the band.
shuffle = [0.20, 0.45, 0.51, 0.49, 0.52, 0.48, 0.53, 0.47, 0.51]
check("shuffling on the line emits nothing", walk(c, 1, shuffle), [])
c = CrossingCounter()
check("hesitate then commit = exactly one IN",
      walk(c, 1, [0.20, 0.48, 0.52, 0.49, 0.51, 0.80]), ["in"])
c = CrossingCounter()
check("approach and retreat, never crossing = nothing",
      walk(c, 1, [0.20, 0.40, 0.48, 0.40, 0.20]), [])

print("\ncooldown")
c = CrossingCounter(cooldown_s=2.0)
# Down then straight back up within the cooldown: the second crossing is suppressed.
check("in-then-out inside cooldown counts once",
      walk(c, 1, [0.20, 0.80, 0.20], t0=0.0, dt=0.1), ["in"])
c = CrossingCounter(cooldown_s=2.0)
# Same path but slowly: both crossings are real and both count.
check("in-then-out outside cooldown counts twice",
      walk(c, 1, [0.20, 0.80, 0.20], t0=0.0, dt=3.0), ["in", "out"])

print("\ntwo people at once")
c = CrossingCounter()
got = []
for t, (y1, y2) in enumerate([(0.20, 0.25), (0.45, 0.48), (0.80, 0.75)]):
    for tid, y in ((1, y1), (2, y2)):
        e = c.update(tid, y, t * 0.2)
        if e:
            got.append(e)
check("side-by-side pair = two INs", got, ["in", "in"])

print("\ndirection flip")
c = CrossingCounter(in_dir="up")
check("IN_DIR=up inverts the mapping", walk(c, 1, [0.20, 0.80]), ["out"])

print("\ntrack eviction (D1)")
c = CrossingCounter(evict_s=5.0)
c.update(1, 0.2, 0.0)
c.update(2, 0.2, 0.0)
c.update(2, 0.2, 100.0)
c.evict(100.0)
check("stale track dropped, live track kept", sorted(c.tracks.keys()), [2])

print("\nband edges")
c = CrossingCounter(line_y=0.5, band=0.04)
check("just above band is undecided", c.side_of(0.53), 0)
check("clear of band above", c.side_of(0.55), 1)
check("clear of band below", c.side_of(0.45), -1)

print("\nvertical line (added 14 Aug: left-right traffic past a camera)")
c = CrossingCounter(axis="vertical", in_dir="right")
check("walks right = one IN", walk(c, 1, [0.20, 0.35, 0.50, 0.65, 0.80]), ["in"])
c = CrossingCounter(axis="vertical", in_dir="right")
check("walks left = one OUT", walk(c, 1, [0.80, 0.65, 0.50, 0.35, 0.20]), ["out"])
c = CrossingCounter(axis="vertical", in_dir="left")
check("IN_DIR=left inverts it", walk(c, 1, [0.20, 0.80]), ["out"])
c = CrossingCounter(axis="vertical", in_dir="right", cooldown_s=2.0)
check("pacing back and forth inside cooldown counts once",
      walk(c, 1, [0.20, 0.80, 0.20], t0=0.0, dt=0.1), ["in"])
c = CrossingCounter(axis="vertical", in_dir="right")
check("shuffling on a vertical line emits nothing",
      walk(c, 1, [0.20, 0.45, 0.51, 0.49, 0.52, 0.48]), [])

print()
if failures:
    print(f"{len(failures)} FAILED: {', '.join(failures)}")
    sys.exit(1)
print("all crossing tests passed")
