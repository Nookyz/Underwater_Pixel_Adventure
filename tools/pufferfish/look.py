"""Draws the eyes that look around, as an overlay for the idle animation.   python tools/pufferfish/look.py

Only the pixels that differ from the approved idle frames are kept, so nothing else is redrawn.
Rows are directions, clockwise from "ahead"; columns are the frames of idle.
"""

import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

from build import OUT, SIZE, game_frame, idle

DIRECTIONS = 8
AHEAD, BACK, UP_DOWN = 1.4, 4.5, 1.3  # how far the rig's gaze goes each way
BOX = 192, 132, 90, 60  # left, top, width, height of the eyes in the frame


def gaze(row):
    turn = math.tau * row / DIRECTIONS
    ahead, down = math.cos(turn), math.sin(turn)
    return ahead * (AHEAD if ahead > 0 else BACK), -down * UP_DOWN


def main():
    poses = list(idle())
    looks = [dict(pose, gaze=gaze(row)) for row in range(DIRECTIONS) for pose in poses]
    x, y, w, h = BOX
    sheet = Image.new("RGBA", (w * len(poses), h * DIRECTIONS))
    with ProcessPoolExecutor(12) as pool:
        frames = [np.array(f.convert("RGBA")) for f in pool.map(game_frame, looks)]
    approved = Image.open(OUT / "spritesheets/idle.png").convert("RGBA")
    for i, frame in enumerate(frames):
        column, row = i % len(poses), i // len(poses)
        base = np.array(approved.crop((column * SIZE, 0, (column + 1) * SIZE, SIZE)))
        changed = (frame != base).any(axis=2)
        inside = np.zeros_like(changed)
        inside[y : y + h, x : x + w] = True
        if (changed & ~inside).any():
            raise SystemExit("The eyes do not fit into BOX")
        frame[~changed] = 0
        sheet.paste(Image.fromarray(frame).crop((x, y, x + w, y + h)), (column * w, row * h))
    sheet.save(OUT / "spritesheets/idle_look.png", optimize=True)


if __name__ == "__main__":
    main()
