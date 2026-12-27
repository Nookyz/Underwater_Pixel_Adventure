"""Draws the treasure map, its ink and the large bottle.   python tools/ui/map.py [part ...]

A place on the map needs two pictures of one size: the drawing and its ink stain.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "locations"))
import reef_parts as P  # noqa: E402
from canvas import BAYER, Canvas, fbm, noise, ramp, rgb, save_parts  # noqa: E402

PAPER = ramp("#8a5a38", "#b98a52", "#d9b478", "#ecd098", "#f5e1b0", "#fbeec8")
SEPIA = rgb("#6b3a2a")
INK = ramp("#120c30", "#1b1444", "#271c5c", "#3a2b7c")
SHEET = 560, 306
PLACE = 170, 124  # drawing and ink of one place


def dither(shape):
    return np.tile(BAYER, (shape[0] // 4 + 1, shape[1] // 4 + 1))[: shape[0], : shape[1]]


def picture(color, alpha):
    a = np.zeros((*alpha.shape, 4), np.uint8)
    a[..., :3] = np.clip(color, 0, 255)
    a[..., 3] = alpha * 255
    a[~alpha] = 0
    return Image.fromarray(a)


def steps(level, colors):
    """Brightness 0..1 to clean dithered color steps."""
    i = level * (len(colors) - 1) + dither(level.shape) * 0.55
    return colors[np.clip(np.round(i).astype(int), 0, len(colors) - 1)]


# ---------------------------------------------------------------- parchment
def sheet():
    w, h = SHEET
    shape = h, w
    Y, X = np.mgrid[:h, :w] + 0.5
    ragged = (fbm((1, w), 26, 1)[0] - 0.5) * 9, (fbm((1, w), 26, 7)[0] - 0.5) * 9
    top, bottom = 5 + ragged[0], h - 5 + ragged[1]
    for x, depth, wide in ((143, 13, 7), (396, 9, 5), (505, 15, 8)):  # small tears
        top = np.maximum(top, 5 + depth * np.clip(1 - np.abs(np.arange(w) - x) / wide, 0, 1))
    for x, depth, wide in ((88, 9, 6), (300, 14, 8)):
        bottom = np.minimum(bottom, h - 5 - depth * np.clip(1 - np.abs(np.arange(w) - x) / wide, 0, 1))
    paper = (Y > top) & (Y < bottom)
    edge = np.minimum(Y - top, bottom - Y)
    level = 0.70 + (fbm(shape, 60, 3) - 0.5) * 0.55 + (noise(shape, 3, 5) - 0.5) * 0.10
    level -= 0.45 * np.exp(-np.clip(edge, 0, 99) / 7)
    for x in (140, 280, 420):  # folds
        d = X - x
        level += np.where(np.abs(d + 1) < 1, 0.13, 0) - np.where(np.abs(d - 1) < 1, 0.20, 0) - 0.06 * np.exp(-np.abs(d) / 9)
    image = picture(steps(np.clip(level, 0, 1), PAPER), paper)
    draw = ImageDraw.Draw(image)
    line = tuple(int(v) for v in SEPIA)
    soft = (168, 112, 68, 255)
    frame(draw, 16, 22, w - 17, h - 23, line, soft)
    compass(draw, 64, 74, 27, line)
    for x, y in ((150, 47), (205, 262), (44, 134), (330, 252), (396, 46), (470, 128), (236, 222), (302, 40)):
        waves(draw, x, y, soft)
    route(draw, line)
    cross(image, 503, 78)
    return image


def frame(draw, x0, y0, x1, y1, line, soft):
    draw.rectangle((x0, y0, x1, y1), outline=line)
    draw.rectangle((x0 + 3, y0 + 3, x1 - 3, y1 - 3), outline=soft)
    for x in (x0, x1 - 6):
        for y in (y0, y1 - 6):
            draw.rectangle((x, y, x + 6, y + 6), outline=line, fill=(217, 180, 120, 255))
            draw.rectangle((x + 2, y + 2, x + 4, y + 4), fill=line)


def compass(draw, x, y, r, line):
    red, pale = (176, 62, 46, 255), (245, 225, 176, 255)
    draw.ellipse((x - r * 0.66, y - r * 0.66, x + r * 0.66, y + r * 0.66), outline=line)
    for i in range(8):
        a, reach, wide = math.tau * i / 8, r * (0.55 if i % 2 else 1), r * 0.17
        tip = x + math.sin(a) * reach, y - math.cos(a) * reach
        for side, fill in ((-1, pale), (1, red if i == 0 else line)):
            q = x + math.cos(a) * wide * side, y + math.sin(a) * wide * side
            draw.polygon((tip, q, (x, y)), fill=fill, outline=line)


def waves(draw, x, y, color):
    for k, (dx, dy) in enumerate(((0, 0), (9, 5))):
        for i in range(3 - k):
            draw.arc((x + dx + i * 7, y + dy, x + dx + i * 7 + 7, y + dy + 5), 180, 360, fill=color)


def route(draw, line):
    """Dashes from the reef past the ship to the cross. Ink hides where they lead in between."""
    points = np.array([(150, 196), (176, 172), (190, 150), (300, 132), (338, 176), (392, 190), (436, 158), (452, 108), (484, 88)], float)
    t = np.linspace(0, len(points) - 1, 1600)
    path = np.stack([np.interp(t, range(len(points)), points[:, k]) for k in (0, 1)], 1)
    for _ in range(40):
        path[1:-1] = (path[:-2] + path[2:]) / 2
    kernel = np.ones(121) / 121
    path = np.stack([np.convolve(np.pad(path[:, k], 60, "edge"), kernel, "valid") for k in (0, 1)], 1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    for start in np.arange(0, run[-1] - 5, 10):
        a, b = (tuple(path[np.searchsorted(run, start + s)]) for s in (0, 5))
        draw.line((a, b), fill=line, width=2)


def cross(image, x, y):
    c = Canvas(34, 34)
    red = ramp("#6e1c24", "#a83028", "#d0482f", "#e8683e")
    c.new()
    c.limb((6, 7), (28, 27), 3.2, 2.4, 0, red)
    c.limb((27, 6), (7, 28), 2.4, 3.2, 1, red)
    c.outline()
    image.alpha_composite(c.image(), (x - 17, y - 17))


def roll():
    """Rolled end of the parchment."""
    w, h = 20, 318
    Y, X = np.mgrid[:h, :w] + 0.5
    u = (X - w / 2) / (w / 2)
    wob = (fbm((h, 1), 30, 11) - 0.5) * 1.5
    body = (np.abs(X - w / 2 + wob) < w / 2 - 1) & (Y > 3 + 3 * u * u) & (Y < h - 3 - 3 * (1 - u * u))
    level = 0.28 + 0.62 * np.exp(-(((u + 0.3) / 0.42) ** 2)) + (fbm((h, w), 14, 12) - 0.5) * 0.35
    level[(np.abs(X - 15.5) < 0.6)] -= 0.22  # edge of the outer turn
    a = picture(steps(np.clip(level, 0, 1), PAPER), body)
    return outlined(a, SEPIA)


def outlined(image, color):
    a = np.array(image)
    solid = np.pad(a[..., 3] > 0, 1)
    near = solid[:-2, 1:-1] | solid[2:, 1:-1] | solid[1:-1, :-2] | solid[1:-1, 2:]
    rim = near & (a[..., 3] == 0)
    a[rim] = (*color, 255)
    return Image.fromarray(a)


# ------------------------------------------------------------------- places
def aged(colors, amount=0.38):
    """Faded watercolor: any ramp pulled toward the parchment."""
    return colors * (1 - amount) + np.linspace(0, 1, len(colors))[:, None] * (PAPER[4] - SEPIA) * amount + SEPIA * amount


def ground(c, x, y, rx, ry, colors):
    c.new()
    c.ball(x, y, -30, rx, ry, colors, rough=0.10, seed=3, rz=8)


def reef():
    """The grotto arch with corals and the clam."""
    c = Canvas(*PLACE)
    stone, moss, sand = aged(P.ROCK, 0.45), aged(P.MOSS, 0.45), aged(P.CREAM[1:], 0.25)
    P.rock(c, 34, 96, 38, 64, -8, 3, stone, moss)
    P.rock(c, 136, 96, 36, 56, -8, 5, stone, moss)
    P.rock(c, 82, 38, 84, 26, -14, 8, stone, moss)
    c.new()
    c.ball(85, 101, 30, 70, 12, sand, rough=0.10, seed=3, rz=8)
    P.branch_coral(c, 58, 101, 36, aged(P.PINK), 50, 2)
    P.tube_sponge(c, 118, 100, 32, aged(P.YELLOW), 50, 4)
    P.fan_coral(c, 137, 104, 30, aged(P.PURPLE), 60, 6)
    P.brain_coral(c, 40, 105, 11, aged(P.TEAL), 60, 1)
    P.grass(c, 24, 103, 24, aged(P.GREEN), 60, 3)
    c.new()  # the clam with its pearl
    shell = aged(P.CREAM, 0.15)
    c.ball(88, 102, 60, 13, 7, shell, floor=107)
    c.new()
    c.ball(88, 93, 56, 13, 8, shell)
    c.ball(88, 99, 67, 10, 3, aged(P.PURPLE[:3], 0.2))
    c.dot(88, 98, 2.6, "#fffaf0")
    low = 100 + 13 * np.sqrt(np.clip(1 - ((c.X - 85) / 76) ** 2, 0, 1))
    c.id[c.Y > low] = 0  # nothing hangs below the sand
    c.outline()
    return c.image()


def shipwreck():
    """The sunken ship from outside: broken hull, leaning masts, torn sail."""
    c = Canvas(*PLACE)
    wood, sand = aged(P.WOOD, 0.45), aged(P.CREAM[1:], 0.25)
    dark = aged(P.ROCK[:3], 0.2)
    ground(c, 86, 102, 68, 12, sand)
    # hull: a curved side seen from the left, bow raised
    X, Y = c.X, c.Y
    u = (X - 84) / 58
    deck = 74 - 15 * u**2 * np.sign(u) - 7 * np.abs(u) ** 3 - 3 * u
    keel = 108 - 34 * np.clip(np.abs(u), 0, 2) ** 3.2
    v = (Y - deck) / np.maximum(keel - deck, 1)
    side = (np.abs(u) < 1.06) & (v > 0) & (v < 1) & (Y < 104 + 1.5 * np.sin(X * 0.2))
    planks = np.where((v * 6) % 1 < 0.16, -0.26, 0) + (noise(X.shape, 14, 4, 2) - 0.5) * 0.3
    c.new()
    c.surface((slice(None), slice(None)), side, 22 * np.sqrt(np.clip(1 - (v - 0.35) ** 2 * 1.5, 0, 1)) - 4 * u * u, wood, planks)
    c.new()
    for x0, x1 in ((-1.06, 1.05),):  # rail
        xs = np.linspace(x0, x1, 26)
        top = lambda q: (84 + q * 58, 73 - 15 * q**2 * np.sign(q) - 7 * abs(q) ** 3 - 3 * q)
        for a, b in zip(xs, xs[1:]):
            if not 0.05 < a < 0.22:
                c.limb(top(a), top(b), 2.1, 2.1, 24, wood[1:])
    # the hole
    rough = (fbm(X.shape, 8, 8) - 0.5) * 0.9
    hole = np.hypot((X - 71) / 17, (Y - 89) / 9) + rough < 0.92
    c.new()
    c.put((slice(None), slice(None)), hole & side, np.full(X.shape, 60.0), np.dstack([X * 0, X * 0, X * 0 + 1]), dark[:2], -0.2)
    c.new()
    for x in (62, 75):
        c.limb((x, 78), (x + 2, 99), 1.4, 1.4, 62, wood[:4])
    # masts, yards, sail
    c.new()
    c.limb((98, 72), (112, 14), 2.6, 1.6, 4, wood)
    c.limb((62, 74), (57, 40), 2.6, 2.2, 4, wood)
    c.new()
    c.limb((84, 28), (131, 38), 1.4, 1.4, 12, wood)
    c.limb((137, 53), (160, 36), 1.9, 1.0, 8, wood)
    sail = (X > 86 + (Y - 30) * 0.10) & (X < 126 - (Y - 38) * 0.30)
    line = 30 + (X - 84) * 0.21
    sail &= (Y > line) & (Y < 56 + (fbm(X.shape, 9, 21) - 0.5) * 30 + np.abs(X - 104) * 0.2)
    sail &= np.hypot((X - 112) / 5, (Y - 49) / 4) > 1
    c.new()
    c.surface((slice(None), slice(None)), sail, 9 + 5 * np.sin((X - 86) / 38 * math.pi), aged(P.CREAM, 0.3), np.where((X - Y * 0.1) % 9 < 1, -0.12, 0))
    P.grass(c, 30, 106, 20, aged(P.GREEN, 0.25), 60, 5)
    P.branch_coral(c, 142, 106, 18, aged(P.PINK, 0.25), 60, 7)
    c.outline()
    return c.image()


SQUARE = 112, 100  # smaller than the others: it lies between the ship and the octopus


def town_square():
    """The clock tower of the town with two shell houses."""
    c = Canvas(*SQUARE)
    pink, wall, wood = aged(P.PINK, 0.35), aged(P.CREAM, 0.2), aged(P.WOOD, 0.3)
    ground(c, 56, 82, 50, 11, aged(P.CREAM[1:], 0.25))
    for x, y, r in ((24, 78, 15), (89, 80, 17)):
        c.new()
        c.ball(x, y - 6, 0, r * 0.86, 12, wall, floor=y + 3)
        c.new()
        c.limb((x, y - 5), (x, y + 2), r * 0.27, r * 0.27, 14, wood)
        for k, (up, wide) in enumerate(((13, 1.12), (19, 0.84), (25, 0.5), (29, 0.22))):
            c.new()
            c.ball(x, y - up, 20 + k * 3, r * wide, 5.4 - k * 0.7, pink)
    for k in range(8):  # the tower, a twisted shell
        c.new()
        wide = 15.5 - k * 1.75
        c.limb((56 - wide * 0.5, 74 - k * 8.4), (56 + wide * 0.5, 70 - k * 8.4), wide * 0.62, wide * 0.62, 30 - k, pink)
    c.new()
    c.limb((44, 80), (68, 80), 5, 5, 34, aged(P.ROCK, 0.45))
    c.new()
    c.ball(57, 45, 60, 11, 11.5, wood)
    c.new()
    c.dot(57, 45, 8.6, "#fbeec8", z=900)
    dark = ramp("#4a2c1e")
    c.limb((57, 45), (57, 38.6), 0.9, 0.9, 960, dark)
    c.limb((57, 45), (61.4, 47), 0.9, 0.9, 960, dark)
    P.branch_coral(c, 40, 90, 14, aged(P.PURPLE, 0.25), 70, 4)
    P.grass(c, 72, 90, 13, aged(P.GREEN, 0.25), 70, 2)
    c.outline()
    return c.image()


# ---------------------------------------------------------------------- ink
def puddle(shape, blobs, seed, rough=0.75):
    """Field of merged drops: above 0 is ink, higher is deeper."""
    Y, X = np.mgrid[: shape[0], : shape[1]] + 0.5
    field = np.zeros(shape)
    for x, y, rx, ry in blobs:
        field += np.exp(-1.1 * (((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2)) * 1.5
    return field - 0.5 + (fbm(shape, 22, seed) - 0.5) * rough + (fbm(shape, 9, seed + 60) - 0.5) * 0.5


def splashes(shape, x, y, reach, seed, count=15):
    """Tongues thrown outward from the middle of a stain, each ending in a drop."""
    rng = np.random.default_rng(seed)
    c = Canvas(shape[1], shape[0])
    c.new()
    for i in range(count):
        a = math.tau * (i + rng.uniform(-0.35, 0.35)) / count
        far = rng.uniform(0.78, 1.0)
        end = x + math.cos(a) * reach[0] * far, y + math.sin(a) * reach[1] * far
        c.limb((x + math.cos(a) * reach[0] * 0.4, y + math.sin(a) * reach[1] * 0.4), end, 7, 1.0, 0, INK)
        c.ball(*end, 0, *[rng.uniform(1.6, 3.4)] * 2, INK)
    return np.where(c.id > 0, 0.12, -1.0)


def drops(shape, seed, count, box, biggest=3.4):
    """Loose splashes around a stain."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    Y, X = np.mgrid[: shape[0], : shape[1]] + 0.5
    field = np.full(shape, -1.0)
    for _ in range(count):
        a, q = rng.uniform(0, math.tau), rng.uniform(0.86, 1.0)
        x, y = (x0 + x1) / 2 + math.cos(a) * q * (x1 - x0) / 2, (y0 + y1) / 2 + math.sin(a) * q * (y1 - y0) / 2
        field = np.maximum(field, (1 - np.hypot(X - x, Y - y) / rng.uniform(0.9, biggest)) * 0.5)
    return field


def stain(field, seed):
    """Ink color: a dark pooled rim, soft clouds and a wet light inside."""
    shape = field.shape
    level = 0.45 + (fbm(shape, 26, seed) - 0.5) * 1.5 + np.clip(field, 0, 0.5) * 0.35
    level -= 0.55 * np.exp(-np.clip(field, 0, 9) / 0.07)
    return picture(steps(np.clip(level, 0, 1), INK), field > 0)


def cover(drawing):
    """Thin ink over every pixel of a drawing, so nothing peeks out beside the stain."""
    solid = drawing.getchannel("A").filter(ImageFilter.MaxFilter(3))
    return np.where(np.array(solid) > 0, 0.05, -1.0)


def reef_ink():
    s = PLACE[::-1]
    f = puddle(s, ((52, 56, 36, 36), (88, 44, 40, 32), (122, 72, 32, 32), (84, 94, 60, 19), (24, 86, 18, 22), (146, 88, 19, 22)), 31, 0.55)
    f = np.maximum(f, splashes(s, 84, 62, (80, 58), 3))
    return stain(np.maximum.reduce([f, cover(reef()), drops(s, 5, 16, (6, 8, 164, 118))]), 32)


def ship_ink():
    s = PLACE[::-1]
    f = puddle(s, ((44, 80, 34, 28), (88, 62, 42, 38), (130, 72, 30, 34), (108, 34, 28, 24), (62, 50, 24, 24), (100, 96, 48, 18), (28, 92, 16, 14)), 41, 0.55)
    f = np.maximum(f, splashes(s, 86, 62, (80, 58), 8))
    return stain(np.maximum.reduce([f, cover(shipwreck()), drops(s, 6, 16, (6, 6, 164, 118))]), 42)


def octopus_ink():
    """The rest of the map lies under ink, and the stain has eight arms: whose work was it?"""
    s = 262, 250
    f = puddle(s, ((44, 46, 32, 34), (76, 70, 34, 32), (40, 98, 28, 28), (112, 96, 36, 30)), 51, 0.6)
    f = np.maximum(f, drops(s, 7, 24, (6, 10, 170, 236)))
    c = Canvas(s[1], s[0])
    hx, hy = 152, 140
    plain = ramp("#000000")
    c.new()
    c.ball(hx, hy - 6, 0, 33, 37, plain, rough=0.05, seed=2)
    c.ball(hx, hy + 24, 0, 25, 18, plain)
    # start angle, curl, length: from the head outward
    for angle, curl, length in ((200, 5, 13), (166, -9, 13), (142, 9, 12), (112, -8, 11), (78, 8, 11), (48, -9, 12), (20, 9, 13), (-18, -8, 12)):
        a, w = math.radians(angle), 9.5
        q = hx + math.cos(a) * 14, hy + 25 + math.sin(a) * 7
        for i in range(length):
            a += math.radians(curl * (0.35 + i * 0.26))
            t = q[0] + math.cos(a) * 7.6, q[1] + math.sin(a) * 7.6
            c.limb(q, t, w, w * 0.90, 0, plain)
            q, w = t, w * 0.90
        c.ball(*q, 0, w * 1.35, w * 1.25, plain)  # a drop hangs at the tip
    solid = Image.fromarray(((c.id > 0) * 255).astype(np.uint8))
    d = np.zeros(s)  # distance to the edge, for the pooled rim
    m = np.array(solid) > 0
    for _ in range(12):
        d += m
        m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    f = np.maximum(f, np.where(d > 0, d / 26, -1))
    image = stain(f, 52)
    a = np.array(image)
    Y, X = np.mgrid[: s[0], : s[1]] + 0.5
    for side in (-1, 1):  # paper left dry where the eyes were
        x = hx + side * 12.5
        eye = np.hypot((X - x) / 7.5, (Y - hy - 6) / 6.5) < 1
        pupil = np.hypot((X - x - 1) / 5, (Y - hy - 6) / 2) < 1
        a[eye & ~pupil] = 0
    return Image.fromarray(a)


def square_ink():
    s = SQUARE[::-1]
    f = puddle(s, ((30, 62, 24, 22), (56, 38, 22, 28), (82, 64, 24, 22), (56, 78, 40, 14)), 61, 0.55)
    f = np.maximum(f, splashes(s, 56, 52, (52, 46), 12))
    return stain(np.maximum.reduce([f, cover(town_square()), drops(s, 9, 10, (4, 4, 108, 96), 2.6)]), 62)


# -------------------------------------------------------------- fish marker
def here(wag):
    """Little fish that marks where the hero is."""
    c = Canvas(30, 26)
    skin, belly = P.YELLOW[1:], P.CREAM
    c.new()
    c.limb((8, 13), (3, 9 + wag), 1.6, 3.0, 0, P.RED[2:])
    c.limb((8, 13), (3, 17 + wag), 1.6, 3.0, 0, P.RED[2:])
    c.new()
    for a in (-120, -85, -50, 50, 85, 120, 160):
        r = math.radians(a)
        c.limb((16, 13), (16 + math.cos(r) * 11.5, 13 + math.sin(r) * 11.0), 2.6, 0.4, 1, P.RED[2:])
    c.new()
    c.ball(16, 13, 4, 9, 8.4, skin)
    c.ball(17, 17, 7, 7, 4.2, belly)
    c.dot(20.5, 11, 2.6, "#ffffff")
    c.dot(21.4, 11, 1.4, "#1c0a26", z=950)
    c.outline()
    return c.image()


# ------------------------------------------------------------------- bottle
BOTTLE = 214, 124
BASE, SHOULDER, MOUTH, RADIUS = (38, 86), (112, 58), (182, 31.5), 27


def along(t, a=BASE, b=MOUTH):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def bottle(rolled):
    """The found bottle, near. With or without the map inside."""
    c = Canvas(*BOTTLE)
    r = RADIUS
    c.new()
    c.limb(BASE, SHOULDER, r, r, 0, P.GLASS[:5])
    c.limb(SHOULDER, along(0.74), r * 0.98, r * 0.34, 0, P.GLASS[:5])
    c.limb(along(0.70), along(0.97), r * 0.33, r * 0.33, 4, P.GLASS[:5])
    c.new()
    for t in (0.955, 0.985):  # lip
        x, y = along(t)
        c.limb((x - 3.4, y - 8.9), (x + 3.4, y + 8.9), 3.0, 3.0, 12, P.GLASS[1:])
    if rolled:
        c.new()
        a, b = along(0.0), along(0.52)
        c.limb(a, b, r * 0.46, r * 0.46, 30, P.PAPER)
        c.new()
        c.ball(*b, 44, r * 0.18, r * 0.40, P.PAPER[:2])
        c.new()
        k = along(0.26)
        c.limb((k[0] - 4.5, k[1] - 12), (k[0] + 4.5, k[1] + 12), 3.0, 3.0, 45, P.RED[1:5])
        c.ball(k[0] + 1, k[1] + 1, 50, 5, 4.6, P.RED[2:])
    c.outline()
    glints = Canvas(*BOTTLE)  # apart, so they get no outline
    n = -0.356 * r, -0.934 * r
    for t0, t1, off, w, color in (
        (0.0, 0.40, 0.68, 1.9, "#ecfff0"), (0.45, 0.49, 0.68, 1.7, "#ecfff0"), (0.74, 0.88, 0.16, 1.2, "#ecfff0"),
        (0.03, 0.30, -0.74, 1.0, "#5cc48c"), (0.34, 0.37, -0.74, 1.0, "#5cc48c"),
    ):  # fmt: skip
        a, b = along(t0), along(t1)
        glints.new()
        glints.limb((a[0] + n[0] * off, a[1] + n[1] * off), (b[0] + n[0] * off, b[1] + n[1] * off), w, w, 0, ramp(color))
    for x, y, q in ((103, 86, 2.2), (110, 79, 1.4), (26, 100, 1.6)):
        glints.dot(x, y, q, "#a8ecb4")
    image = c.image()
    image.alpha_composite(glints.image())
    return image


def cork():
    c = Canvas(34, 28)
    c.new()
    speckle = lambda t: np.where((t * 7) % 1 < 0.2, -0.12, 0)
    c.limb((9, 18), (24, 12), 8.0, 9.4, 0, P.CORK, tex=speckle)
    c.new()
    c.ball(25.5, 11.5, 14, 4.4, 8.2, P.CORK[1:])
    c.outline()
    return c.image()


def scroll():
    """The map still rolled up, on its way out of the bottle."""
    c = Canvas(88, 52)
    a, b = (14, 38), (72, 16)
    c.new()
    c.limb(a, b, 11, 11, 0, P.PAPER)
    c.new()
    c.ball(*b, 14, 4.6, 10.2, P.PAPER[:3])
    c.ball(*b, 20, 2.0, 5.2, P.PAPER[:1])
    c.new()
    c.limb((38, 15), (47, 40), 2.8, 2.8, 16, P.RED[1:5])
    c.ball(43, 28, 24, 4.6, 4.2, P.RED[2:])
    c.outline()
    return c.image()


def icon():
    """Unrolled map with a red cross, for the inventory."""
    c = Canvas(27, 27)
    Y, X = c.Y, c.X
    flat = np.dstack([X * 0, X * 0 - 0.5, X * 0 + 0.86])
    c.new()
    body = (X > 5) & (X < 22) & (Y > 5.5 + np.sin(X * 0.5)) & (Y < 21 + np.sin(X * 0.5))
    c.put((slice(None), slice(None)), body, X * 0, flat, P.PAPER, (noise(X.shape, 5, 2) - 0.5) * 0.35)
    for x in (4.5, 22.5):
        c.new()
        c.limb((x, 6), (x, 21), 2.5, 2.5, 5, P.PAPER)
    for q in ((8.5, 18.5), (10.5, 16.0), (13.0, 14.5)):
        c.dot(*q, 0.8, "#6b3a2a")
    c.limb((14.8, 8.5), (19.2, 12.5), 0.8, 0.8, 40, P.RED[2:4])
    c.limb((19.2, 8.5), (14.8, 12.5), 0.8, 0.8, 40, P.RED[2:4])
    c.dot(9, 9, 1.9, "#271c5c")
    c.outline()
    return c.image()


FOLDERS = {
    "ui/map": {
        "sheet": sheet, "roll": roll, "coral_reef": reef, "coral_reef_ink": reef_ink,
        "shipwreck": shipwreck, "shipwreck_ink": ship_ink, "octopus_ink": octopus_ink,
        "town_square": town_square, "town_square_ink": square_ink,
        "here_00": lambda: here(-1), "here_01": lambda: here(1),
    },
    "ui/bottle": {"bottle_full": lambda: bottle(True), "bottle_empty": lambda: bottle(False), "cork": cork, "scroll": scroll},
    "items": {"treasure_map": icon},
}  # fmt: skip

if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
