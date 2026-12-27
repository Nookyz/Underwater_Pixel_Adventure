"""Cuts the sunken ship out of the user's picture and draws what moves in it.

python tools/locations/shipwreck_reference.py [part ...]

`reference/shipwreck.png` is that picture on our grid, `shipwreck_full.webp` the same four times finer:
moving parts are turned and bent there and reduced afterwards, see `animation.py`.
Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path
from typing import Callable, NamedTuple

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

from animation import Paint, curl, ellipse, limb, melt, save_animations
from canvas import ramp, save_parts
from reef_reference import flood, grow

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "shipwreck.png").convert("RGB"))
FULL = np.array(Image.open(REFERENCE / "shipwreck_full.webp").convert("RGB")).astype(float)
H, W = PICTURE.shape[:2]
SHIP = "locations/shipwreck"
FPS = 12

INK = (26, 14, 34)
WOOD = ramp("#24140f", "#4a2c1e", "#75492c", "#a06c3e", "#c8935a", "#e6bd84")
PURPLE = ramp("#35124a", "#5b2170", "#86358f", "#b04fae", "#d678c4", "#f4b0dc")
SUCKER = ramp("#a04a86", "#e08fb4", "#ffd2dc")
EYE = ramp("#8f9fc0", "#dfe6f0", "#ffffff", "#ffffff")

BELL_BOX = 196, 84, 78, 88
BELL_HOOK = 234.4, 90
CLAPPER_BOX = 200, 131, 68, 40
CLAPPER_HOOK = 234.4, 135
BELL = ((230, 108), (226, 110), (223, 116), (222, 126), (219, 131), (215.5, 135), (213.5, 139), (216, 142.5), (230, 143.6), (241, 143.4), (251, 142), (254, 139), (253, 135), (249, 130.5), (246, 125), (244.5, 115), (241, 109.5), (239, 108), (238.2, 102.5), (236, 102.5), (235, 108), (233, 108), (232.6, 103), (230.6, 103))  # fmt: skip
CHAIN = ((231.6, 90), (236.8, 90), (236.8, 109), (231.6, 109))
CLAPPER = ((231.4, 136), (239.4, 136), (239.4, 145), (237, 148), (239, 158), (239, 167), (232, 167), (232, 148), (231, 145))  # fmt: skip

LID = ((370.6, 227.5), (372, 224.6), (376, 222.2), (384, 221.4), (387, 219), (396, 218.4), (406, 218.8), (412, 220.4), (416, 222.6), (417.2, 225.4), (416, 228.4), (411, 231), (404, 233.4), (395, 235), (383, 235.2), (377, 234.2), (373, 231.6))  # fmt: skip
UPRIGHT = ((380.6, 232), (381, 239), (379, 244), (377.6, 252), (377.6, 274), (380, 281), (381.6, 289), (385, 292), (395, 292.6), (404, 296), (411, 296), (418, 292), (427, 289.4), (430, 287), (430.6, 281), (433, 273), (433, 249), (431, 240), (428.6, 231), (425, 227.4), (419, 224.6), (411, 223), (398, 223), (386, 226))  # fmt: skip
OCTOPUS_BOX = 350, 172, 100, 126
MOUTH = 404.8, 232.0, 23.0, 5.8  # the opening of the upright barrel: center and half size

LYING = ((134.6, 301), (134.8, 290), (137.8, 281), (142.6, 273.6), (150, 269.6), (163, 267.6), (180, 267.8), (192, 268.8), (204, 272.6), (213, 277.6), (220, 282.6), (224, 290), (225.4, 300), (224.6, 310), (221.6, 318), (216.6, 326.6), (206, 326.6), (201.6, 331.6), (196, 331.8), (188, 329.6), (176, 329.6), (168, 328.6), (158, 323.6), (150, 319.6), (143, 316.6), (138, 310))  # fmt: skip
BARREL_BOX = 130, 262, 100, 72
HOLLOW = ramp("#150c12", "#2c1a18", "#4d2f20", "#7a4d2e", "#a97342", "#cf9c62")
SAND = ramp("#26282e", "#454a4c", "#666d6a", "#868d84", "#a3a999")
PEARL_SHADOW = 207.0, 316.4, 8.0, 2.2
HEAD = 206.2, 304.6, 15.6, 24.4, 0.20  # the round lid of the lying barrel: center, half size, lean

SCALLOP = ((544.6, 178), (545.4, 172), (547, 168), (550, 165), (554, 162.4), (557, 160.8), (561, 160.8), (565, 162.2), (568, 164.6), (570.6, 168), (572.4, 173), (572.8, 179), (570.6, 182.4), (567, 185.6), (566.8, 191.4), (550.8, 191.4), (550, 187.4), (547.4, 184.4), (545.4, 181))  # fmt: skip
SCALLOP_BOX = 534, 152, 50, 48

HERMIT_BOX = 292, 312, 60, 38


# ------------------------------------------------------------------ layers
def drawn(points):
    paint = Paint((0, 0, W, H))
    return paint.polygon(points).reshape(H, 4, W, 4).mean(axis=(1, 3)) > 0.35


def mend(picture, mask, patch=4, reach=38, avoid=False):
    """Fills a hole with pieces of the picture from nearby that continue its edges best, never with
    those that hold something to `avoid`."""
    out, known = picture.astype(np.int32), ~mask
    size = 2 * patch + 1
    while not known.all():
        edge = np.argwhere(~known & grow(known))
        trust = [known[max(0, y - patch) : y + patch + 1, max(0, x - patch) : x + patch + 1].mean() for y, x in edge]
        y, x = np.clip(edge[int(np.argmax(trust))], patch, (H - patch - 1, W - patch - 1))
        here = slice(y - patch, y + patch + 1), slice(x - patch, x + patch + 1)
        top, left = max(0, y - reach), max(0, x - reach)
        area = slice(top, min(H, y + reach)), slice(left, min(W, x + reach))
        whole = sliding_window_view(~(mask | avoid)[area], (size, size)).all(axis=(2, 3))
        pieces = sliding_window_view(out[area], (size, size), axis=(0, 1))
        unlike = (np.abs(pieces - out[here].transpose(2, 0, 1)) * known[here]).sum(axis=(2, 3, 4))
        unlike = np.where(whole, unlike, 1 << 40)
        row, column = np.unravel_index(int(np.argmin(unlike)), unlike.shape)
        hole = ~known[here]
        out[here][hole] = pieces[row, column].transpose(1, 2, 0)[hole]
        known[here] = True
    return out.astype(np.uint8)


def anemone_place(name):
    still, arms = anemone_masks(name)
    x, y, w, h = ANEMONES[name].box
    place = np.zeros((H, W), bool)
    place[y : y + h, x : x + w] = np.logical_or.reduce([still, *arms]).reshape(h, 4, w, 4).any(axis=(1, 3))
    return grow(place)


def calm(picture, hole, source):
    """Fills a hole evenly from its edges, with the colors of `source` that are around it."""
    near = grow(grow(grow(hole))) & ~hole & source
    out = picture.astype(float)
    out[hole] = out[near].mean(axis=0)
    weight = (hole | near).astype(float)
    for _ in range(400):
        total, count = np.zeros(out.shape), np.zeros((H, W))
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            total += np.roll(out * weight[..., None], shift, axis)
            count += np.roll(weight, shift, axis)
        out[hole] = (total / np.maximum(count, 1)[..., None])[hole]
    colors = picture[near].astype(float)  # no new shades
    out[hole] = colors[np.abs(out[hole][:, None] - colors[None]).sum(axis=2).argmin(axis=1)]
    return out.astype(np.uint8)


def without_anemones(picture):
    """What is behind them shows between the moving arms."""
    rows, columns = np.mgrid[:H, :W]
    r, g, b = (picture[..., i].astype(int) for i in range(3))
    dull = picture.max(axis=2).astype(int) - picture.min(axis=2) < 28
    dark, pale = dull & (r < 72), dull & (r >= 72)

    place = anemone_place("anemone_sand")
    wood = place & (rows < 280)
    picture = calm(calm(picture, wood, dark), place & ~wood, pale)

    place = anemone_place("anemone_teal_left")
    sand = place & ((rows < 318) | (columns > 65)) & (rows < 328)
    picture = calm(calm(picture, sand, pale), place & ~sand, r < 60)

    bright = picture.max(axis=2).astype(int) - picture.min(axis=2) > 62
    picture = mend(picture, anemone_place("anemone_teal_right"), avoid=bright)

    place = anemone_place("anemone")
    water = place & (columns >= np.where(rows > 185, 56, 53))
    return mend(calm(picture, water, b > r + 48), place & ~water)


def with_mirror_shadow(picture):
    """The mirror image of the anemone touches the right rib."""
    body = [(MIRRORED[0] - x + 0.8, y + MIRRORED[1] + 1.4) for x, y in ANEMONES["anemone"].body]
    return np.where(drawn(body)[..., None], picture * 0.5, picture).astype(np.uint8)


def background_picture():
    """Without everything that moves. The upright barrel stays, only its lid is live."""
    out = PICTURE
    for shapes in ((BELL, CHAIN, CLAPPER), (LID,), (LYING,), (SCALLOP,)):
        hole = np.logical_or.reduce([drawn(shape) for shape in shapes])
        if shapes[0] is LID:
            hole &= ~(drawn(UPRIGHT) & (np.mgrid[:H, :W][0] > 236))
        out = mend(out, grow(grow(hole)))
    return with_mirror_shadow(without_anemones(out))


def layer(image):
    return Image.fromarray(np.pad(image, ((8, 8), (16, 16), (0, 0)), "edge"))


def background():
    return layer(BACKGROUND)


def front():
    """The ship and all that stands in it: animals outside swim behind it and show through the holes."""
    r, g, b = (BACKGROUND[..., i].astype(int) for i in range(3))
    water = (b > r + 48) & (b > 78) & (b > g - 28)
    start = np.zeros((H, W), bool)
    for x, y in ((325, 60), (327, 200), (90, 150), (140, 150), (190, 185), (330, 120), (10, 140), (120, 45), (230, 70)):
        start[y - 2 : y + 3, x - 2 : x + 3] = True
    water = flood(start, water)
    water[236:] = False
    return layer(np.dstack([BACKGROUND, ~water * np.uint8(255)]))


# -------------------------------------------------------------------- bell
def turned(paint, x, y, degrees):
    """Where every sample was before the turn around a point."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return x + (paint.X - x) * c + (paint.Y - y) * s, y + (paint.Y - y) * c - (paint.X - x) * s


@lru_cache
def whole_polygon(points):
    return Paint((0, 0, W, H)).polygon(points)


def inside_of(points, at):
    """A polygon looked up at other places."""
    whole = whole_polygon(points)
    rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((at[1], H), (at[0], W)))
    return whole[rows, columns]


def bell_body(swing):
    paint = Paint(BELL_BOX)
    at = turned(paint, *BELL_HOOK, swing)
    paint.picture(inside_of(CHAIN, at), FULL, at)
    body = inside_of(BELL, at)
    paint.picture(body, FULL, at)
    # the mouth is empty where the clapper was painted
    paint.fill(body & inside_of(((230, 135), (240.5, 135), (240.5, 143), (230, 143)), at), (52, 33, 27))
    return paint.frame()


def bell_clapper(swing):
    paint = Paint(CLAPPER_BOX)
    at = turned(paint, *CLAPPER_HOOK, swing)
    paint.picture(inside_of(CLAPPER, at), FULL, at)
    return paint.frame()


def poses(draw, largest, step):
    """All turns side by side, the picture at rest in the middle; `swinging_bell.gd` picks one."""
    return Image.fromarray(np.hstack([draw(i * step) for i in range(-round(largest / step), round(largest / step) + 1)]))


# ----------------------------------------------------------------- octopus
def eye(paint, x, y, rx, ry, look, look_up, closed, iris, skin, only):
    if closed > 0.85:  # a happy arc
        arc = np.abs(np.hypot((paint.X - x) / rx, (paint.Y - y - 2) / (ry * 0.75)) - 0.8) * rx < 0.75
        paint.fill(arc & (paint.Y < y + 1) & only, INK)
        return
    ball = ellipse(paint.X, paint.Y, x, y, rx, ry)
    paint.solid(ball, EYE, 4, 0.12, only=only, dark=INK)
    white = (ball < 0) & only
    px, py = x + look * rx * 0.34, y + 0.4 + look_up * ry * 0.3
    paint.fill(white & (ellipse(paint.X, paint.Y, px, py, rx * 0.66, ry * 0.68) < 0), iris[0])
    paint.fill(white & (ellipse(paint.X, paint.Y, px, py + 0.5, rx * 0.54, ry * 0.52) < 0), iris[1])
    paint.fill(white & (ellipse(paint.X, paint.Y, px, py, rx * 0.40, ry * 0.46) < 0), INK)
    paint.fill(white & (ellipse(paint.X, paint.Y, px - rx * 0.24, py - ry * 0.26, rx * 0.21, ry * 0.19) < 0), (255, 255, 255))
    paint.fill(white & (ellipse(paint.X, paint.Y, px + rx * 0.2, py + ry * 0.24, rx * 0.12, ry * 0.1) < 0), (255, 255, 255))
    if closed > 0.02:
        edge = y - ry + 2 * ry * closed
        paint.fill(white & (paint.Y < edge), skin)
        paint.fill(white & (np.abs(paint.Y - edge) < 0.5), INK)


def arm(paint, points, radii, only=None, suckers=0):
    """`suckers` tells the side they sit on: 1 or -1."""
    paint.solid(limb(paint.X, paint.Y, points, radii), PURPLE, 3.4, only=only)
    if not suckers:
        return
    for i in range(3, len(points) - 1):
        (ax, ay), (bx, by) = points[i - 1], points[i + 1]
        length = math.hypot(bx - ax, by - ay) or 1
        side = suckers * radii[i] * 0.55
        x, y, r = points[i][0] - (by - ay) / length * side, points[i][1] + (bx - ax) / length * side, radii[i] * 0.42
        spot = ellipse(paint.X, paint.Y, x, y, r, r)
        only_here = True if only is None else only
        paint.fill((spot < 0) & only_here, SUCKER[1])
        paint.fill((ellipse(paint.X, paint.Y, x - r * 0.15, y - r * 0.2, r * 0.6, r * 0.6) < 0) & only_here, SUCKER[2])


@lru_cache
def octopus(up=0.0, lid=(0.0, 0.0, 0.0), look=0.0, look_up=0.0, closed=0.0, raised=0.0, wave=0.0, tip=0.0, lean=0.0, peek=False):
    """`up` lifts it out of the barrel with the lid on its head, `tip` lifts the lid like a hat,
    `raised` and `wave` move the left arm, `peek` only shows the eyes under the lid."""
    paint = Paint(OCTOPUS_BOX)
    X, Y = paint.X, paint.Y
    mx, my, mrx, mry = MOUTH
    at_rest = up == 0 and lid == (0.0, 0.0, 0.0)
    barrel = paint.polygon(UPRIGHT)
    paint.picture(barrel, FULL)
    x, y = mx - 1 + lean, 246 - up * 31
    top = y - 17
    rest_x, rest_y = 394.4, 226.6
    follow = min(1.0, up * 1.6)
    lx = rest_x + (x - rest_x) * follow + lid[0] + tip * 5
    ly = (rest_y if peek else min(rest_y, top)) + lid[1] - tip * 11
    turn = lid[2] + tip * 16
    if not at_rest:
        rim = ellipse(X, Y, mx, my, mrx, mry)
        paint.fill(rim < 0.9, INK)
        paint.solid(rim, WOOD[1:], 3, 0.05, line=0)
        hollow = ellipse(X, Y, mx, my + 0.2, mrx - 2.6, mry - 1.7)
        paint.fill(hollow < 0.5, INK)
        paint.fill((hollow < 0) & (Y < my), (58, 34, 26))
    if up > 0:
        near = my + 0.4 + (mry - 1.7) * np.sqrt(np.clip(1 - ((X - mx) / (mrx - 2.6)) ** 2, 0, 1))
        open_ = (Y < near) & ((np.abs(X - mx) < mrx - 2.6) | (Y < my - 2))
        if peek:
            open_ &= Y > ly
        if raised > 0:  # the arm that waves, behind the head
            swing = 42 * math.sin(wave)
            points, radii = curl(mx - 13, my + 3, 108 + 14 * raised, 41 * raised, (70, 45, -60 + swing, -190 + swing * 2.2), 4.4, 1.5)
            arm(paint, points, radii, open_, suckers=1)
        head = ellipse(X, Y, x, y, 16.5, 17.5)
        skirt = ellipse(X, Y, x - lean * 0.6, y + 18, 18, 14)
        body = melt(head, skirt, 9)
        freckles = np.zeros(X.shape)
        for u, v, r in ((-10, -8, 2.0), (-6, -12, 1.4), (9, -10, 2.2), (12.5, -4, 1.3), (-13, -2, 1.2), (3.5, -13, 1.2), (-9, 17, 1.7), (10, 18, 2.0), (1, 21, 1.4)):
            freckles += 0.13 * (np.hypot(X - x - u, Y - y - v) < r)
        paint.solid(body, PURPLE, 11, freckles - 0.03, only=open_)
        for side in (-1, 1):  # cheeks
            paint.fill((ellipse(X, Y, x + side * 11.5 + look, y + 9, 2.7, 1.5) < 0) & open_ & (body < -0.5), PURPLE[4])
        for side in (-1, 1):
            eye(paint, x + side * 6.6 + look * 1.2, y + 1.5, 5.7, 6.6, look, look_up, closed, ((150, 82, 20), (255, 190, 62)), PURPLE[3], open_)
        smile = np.abs(np.hypot(X - x - look * 1.5, (Y - y - 8.4) * 1.3) - 3.2) < 0.6
        paint.fill(smile & (Y > y + 9.4) & open_, INK)
        if not peek:
            # the near edge of the barrel hides the rest
            paint.picture(barrel & (Y > near + 2.6), FULL)
            band = (Y > near) & (Y <= near + 2.6) & (np.abs(X - mx) < mrx)
            paint.fill(band, WOOD[4])
            paint.fill(band & (Y < near + 0.7), INK)
            paint.fill(band & (Y > near + 2.0), WOOD[1])
        grip = min(1.0, max(0.0, up * 1.7 - 0.6)) if not peek else 0
        for side, place, hang, bend in ((-1, -10.5, 12, 1), (-1, -2.5, 7.5, -1), (1, 11, 13, -1)):
            if grip > 0.05:
                ax = mx + place
                edge = my + (mry - 1) * math.sqrt(1 - (place / mrx) ** 2)
                down = hang * grip
                points = [(ax - bend, edge + 0.5), (ax, edge - 2.4), (ax + bend * 0.6, edge - 1), (ax + bend, edge + down * 0.35), (ax + bend * 0.8, edge + down * 0.7), (ax - bend * 0.6, edge + down), (ax - bend * 3.2, edge + down * 0.98), (ax - bend * 4.0, edge + down * 0.72)]
                arm(paint, points, [3.5, 3.5, 3.4, 3.1, 2.7, 2.2, 1.7, 1.2])
                for k in (3, 4, 5):
                    px, py = points[k]
                    paint.fill(ellipse(X, Y, px, py, 0.9, 0.9) < 0, SUCKER[1])
    at = turned(paint, lx, ly, turn)
    from_rest = at[0] - lx + rest_x, at[1] - ly + rest_y
    paint.picture(inside_of(LID, from_rest), FULL, from_rest)
    if tip > 0:  # the arm that holds the hat
        edge_x, edge_y = lx + 19 * math.cos(math.radians(turn)), ly + 2 + 19 * math.sin(math.radians(turn))
        reach = min(1.0, tip * 2.5)
        bow = mx + 34, my - 12
        points = []
        for k in range(13):
            t = k / 12 * reach
            points.append(tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip((mx + 14, my + 1), bow, (edge_x, edge_y))))
        hidden = ~((Y > my + 2) & (np.abs(X - mx) < mrx))
        arm(paint, points, list(np.linspace(4.2, 1.9, 13)), hidden, suckers=-1)
    return paint.frame()


def ease(t):
    return t * t * (3 - 2 * t)


def octopus_react():
    out = [octopus(lid=(dx, dy, turn)) for dx, dy, turn in ((1, -1, 2), (-1, -2, -3), (1, -1, 3), (-1, -3, -4), (0, -1, 1))]
    out += [octopus(up=u, look_up=-0.4) for u in (0.18, 0.42, 0.68, 0.9, 1.04, 1.07, 1.03, 1.0)]
    out += [octopus(up=1, look=-0.5 * k, lean=-0.6 * k) for k in (1, 2, 2, 2)]
    out += [octopus(up=1, look=-0.6, closed=c) for c in (0.5, 0.8, 0.4)]
    out += [octopus(up=1, look=look, lean=look) for look in (0, 0.6, 1, 1, 1, 0.5, 0)]
    out += [octopus(up=1, look=-0.7 * r, raised=r, wave=0, lean=0.8 * r) for r in (0.35, 0.7, 1.0)]
    out += [octopus(up=1 + 0.02 * math.sin(i * 1.05), look=-0.7, raised=1, wave=i * math.tau / 8, lean=0.8) for i in range(1, 17)]
    out += [octopus(up=1, look=-0.4 * r, raised=r) for r in (0.7, 0.35)]
    out += [octopus(up=1, look=0.3, tip=ease(t)) for t in (0.25, 0.5, 0.75, 1)]
    out += [octopus(up=1.02, tip=1, closed=1)] * 2 + [octopus(up=1, tip=1, closed=1)] * 3
    out += [octopus(up=1, look=0.2, tip=ease(t)) for t in (0.75, 0.5, 0.25)]
    out += [octopus(up=1), octopus(up=1), octopus(up=1.05, look_up=0.3)]
    out += [octopus(up=u, look_up=0.4, closed=c) for u, c in ((0.9, 0), (0.66, 0.2), (0.4, 0.4), (0.16, 0.6))]
    out += [octopus(lid=(dx, dy, turn)) for dx, dy, turn in ((2, -4, 4), (0, 0.6, 0), (0, -1.5, -2))]
    return out + [octopus()]


def octopus_idle():
    """Now and then somebody looks out from under the lid."""
    still = octopus()

    def look(lift, side, closed=0.0):
        return octopus(up=0.44, lid=(0, -7 * lift, -4 * lift), look=side, closed=closed, peek=True)

    out = [still] * 44
    out += [octopus(lid=(0, -1, -1)), look(0.4, 0), look(0.75, 0), look(1, 0)]
    out += [look(1, -1)] * 7 + [look(1, 0, 0.6), look(1, 0.6, 0.8), look(1, 1)] + [look(1, 1)] * 8
    return out + [look(0.8, 0), look(0.4, 0), octopus(lid=(0, -1, -1))] + [still] * 24


# ------------------------------------------------------------ lying barrel
def paint_hollow(paint, u, v, hollow):
    """Looks into the barrel, which goes back and to the left: every sample follows its line of sight
    until it meets the staves on the far right side or the sand that has drifted in."""
    U, V, Z = u.copy(), v.copy(), np.zeros(u.shape)
    on_wall, on_sand = np.zeros(u.shape, bool), np.zeros(u.shape, bool)
    for _ in range(170):
        going = hollow & ~on_wall & ~on_sand
        on_sand |= going & (V > 0.60 + 0.05 * np.sin(U * 4 + 1) + 0.05 * Z)
        on_wall |= going & ~on_sand & (np.hypot(U, V) > 1.18 - 0.22 * (Z / 1.7 - 1) ** 2)
        going = hollow & ~on_wall & ~on_sand
        U[going] += 0.74 * 0.02
        V[going] += 0.20 * 0.02
        Z[going] += 0.64 * 0.02
    light = np.clip(1.12 - Z * 0.78, 0.0, 1)
    around = np.arctan2(V, U) / math.tau * 22 + 0.3
    number = np.floor(around).astype(int)
    tone = np.array([0.0, 0.10, -0.06, 0.05, -0.10, 0.07, -0.02])[number % 7]
    grain = 0.05 * np.sign(np.sin(Z * 9 + number * 2.4) * np.sin(around * 19 + Z * 2))
    value = np.clip(light * (0.62 + 0.14 * V) + (tone + grain) * light, 0, 0.99)
    value[np.abs(around - np.round(around)) < 0.07] *= 0.45  # gaps between the staves
    value[np.abs(Z - 0.13) < 0.03] *= 0.5  # the groove that holds the lid
    place = (np.floor(value * 10) + 0.5) / 10 * (len(HOLLOW) - 1)
    low = np.floor(place).astype(int)
    wood = HOLLOW[low] + (HOLLOW[np.minimum(low + 1, len(HOLLOW) - 1)] - HOLLOW[low]) * (place - low)[..., None]
    paint.fill(hollow, HOLLOW[0])
    paint.fill(on_wall, wood)
    drift = np.clip(light * 0.86 + 0.14 * np.sin(U * 6 + Z * 5) - 0.9 * np.clip(v - 0.72, 0, 1), 0, 0.99)
    paint.fill(on_sand, SAND[(drift * len(SAND)).astype(int)])
    pearl = ellipse(paint.X, paint.Y, *PEARL_SHADOW)
    paint.fill(on_sand & (pearl < 0), SAND[1])
    # the thick ends of the staves around the opening
    rim, ends = np.hypot(u, v), np.arctan2(v, u) / math.tau * 22
    paint.fill(hollow & (rim > 0.90), WOOD[3])
    paint.fill(hollow & (rim > 0.90) & (np.abs(ends - np.round(ends)) < 0.09), WOOD[1])
    paint.fill(hollow & (rim > 0.885) & (rim < 0.915), INK)


def paint_lid_inside(paint, along, high, door):
    """The back of the lid: boards held by two battens."""
    boards = along * 2.4 + 0.5
    tone = np.array([0.92, 1.06, 0.98, 1.1, 0.9])[np.floor(boards).astype(int) % 5]
    paint.fill(door, WOOD[2] * tone[..., None])
    paint.fill(door & (np.abs(boards - np.round(boards)) < 0.09), WOOD[0])
    for place in (-0.42, 0.42):
        bar = door & (np.abs(along) < 0.86)
        paint.fill(bar & (np.abs(high - place) < 0.145), INK)
        paint.fill(bar & (np.abs(high - place) < 0.105), WOOD[3])
        paint.fill(bar & (np.abs(high - place + 0.075) < 0.03), WOOD[4])


def barrel(angle):
    """The round lid swings open like a door; its hinge is on the left."""
    paint = Paint(BARREL_BOX)
    whole = paint.polygon(LYING)
    paint.picture(whole, FULL)
    if angle == 0:
        return Image.fromarray(paint.frame())
    x, y, rx, ry, lean = HEAD
    c, s = math.cos(lean), math.sin(lean)
    u, v = ((paint.X - x) * c + (paint.Y - y) * s) / rx, ((paint.Y - y) * c - (paint.X - x) * s) / ry
    hollow = (np.hypot(u, v) < 1) & whole
    paint_hollow(paint, u, v, hollow)
    turn = math.radians(angle)
    flat = math.cos(turn)
    flat = math.copysign(max(abs(flat), 0.03), flat)
    for shift, is_edge in ((-0.13 * math.sin(turn), True), (0.0, False)):
        along = (u + 1 - shift) / flat
        high = v / (1 + 0.10 * math.sin(turn) * np.clip(along, 0, 2))
        far = np.hypot(along - 1, high)
        door = far < 1
        if is_edge:
            paint.fill(far < 1.05, INK)
            paint.fill(door, WOOD[3])
            continue
        paint.fill(far < 1.04, INK)
        px, py = (along - 1) * rx * 0.97, high * ry * 0.97
        if flat < 0:
            paint_lid_inside(paint, along - 1, high, door)
            continue
        tint = 1.0 + 0.12 * math.sin(turn)
        paint.picture(door, FULL, (x + px * c - py * s, y + px * s + py * c), tint)
    return Image.fromarray(paint.frame())


BARREL_ANGLES = (0, 10, 26, 46, 68, 90, 110, 124, 130, 126)


# ----------------------------------------------------------------- scallop
@lru_cache
def scallop(open_, look=0.0, closed=0.0):
    """The outer shell tips toward the viewer; somebody shy lives behind it."""
    paint = Paint(SCALLOP_BOX)
    if open_ == 0:
        paint.picture(paint.polygon(SCALLOP), FULL)
        return paint.frame()
    X, Y = paint.X, paint.Y
    shell = paint.polygon(SCALLOP)
    dx, dy = X - 558.8, 190 - Y
    angle, reach = np.arctan2(dx, dy + 3), np.hypot(dx, dy) / 29
    ribs = np.cos(angle * 17)
    pearl = ramp("#5a2348", "#8f3f6c", "#c96a92", "#eaa0b4", "#fbd3d2")
    level = np.clip(reach * 3.4 + 0.45 * (ribs > 0) + 0.3 * (dx < 0), 0, 4).astype(int)
    paint.fill(shell, INK)
    inner = inside_of(SCALLOP, (558.8 + dx * 1.07, 190 - dy * 1.05 + 0.6))
    paint.fill(inner, PURPLE[4] * 0.92)
    inner = inside_of(SCALLOP, (558.8 + dx * 1.2, 190 - dy * 1.17 + 1))
    paint.fill(inner, pearl[level])
    if open_ > 0.4:
        soft = ellipse(X, Y, 558.8 + look, 184 - 3 * open_, 9, 8)
        paint.solid(soft, ramp("#7a2c58", "#b9527c", "#e88aa0", "#ffc2bd"), 5, only=inner)
        for side in (-1, 1):
            eye(paint, 558.8 + side * 4.2 + look * 1.6, 179.6 - 3 * open_, 3.3, 3.9, look, 0, closed, ((22, 92, 112), (72, 200, 206)), (232, 138, 160), inner)
    tilt = math.radians(66 * open_)
    low, wide = math.cos(tilt), 1 + 0.13 * math.sin(tilt)
    at = 558.8 + dx / wide, 190 - dy / low
    outer = inside_of(SCALLOP, at) & (Y < 190)
    paint.fill(inside_of(SCALLOP, (558.8 + dx / wide / 1.05, 190 - (dy - 1) / low)) & (Y < 191), INK)
    paint.picture(outer, FULL, at, 1 - 0.10 * math.sin(tilt))
    foot = paint.polygon(SCALLOP) & (Y >= 189.5)
    paint.picture(foot, FULL)
    return paint.frame()


def scallop_react():
    out = [scallop(a) for a in (0.08, 0.02, 0.15, 0.35, 0.6, 0.85, 1.04, 1.0)]
    out += [scallop(1, 0)] * 3 + [scallop(1, -0.5)] + [scallop(1, -1)] * 5 + [scallop(1, 0, 0.7)] + [scallop(1, 0.6)] + [scallop(1, 1)] * 5
    out += [scallop(1, 0, 0.6), scallop(1, 0, 1), scallop(1, 0, 1), scallop(1, 0, 0.5), scallop(1, 0), scallop(1, 0)]
    return out + [scallop(a) for a in (0.8, 0.5, 0.2, 0, 0.1, 0)]


# ------------------------------------------------------------- hermit crab
SHELL = ramp("#4a2a2c", "#8a5644", "#c08a62", "#e8c08c", "#fbe6bd", "#fff6dc")
BODY = ramp("#5a1a2a", "#9a2f34", "#d65440", "#f58356", "#ffb684", "#ffd9b0")


@lru_cache
def hermit(out=1.0, look=0.0, closed=0.0, bob=0.0, snap=0.3, hop=0.0, rock=0.0, feeler=0.0):
    paint = Paint(HERMIT_BOX)
    X, Y = paint.X, paint.Y
    foot = 346.0
    X0, Y0 = X, Y + hop
    c, s = math.cos(math.radians(rock)), math.sin(math.radians(rock))
    X, Y = 326 + (X0 - 326) * c + (Y0 - foot) * s, foot + (Y0 - foot) * c - (X0 - 326) * s
    shade = (ellipse(paint.X, paint.Y, 324, foot + 0.2, 17 + 5 * out - hop * 0.6, 1.9) < 0)
    paint.fill(shade, (72, 88, 98))
    if out > 0.05:
        bx, by = 317 - 6 * out, foot - 8 + bob
        for i in range(3):  # legs
            hip = bx + 3 - i * 3.2, by + 2
            knee = hip[0] - (2.5 + i * 1.6) * out, foot - 6.4 + bob * 0.5
            toe = knee[0] - 2.0 * out, foot - 0.4
            paint.solid(limb(X, Y, [hip, knee, toe], [1.7, 1.4, 0.7]), BODY, 1.6, -0.12 + 0.05 * i)
        for side in (0, 1):  # feelers
            sway = math.sin(feeler + side) * 1.6
            points = [(bx - 3, by - 3), (bx - 8 * out - side * 2, by - 9 + sway * 0.4), (bx - 13 * out - side, by - 11 - side * 3 + sway)]
            paint.fill(limb(X, Y, points, [0.45, 0.4, 0.35]) < 0, BODY[1])
        paint.solid(ellipse(X, Y, bx, by, 7.0, 5.4), BODY, 5)
        for u, v in ((-2, -2.4), (1.4, -3), (3.4, -0.8)):
            paint.fill(ellipse(X, Y, bx + u, by + v, 0.7, 0.6) < 0, BODY[5])
        for side, look_x in ((-1, -2.6), (1, 2.2)):  # eyes on stalks
            ex, ey = bx + look_x - 1.5 * out + look * 0.8, by - 6.5 - 4.2 * out + (0.6 if side > 0 else 0)
            paint.solid(limb(X, Y, [(bx + look_x * 0.7, by - 3), (ex, ey)], [1.2, 1.1]), BODY, 1.4)
            eye(paint, ex, ey, 2.5, 2.8, look, 0, closed, ((22, 92, 112), (72, 200, 206)), BODY[3], np.ones(X.shape, bool))
        px, py = bx - 7.5 * out, by + 2.4  # the large claw
        paint.solid(limb(X, Y, [(bx - 2, by + 1.6), (px + 1, py)], [2.0, 2.2]), BODY, 2.2)
        claw = melt(ellipse(X, Y, px - 1.5, py, 4.2, 3.4), limb(X, Y, [(px - 3, py - 1.4), (px - 6.6, py - 2.2 - snap * 2)], [2.0, 0.8]), 1.5)
        claw = melt(claw, limb(X, Y, [(px - 3, py + 1.4), (px - 6.8, py + 1.2 + snap)], [1.7, 0.7]), 1.2)
        paint.solid(claw, BODY, 3.4, 0.05)
    for x, y, r in ((345.0, 321.4, 2.4), (341.6, 324.4, 4.4), (335.8, 328.4, 7.0)):  # the shell from its tip
        bands = 0.12 * np.sin((X - Y) * 1.1) * (np.abs(np.hypot(X - x, Y - y) / r - 0.5) < 0.42)
        paint.solid(ellipse(X, Y, x, y, r, r * 0.9, -0.6), SHELL, r * 0.9, bands)
    around, far = np.arctan2(Y - 336, X - 326.5), np.hypot((X - 326.5) / 11.5, (Y - 336) / 10)
    bands = np.where(np.abs((far * 2.6 + around * 0.42) % 1 - 0.5) < 0.17, -0.17, 0.03) + 0.05 * np.sin(around * 9)
    paint.solid(ellipse(X, Y, 326.5, 336, 11.5, 10), SHELL, 9, bands)
    paint.solid(ellipse(X, Y, 318.6, 338.6, 4.4, 6.6, 0.15), SHELL[2:], 2.2, 0.1)
    paint.fill(ellipse(X, Y, 318.2, 338.8, 3.0, 5.2, 0.15) < 0, (44, 20, 34))
    if out > 0.05:  # it comes out of the opening
        paint.solid(limb(X, Y, [(319, 339), (317 - 6 * out, foot - 8 + bob)], [3.6, 4.6]), BODY, 4, -0.05, line=0.0)
        bx, by = 317 - 6 * out, foot - 8 + bob
        paint.solid(ellipse(X, Y, bx + 0.6, by, 6.2, 4.8), BODY, 5, line=0.0)
    elif closed < 1:  # only the eyes shine in the dark
        for side in (-1, 1):
            paint.fill(ellipse(X, Y, 318.2 + side * 1.3 + look * 0.5, 337.4, 0.85, 1.1) < 0, (255, 244, 210))
    return paint.frame()


def hermit_idle():
    out = []
    for i in range(48):
        t = i / 48 * math.tau
        look = -1 if 12 <= i < 22 else 0.9 if 30 <= i < 40 else 0
        out.append(hermit(look=look, closed=0.7 if i in (11, 29, 44) else 0, bob=round(math.sin(t * 2)) * 0.5, snap=0.9 if i in (24, 26) else 0.3, feeler=t * 3))
    return out


def hermit_react():
    out = [hermit(hop=h, look=0, snap=1) for h in (2, 4, 3)]
    out += [hermit(out=o, closed=0.4) for o in (0.7, 0.4, 0.2)]
    out += [hermit(out=0, closed=1, hop=h, rock=r) for h, r in ((1, 0), (0, 7), (0, -6), (0, 4), (0, -3), (0, 0))]
    out += [hermit(out=0, closed=1)] * 9
    out += [hermit(out=0, look=look) for look in (0, 0, 0, -1, -1, -1, -1, 1, 1, 1, 1)] + [hermit(out=0, closed=1)] * 2
    out += [hermit(out=0, look=0)] * 4
    out += [hermit(out=o, look=-0.5) for o in (0.15, 0.3, 0.5, 0.7, 0.9, 1.04)]
    return out + [hermit(look=look) for look in (-1, -1, -1, 0.9, 0.9, 0.9, 0)]


# ---------------------------------------------------------------- anemones
def pink_colors(r, g, b):
    """Pink, purple and their dark outline: neither water nor wood."""
    return (r > g + 14) & (b > g - 4)


def teal_colors(r, g, b):
    return (g > r + 22) & (b > r + 18)


class Anemone(NamedTuple):
    """One painted in the picture; it stays as it is, only its arms are bent, each on its own."""

    box: tuple
    body: tuple
    crown: tuple  # center and radius of the part that stays still
    arms: tuple  # each from the root to the tip
    colors: Callable  # tells it from what is behind it
    reach: float  # half the width of an arm with its outline


# fmt: off
ANEMONES = {
    "anemone": Anemone(  # on the left rib; its mirror image sits on the right one
        box=(40, 158, 40, 40),
        body=((45.8, 180.8), (46.2, 178.8), (47.4, 177.1), (49.9, 175.8), (52.8, 175.0), (57.0, 176.7), (59.1, 179.2), (59.6, 181.7), (58.9, 184.9), (57.5, 186.9), (56.1, 189.0), (54.7, 190.1), (52.8, 190.6), (50.8, 189.7), (48.2, 187.2), (46.4, 184.4)),
        crown=(57.8, 177.1, 5.6),
        arms=(
            ((55.1, 175.4), (52.8, 172.5), (50.8, 170.6), (49.5, 168.3), (49.2, 165.8)),
            ((55.3, 175.0), (54.3, 171.7), (53.2, 168.3), (52.2, 165.2)),
            ((56.0, 175.0), (55.0, 172.1), (56.4, 169.2), (56.7, 163.5)),
            ((57.0, 175.4), (57.6, 172.5), (58.9, 170.4), (60.8, 170.0), (61.4, 168.3), (61.3, 164.2)),
            ((58.7, 175.8), (60.8, 173.8), (63.2, 171.9), (65.3, 170.4), (65.5, 167.6)),
            ((60.3, 176.7), (63.2, 175.4), (65.3, 174.6), (67.4, 173.3)),
            ((60.3, 178.5), (63.7, 178.8), (67.8, 179.0), (69.7, 177.5), (71.5, 176.0)),
            ((62.8, 178.8), (65.3, 179.8), (67.4, 182.9), (69.5, 183.8), (72.3, 183.1)),
            ((59.5, 179.6), (62.4, 181.2), (64.5, 184.6), (66.6, 187.3), (68.9, 188.2)),
            ((60.8, 182.5), (61.6, 185.8), (61.8, 188.8), (63.1, 190.4)),
            ((54.1, 175.4), (52.0, 174.2), (49.0, 173.2)),
        ),
        colors=pink_colors,
        reach=1.7,
    ),
    "anemone_sand": Anemone(
        box=(112, 262, 32, 30),
        body=((118.1, 284.2), (118.8, 282.0), (119.0, 278.5), (120.2, 277.2), (122.5, 277.2), (125.0, 278.2), (128.0, 278.8), (131.8, 280.0), (133.2, 282.0), (133.8, 284.5), (133.5, 287.0), (132.0, 288.2), (130.0, 288.8), (129.0, 288.4), (127.0, 286.8), (124.5, 285.8), (122.0, 284.6)),
        crown=(126.8, 278.2, 3.0),
        arms=(
            ((121.5, 276.8), (120.5, 275.0), (118.0, 272.3)),
            ((122.8, 277.0), (121.8, 274.5), (121.2, 272.0), (120.4, 269.6)),
            ((124.5, 277.5), (124.2, 275.0), (123.5, 272.0), (123.8, 269.0)),
            ((126.2, 277.5), (126.0, 274.5), (125.9, 271.5), (126.0, 267.2)),
            ((127.0, 277.8), (127.4, 275.2), (128.0, 272.5), (129.2, 271.2), (129.6, 268.0)),
            ((129.4, 277.2), (129.4, 273.2)),
            ((130.5, 277.2), (131.1, 274.2), (132.0, 272.0), (132.4, 269.3)),
            ((131.8, 277.0), (132.8, 274.8), (134.0, 273.2), (135.5, 272.6)),
            ((132.5, 278.2), (133.5, 276.8), (135.2, 276.5), (136.6, 276.0)),
            ((132.0, 279.2), (134.0, 279.2), (136.0, 279.4), (137.7, 279.0)),
        ),
        colors=pink_colors,
        reach=1.5,
    ),
    "anemone_teal_left": Anemone(
        box=(46, 304, 32, 30),
        body=((55.1, 318.7), (58.4, 317.6), (63.4, 317.6), (65.7, 318.7), (65.7, 322.0), (64.6, 323.9), (64.0, 327.0), (63.2, 329.2), (60.9, 329.5), (57.9, 330.1), (56.8, 327.0), (56.2, 322.6), (54.6, 320.3)),
        crown=(60.7, 320.1, 3.5),
        arms=(
            ((55.9, 318.4), (53.7, 317.8), (50.8, 316.0)),
            ((56.2, 317.8), (54.8, 315.6), (52.8, 312.1)),
            ((58.4, 318.4), (57.3, 315.3), (56.2, 312.6), (56.6, 310.2), (57.9, 310.1), (58.4, 312.7)),
            ((61.2, 318.7), (61.0, 316.2), (60.4, 313.9), (60.7, 311.7)),
            ((62.3, 318.4), (61.8, 314.5), (61.8, 311.2), (62.1, 308.4)),
            ((62.9, 318.7), (63.0, 315.3), (63.3, 312.5)),
            ((63.2, 318.4), (64.8, 317.0), (64.8, 314.6)),
            ((64.4, 317.6), (65.1, 313.7), (65.9, 310.5), (67.3, 311.2), (66.6, 314.4)),
            ((65.1, 317.6), (66.8, 316.3), (68.7, 314.8), (70.9, 314.3)),
            ((64.6, 321.2), (66.2, 318.9), (68.4, 318.4), (70.0, 317.3)),
            ((65.7, 322.3), (68.4, 321.2), (70.9, 319.6), (73.9, 318.6)),
            ((65.1, 322.6), (67.9, 322.7), (70.7, 323.5), (72.0, 323.4)),
            ((55.9, 327.3), (55.4, 323.7), (52.9, 320.3)),
        ),
        colors=teal_colors,
        reach=1.45,
    ),
    "anemone_teal_right": Anemone(
        box=(554, 256, 32, 30),
        body=((566.1, 268.7), (568.7, 267.7), (571.3, 268.7), (573.2, 270.8), (572.4, 273.5), (570.0, 274.8), (567.4, 275.1), (565.8, 272.9), (565.5, 270.8)),
        crown=(568.9, 271.6, 5.2),
        arms=(
            ((567.4, 268.7), (566.6, 267.2), (566.6, 264.1)),
            ((568.2, 269.0), (569.5, 265.8), (569.3, 261.9)),
            ((570.5, 268.7), (572.6, 265.3), (573.9, 262.6)),
            ((571.4, 271.6), (572.1, 269.0), (573.9, 266.9), (577.8, 264.9)),
            ((572.9, 270.6), (575.3, 269.0), (577.8, 269.1)),
            ((572.9, 272.2), (575.0, 272.2), (577.7, 272.3)),
            ((571.8, 273.5), (573.2, 274.4), (575.5, 275.1), (576.1, 276.6)),
            ((570.0, 273.5), (570.3, 275.6), (571.6, 277.7), (573.6, 278.1)),
            ((568.7, 274.5), (568.7, 277.2), (569.5, 278.9), (570.6, 280.1)),
            ((567.4, 274.5), (565.8, 276.4), (565.7, 279.0), (566.6, 281.3)),
            ((566.1, 274.3), (563.2, 276.9), (560.8, 278.2)),
            ((565.5, 276.1), (563.7, 278.5), (561.8, 281.2)),
            ((566.1, 272.9), (563.4, 273.5), (560.7, 274.2)),
            ((566.6, 270.8), (563.9, 270.7), (561.6, 270.3)),
            ((566.1, 269.3), (564.2, 268.5), (562.5, 267.8)),
        ),
        colors=teal_colors,
        reach=1.5,
    ),
}
# fmt: on
ANEMONE_FRAMES = 72
MIRRORED = 633, 29  # x + x of the anemone on the left rib and its image, and how much lower that is


def along(points, count=16):
    """The same line with evenly spaced points."""
    points = np.array(points, float)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
    steps = np.linspace(0, far[-1], count + 1)
    return np.column_stack([np.interp(steps, far, points[:, i]) for i in (0, 1)])


def beside(points, X, Y):
    """For every sample the nearest place on the line: distance, piece, how far along it, how far beside it."""
    nearest = np.full(X.shape, 1e9)
    piece, share, side = np.zeros(X.shape, int), np.zeros(X.shape), np.zeros(X.shape)
    for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        t = ((X - ax) * dx + (Y - ay) * dy) / length**2
        t = np.clip(t, 0, 1 if i < len(points) - 2 else 1 + 0.8 / length)
        off = np.hypot(X - ax - dx * t, Y - ay - dy * t)
        closer = off < nearest
        nearest[closer], piece[closer], share[closer] = off[closer], i, t[closer]
        side[closer] = (((Y - ay) * dx - (X - ax) * dy) / length)[closer]
    return nearest, piece, share, side


def bent(points, angles):
    out = [points[0]]
    for (dx, dy), angle in zip(np.diff(points, axis=0), np.radians(angles)):
        c, s = math.cos(angle), math.sin(angle)
        out.append(out[-1] + np.array((dx * c - dy * s, dx * s + dy * c)))
    return np.array(out)


@lru_cache
def anemone_masks(name):
    """What of the fine picture inside the box belongs to the still part and to every arm."""
    own = ANEMONES[name]
    paint = Paint(own.box)
    x, y, w, h = own.box
    fine = FULL[y * 4 : (y + h) * 4, x * 4 : (x + w) * 4]
    colored = own.colors(*(fine[..., i] for i in range(3)))
    x, y, radius = own.crown
    still = paint.polygon(own.body) | (colored & (np.hypot(paint.X - x, paint.Y - y) < radius))
    far = np.array([beside(along(arm), paint.X, paint.Y)[0] for arm in own.arms])
    return still, [colored & (far.argmin(axis=0) == i) & (far[i] < own.reach) for i in range(len(own.arms))]


def anemone(name, t):
    """`t` runs once around the clock."""
    own = ANEMONES[name]
    still, arms = anemone_masks(name)
    paint = Paint(own.box)
    x, y, w, h = own.box
    paint.picture(still, FULL)
    for i, (points, mask) in enumerate(zip(own.arms, arms)):
        rest = along(points)
        s = np.linspace(0, 1, len(rest) - 1)
        # the current runs around the crown and out to the tips, which follow late
        turn = 30 * np.sin(2 * t - i * 0.75 - s * 2.2) + 15 * np.sin(t + i * 2.3 - s * 1.4) + 7 * np.sin(3 * t + i * 1.3 - s * 3)
        moved = bent(rest, turn * s**1.2)
        off, piece, share, side = beside(moved, paint.X, paint.Y)
        start, way = rest[piece], np.diff(rest, axis=0)[piece]
        length = np.hypot(way[..., 0], way[..., 1])
        at = (
            start[..., 0] + way[..., 0] * share - way[..., 1] / length * side,
            start[..., 1] + way[..., 1] * share + way[..., 0] / length * side,
        )
        rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((at[1] - y, h), (at[0] - x, w)))
        paint.picture((off < own.reach) & mask[rows, columns], FULL, at)
    return paint.frame()


def anemone_idle(name):
    return {"idle": ([anemone(name, i / ANEMONE_FRAMES * math.tau) for i in range(ANEMONE_FRAMES)], FPS, True)}


ANIMATIONS = {
    "octopus": lambda: {"react": (octopus_react(), FPS, False), "idle": (octopus_idle(), FPS, True)},
    "scallop": lambda: {"react": (scallop_react(), FPS, False)},
    "hermit": lambda: {"react": (hermit_react(), FPS, False), "idle": (hermit_idle(), FPS, True)},
}
ANIMATIONS |= {name: lambda name=name: anemone_idle(name) for name in ANEMONES}
PARTS = {
    f"{SHIP}/background": {"ship": background, "front": front},
    f"{SHIP}/bell": {
        "bell_body": lambda: poses(bell_body, 24, 1.5),
        "bell_clapper": lambda: poses(bell_clapper, 48, 3),
    },
    f"{SHIP}/barrel": {f"barrel_{i}": lambda angle=angle: barrel(angle) for i, angle in enumerate(BARREL_ANGLES)},
}


if __name__ == "__main__":
    wanted = sys.argv[1:]
    pictures = [name for name in wanted if name not in ANIMATIONS]
    if not wanted or pictures:
        if not wanted or {"ship", "front"} & set(wanted):
            BACKGROUND = background_picture()
        save_parts(PARTS, pictures)
    for name, animate in ANIMATIONS.items():
        if not wanted or name in wanted:
            save_animations(f"{SHIP}/{name.split('_')[0]}", name, animate())
