"""Draws the eyes that look around, as an overlay for the idle animation.   python tools/pufferfish/look.py

Rows are directions, clockwise from "ahead"; columns are the frames of idle.
"""

import math

from build import idle
from overlay import save_overlay

DIRECTIONS = 8
AHEAD, BACK, UP_DOWN = 1.4, 4.5, 1.3  # how far the rig's gaze goes each way
BOX = 192, 132, 90, 60  # left, top, width, height of the eyes in the frame


def gaze(row):
    turn = math.tau * row / DIRECTIONS
    ahead, down = math.cos(turn), math.sin(turn)
    return ahead * (AHEAD if ahead > 0 else BACK), -down * UP_DOWN


if __name__ == "__main__":
    save_overlay("idle", list(idle()), [dict(gaze=gaze(row)) for row in range(DIRECTIONS)], BOX, "idle_look")
