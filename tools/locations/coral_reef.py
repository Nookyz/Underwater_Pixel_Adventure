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
from canvas import BAYER, K, Canvas, dense, facets, fbm, haze, noise, normals, ramp, rgb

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


def sea_floor(c, base, amp, seed, colors, cell=70, slope=1.6, dune=2.4, z=0):
    """Sand rising from the viewer to a crest line, with wind-like ripples."""
    c.new()
    line = base - amp * fbm((1, W * K), cell, seed)[0] * 2 + amp
    depth = c.Y - line[None]
    near = np.clip(depth, 0, None)
    warp = noise((H * K, W * K), 60, seed + 5, 18) * 7 + np.sin(c.X / 37) * 0.8
    wave = np.sin(near**0.72 * 1.5 + warp)
    ripple = (wave + 0.35 * np.sin(2 * (near**0.72 * 1.5 + warp) + 0.8)) * dune * np.clip(near / 10, 0, 1)
    ripple *= 0.25 + 1.1 * noise((H * K, W * K), 46, seed + 6, 14)  # dying out here and there
    dunes = (fbm((H * K, W * K), 55, seed + 9) - 0.5) * dune * 7
    everything = (slice(None), slice(None))
    relief = ripple + dunes
    # lit as gentler ground than it is, otherwise the whole slope burns out
    direction = normals(near * 0.35 + relief)
    m = c.put(everything, depth > 0, z + near * slope + relief, direction, colors, -0.04)
    c.floor |= m
    # the crest catches the light
    c.tex[(depth > 0) & (depth < 2.2)] += 0.12
    return line


def cliff(c, base, amp, seed, colors, z, cell=60):
    """Distant rocky ridge."""
    c.new()
    big = facets((H * K, W * K), 34, seed + 1)
    small = facets((H * K, W * K), 13, seed + 2)
    line = base - amp * fbm((1, W * K), cell, seed)[0] * 2 + amp
    depth = c.Y - line[None] + big * 5 + small * 2
    height = z + np.clip(depth, 0, None) ** 0.8 * 1.4 + big * 9 + small * 3
    c.surface((slice(None), slice(None)), depth > 0, height, colors)


def wreck(c, x, y, z, tone):
    """Broken wooden ship lying on its side: a rounded planked hull."""
    tilt = math.radians(-9)
    ca, sa = math.cos(tilt), math.sin(tilt)
    T = lambda px, py: (x + px * ca - py * sa, y + px * sa + py * ca)
    dx, dy = c.X - x, c.Y - y
    lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca  # ship coordinates
    a = np.abs((lx + 5) / 95)
    deck_y = -38 - 20 * a**2.2 - np.where(lx < -52, 13, 0)
    keel_y = 16 - 30 * np.abs((lx + 5) / 100) ** 3.2
    t = (ly - deck_y) / np.maximum(keel_y - deck_y, 1)
    hull = (np.abs(lx - 3) < 96) & (t > 0) & (t < 1)
    bulge = np.sqrt(np.clip(1 - (t * 1.25 - 0.45) ** 2, 0, 1)) * (1 - 0.45 * a**2.5)
    row = np.clip(t, 0, 1) * 9
    seam = np.abs(row % 1 - 0.5) > 0.42
    joint = np.abs((lx + (row.astype(int) * 17) % 40) % 40) < 0.5
    grain = noise((H * K, W * K), 14, 71, 1.2) - 0.5
    boards = (np.random.default_rng(3).random((10, 9)) - 0.5)[np.clip(row, 0, 9).astype(int), np.clip((lx + 100) / 25, 0, 8).astype(int)]
    hx = (lx - 37) / 21
    hy = (ly + 16) / 20
    hole = hx**2 + hy**2 + 0.45 * (noise((H * K, W * K), 9, 72) - 0.5) < 1 - 0.0
    windows = (t > 0) & (np.abs(ly + 49) < 3.4) & (np.abs((lx + 84) % 10 - 3) < 2.6) & (lx > -87) & (lx < -58)
    height = z + 30 * bulge - np.where(seam | joint, 1.3, 0) + grain * 0.8
    c.new()
    everything = (slice(None), slice(None))
    c.surface(everything, hull & ~hole & ~windows, height, tone, tex=boards * 0.16 + grain * 0.12)
    c.new()
    c.surface(everything, hull & (hole | windows), z - 6 + 0 * height, tone[:3], tex=-0.45)
    xs = np.linspace(-92, 98, 60)
    top = lambda p: -38 - 20 * abs((p + 5) / 95) ** 2.2 - (13 if p < -52 else 0)
    front = lambda p: z + 30 * (1 - 0.45 * abs((p + 5) / 95) ** 2.5)
    c.new()
    for off, r in ((-1, 2.3), (11, 1.7)):  # rail and wale
        for p, q in zip(xs, xs[1:]):
            if off > 0 and 16 < p < 58:
                continue
            c.limb(T(p, top(p) + off), T(q, top(q) + off), r, r, front(p) - (3 if off < 0 else 1), tone, z2=front(q) - (3 if off < 0 else 1))
    c.new()
    for p in (24, 32, 41, 50):  # ribs in the hole
        c.limb(T(p, -36), T(p - 2, 4), 1.5, 1.5, z + 8, tone)
    c.new()
    deck_z = z + 6
    for a0, b0, r0, r1 in (
        ((-28, -36), (-20, -128), 3.2, 1.9), ((-50, -101), (6, -93), 1.6, 1.3),
        ((-42, -76), (0, -70), 1.5, 1.2), ((40, -38), (46, -84), 3.2, 2.5),
        ((46, -84), (76, -66), 2.1, 1.4), ((92, -52), (126, -74), 2.3, 1.1),
    ):  # fmt: skip
        c.limb(T(*a0), T(*b0), r0, r1, deck_z + (4 if r0 < 2 else 0), tone)
    c.new()
    for a0, b0 in (((-20, -126), (-80, -60)), ((-20, -126), (40, -48)), ((-24, -98), (12, -44)), ((44, -82), (92, -56))):
        c.limb(T(*a0), T(*b0), 0.45, 0.45, deck_z - 4, tone[:4])
    # torn sail hanging in folds
    c.new()
    sx, sy = (lx + 48) / 23, (ly + 100) / 22
    torn = 0.62 + 0.30 * np.sin(sx * 9) + 0.12 * np.sin(sx * 23)
    sail = (sx > 0) & (sx < 1) & (sy > 0.02 - 0.12 * sx) & (sy < torn)
    folds = deck_z + 2 + 2.2 * np.sin(sx * 15 + sy * 2)
    c.surface(everything, sail, folds, tone[2:], tex=0.12)


def far():
    c = Canvas(W, H)
    blue = "#36acc4"
    cliff(c, 232, 40, 11, haze(P.ROCK, "#4cc3d0", 0.84), -160)
    # rock towers fading into the blue
    for x, y, w, h, seed in ((250, 262, 74, 118, 91), (212, 262, 60, 78, 92), (322, 262, 50, 62, 93), (640, 262, 90, 150, 94)):
        P.rock(c, *view(x, y), w, h, -120, seed, haze(P.ROCK, "#38b0c8", 0.88), haze(P.MOSS, "#38b0c8", 0.88))
    sand = haze(P.SAND, "#3fb4c8", 0.66)
    line = sea_floor(c, 252, 14, 23, sand, 46, slope=1.4, dune=1.6, z=-40)
    wreck(c, *view(452, 243), -40, haze(P.WOOD, "#2090b6", 0.66))
    # sand drifted over the keel, so the ship lies in the bottom
    drift = lambda u, v: 0.9 * np.sin(v * 13 + 3 * u * u + 2 * noise(u.shape, 40, 66)) + 5 * fbm(u.shape, 30, 65)
    for x, y, rx, ry in ((388, 262, 62, 15), (452, 271, 84, 17), (522, 261, 56, 15)):
        c.ball(*view(x, y), -22, rx, ry, sand, bump=drift, rz=24)
    for x, y, w, h, seed in ((330, 262, 40, 20, 81), (205, 268, 56, 26, 82), (560, 268, 44, 22, 83)):
        P.rock(c, *view(x, y), w, h, -20, seed, haze(P.ROCK, blue, 0.72), haze(P.MOSS, blue, 0.72))
    tint = lambda r: haze(r, blue, 0.72)
    items = (
        (P.branch_coral, 40, 44, P.PURPLE), (P.fan_coral, 96, 40, P.TEAL),
        (P.branch_coral, 168, 34, P.PURPLE), (P.fan_coral, 296, 34, P.TEAL),
        (P.branch_coral, 345, 30, P.PURPLE), (P.branch_coral, 575, 36, P.PURPLE),
        (P.fan_coral, 622, 48, P.TEAL),
    )  # fmt: skip
    for i, (fn, x, size, colors) in enumerate(items):
        P.plant(c, fn, *view(x, 236), size, tint(colors), seed=i)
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
    sea_floor(c, 292, 12, 41, t(P.SAND, 0.44), 80, dune=1.8)
    for x, y, w, h, seed in ((52, 322, 190, 154, 5), (182, 318, 90, 58, 6), (612, 322, 150, 124, 7), (520, 316, 74, 40, 8)):
        P.rock(c, *view(x, y), w, h, 10, seed, t(P.ROCK), t(P.MOSS))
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
    small = [(*view(x, y), size) for x, y, size in (
        (8, 236, 24), (62, 240, 20), (100, 254, 16), (20, 262, 22), (104, 286, 18), (206, 288, 18),
        (574, 250, 20), (612, 256, 22), (566, 282, 18), (490, 292, 16), (636, 268, 20),
    )]  # fmt: skip
    P.scatter(c, small, [t(r, 0.38) for r in (P.YELLOW, P.PINK, P.TEAL, P.PURPLE, P.RED)], 90)
    for i, x in enumerate((262, 338, 372, 460)):
        P.plant(c, P.grass, *view(x, 296), 26, t(P.GREEN), seed=i, n=5, width=1.5)
    c.outline(outer=False)
    return lit(c.image(), center_light(0.74, 1.02))


def ground_canvas():
    """The playable layer: full color, outlined. Also returns IDs of its parts."""
    c = Canvas(W, H)
    line = sea_floor(c, 306 + MY, 4.5, 77, P.SAND, 90, dune=1.5)
    parts = {}

    def rock(x, y, w, h, seed):
        foot = (y + MY - 306 - MY) * 1.6  # depth of the sand under it
        P.rock(c, *view(x, y), w, h, foot - 14, seed)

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
    small = [(*view(x, y), size) for x, y, size in (
        (80, 324, 16), (12, 338, 20), (62, 340, 18), (84, 350, 15), (634, 318, 18), (584, 346, 15), (560, 352, 13),
    )]  # fmt: skip
    P.scatter(c, small, [P.TEAL, P.YELLOW, P.PINK, P.PURPLE, P.RED], 40)
    # boulders at the foot of the big rocks, half sunk in the sand
    for i, (x, y, w, h) in enumerate(((112, 362, 46, 26), (142, 361, 26, 13), (540, 363, 44, 24), (512, 361, 24, 12))):
        rock(x, y, w, h, 61 + i)
    # small things on the sand
    x, y = view(330, 324)
    c.new()
    c.ball(x, y, c.seat(x, y, 12)[1], 15, 8, P.ROCK, rough=0.16, seed=31, floor=y + 4)
    P.pebbles(c, *(v + MX for v in (210, 520)), *(v + MY for v in (320, 352)), 16, 6)
    # shade under objects that are separate sprites: the clam and the starfish
    for x, y, rx, ry in ((427, 335.5, 26, 7), (270, 346.5, 15, 5)):
        d = ((c.X - x - MX) / rx) ** 2 + ((c.Y - y - MY) / ry) ** 2
        c.tex[c.floor] -= (0.18 * (d < 1) + 0.16 * (d < 0.7))[c.floor]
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
    P.rock(c, 6, H + 12, 130, 60, 0, 51, dark, None)
    P.rock(c, W - 6, H + 12, 140, 56, 0, 52, dark, None)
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
    # ribs fan out from the hinge at the back
    ribs = lambda u, v: 1.5 * np.abs(np.cos(np.arctan2(u, 1.5 - v) * 9))
    front = lambda u, v: 1.5 * np.abs(np.cos(np.arctan2(u, v + 2.0) * 13))
    if opened:
        c.new()
        c.ball(x, y - 12, 0, 20, 15, P.PURPLE, bump=ribs)
        c.ball(x, y - 9, 10, 16, 10, P.PINK[1:5], tex=lambda u, v: v * 0.55)
    else:
        c.new()
        c.ball(x, y - 6, 0, 20, 11, P.PURPLE, bump=ribs)
    c.new()
    c.ball(x, y - 1, 30, 20.5, 8.5, P.PURPLE, bump=front, tex=lambda u, v: -0.04)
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
    c.ball(12, 32, 0, 11, 6, P.SAND, rough=0.12, seed=2, floor=33)
    c.ball(25, 32.5, 1, 13, 5, P.SAND, rough=0.12, seed=5, floor=33)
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
