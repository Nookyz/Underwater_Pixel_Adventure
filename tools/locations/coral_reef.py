"""Builds the coral reef location.   python tools/locations/coral_reef.py

Layers are larger than the 640x360 view so they can shift for parallax.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import reef_parts as P
from canvas import BAYER, Canvas, fbm, haze, noise, ramp, rgb

MX, MY = 16, 8  # margin around the view
W, H = 640 + MX * 2, 360 + MY * 2
OUT = Path(__file__).resolve().parents[2] / "assets/locations/coral_reef"

WATER = ramp(
    "#b4f5e6", "#8debe0", "#66dcda", "#46c9d3", "#31b3cb", "#2599bd", "#2183ac", "#1f709a",
)  # fmt: skip
FAR = "#3fbccb"
MID = "#2fa3bf"


def view(x, y):
    """View coordinates to canvas coordinates."""
    return x + MX, y + MY


def water():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None]
    glow = 0.16 * np.exp(-(((x + 0.25) / 0.55) ** 2))  # brighter below the sun
    v = np.clip((y**0.85) * 1.02 - glow + (noise((H, W), 90, 3, 30) - 0.5) * 0.10, 0, 0.999)
    d = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
    k = np.clip(np.floor(v * len(WATER) + d * 0.55), 0, len(WATER) - 1).astype(int)
    a = np.full((H, W, 4), 255, np.uint8)
    a[..., :3] = WATER[k]
    return Image.fromarray(a)


def ridge(c, base, amp, seed, z, colors, cell=70):
    """Distant hills with a soft lit crest."""
    c.new()
    line = base - amp * fbm((1, W), cell, seed)[0] * 2 + amp
    depth = c.Y - line[None]
    f = fbm((H, W), 16, seed + 9)
    lum = 0.95 - depth / 46 + (f - 0.5) * 0.9
    c.put((slice(None), slice(None)), depth > 0, np.full((H, W), float(z)), lum, colors, dither=0.7)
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
    wreck(c, *view(452, 236), 50)
    line = ridge(c, 262, 16, 23, 120, ramp("#2b9cba", "#33a8c2", "#40b7ca", "#55c7d2"), 46)
    tint = lambda r: haze(r, "#36acc4", 0.80)
    for i, (x, kind, s) in enumerate(((40, "b", 44), (96, "f", 40), (168, "b", 34), (300, "f", 34), (345, "b", 30), (565, "b", 40), (622, "f", 48))):
        px, _ = view(x, 0)
        y = line[int(px)] + 5
        if kind == "b":
            P.branch_coral(c, px, y, s, tint(P.PURPLE), 110, i, thick=0.06)
        else:
            P.fan_coral(c, px, y, s, tint(P.TEAL), 110, i)
    return c.image()


def middle():
    c = Canvas(W, H)
    t = lambda r, k=0.50: haze(r, MID, k)
    ground = ridge(c, 292, 12, 41, 40, t(P.SAND, 0.52), 80)
    # left rise, framing the scene
    P.rock(c, *view(52, 318), 190, 150, 60, 5, t(P.ROCK), t(P.MOSS))
    P.rock(c, *view(182, 312), 90, 52, 66, 6, t(P.ROCK), t(P.MOSS))
    P.rock(c, *view(612, 318), 150, 120, 60, 7, t(P.ROCK), t(P.MOSS))
    P.rock(c, *view(520, 310), 74, 34, 66, 8, t(P.ROCK), t(P.MOSS))
    items = (
        (P.fan_coral, 30, 208, 62, P.PURPLE), (P.branch_coral, 88, 222, 46, P.PINK),
        (P.tube_sponge, 135, 268, 40, P.YELLOW), (P.brain_coral, 176, 276, 19, P.TEAL),
        (P.branch_coral, 226, 300, 42, P.RED), (P.fan_coral, 590, 232, 52, P.RED),
        (P.tube_sponge, 640, 232, 46, P.PURPLE), (P.branch_coral, 545, 292, 44, P.YELLOW),
        (P.brain_coral, 500, 298, 16, P.PINK), (P.fan_coral, 300, 304, 34, P.PINK),
        (P.brain_coral, 418, 304, 13, P.YELLOW),
    )  # fmt: skip
    for i, (fn, x, y, s, r) in enumerate(items):
        fn(c, *view(x, y), s, t(r, 0.42), 130 + i, i + 3)
    for i, x in enumerate((262, 338, 372, 460)):
        P.grass(c, *view(x, 306), 26, t(P.GREEN), 120, i, 5, 1.5)
    c.outline(outer=False)
    return c.image()


def ground_canvas():
    """The playable layer: full color, outlined. Also returns IDs of its parts."""
    c = Canvas(W, H)
    c.new()
    line = 306 + MY + 9 * (fbm((1, W), 90, 77)[0] - 0.5) * 2
    depth = c.Y - line[None]
    persp = np.clip(depth, 0, None) ** 0.72
    warp = noise((H, W), 60, 5, 14) * 7
    ripple = np.sin(persp * 1.55 + warp + np.sin(c.X / 37) * 0.8)
    lum = 0.70 + 0.15 * ripple - depth / 300 + (fbm((H, W), 40, 8) - 0.5) * 0.35
    lum = np.where(depth < 2, 0.95, lum)
    c.put((slice(None), slice(None)), depth > 0, np.zeros((H, W)), lum, P.SAND, dither=0.45, dark=rgb("#a9805f"))
    contact, parts = [], {}

    def put(fn, x, y, *a, **k):
        first = c.next_id + 1
        contact.append((x, y, k.pop("shadow", 0)))
        fn(c, *view(x, y), *a, **k)
        parts[fn.__name__, x] = (first, c.next_id)

    # left group
    put(P.rock, 40, 352, 150, 84, 20, 12, shadow=80)
    put(P.fan_coral, 20, 290, 70, P.PURPLE, 18, 3)
    put(P.branch_coral, 78, 296, 58, P.PINK, 40, 4)
    put(P.tube_sponge, 124, 338, 50, P.YELLOW, 90, 2, shadow=26)
    put(P.brain_coral, 160, 346, 22, P.TEAL, 120, 6, shadow=26)
    put(P.anemone, 40, 322, 32, P.RED, 110, 7)
    put(P.grass, 190, 344, 34, P.GREEN, 100, 9, 6, shadow=12)
    # right group
    put(P.rock, 606, 354, 130, 92, 20, 15, shadow=74)
    put(P.branch_coral, 628, 282, 54, P.YELLOW, 18, 21)
    put(P.table_coral, 578, 320, 62, 36, P.TEAL, 95, 3)
    put(P.fan_coral, 548, 342, 46, P.RED, 85, 13, shadow=16)
    put(P.brain_coral, 604, 350, 24, P.PINK, 130, 8, shadow=28)
    put(P.grass, 520, 346, 28, P.GREEN, 100, 4, 5, shadow=11)
    # small things on the sand
    put(P.rock, 330, 326, 34, 13, 50, 31, shadow=20)
    P.pebbles(c, *(v + MX for v in (210, 520)), *(v + MY for v in (320, 352)), 13, 50, 6)
    sand = (c.id == 1) & (depth > 2)
    for x, y, r in contact:  # soft shadow where something touches the sand
        if r:
            px, py = view(x, y)
            q = ((c.X - px) / r) ** 2 + ((c.Y - py) / (r * 0.16 + 2)) ** 2
            m = sand & (q + c.dither * 0.5 < 1)
            c.rgb[m] = P.SAND[0]
    c.outline()
    return c, parts


def ground():
    return ground_canvas()[0].image()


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
    a = np.array(c.image())
    a[~grown] = 0
    x0, y0 = view(box[0], box[1])
    return Image.fromarray(a).crop((x0, y0, x0 + box[2], y0 + box[3]))


def foreground():
    """Dark shapes close to the viewer, only in the corners."""
    c = Canvas(W, H)
    dark = ramp("#10284a", "#14355a", "#1a466c", "#205a7e")
    P.rock(c, 6, H + 26, 120, 66, 0, 51, dark, None)
    P.rock(c, W - 6, H + 24, 130, 60, 0, 52, dark, None)
    P.branch_coral(c, 26, H - 14, 60, dark, 40, 53, thick=0.09)
    P.fan_coral(c, W - 34, H - 12, 58, dark, 40, 54)
    return c.image()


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
    c.outline()
    im = c.image()
    for dx in (-3, 2):
        px, py = int(x) + dx, int(y) - 2
        if frame:
            for j in range(3):
                for i in range(2):
                    im.putpixel((px + i, py + j - 1), (46, 21, 48, 255))
            im.putpixel((px, py - 1), (255, 255, 255, 255))
        else:
            im.putpixel((px, py), (94, 26, 63, 255))
            im.putpixel((px + 1, py), (94, 26, 63, 255))
    if frame:
        for i, j in ((-1, 0), (0, 1), (1, 0)):
            im.putpixel((int(x) + i, int(y) + 2 + j), (94, 26, 63, 255))
    return im


def shy_fish(blink):
    c = Canvas(29, 21)
    c.new()
    for dy in (-5, 5):
        c.limb((8, 11), (2.5, 11 + dy), 2.4, 1.6, -2, P.PURPLE[1:5])
    c.limb((12, 6), (17, 3.5), 2.4, 1.2, -1, P.PURPLE[1:5])
    c.ball(16, 11, 0, 9.5, 7, P.YELLOW)
    c.limb((12, 5.5), (12, 16.5), 1.3, 1.3, 9, P.PURPLE[1:4])
    c.limb((14, 13), (10.5, 15), 1.6, 1.2, 14, P.YELLOW[1:4])
    c.outline()
    im = c.image()
    dark = (46, 21, 48, 255)
    for i in range(4):
        for j in range(5):
            if blink:
                col = dark if j == 3 else None
            else:
                col = dark if i >= 1 and 1 <= j <= 3 else (255, 255, 255, 255)
            if col:
                im.putpixel((18 + i, 6 + j), col)
    if not blink:
        im.putpixel((19, 7), (255, 255, 255, 255))
    im.putpixel((23, 14), dark)
    im.putpixel((22, 14), dark)
    return im


def buried_bottle():
    c = Canvas(41, 35)
    P.bottle(c, (15, 27), (22, 16), (27, 7.5), 6.6)
    c.outline()
    im = c.image()
    im.putalpha(Image.fromarray(np.where(np.arange(35)[:, None] < 30, np.array(im)[..., 3], 0).astype(np.uint8)))
    return im


def sand_mound():
    c = Canvas(41, 35)
    c.new()
    c.ball(12, 32, 0, 11, 6, P.SAND, rough=0.12, seed=2, dither=0.5, floor=33)
    c.ball(25, 32.5, 1, 13, 5, P.SAND, rough=0.12, seed=5, dither=0.5, floor=33)
    return c.image()


def bubble(r):
    n = r * 2 + 1
    a = np.zeros((n, n, 4), np.uint8)
    Y, X = np.mgrid[:n, :n] - r
    d = np.hypot(X, Y)
    a[d <= r + 0.3] = (190, 246, 246, 60)
    a[(d <= r + 0.3) & (d > r - 0.7)] = (214, 252, 248, 200)
    a[(np.hypot(X + r * 0.4, Y + r * 0.4) < max(r * 0.28, 0.6))] = (255, 255, 255, 255)
    return Image.fromarray(a)


def small_fish():
    rows = ["..aaa...b", ".aaaaa.bb", "aeaaaaabb", ".ccccc.bb", "..ccc...b"]
    col = dict(a="#2a86ac", b="#2478a0", c="#4bb3c8", e="#175a80")
    im = Image.new("RGBA", (9, 5))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".":
                im.putpixel((x, y), tuple(rgb(col[ch]).astype(int)) + (255,))
    return im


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
    "bubble_small": lambda: bubble(2),
    "bubble_large": lambda: bubble(4),
    "small_fish": small_fish,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or PARTS:
        PARTS[name]().save(OUT / f"{name}.png", optimize=True)


if __name__ == "__main__":
    main()
