"""Draws the eyes in a mood, as overlays for idle and swim.   python tools/pufferfish/mood.py [idle|swim]

Columns are the frames of the animation. Rows of idle: thoughtful and surprised, each in the
directions of look.py, then happy. Rows of swim: thoughtful, surprised, happy.
"""

import sys

from build import idle, swim
from look import DIRECTIONS, gaze
from overlay import save_overlay

THOUGHTFUL = dict(lid=0.3, cheek=0.3)
SURPRISED = dict(pupil=0.55)
HAPPY = dict(lid=1.1, glad=60)  # over 1: shut without a gap
BOX = 186, 120, 102, 84  # around the same center as the box of look.py

if __name__ == "__main__":
    names = sys.argv[1:] or ["idle", "swim"]
    if "idle" in names:
        looking = [dict(mood, gaze=gaze(row)) for mood in (THOUGHTFUL, SURPRISED) for row in range(DIRECTIONS)]
        save_overlay("idle", list(idle()), looking + [HAPPY], BOX, "idle_mood")
    if "swim" in names:
        save_overlay("swim", list(swim()), [THOUGHTFUL, SURPRISED, HAPPY], BOX, "swim_mood")
