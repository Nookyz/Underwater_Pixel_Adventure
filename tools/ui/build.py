"""Builds inventory bubbles, item icons, cursors and sparkles.   python tools/ui/build.py"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/locations"))
import reef_parts as P  # noqa: E402
from canvas import Canvas, ramp  # noqa: E402

PEARL = ramp("#8f6f9c", "#c3a0bd", "#ecd0d3", "#fdeee6", "#ffffff")


def bubble(size, empty):
    """Glassy ball: clear center, bright rim, two reflections."""
    a = np.zeros((size, size, 4), np.uint8)
    r = size / 2
    Y, X = np.mgrid[:size, :size] + 0.5 - r
    d = np.hypot(X, Y)
    inside = d < r
    a[inside] = (24, 84, 128, 96 if empty else 128)
    a[inside & (d > r - 5) & (Y > 0)] = (64, 176, 200, 120)
    a[inside & (d > r - 3) & (Y > r * 0.3)] = (124, 226, 222, 170)
    a[inside & (d > r - 1.5)] = (196, 248, 240, 190 if empty else 255)
    shine = inside & (d > r * 0.68) & (d < r * 0.80) & (X < -r * 0.12) & (Y < -r * 0.12)
    a[shine] = (255, 255, 255, 190 if empty else 240)
    spot = np.hypot(X - r * 0.45, Y - r * 0.50) < 1.6
    a[spot] = (255, 255, 255, 170)
    return Image.fromarray(a)


def pearl(size):
    c = Canvas(size, size)
    c.new()
    r = size / 2
    c.ball(r, r, 0, r - 1.3, r - 1.3, PEARL)
    c.outline()
    k = size // 4 + (size > 12)
    c.rgb[k : k + 2, k + 1 : k + 3] = 255
    return c.image()


def shell_icon():
    c = Canvas(27, 25)
    c.new()
    c.limb((9, 21), (18, 21), 2.6, 2.6, 0, P.CREAM)
    c.new()
    for i, x in enumerate((3.5, 7.5, 13.5, 19.5, 23.5)):
        c.limb((13.5, 20), (x, 5.5 + abs(i - 2) * 2.2), 1.6, 3.3, 5 - abs(i - 2), P.CREAM)
    c.outline()
    return c.image()


def sparkle(n):
    a = np.zeros((n, n, 4), np.uint8)
    Y, X = np.abs(np.mgrid[:n, :n] - n // 2)
    a[(X == 0) | (Y == 0)] = (255, 246, 196, 255)
    a[X + Y <= n // 5] = (255, 255, 255, 255)
    return Image.fromarray(a)


def bottle_icon():
    c = Canvas(27, 27)
    P.bottle(c, (8, 19), (16, 11), (22, 5), 5.6)
    c.outline()
    return c.image()


def cursor(active):
    """Pointed spiral shell. The tip is the hot spot; it turns gold over objects."""
    c = Canvas(25, 25)
    c.new()
    body, band = (P.YELLOW[1:], P.RED[3:5]) if active else (P.CREAM, P.PINK[2:4])
    c.limb((1.9, 1.9), (7, 7), 0.75, 2.4, 0, body)
    whorls = 6
    for i in range(whorls):  # each turn of the spiral is a bit wider
        t = i / (whorls - 1)
        x = 2.6 + 13.5 * t**0.85
        r = 1.1 + 4.6 * t
        c.ball(x, x, i * 3, r, r, body)
        if i == 0:
            continue
        c.limb((x + r * 0.55, x - r * 0.62), (x - r * 0.62, x + r * 0.55), 0.55, 0.55, i * 3 + 9, band)
    c.ball(18.4, 17.0, 30, 2.6, 3.4, P.RED[:2] if active else P.PINK[:2])
    c.outline()
    im = c.image()
    if active:
        im.alpha_composite(sparkle(7), (17, 1))
    return im


for path, image in {
    "ui/inventory/bubble_empty": bubble(33, True),
    # one per item in a stack: 33 px for one, 2 px more for each next
    **{f"ui/inventory/bubble_{s}": bubble(s, False) for s in range(33, 53, 2)},
    "ui/inventory/bubble_toggle": bubble(41, False),
    "ui/inventory/shell_icon": shell_icon(),
    "ui/cursor/default": cursor(False),
    "ui/cursor/active": cursor(True),
    "effects/sparkle_small": sparkle(5),
    "effects/sparkle_medium": sparkle(9),
    "effects/sparkle_large": sparkle(13),
    "items/treasure_bottle": bottle_icon(),
    "items/pearl": pearl(15),
    "items/pearl_small": pearl(11),
}.items():
    image.save(ROOT / f"assets/{path}.png", optimize=True)
