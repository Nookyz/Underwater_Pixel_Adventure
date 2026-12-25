"""Builds the coral reef location.   python tools/locations/coral_reef.py

Coordinates are in units of 3 pixels: the view is 640x360 units.
Layers are larger than the view so they can shift for parallax.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import reef_parts as P
from canvas import BAYER, K, Canvas, dense, fbm, haze, noise, ramp, rgb

MX, MY = 16, 8  # margin around the view
W, H = 640 + MX * 2, 360 + MY * 2
OUT = Path(__file__).resolve().parents[2] / "assets/locations/coral_reef"

WATER = dense(
    dense(ramp("#a6f0e2", "#62d6d8", "#2fb4cc", "#1c8fb8", "#17709f", "#155a88"))
)
FAR = "#3fbccb"
MID = "#2fa3bf"


def view(x, y):
    """View coordinates to canvas coordinates."""
    return x + MX, y + MY


def lit(image, light):
    """Multiply colors by a light map (height x width)."""
    a = np.array(image).astype(float)
    a[..., :3] = np.clip(a[..., :3] * light[..., None], 0, 255)
    return Image.fromarray(a.astype(np.uint8))


def center_light(low, high):
    """Brighter in the middle of the view, darker toward the sides."""
    x = (np.arange(W * K) / K - W / 2) / 260
    return np.tile(low + (high - low) * np.exp(-x * x), (H * K, 1))


def water():
    y = np.linspace(0, 1, H * K)[:, None]
    x = np.linspace(-1, 1, W * K)[None]
    glow = 0.16 * np.exp(-(((x + 0.25) / 0.55) ** 2))  # brighter below the sun
    v = np.clip((y**0.85) * 1.02 - glow + (noise((H * K, W * K), 90, 3, 30) - 0.5) * 0.10, 0, 0.999)
    d = np.tile(BAYER, (H * K // 4 + 1, W * K // 4 + 1))[: H * K, : W * K]
    k = np.clip(np.floor(v * len(WATER) + d * 0.55), 0, len(WATER) - 1).astype(int)
    a = np.full((H * K, W * K, 4), 255, np.uint8)
    a[..., :3] = WATER[k]
    return Image.fromarray(a)


def ridge(c, base, amp, seed, z, colors, cell=70):
    """Distant hills with a soft lit crest."""
    c.new()
    line = base - amp * fbm((1, W * K), cell, seed)[0] * 2 + amp
    depth = c.Y - line[None]
    f = fbm((H * K, W * K), 16, seed + 9)
    lum = 0.95 - depth / 46 + (f - 0.5) * 0.9
    c.put((slice(None), slice(None)), depth > 0, np.full((H * K, W * K), float(z)), lum, colors, dither=0.7)
    return line


def wreck(c, x, y, z):
    """Broken wooden ship lying on its side, seen through a lot of water."""
    tone = ramp("#1d7ba2", "#2489ad", "#2d98b8", "#3aa9c3", "#52bccd")
    tilt = math.radians(-9)
    ca, sa = math.cos(tilt), math.sin(tilt)
    T = lambda px, py: (x + px * ca - py * sa, y + px * sa + py * ca)
    quad = lambda pts, zz, col: c.poly([T(*p) for p in pts], zz, tone[col], tone[0])

    def deck(px):  # sheer line: high at the bow and stern
        return -38 - 20 * abs((px + 5) / 95) ** 2.2 - (13 if px < -52 else 0)

    def keel(px):
        t = (px + 5) / 100
        return 16 - 30 * abs(t) ** 3.2

    c.new()
    xs = np.linspace(-92, 98, 70)
    quad([(p, deck(p)) for p in xs] + [(p, keel(p)) for p in xs[::-1]], z, 1)
    # planks
    for i in range(1, 8):
        t = i / 8
        pts = [(p, deck(p) + (keel(p) - deck(p)) * t) for p in xs]
        for a, b in zip(pts, pts[1:]):
            if (int(a[0]) // 9 + i * 3) % 7:
                c.limb(T(*a), T(*b), 0.6, 0.6, z + 1, tone[2:3] if i < 4 else tone[:1])
    # rail and wale
    for off, r, col in ((-2, 2.0, 4), (9, 1.4, 3)):
        for a, b in zip(xs, xs[1:]):
            c.limb(T(a, deck(a) + off), T(b, deck(b) + off), r, r, z + 2, tone[col : col + 1])
    # hole with ribs showing
    hole = [(18, -30), (28, -36), (37, -27), (50, -31), (57, -18), (51, -4), (39, 3), (30, -3), (17, -6), (22, -17)]
    c.new()
    quad(hole, z + 4, 0)
    for p in (25, 34, 43, 51):
        c.limb(T(p, -31), T(p - 3, 0), 1.1, 1.1, z + 5, tone[2:3])
    # stern cabin windows
    for p in (-84, -74, -64):
        quad([(p, -53), (p + 6, -52), (p + 6, -45), (p, -46)], z + 4, 0)
        c.limb(T(p - 1, -44), T(p + 7, -43), 0.8, 0.8, z + 5, tone[4:5])
    # masts: one snapped, one leaning, bowsprit
    c.new()
    c.limb(T(-28, -42), T(-20, -128), 2.8, 1.7, z - 1, tone[1:5])
    c.limb(T(-50, -101), T(6, -93), 1.4, 1.2, z - 1, tone[2:4])
    c.limb(T(-42, -76), T(0, -70), 1.3, 1.1, z - 1, tone[2:4])
    c.limb(T(40, -44), T(46, -84), 2.8, 2.2, z - 1, tone[1:5])
    c.limb(T(46, -84), T(76, -66), 1.8, 1.2, z - 1, tone[1:4])
    c.limb(T(95, -54), T(126, -74), 2.0, 1.0, z - 1, tone[1:5])
    # rigging and torn sail
    for a, b in (((-20, -126), (-80, -60)), ((-20, -126), (40, -48)), ((-24, -98), (12, -44)), ((44, -82), (92, -56))):
        c.limb(T(*a), T(*b), 0.55, 0.55, z - 3, tone[1:2])
    c.new()
    sail = [(-48, -100), (-34, -98), (-25, -97), (-26, -84), (-31, -89), (-34, -78), (-40, -86), (-44, -80), (-46, -88)]
    quad(sail, z - 2, 4)


def far():
    c = Canvas(W, H)
    ridge(c, 236, 34, 11, 0, ramp("#42bfce", "#4cc8d3", "#59d0d7"))
    wreck(c, *view(452, 243), 50)
    sand = ramp("#2b9cba", "#33a8c2", "#40b7ca", "#55c7d2")
    ridge(c, 262, 16, 23, 120, sand, 46)
    # sand drifted over the keel, so the ship lies in the bottom
    for i, (x, y, rx, ry) in enumerate(((388, 259, 62, 13), (452, 268, 84, 15), (522, 258, 56, 13))):
        c.ball(*view(x, y), 125, rx, ry, sand[1:], dither=0.3)
    tint = lambda r: haze(r, "#36acc4", 0.80)
    items = (
        (P.branch_coral, 40, 44, P.PURPLE), (P.fan_coral, 96, 40, P.TEAL),
        (P.branch_coral, 168, 34, P.PURPLE), (P.fan_coral, 296, 34, P.TEAL),
        (P.branch_coral, 345, 30, P.PURPLE), (P.branch_coral, 575, 36, P.PURPLE),
        (P.fan_coral, 622, 48, P.TEAL),
    )  # fmt: skip
    for i, (fn, x, size, colors) in enumerate(items):
        P.plant(c, fn, *view(x, 225), size, tint(colors), seed=i)
    a = np.array(lit(c.image(), np.full((H * K, W * K), 0.94)))
    # mist rising from the bottom, also over the water behind
    y = np.arange(H * K)[:, None] / K
    d = np.tile(BAYER, (H * K // 4 + 1, W * K // 4 + 1))[: H * K, : W * K]
    k = np.round(np.clip((y - 200) / 120, 0, 1) * 8 + d * 0.8) / 8 * 0.30
    solid = a[..., 3] > 0
    mist = np.array([78, 196, 214])
    a[..., :3] = np.where(solid[..., None], a[..., :3] * (1 - k[..., None]) + mist * k[..., None], mist)
    a[..., 3] = np.where(solid, 255, np.clip(k * 255, 0, 255))
    return Image.fromarray(a)


def middle():
    c = Canvas(W, H)
    t = lambda r, k=0.42: haze(r, MID, k)
    ridge(c, 292, 12, 41, 0, t(P.SAND, 0.48), 80)
    for x, y, w, h, seed in ((52, 322, 190, 154, 5), (182, 318, 90, 58, 6), (612, 322, 150, 124, 7), (520, 316, 74, 40, 8)):
        P.rock(c, *view(x, y), w, h, 60, seed, t(P.ROCK), t(P.MOSS))
    items = (
        (P.fan_coral, 34, 196, 62, P.PURPLE), (P.branch_coral, 92, 214, 46, P.PINK),
        (P.tube_sponge, 142, 262, 40, P.YELLOW), (P.brain_coral, 182, 270, 17, P.TEAL),
        (P.branch_coral, 232, 292, 40, P.RED), (P.fan_coral, 588, 222, 52, P.RED),
        (P.tube_sponge, 632, 222, 44, P.PURPLE), (P.branch_coral, 546, 284, 42, P.YELLOW),
        (P.brain_coral, 512, 284, 14, P.PINK), (P.fan_coral, 300, 296, 34, P.PINK),
        (P.brain_coral, 418, 296, 13, P.YELLOW),
    )  # fmt: skip
    for i, (fn, x, y, size, colors) in enumerate(items):
        P.plant(c, fn, *view(x, y), size, t(colors, 0.36), seed=i + 3)
    for i, x in enumerate((262, 338, 372, 460)):
        P.plant(c, P.grass, *view(x, 296), 26, t(P.GREEN), seed=i, n=5, width=1.5)
    c.outline(outer=False)
    return lit(c.image(), center_light(0.74, 1.02))


def ground_canvas():
    """The playable layer: full color, outlined. Also returns IDs of its parts."""
    c = Canvas(W, H)
    c.new()
    line = 306 + MY + 9 * (fbm((1, W * K), 90, 77)[0] - 0.5) * 2
    depth = c.Y - line[None]
    persp = np.clip(depth, 0, None) ** 0.72
    warp = noise((H * K, W * K), 60, 5, 14) * 7
    ripple = np.sin(persp * 1.55 + warp + np.sin(c.X / 37) * 0.8)
    lum = 0.70 + 0.15 * ripple - depth / 300 + (fbm((H * K, W * K), 40, 8) - 0.5) * 0.35
    lum = np.where(depth < 2, 0.95, lum)
    c.put((slice(None), slice(None)), depth > 0, np.zeros((H * K, W * K)), lum, P.SAND, dither=0.45, dark=rgb("#a9805f"))
    parts = {}

    def rock(x, y, w, h, seed):
        c.contact_shadow(*view(x, y - 3), w * 0.36)
        P.rock(c, *view(x, y), w, h, 20, seed)

    def put(fn, x, y, size, *a, **k):
        parts[fn.__name__, x] = P.plant(c, fn, *view(x, y), size, *a, **k)

    rock(40, 358, 150, 90, 12)
    rock(606, 358, 130, 96, 15)
    # left group
    put(P.fan_coral, 20, 284, 70, P.PURPLE, seed=3, front=False)
    put(P.branch_coral, 74, 290, 56, P.PINK, seed=4)
    put(P.anemone, 40, 318, 32, P.RED, seed=7)
    put(P.tube_sponge, 124, 336, 50, P.YELLOW, seed=2)
    put(P.brain_coral, 160, 345, 22, P.TEAL, seed=6)
    put(P.grass, 192, 344, 34, P.GREEN, seed=9, n=6)
    # right group
    put(P.branch_coral, 626, 274, 52, P.YELLOW, seed=21)
    put(P.table_coral, 576, 316, 62, 36, P.TEAL, seed=3)
    put(P.fan_coral, 546, 342, 46, P.RED, seed=13)
    put(P.brain_coral, 602, 338, 20, P.PINK, seed=8)
    put(P.grass, 520, 346, 28, P.GREEN, seed=4, n=5)
    # small things on the sand
    rock(330, 327, 34, 14, 31)
    P.pebbles(c, *(v + MX for v in (210, 520)), *(v + MY for v in (320, 352)), 13, 50, 6)
    c.outline()
    return c, parts


GROUND_LIGHT = center_light(0.80, 1.06)


def ground():
    return lit(ground_canvas()[0].image(), GROUND_LIGHT)


def ground_part(name, x, box):
    """One visible part of the ground cut out with its outline, as an overlay.

    It sits exactly over the same pixels, so it can brighten or hide things."""
    c, parts = ground_canvas()
    first, last = parts[name, x]
    m = (c.id >= first) & (c.id <= last)
    grown = m.copy()
    grown[1:] |= m[:-1]
    grown[:-1] |= m[1:]
    grown[:, 1:] |= m[:, :-1]
    grown[:, :-1] |= m[:, 1:]
    a = np.array(lit(c.image(), GROUND_LIGHT))
    a[~grown] = 0
    x0, y0 = view(box[0], box[1])
    x1, y1 = x0 + box[2], y0 + box[3]
    return Image.fromarray(a).crop((x0 * K, y0 * K, x1 * K, y1 * K))


def foreground():
    """Dark blurred shapes close to the viewer, only in the corners."""
    c = Canvas(W, H)
    dark = ramp("#0c2140", "#102c4e", "#153a5e", "#1b4a6e")
    P.rock(c, 6, H + 20, 130, 72, 0, 51, dark, None)
    P.rock(c, W - 6, H + 18, 140, 66, 0, 52, dark, None)
    P.plant(c, P.branch_coral, 30, H - 40, 56, dark, seed=53, thick=0.09)
    P.plant(c, P.fan_coral, W - 34, H - 40, 56, dark, seed=54)
    a = np.array(c.image()).astype(float)
    a[..., :3][a[..., 3] == 0] = dark[1]  # no light fringe after the blur
    return Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7 * K))


def kelp(seed, h, colors, n):
    """Separate sprite, swayed by a shader. The base is the bottom edge."""
    c = Canvas(48, h + 6)
    P.grass(c, 24, h + 6, h, colors, 0, seed, n, 2.6)
    c.outline()
    return c.image()


def clam(opened):
    c = Canvas(48, 40)
    x, y = 24, 30
    ribs = lambda u, v: 0.13 * np.sin(u * 11) - 0.05
    if opened:
        c.new()
        c.ball(x, y - 12, 0, 20, 15, P.PURPLE, tex=ribs)
        c.ball(x, y - 9, 10, 16, 10, P.PINK[1:5], tex=lambda u, v: v * 0.55)
    else:
        c.new()
        c.ball(x, y - 6, 0, 20, 11, P.PURPLE, tex=ribs)
    c.new()
    s = c.box(0, y - 2, 48, 40)
    c.ball(x, y - 1, 30, 20.5, 8.5, P.PURPLE, tex=lambda u, v: ribs(u, v) - 0.06)
    if opened:  # soft lip where the pearl rests
        lip = (c.id == c.next_id) & (c.Y < y - 4)
        c.rgb[lip] = P.PINK[4]
    c.outline()
    return c.image()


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
    c.ball(12, 32, 0, 11, 6, P.SAND, rough=0.12, seed=2, dither=0.5, floor=33)
    c.ball(25, 32.5, 1, 13, 5, P.SAND, rough=0.12, seed=5, dither=0.5, floor=33)
    return c.image()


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


def small_fish():
    c = Canvas(12, 8)
    c.new()
    c.ball(5, 4, 0, 4, 2.3, ramp("#1f6f96", "#2a86ac", "#4bb3c8"))
    for dy in (-1.6, 1.6):
        c.limb((8.5, 4), (10.8, 4 + dy), 0.9, 0.6, -1, ramp("#1f6f96", "#2478a0", "#2a86ac"))
    c.dot(2.8, 3.5, 0.5, "#123f58")
    return c.image()


PARTS = {
    "water": water,
    "far": far,
    "middle": middle,
    "ground": ground,
    "foreground": foreground,
    "kelp_tall": lambda: kelp(3, 96, P.GREEN, 5),
    "kelp_short": lambda: kelp(8, 60, P.TEAL, 5),
    "clam_closed": lambda: clam(False),
    "clam_open": lambda: clam(True),
    "sponge": lambda: ground_part("tube_sponge", 124, (90, 278, 72, 66)),
    "brain_coral": lambda: ground_part("brain_coral", 160, (134, 318, 52, 34)),
    "starfish_0": lambda: starfish(0),
    "starfish_1": lambda: starfish(1),
    "starfish_2": lambda: starfish(2),
    "shy_fish": lambda: shy_fish(False),
    "shy_fish_blink": lambda: shy_fish(True),
    "bottle": buried_bottle,
    "sand_mound": sand_mound,
    "bubble_small": lambda: bubble(2 * K),
    "bubble_large": lambda: bubble(4 * K),
    "small_fish": small_fish,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or PARTS:
        PARTS[name]().save(OUT / f"{name}.png", optimize=True)


if __name__ == "__main__":
    main()
