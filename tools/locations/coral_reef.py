"""Builds small objects of the reef and animals shared by locations.   python tools/locations/coral_reef.py [part ...]

The background, the clam and the brain coral come from the user's picture: see reef_reference.py.

Coordinates are in art pixels: the view is 640x360, saved three times larger.
Layers are slightly larger than the view; the margin around it is never seen.
"""

import math
import sys

import numpy as np
from PIL import Image, ImageDraw

import reef_parts as P
from canvas import BAYER, K, Canvas, ramp, save_parts

MX, MY = 16, 8  # margin around the view
W, H = 640 + MX * 2, 360 + MY * 2

WATER = ramp(
    "#d2ffe8", "#92f7e2", "#54e4dc", "#2fc6d2", "#279fc2", "#2a7bae", "#2d5b97", "#2b417e", "#232c62", "#1a1f4b",
)  # fmt: skip


def view(x, y):
    """View coordinates to canvas coordinates."""
    return x + MX, y + MY


def starfish(frame):
    """0 rests; 1 and 2 wake up and wave an arm."""
    c = Canvas(33, 29)
    c.new()
    x, y, r = 16.5, 16, 12
    for i in range(5):
        a = math.pi / 2 + i * math.tau / 5
        ln, sy = r, 0.80
        if frame and i == 4:  # the waving arm, on the right
            a += (0.30, 0.75)[frame - 1]
            ln, sy = r * 1.12, 1.0
        c.limb((x, y), (x + math.cos(a) * ln, y - math.sin(a) * ln * sy), r * 0.36, r * 0.15, i * 0.1, P.RED)
    ink = "#2e1530"
    for dx in (-3, 3):
        if frame:
            c.dot(x + dx, y - 2, 1.6, ink, ry=2.1)
            c.dot(x + dx - 0.4, y - 3, 0.7, "#ffffff", z=905)
        else:  # asleep
            c.limb((x + dx - 1.4, y - 1.5), (x + dx + 1.4, y - 1.5), 0.45, 0.45, 900, ramp(ink))
    if frame:
        c.dot(x, y + 2.2, 1.5, "#7a1f3a", ry=1.2)
        c.dot(x, y + 2.8, 0.9, "#ff9a6b", z=905, ry=0.6)
    c.outline()
    return c.image()


def shy_fish(blink):
    c = Canvas(29, 21)
    c.new()
    for dy in (-5, 5):
        c.limb((8, 11), (2.5, 11 + dy), 2.4, 1.6, -2, P.PURPLE[1:5])
    c.limb((12, 6), (17, 3.5), 2.4, 1.2, -1, P.PURPLE[1:5])
    c.ball(16, 11, 0, 9.5, 7, P.YELLOW)
    c.limb((12, 5.5), (12, 16.5), 1.3, 1.3, 9, P.PURPLE[1:4])
    c.limb((14, 13), (10.5, 15), 1.6, 1.2, 14, P.YELLOW[1:4])
    ink = "#2e1530"
    if blink:
        c.limb((18, 9.6), (22, 9.6), 0.5, 0.5, 900, ramp(ink))
    else:
        c.dot(20, 8.6, 3.0, "#ffffff")
        c.dot(20.7, 8.7, 1.9, ink, z=905)
        c.dot(20.0, 7.8, 0.7, "#ffffff", z=910)
    c.limb((22.5, 14), (24.3, 13.2), 0.45, 0.45, 900, ramp(ink))
    c.outline()
    return c.image()


REEF_SAND = ramp("#1f4358", "#35647a", "#4f8391", "#739c9d", "#9ab6ac", "#c0cebb")


def buried_bottle():
    c = Canvas(41, 35)
    P.bottle(c, (15, 27), (22, 16), (27, 7.5), 6.6)
    c.outline()
    a = np.array(c.image())
    a[30 * K :] = 0  # below the sand
    return Image.fromarray(a)


def sand_mound():
    c = Canvas(41, 35)
    c.new()
    c.ball(12, 32, 0, 11, 6, REEF_SAND, tex=lambda u, v: -0.10, rough=0.12, seed=2, floor=33)
    c.ball(25, 32.5, 1, 13, 5, REEF_SAND, tex=lambda u, v: -0.10, rough=0.12, seed=5, floor=33)
    return c.image()


FAR_SAND = ramp("#1f5668", "#2a6d86", "#36829a", "#4795ab", "#66aebd", "#93cbd0")


def buried(stage):
    """Heap of sand in the middle of the reef: 0 whole, 1 half blown away, 2 a hollow with a low rim."""
    c = Canvas(44, 20)
    flat = lambda u, v: -0.06
    c.new()
    if stage < 2:
        high = (8.5, 5.0)[stage]
        c.ball(21, 15.5, 0, (17, 18)[stage], high, FAR_SAND, tex=flat, rough=0.10, seed=4, floor=16)
        c.ball(30, 15.8, 1, 10, high * 0.6, FAR_SAND, tex=flat, rough=0.10, seed=9, floor=16)
        return c.image()
    c.ball(22, 13, 0, 19, 5.2, FAR_SAND, tex=flat, rough=0.10, seed=4)
    c.ball(22, 12.4, 6, 13.5, 3.1, FAR_SAND[:3], tex=lambda u, v: v * 0.25 - 0.1, rough=0.06, seed=6)
    return c.image()


def sand_grain():
    a = np.zeros((2, 2, 4), np.uint8)
    a[:] = (120, 178, 186, 255)
    a[1, 1] = (71, 149, 171, 255)
    return Image.fromarray(a)


def bubble(r):
    """Radius in pixels."""
    n = r * 2 + 1
    a = np.zeros((n, n, 4), np.uint8)
    Y, X = np.mgrid[:n, :n] - r
    d = np.hypot(X, Y)
    a[d <= r + 0.3] = (190, 246, 246, 46)
    a[(d <= r + 0.3) & (d > r - 0.6 * K)] = (214, 252, 248, 190)
    a[(d < r - 0.75 * K) & (d > r * 0.55) & (X > 0) & (Y > 0)] = (170, 236, 240, 90)
    a[np.hypot(X + r * 0.38, Y + r * 0.38) < max(r * 0.26, 0.8)] = (255, 255, 255, 255)
    return Image.fromarray(a)


def jellyfish(frame):
    """Glowing bell in three stages of a pulse."""
    c = Canvas(27, 34)
    rx, ry = ((10, 9), (11, 7.5), (8.8, 10))[frame]
    x, y = 13.5, 12
    for i, dx in enumerate((-6, -2.4, 1.4, 5.4)):
        c.new()
        px, py = x + dx * rx / 10, y
        for k in range(6):
            q = x + dx * rx / 10 + 1.3 * math.sin(k * 1.1 + i * 1.7 + frame * 1.2), py + 2.2 + (i % 2) * 0.8
            c.limb((px, py), q, 0.75, 0.6, -5, P.YELLOW[1:5], tex=lambda t: 0.22 - k * 0.06)
            px, py = q
    c.new()
    spots = lambda u, v: np.where(np.hypot((u * 5 + v * 2) % 2 - 1, (v * 5) % 2 - 1) < 0.45, 0.16, 0.0)
    c.ball(x, y, 0, rx, ry, P.YELLOW[1:], tex=spots, floor=y + 2)
    c.ball(x, y + 2, 12, rx * 0.92, 1.7, P.RED[2:5])
    c.outline(outer=False)
    return c.image()


def glow(color=(255, 158, 40)):
    """Soft halo; dithering hides the borders between its steps."""
    n = 81
    Y, X = np.mgrid[:n, :n] - n // 2
    d = np.hypot(X, Y) / (n // 2)
    dither = np.tile(BAYER, (n // 4 + 1, n // 4 + 1))[:n, :n]
    level = np.clip(np.round(np.clip(1 - d, 0, 1) ** 2.0 * 9 + dither), 0, 9) / 9
    a = np.zeros((n, n, 4), np.uint8)
    a[..., :3] = color
    a[..., 3] = level * 150
    return Image.fromarray(a)


def tiny_fish():
    """Bright speck of a school."""
    a = np.zeros((4, 7, 4), np.uint8)
    for x, y, color in ((1, 1, "#ffd054"), (2, 1, "#ff9c2c"), (3, 1, "#ff9c2c"), (1, 2, "#ff9c2c"),
                        (2, 2, "#dc6428"), (3, 2, "#dc6428"), (2, 0, "#ff9c2c"), (5, 0, "#dc6428"),
                        (4, 1, "#dc6428"), (5, 3, "#963434"), (4, 2, "#963434"), (0, 1, "#fff4ae")):  # fmt: skip
        a[y, x] = (*bytes.fromhex(color[1:]), 255)
    return Image.fromarray(a)


def small_fish():
    c = Canvas(12, 8)
    c.new()
    c.ball(5, 4, 0, 4, 2.3, ramp("#2b3f86", "#3a55a4", "#5a86c8"))
    for dy in (-1.6, 1.6):
        c.limb((8.5, 4), (10.8, 4 + dy), 0.9, 0.6, -1, ramp("#2b3f86", "#33499a", "#3a55a4"))
    c.dot(2.8, 3.5, 0.5, "#141a45")
    return c.image()


WHALE_FRAMES = 12


def whale(frame):
    """Dark shape of a humpback far away, facing right. The body beats up and down, most at the tail."""
    fine = 4  # drawn larger, then reduced to hard pixels
    turn = frame / WHALE_FRAMES * math.tau
    image = Image.new("L", (132 * fine, 52 * fine))
    draw = ImageDraw.Draw(image)

    def spine(u):  # 0 at the tail, 1 at the nose
        return 18 + 104 * u, 25 + 6.5 * (1 - u) ** 1.8 * math.sin(turn + u * 2.6) + 0.8 * math.sin(turn + 2.6)

    def shape(points):
        draw.polygon([(x * fine, y * fine) for x, y in points], fill=255)

    def along(profile, u):
        return float(np.interp(u, *zip(*profile)))

    back = ((0, 1.2), (0.15, 2.2), (0.30, 4.0), (0.36, 6.6), (0.41, 5.6), (0.6, 8.2), (0.8, 7.6), (0.93, 4.6), (1, 0.8))
    belly = ((0, 1.2), (0.15, 2.4), (0.35, 5.4), (0.6, 10.2), (0.8, 10.4), (0.92, 7.4), (1, 1.2))
    steps = np.linspace(0, 1, 60)
    top = [(spine(u)[0], spine(u)[1] - along(back, u)) for u in steps]
    bottom = [(spine(u)[0], spine(u)[1] + along(belly, u)) for u in steps]
    shape(top + bottom[::-1])
    x, y = spine(0)
    lift = 4.5 * math.cos(turn - 0.5)  # the flukes trail behind the beat
    shape([(x + 3, y - 1.4), (x - 5, y - 5 + lift * 0.6), (x - 13, y - 8 + lift), (x - 8, y - 1 + lift * 0.5),
           (x - 11, y + 5 + lift), (x - 4, y + 3 + lift * 0.4), (x + 3, y + 1.4)])  # fmt: skip
    x, y = spine(0.70)
    sweep = 3 * math.sin(turn + 0.8)  # the long flipper
    shape([(x + 5, y + 7), (x - 2, y + 14 + sweep * 0.4), (x - 14, y + 20 + sweep), (x - 16, y + 19 + sweep),
           (x - 9, y + 12 + sweep * 0.4), (x - 4, y + 7)])  # fmt: skip
    solid = np.array(image.resize((106, 42), Image.Resampling.BOX)) > 127
    a = np.zeros((42, 106, 4), np.uint8)
    a[solid] = (12, 52, 100, 255)
    lit = solid & ~np.roll(solid, 1, axis=0)  # daylight on the back
    a[lit] = (24, 84, 136, 255)
    return Image.fromarray(a)


REEF = "locations/coral_reef"
def sleep_bubble():
    """Strip for the sleeping hero: grows at the mouth while he breathes out. One frame per frame of "sleep"."""
    side = 24
    strip = Image.new("RGBA", (side * 8, side))
    for i, size in enumerate((10, 7, 5, 8, 11, 14, 16, 13)):
        Y, X = np.mgrid[:size, :size] + 0.5 - size / 2
        d, r = np.hypot(X, Y), size / 2
        a = np.zeros((size, size, 4), np.uint8)
        a[d < r] = (120, 214, 232, 70)
        a[(d < r) & (d > r * 0.55) & (X + Y > 0)] = (120, 230, 232, 120)
        a[(d < r) & (d > r - 1.1)] = (214, 250, 246, 235)
        a[np.hypot(X + r * 0.36, Y + r * 0.36) < max(size * 0.11, 0.8)] = (255, 255, 255, 255)
        breath = round(1.4 * math.sin(math.tau * i / 8))
        strip.paste(Image.fromarray(a), (i * side, (side - size) // 2 - breath))
    return strip


FOLDERS = {
    f"{REEF}/shy_fish": {"shy_fish": lambda: shy_fish(False), "shy_fish_blink": lambda: shy_fish(True)},
    f"{REEF}/starfish": {f"starfish_{i}": lambda i=i: starfish(i) for i in range(3)},
    f"{REEF}/buried": {f"buried_{i}": lambda i=i: buried(i) for i in range(3)},
    f"{REEF}/bottle": {"bottle": buried_bottle, "sand_mound": sand_mound},
    # shared by all locations
    "effects": {
        "bubble_small": lambda: bubble(2 * K),
        "bubble_large": lambda: bubble(4 * K),
        "sleep_bubble": sleep_bubble,
        "sand_grain": sand_grain,
        "glow": glow,
        "glow_pale": lambda: glow((196, 170, 255)),
    },
    "creatures/whale": {f"whale_{i}": lambda i=i: whale(i) for i in range(WHALE_FRAMES)},
    "creatures/fish": {"small_fish": small_fish, "tiny_fish": tiny_fish},
    "creatures/jellyfish": {f"jellyfish_{i}": lambda i=i: jellyfish(i) for i in range(3)},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
