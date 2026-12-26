"""Draws the mouth that speaks, as overlays for idle and swim.   python tools/pufferfish/talk.py

Rows are the half open and the open mouth; columns are the frames of the animation.
"""

from build import idle, swim
from overlay import save_overlay

OPEN = 0.42, 0.88
BOX = 222, 180, 60, 60  # left, top, width, height of the mouth in the frame

if __name__ == "__main__":
    for name, poses in (("idle", idle), ("swim", swim)):
        save_overlay(name, list(poses()), [dict(talk=talk) for talk in OPEN], BOX, f"{name}_talk")
