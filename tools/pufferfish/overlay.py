"""Draws a changed detail of the hero as an overlay for an approved animation."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

from build import OUT, SIZE, game_frame


def save_overlay(animation, poses, changes, box, name):
    """Rows are the changes to the poses, columns the frames of the animation. Only the pixels that
    differ from the approved frames are kept; they must lie in the box (left, top, width, height)."""
    x, y, w, h = box
    sheet = Image.new("RGBA", (w * len(poses), h * len(changes)))
    with ProcessPoolExecutor(8) as pool:
        frames = list(pool.map(game_frame, [dict(pose, **change) for change in changes for pose in poses]))
    approved = Image.open(OUT / f"spritesheets/{animation}.png").convert("RGBA")
    for i, image in enumerate(frames):
        frame = np.array(image.convert("RGBA"))
        column, row = i % len(poses), i // len(poses)
        base = np.array(approved.crop((column * SIZE, 0, (column + 1) * SIZE, SIZE)))
        changed = (frame != base).any(axis=2)
        inside = np.zeros_like(changed)
        inside[y : y + h, x : x + w] = True
        if (changed & ~inside).any():
            raise SystemExit(f"{name}: the changed pixels do not fit into the box")
        frame[~changed] = 0
        sheet.paste(Image.fromarray(frame).crop((x, y, x + w, y + h)), (column * w, row * h))
    sheet.save(OUT / f"spritesheets/{name}.png", optimize=True)
