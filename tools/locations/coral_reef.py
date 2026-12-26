"""Builds the coral reef location.   python tools/locations/coral_reef.py

Coordinates are in art pixels: the view is 640x360, saved three times larger.
Layers are slightly larger than the view; the margin around it is never seen.
"""

import math
import sys

import numpy as np
from PIL import Image

import reef_parts as P
from canvas import BAYER, K, Canvas, facets, fbm, haze, noise, normals, ramp, save_parts

MX, MY = 16, 8  # margin around the view
W, H = 640 + MX * 2, 360 + MY * 2

WATER = ramp(
    "#d2ffe8", "#92f7e2", "#54e4dc", "#2fc6d2", "#279fc2", "#2a7bae", "#2d5b97", "#2b417e", "#232c62", "#1a1f4b",
)  # fmt: skip
OPENING = 432, 40  # where daylight enters the grotto, in the view


def view(x, y):
    """View coordinates to canvas coordinates."""
    return x + MX, y + MY


def water():
    """Flat steps of color spreading from the opening, like in a deep cave."""
    X, Y = np.meshgrid(np.arange(W * K) / K - MX, np.arange(H * K) / K - MY)
    x, y = OPENING
    d = np.hypot((X - x) / 250, (Y - y) / 265)
    d = d + (fbm(X.shape, 70, 3) - 0.5) * 0.42 + facets(X.shape, 34, 8) * 0.07
    v = np.clip(d * 0.92 - 0.02, 0, 0.999)
    a = np.full((H * K, W * K, 4), 255, np.uint8)
    a[..., :3] = WATER[(v * len(WATER)).astype(int)]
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
    # the deck and the upper boards amidships are gone, as seen from inside
    board = np.clip(((ly - deck_y) / 5).astype(int), 0, 9)
    left = np.array([-14, -9, -17, -6, 2, 9, 0, 0, 0, 0])[board]
    right = np.array([71, 64, 73, 60, 52, 47, 0, 0, 0, 0])[board]
    crushed = (board < 6) & (lx > left) & (lx < right)
    hull = (np.abs(lx - 3) < 96) & (t > 0) & (t < 1) & ~crushed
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
            if -19 < p < 72:
                continue
            c.limb(T(p, top(p) + off), T(q, top(q) + off), r, r, front(p) - (3 if off < 0 else 1), tone, z2=front(q) - (3 if off < 0 else 1))
    c.new()
    for p in (24, 32, 41, 50):  # ribs in the hole
        c.limb(T(p, -12), T(p - 2, 4), 1.5, 1.5, z + 8, tone)
    for i, p in enumerate((-8, 4, 16, 28, 40, 52, 64)):  # bare frames above the broken boards
        rise = (4, 13, 2, 9, 16, 3, 7)[i]
        low = (-22, -14, -8, -6, -8, -12, -22)[i]
        q = T(p, low)
        for k in range(1, 7):
            f = k / 6
            nxt = T(p - 1.2 * f + 2.2 * f * f, low + (-40 - rise - low) * f)
            c.limb(q, nxt, 1.9 - 0.5 * f, 1.8 - 0.5 * f, z + 27 - 14 * f * f, tone, tex=lambda _: 0.05)
            q = nxt
    c.new()
    deck_z = z + 6
    for a0, b0, r0, r1 in (
        ((-28, -36), (-20, -128), 3.2, 1.9), ((-50, -101), (6, -93), 1.6, 1.3),
        ((-42, -76), (0, -70), 1.5, 1.2), ((92, -52), (126, -74), 2.3, 1.1),
    ):  # fmt: skip
        c.limb(T(*a0), T(*b0), r0, r1, deck_z + (4 if r0 < 2 else 0), tone)
    c.new()
    for a0, b0 in (((-20, -126), (-80, -60)), ((-20, -126), (28, -58)), ((-24, -98), (5, -52))):
        c.limb(T(*a0), T(*b0), 0.45, 0.45, deck_z - 4, tone[:4])
    # torn sail hanging in folds
    c.new()
    sx, sy = (lx + 48) / 23, (ly + 100) / 22
    torn = 0.62 + 0.30 * np.sin(sx * 9) + 0.12 * np.sin(sx * 23)
    sail = (sx > 0) & (sx < 1) & (sy > 0.02 - 0.12 * sx) & (sy < torn)
    folds = deck_z + 2 + 2.2 * np.sin(sx * 15 + sy * 2)
    c.surface(everything, sail, folds, tone[2:], tex=0.12)


def far():
    """Walls of the grotto fading into the light and the ship lying in it."""
    c = Canvas(W, H)
    c.key, c.ambient, c.shadow = (*view(*OPENING), 230, 0.95), 0.20, 0.10
    P.grotto(c, *view(424, 90), 168, 330, -330, 21, haze(P.ROCK, "#2fa6c0", 0.72), haze(P.MOSS, "#3cc0c4", 0.62), 0.30)
    P.grotto(c, *view(420, 100), 236, 330, -240, 34, haze(P.ROCK, "#2a6ea6", 0.55), haze(P.MOSS, "#2c92ac", 0.50), 0.30)
    P.vines(c, 90, 12, haze(P.MOSS, "#3cc0c4", 0.40), 60)
    sand = haze(P.SAND, "#2f7fb0", 0.42)
    sea_floor(c, 256, 12, 23, sand, 46, slope=1.4, dune=1.4, z=-150)
    wreck(c, *view(452, 243), -110, haze(P.WOOD, "#1c5a92", 0.45))
    # sand drifted over the keel, so the ship lies in the bottom
    drift = lambda u, v: 0.9 * np.sin(v * 9 + 3 * u * u) + 5 * fbm(u.shape, 30, 65)
    for x, y, rx, ry in ((388, 264, 62, 15), (452, 273, 84, 17), (522, 263, 56, 15)):
        c.ball(*view(x, y), -92, rx, ry, sand, bump=drift, rz=24)
    for x, y, w, h, seed in ((322, 268, 44, 24, 81), (214, 272, 70, 40, 82), (572, 270, 50, 30, 83)):
        P.rock(c, *view(x, y), w, h, -90, seed, haze(P.ROCK, "#2a5c9a", 0.45), haze(P.MOSS, "#2a86a4", 0.40))
    tint = lambda r: haze(r, "#2c62a4", 0.42)
    for i, (fn, x, y, size, colors) in enumerate((
        (P.branch_coral, 172, 240, 34, P.PURPLE), (P.fan_coral, 212, 226, 32, P.TEAL),
        (P.fan_coral, 306, 236, 28, P.PURPLE), (P.branch_coral, 340, 240, 22, P.PINK),
        (P.branch_coral, 582, 236, 34, P.PURPLE), (P.fan_coral, 616, 236, 40, P.TEAL),
    )):  # fmt: skip
        P.plant(c, fn, *view(x, y), size, tint(colors), seed=i)
    return c.image()


def middle():
    c = Canvas(W, H)
    c.key, c.ambient = (*view(*OPENING), 190, 1.0), 0.15
    t = lambda r, k=0.20: haze(r, "#20387c", k)
    c.lights = [(*view(x, y), 20, 0.6, "#ff8a2c") for x, y in ((118, 118), (620, 196), (190, 256))]
    P.grotto(c, *view(374, 170), 238, 212, -40, 47, t(P.ROCK), t(P.MOSS), 0.36)
    P.vines(c, 130, 5, t(P.MOSS), 64)
    colonies = [(*view(x, y), r) for x, y, r in (
        (118, 118, 9), (620, 196, 8), (70, 150, 13), (100, 60, 11), (150, 30, 9), (610, 110, 14), (590, 60, 10),
        (636, 160, 13), (20, 110, 12), (130, 180, 10), (600, 160, 9),
    )]  # fmt: skip
    P.polyps(c, colonies, 4, (P.YELLOW, P.YELLOW, P.PURPLE, P.TEAL, P.PINK, P.PURPLE, P.TEAL))
    sea_floor(c, 290, 12, 41, t(P.SAND), 80, dune=1.6)
    for x, y, w, h, seed in ((40, 322, 200, 150, 5), (186, 318, 92, 56, 6), (616, 322, 150, 140, 7), (520, 318, 76, 40, 8)):
        P.rock(c, *view(x, y), w, h, 40, seed, t(P.ROCK), t(P.MOSS))
    items = (
        (P.fan_coral, 30, 198, 56, P.PURPLE), (P.branch_coral, 88, 216, 44, P.PINK),
        (P.tube_sponge, 146, 266, 36, P.PURPLE), (P.anemone, 190, 266, 24, P.YELLOW),
        (P.fan_coral, 236, 292, 38, P.PURPLE), (P.branch_coral, 584, 206, 46, P.PURPLE),
        (P.tube_sponge, 628, 214, 38, P.TEAL), (P.branch_coral, 548, 284, 38, P.PINK),
        (P.brain_coral, 512, 286, 13, P.TEAL), (P.fan_coral, 306, 296, 30, P.PINK),
        (P.brain_coral, 410, 297, 11, P.PURPLE),
    )  # fmt: skip
    for i, (fn, x, y, size, colors) in enumerate(items):
        P.plant(c, fn, *view(x, y), size, t(colors, 0.14), seed=i + 3)
    small = [(*view(x, y), size) for x, y, size in (
        (8, 238, 22), (60, 244, 18), (108, 258, 16), (206, 290, 16),
        (572, 252, 18), (610, 262, 20), (490, 294, 14), (636, 274, 18),
    )]  # fmt: skip
    P.scatter(c, small, [t(r, 0.14) for r in (P.TEAL, P.PINK, P.PURPLE, P.YELLOW)], 90)
    for i, x in enumerate((266, 340, 372, 460)):
        P.plant(c, P.grass, *view(x, 297), 24, t(P.GREEN), seed=i, n=5, width=1.5)
    c.outline(outer=False)
    return c.image()


def ground_canvas():
    """The playable layer: strongest colors, outlined. Also returns IDs of its parts."""
    c = Canvas(W, H)
    c.key, c.ambient = (*view(390, 90), 260, 0.92), 0.17
    c.lights = [
        (*view(46, 300), 38, 1.0, "#ff7a2c"), (*view(124, 292), 36, 0.8, "#ffb43c"),
        (*view(556, 312), 34, 0.6, "#ff3c9c"), (*view(424, 318), 46, 0.6, "#a070ff"),
    ]  # fmt: skip
    sea_floor(c, 306 + MY, 4.5, 77, P.SAND, 90, dune=1.5)
    parts = {}

    def rock(x, y, w, h, seed):
        foot = (y + MY - 306 - MY) * 1.6  # depth of the sand under it
        P.rock(c, *view(x, y), w, h, foot - 14, seed)

    def put(fn, x, y, size, *a, **k):
        parts[fn.__name__, x] = P.plant(c, fn, *view(x, y), size, *a, **k)

    rock(40, 358, 150, 90, 12)
    rock(606, 358, 130, 96, 15)
    # left group
    put(P.fan_coral, 20, 284, 66, P.PURPLE, seed=3, front=False)
    put(P.branch_coral, 74, 290, 52, P.PINK, seed=4)
    put(P.anemone, 40, 318, 32, P.YELLOW, seed=7)
    put(P.tube_sponge, 124, 336, 50, P.YELLOW, seed=2)
    put(P.brain_coral, 160, 345, 22, P.TEAL, seed=6)
    put(P.grass, 192, 344, 34, P.GREEN, seed=9, n=6)
    # right group
    put(P.branch_coral, 626, 274, 50, P.PURPLE, seed=21)
    put(P.table_coral, 576, 316, 62, 36, P.TEAL, seed=3)
    put(P.branch_coral, 556, 344, 42, P.PINK, seed=13)
    put(P.brain_coral, 602, 338, 20, P.PURPLE, seed=8)
    put(P.grass, 520, 346, 28, P.GREEN, seed=4, n=5)
    small = [(*view(x, y), size) for x, y, size in (
        (80, 324, 16), (12, 338, 20), (62, 340, 18), (84, 350, 15), (634, 318, 18), (584, 346, 15), (560, 352, 13),
    )]  # fmt: skip
    P.scatter(c, small, [P.TEAL, P.PURPLE, P.PINK, P.PURPLE, P.YELLOW], 40)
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
        c.tex[c.floor] -= (0.12 * (d < 1) + 0.12 * (d < 0.7))[c.floor]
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
    x1, y1 = x0 + box[2], y0 + box[3]
    return Image.fromarray(a).crop((x0 * K, y0 * K, x1 * K, y1 * K))


def foreground():
    """Nearest rim of the grotto: almost black, with a thin edge of light."""
    c = Canvas(W, H)
    c.key, c.ambient, c.shadow = (*view(400, 130), 150, 0.62), 0.04, 0
    dark = ramp("#05061a", "#080a24", "#0d1034", "#171a50", "#33308a", "#6a55c8")
    P.grotto(c, *view(326, 200), 362, 226, 0, 58, dark, None, 0.15, depth=40)
    P.vines(c, 46, 9, dark[1:], 40)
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
    c.ball(12, 32, 0, 11, 6, P.SAND, tex=lambda u, v: -0.28, rough=0.12, seed=2, floor=33)
    c.ball(25, 32.5, 1, 13, 5, P.SAND, tex=lambda u, v: -0.28, rough=0.12, seed=5, floor=33)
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


def glow():
    """Soft warm halo; dithering hides the borders between its steps."""
    n = 81
    Y, X = np.mgrid[:n, :n] - n // 2
    d = np.hypot(X, Y) / (n // 2)
    dither = np.tile(BAYER, (n // 4 + 1, n // 4 + 1))[:n, :n]
    level = np.clip(np.round(np.clip(1 - d, 0, 1) ** 2.0 * 9 + dither), 0, 9) / 9
    a = np.zeros((n, n, 4), np.uint8)
    a[..., :3] = (255, 158, 40)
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


REEF = "locations/coral_reef"
FOLDERS = {
    f"{REEF}/background": {
        "water": water,
        "far": far,
        "middle": middle,
        "ground": ground,
        "foreground": foreground,
    },
    f"{REEF}/plants": {
        "kelp_tall": lambda: kelp(3, 96, P.GREEN, 5),
        "kelp_short": lambda: kelp(8, 60, P.TEAL, 5),
    },
    f"{REEF}/clam": {"clam_closed": lambda: clam(False), "clam_open": lambda: clam(True)},
    f"{REEF}/sponge": {"sponge": lambda: ground_part("tube_sponge", 124, (90, 278, 72, 66))},
    f"{REEF}/shy_fish": {
        "brain_coral": lambda: ground_part("brain_coral", 160, (134, 318, 52, 34)),
        "shy_fish": lambda: shy_fish(False),
        "shy_fish_blink": lambda: shy_fish(True),
    },
    f"{REEF}/starfish": {f"starfish_{i}": lambda i=i: starfish(i) for i in range(3)},
    f"{REEF}/bottle": {"bottle": buried_bottle, "sand_mound": sand_mound},
    # shared by all locations
    "effects": {
        "bubble_small": lambda: bubble(2 * K),
        "bubble_large": lambda: bubble(4 * K),
        "glow": glow,
    },
    "creatures/fish": {"small_fish": small_fish, "tiny_fish": tiny_fish},
    "creatures/jellyfish": {f"jellyfish_{i}": lambda i=i: jellyfish(i) for i in range(3)},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
