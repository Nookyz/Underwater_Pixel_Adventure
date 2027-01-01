"""Builds inventory bubbles, item icons, cursors and sparkles.   python tools/ui/build.py"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/locations"))
import reef_parts as P  # noqa: E402
from canvas import K, Canvas, enlarge, ramp  # noqa: E402

PEARL = ramp("#8f6f9c", "#c3a0bd", "#ecd0d3", "#fdeee6", "#ffffff")


def bubble(size, empty):
    """Glassy ball: clear center, bright rim, two reflections. Size in pixels."""
    a = np.zeros((size, size, 4), np.uint8)
    r, u = size / 2, K / 2
    Y, X = np.mgrid[:size, :size] + 0.5 - r
    d = np.hypot(X, Y)
    inside = d < r
    a[inside] = (20, 76, 122, 100 if empty else 135)
    a[inside & (d > r * 0.62)] = (28, 96, 142, 112 if empty else 142)
    a[inside & (d > r - 13 * u) & (Y > r * 0.05)] = (44, 140, 176, 118)
    a[inside & (d > r - 9 * u) & (Y > r * 0.18)] = (76, 190, 206, 135)
    a[inside & (d > r - 5 * u) & (Y > r * 0.32)] = (136, 230, 224, 175)
    a[inside & (d > r - 2.6 * u)] = (190, 244, 238, 170 if empty else 235)
    a[inside & (d > r - 1.3 * u)] = (226, 255, 250, 200 if empty else 255)
    angle = np.degrees(np.arctan2(-Y, X))
    glow = 200 if empty else 245
    a[(d > r * 0.70) & (d < r * 0.82) & (angle > 112) & (angle < 162)] = (255, 255, 255, glow)
    a[(d > r * 0.71) & (d < r * 0.80) & (angle > 98) & (angle < 106)] = (255, 255, 255, glow)
    a[np.hypot(X - r * 0.46, Y - r * 0.52) < 2.6 * u] = (255, 255, 255, 170)
    return Image.fromarray(a)


def burst(stage):
    """The rim of a bubble flies apart: 0 in arcs, 1 in drops."""
    n = 43
    a = np.zeros((n, n, 4), np.uint8)
    Y, X = np.mgrid[:n, :n] + 0.5 - n / 2
    d, turn = np.hypot(X, Y), np.degrees(np.arctan2(Y, X)) % 45
    if stage == 0:
        a[(np.abs(d - 18) < 0.9) & (turn > 9) & (turn < 34)] = (226, 255, 250, 255)
    else:
        for i in range(8):
            t = np.radians(i * 45 + 22)
            a[np.hypot(X - np.cos(t) * 20, Y - np.sin(t) * 20) < 1.5] = (190, 244, 238, 220)
    return Image.fromarray(a)


def chest_key():
    """Old golden key with a shell-shaped bow."""
    c = Canvas(27, 27)
    gold = P.YELLOW[1:]
    c.new()
    c.limb((10.5, 10.5), (21.5, 21.5), 1.5, 1.5, 0, gold)
    c.limb((18.0, 18.0), (21.2, 14.8), 1.4, 1.1, 0, gold)
    c.limb((21.5, 21.5), (24.2, 18.8), 1.4, 1.1, 0, gold)
    c.new()
    for x, y in ((3.6, 8.4), (4.6, 4.6), (8.4, 3.6)):
        c.limb((10, 10), (x, y), 1.3, 2.4, 4, gold)
    c.new()
    c.ball(10, 10, 9, 2.5, 2.5, P.TEAL[1:])
    c.outline()
    return c.image()


def locker_key():
    """Small steel key with a round bow; a yellow tag like the door of its locker hangs on it."""
    c = Canvas(27, 27)
    steel = ramp("#3c4a66", "#6d84a4", "#a4bccf", "#dcecf0")
    c.new()
    c.limb((17, 10), (17, 23), 1.4, 1.4, 0, steel)
    c.limb((17, 18.6), (21, 18.6), 1.1, 1.1, 0, steel)
    c.limb((17, 22.6), (22, 22.6), 1.2, 1.2, 0, steel)
    c.new()
    c.ball(17, 6.6, 9, 5, 5, steel)
    c.new()
    c.limb((7, 13), (7, 20), 3.6, 3.6, 0, P.YELLOW[1:])
    c.outline()
    image = np.array(c.image())
    Y, X = np.mgrid[:27, :27] + 0.5
    image[np.hypot(X - 17, Y - 6.6) < 1.9] = 0
    string = np.abs(Y - (12 - (X - 7) * 0.62)) < 0.75
    image[string & (X > 7) & (X < 14)] = (58, 34, 60, 255)
    image[np.hypot(X - 7, Y - 12) < 1.1] = (58, 34, 60, 255)
    return Image.fromarray(image)


def request_bubble():
    """Cloud of water for wordless speech, with a small tail below."""
    w, h, r = 72, 42, 14
    Y, X = np.mgrid[:h, :w] + 0.5
    body = np.hypot(np.maximum(np.abs(X - w / 2) - (w / 2 - r - 1), 0), np.maximum(np.abs(Y - 16) - 1, 0)) - r
    tail = np.minimum(np.hypot(X - 30, Y - 34) - 3.6, np.hypot(X - 26, Y - 39.5) - 2)
    d = np.minimum(body, tail)
    a = np.zeros((h, w, 4), np.uint8)
    a[d < 0] = (22, 70, 124, 215)
    a[(d < 0) & (d > -4) & (Y > 18)] = (44, 140, 176, 215)
    a[(d < 0) & (d > -1.2)] = (206, 250, 244, 255)
    a[(np.abs(Y - 6) < 1) & (X > 14) & (X < 26)] = (255, 255, 255, 235)
    return Image.fromarray(a)


def mouse_icon(side):
    """A computer mouse seen from above with one button in gold: -1 left, 1 right."""
    w, h = 17, 23
    Y, X = np.mgrid[:h, :w] + 0.5 - np.array((h / 2, w / 2))[:, None, None]
    d = np.hypot(X, np.maximum(np.abs(Y) - 4, 0)) - 7.4
    a = np.zeros((h, w, 4), np.uint8)
    a[d < 1] = (44, 24, 52, 255)
    a[d < 0] = (*P.CREAM[3].astype(int), 255)
    a[(d < 0) & (X > 4)] = (*P.CREAM[2].astype(int), 255)
    a[(d < 0) & (Y < -1) & (X * side > 0)] = (*P.YELLOW[4].astype(int), 255)
    a[(d < 0) & ((np.abs(Y + 1) < 0.6) | ((np.abs(X) < 0.6) & (Y < -1)))] = (44, 24, 52, 255)
    return Image.fromarray(a)


def keycap():
    """A key of the keyboard; its middle stretches."""
    n = 16
    a = np.zeros((n, n, 4), np.uint8)
    a[:, :] = (44, 24, 52, 255)
    a[1:-1, 1:-1] = (*P.CREAM[2].astype(int), 255)
    a[1:-4, 1:-1] = (*P.CREAM[3].astype(int), 255)
    a[1, 1:-1] = (*P.CREAM[4].astype(int), 255)
    for y, x in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
        a[y, x] = 0
    return Image.fromarray(a)


def speech_panel():
    """Rounded body of the hero's speech bubble; its middle stretches."""
    n, r = 36, 11
    Y, X = np.mgrid[:n, :n] + 0.5 - n / 2
    d = np.hypot(np.maximum(np.abs(X) - (n / 2 - r), 0), np.maximum(np.abs(Y) - (n / 2 - r), 0)) - r
    return water(d, Y > n / 2 - 6)


def speech_tail():
    """Two small bubbles between the speaker and the speech bubble."""
    Y, X = np.mgrid[:16, :14] + 0.5
    return water(np.minimum(np.hypot(X - 5, Y - 5) - 4.4, np.hypot(X - 10.5, Y - 12.5) - 2.4), Y > 99)


def water(d, light):
    a = np.zeros((*d.shape, 4), np.uint8)
    a[d < 0] = (18, 58, 104, 235)
    a[(d < 0) & light] = (30, 92, 136, 235)
    a[(d < 0) & (d > -1.2)] = (206, 250, 244, 255)
    return Image.fromarray(a)


def pearl(size):
    c = Canvas(size, size)
    c.new()
    r = size / 2
    c.ball(r, r, 0, r - 1, r - 1, PEARL)
    c.ball(r + r * 0.28, r + r * 0.42, 40, r * 0.34, r * 0.2, PEARL[2:4])  # soft inner glow
    c.dot(r * 0.72, r * 0.66, r * 0.20, "#ffffff")
    c.outline()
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


def small_shell():
    c = Canvas(17, 16)
    c.new()
    c.limb((6, 13.5), (11, 13.5), 1.3, 1.3, 0, P.CREAM)
    c.new()
    for i, x in enumerate((2.6, 5, 8.5, 12, 14.4)):
        c.limb((8.5, 12.5), (x, 3.4 + abs(i - 2) * 1.5), 1.0, 2.0, 5 - abs(i - 2), P.CREAM)
    c.outline()
    return c.image()


def gear(step):
    """Shell-colored gear with eight teeth; three steps of a turn from tooth to tooth."""
    n = 21
    Y, X = np.mgrid[:n, :n] + 0.5 - n / 2
    d = np.hypot(X, Y)
    turn = (np.degrees(np.arctan2(Y, X)) + 22.5 - step * 15) % 45
    solid = ((d < 6.9) | ((d < 9.4) & (np.abs(turn - 22.5) < 11))) & (d > 2.8)
    a = np.zeros((n, n, 4), np.uint8)
    edge = solid.copy()
    for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        edge |= np.roll(solid, shift, axis)
    a[edge] = (44, 24, 52, 255)
    light = -(X + Y) / 13  # from the upper left, like everywhere
    shade = np.clip(np.round(3 + light * 1.6 - (d < 4.4) * 1.0), 1, 5).astype(int)
    a[solid, :3] = P.CREAM[np.minimum(shade, 4)][solid]
    return Image.fromarray(a)


def sparkle(n):
    """Four-pointed star with soft edges."""
    a = np.zeros((n, n, 4), np.uint8)
    Y, X = np.abs(np.mgrid[:n, :n] - n // 2)
    r = n // 2
    star = np.sqrt(X / r) + np.sqrt(Y / r)
    a[star <= 1.22] = (255, 236, 160, 110)
    a[star <= 1.01] = (255, 247, 206, 255)
    a[star <= 0.72] = (255, 255, 255, 255)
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
    c.limb((1.4, 1.4), (7, 7), 0.7, 2.4, 0, body)
    whorls = 7
    for i in range(1, whorls):  # each turn of the spiral is a bit wider
        t = i / (whorls - 1)
        x = 2.6 + 13.5 * t**0.85
        r = 1.1 + 4.6 * t
        c.ball(x, x, i * 3, r, r, body)
        c.limb((x + r * 0.55, x - r * 0.62), (x - r * 0.62, x + r * 0.55), 0.5, 0.5, i * 3 + 9, band)
    c.ball(18.4, 17.0, 30, 2.6, 3.4, P.RED[:3] if active else P.PINK[:3])
    c.outline()
    im = c.image()
    if active:
        im.alpha_composite(sparkle(7), (17, 1))
    return im


def exit_cursor(dx, dy):
    """The same shell as an arrow: a pointed cone and a short tail, seen over ways to other places."""
    c = Canvas(29, 29)
    at = lambda along, across=0.0: (14.5 + dx * along + dy * across, 14.5 + dy * along + dx * across)
    bands = lambda t: np.where((t * 5) % 1 < 0.3, -0.24, 0.05)
    c.new()
    c.limb(at(-11.5), at(-1), 2.6, 3.6, 0, P.RED[2:], tex=lambda t: np.where((t * 3) % 1 < 0.35, -0.2, 0.0))
    c.new()
    for across in (-5.6, 0, 5.6):  # three ribs meet at the tip
        c.limb(at(12.5), at(0.5, across), 0.9, 3.7, 6 - abs(across) * 0.3, P.YELLOW[1:], tex=bands)
    c.outline()
    return c.image()


for path, image in {
    "ui/inventory/bubble_empty": bubble(33 * K, True),
    # one per number of items in a stack, each 2 units larger
    **{f"ui/inventory/bubble_{n}": bubble((31 + n * 2) * K, False) for n in range(1, 11)},
    # a new bubble grows where one has burst
    **{f"ui/inventory/bubble_grow_{i}": bubble(size * K, True) for i, size in enumerate((5, 11, 17, 23, 28, 35))},
    **{f"ui/inventory/bubble_burst_{i}": burst(i) for i in range(2)},
    "ui/inventory/bubble_toggle": bubble(41 * K, False),
    "ui/inventory/shell_icon": shell_icon(),
    **{f"ui/gear/gear_{i}": gear(i) for i in range(3)},
    "ui/controls/mouse_left": mouse_icon(-1),
    "ui/controls/mouse_right": mouse_icon(1),
    "ui/controls/key": keycap(),
    "ui/speech/panel": speech_panel(),
    "ui/speech/tail": speech_tail(),
    "ui/save/bubble": bubble(25 * K, False),
    "ui/save/shell": small_shell(),
    "ui/cursor/default": cursor(False),
    "ui/cursor/active": cursor(True),
    "ui/cursor/exit_left": exit_cursor(-1, 0),
    "ui/cursor/exit_right": exit_cursor(1, 0),
    "ui/cursor/exit_up": exit_cursor(0, -1),
    "ui/cursor/exit_down": exit_cursor(0, 1),
    "ui/request_bubble": request_bubble(),
    "effects/sparkle_small": sparkle(5),
    "effects/sparkle_medium": sparkle(9),
    "effects/sparkle_large": sparkle(13),
    "items/treasure_bottle": bottle_icon(),
    "items/reef_chest_key": chest_key(),
    "items/locker_key": locker_key(),
    "items/pearl": pearl(15),
    "items/pearl_small": pearl(11),
}.items():
    enlarge(image).save(ROOT / f"assets/{path}.png", optimize=True)
