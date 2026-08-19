"""Directional line-crossing state machine.

Split out of counter.py so it can be tested without a camera, a GPU or ultralytics.
This is the piece the +/-5% accuracy gate (PRD-v1 G3) actually rests on, so it is the
piece that needs a test.

The rule (PRD-v1 CAM-004 / CAM-005):
  - the frame is divided into three zones by a hysteresis band around the line
        cy <  line - band   -> side -1
        cy >  line + band   -> side +1
        otherwise           -> 0, undecided
  - a count is emitted only when a track moves from a decided side to the OPPOSITE
    decided side. Drifting into the band and back out the same way emits nothing.
  - the same track cannot count twice within `cooldown_s`.
"""


class CrossingCounter:
    """`axis` decides which way the line lies, and therefore which coordinate the
    caller feeds to update():

        axis="horizontal"  a line across the frame; feed cy; in_dir "down"/"up"
        axis="vertical"    a line up the frame;    feed cx; in_dir "right"/"left"

    This matters more than it looks. On 14 Aug at the store a person walked
    left-to-right past the camera repeatedly and almost nothing counted, which
    read like a broken counter. A horizontal line cannot be crossed by
    left-right movement - the geometry was wrong, not the rule. Whichever way
    customers actually travel through the frame decides the axis, and getting it
    wrong looks exactly like a bug.
    """

    def __init__(self, line_y=0.5, band=0.04, cooldown_s=2.0, in_dir="down",
                 evict_s=30.0, axis="horizontal", line_pos=None):
        # line_y is kept as the name for the horizontal case because .env, the
        # docs and counter.py all already use it.
        self.line_y = line_pos if line_pos is not None else line_y
        self.band = band
        self.cooldown_s = cooldown_s
        self.axis = axis
        self.in_dir = in_dir
        self.evict_s = evict_s
        self.tracks = {}

    @property
    def positive_dir(self):
        """Which in_dir value corresponds to an increasing coordinate: down the
        frame when horizontal, right across it when vertical."""
        return "down" if self.axis == "horizontal" else "right"

    def side_of(self, cy):
        if cy < self.line_y - self.band:
            return -1
        if cy > self.line_y + self.band:
            return 1
        return 0

    def evict(self, now):
        """D1: stop the per-track dict growing for the life of a 24x7 process."""
        for tid in [t for t, s in self.tracks.items() if now - s["seen"] > self.evict_s]:
            del self.tracks[tid]

    def update(self, tid, cy, now):
        """Feed one observation. Returns 'in', 'out', or None."""
        side = self.side_of(cy)
        st = self.tracks.get(tid)
        if st is None:
            # -inf, not 0.0: with 0.0 the cooldown check would swallow a track's FIRST
            # crossing whenever the clock is near zero (and it silently depends on
            # time.time() being large, which a test clock is not).
            self.tracks[tid] = {"side": side, "last_count": float("-inf"), "seen": now}
            return None

        st["seen"] = now
        if side == 0 or side == st["side"]:
            return None

        emitted = None
        if now - st["last_count"] >= self.cooldown_s:
            # Increasing coordinate: down the frame (horizontal) or right (vertical).
            increasing = st["side"] == -1 and side == 1
            in_is_positive = self.in_dir == self.positive_dir
            if increasing:
                emitted = "in" if in_is_positive else "out"
            else:
                emitted = "out" if in_is_positive else "in"
            st["last_count"] = now
        st["side"] = side
        return emitted
