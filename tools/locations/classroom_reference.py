"""Cuts the classroom out of the user's picture and draws what moves in it.

python tools/locations/classroom_reference.py [part ...]

`reference/classroom.png` is that picture on our grid, `classroom_full.webp` the same four times finer, see
`animation.py`. The lockers behind the door and the hand bell on the desk are taken out, as the user asked.
Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from animation import INK, Paint, ease, ellipse, limb, save_animations
from canvas import ramp, save_parts
from reef_reference import calm, flood, grow
from school_corridor_reference import COLUMNS, FINE, FINE_X, FINE_Y, ROWS, H, W, box, coarse, cut, fade, layer, looked_up, melted, sideways, turned

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "classroom.png").convert("RGB"))
FULL = np.array(Image.open(REFERENCE / "classroom_full.webp").convert("RGB")).astype(float)
CLASSROOM = "locations/classroom"
FPS = 12

# ---- the wall chart
CHART_BOX = 2, 102, 56, 108
SHEET = (
    (11.6, 112), (45, 118), (41.8, 124.5), (41.8, 159.5), (43, 160), (43.4, 170), (44.6, 178), (45.8, 185), (47, 190), (48, 197), (49.4, 201), (48.8, 203.5),
    (24, 205.4), (21, 203), (19.6, 194), (18, 180), (16.6, 166), (15.4, 152), (13.8, 140), (12.6, 127), (11.6, 118),
)  # fmt: skip
ROLL = (
    (6, 110), (8, 106.4), (10.5, 104.4), (15, 104.6), (18, 106.6), (43.4, 114.4), (45.6, 118), (45.4, 122.4), (43.4, 124.8), (38, 123.6), (16.4, 118), (10, 118.6), (6.4, 115.4),
)  # fmt: skip

# ---- on the teacher's desk
BELL = (106, 209.4), (106, 203), (109, 199), (110.4, 191), (113.6, 188), (115, 186), (114.4, 179), (116, 175.6), (119.4, 175.6), (121, 179), (120.6, 187), (124.6, 191), (125, 198), (129.4, 204), (129.4, 209.4)
BOOKS_BOX = 62, 160, 68, 50
BOOKS = (
    ((66, 183.4), (69, 182.8), (98, 182.8), (99.8, 184), (99.8, 191), (97.6, 192), (68, 191.8), (66, 190)),
    ((65, 193.6), (67.6, 191.9), (97.6, 192.1), (97.6, 198), (99.8, 198.4), (99.4, 200.2), (66, 199.8), (65, 198)),
    ((65, 201), (67, 200), (97.4, 200.3), (97.8, 204.6), (99.8, 205.6), (99.4, 207.6), (66, 208), (65, 206)),
)  # fmt: skip
SKULL_BOX = 136, 144, 68, 66
HINGE = 187.0, 191.0
CRANIUM = (
    (141.6, 182.5), (147, 178.8), (153, 175.2), (158, 171.4), (162, 168), (168, 164.6), (172, 163.4), (183, 163.4), (187, 165.6), (191, 169),
    (195.8, 174.6), (197.4, 180), (198.6, 182), (198.4, 187.8), (195.4, 191.4), (191, 195), (187, 196), (184, 191), (178, 187.6), (173, 189.4),
    (170, 191.8), (165, 192.2), (163, 191), (157, 191.3), (152, 191), (149, 190.5), (146, 189.8), (143, 188.4), (141.6, 186),
)  # fmt: skip
JAW = (
    (143.8, 193.2), (146, 192.8), (149, 194), (149.4, 191), (152, 191.4), (157, 191.6), (163, 191.4), (165, 192.6), (170, 192), (173, 189.6), (178, 187.4),
    (184, 187.6), (189, 191), (189.4, 195), (185, 197), (180, 197.4), (172, 198.4), (165, 199.4), (150, 199), (145, 197.6), (143.8, 195.6),
)  # fmt: skip
SOCKET = 179.0, 176.6
DESK_BOX = 62, 212, 134, 46
DRAWERS = (71, 217.4, 101, 231.4), (71, 233, 101, 247.6), (159, 217.4, 189, 231.4), (159, 233, 189, 247.6)

# ---- the blackboard
BOARD_BOX = 218, 104, 178, 96
FISH_PLACE = 238, 114, 134, 72

# ---- the jars: the inside of each
JARS_TOP = 98
LIGHT, SNAIL, STAR = (424.4, 137.4), (451.4, 138.0), (480.4, 136.6)
INSIDE = {"jar_light": (415, 123, 434, 146.6), "jar_snail": (441.6, 123, 462, 146.6), "jar_star": (469.6, 122, 491, 146.6)}

# ---- on the pupils' desks
SEASHELL_BOX = 92, 304, 92, 34
SEASHELL = (149.4, 329), (149.4, 324.6), (152, 321.6), (156, 318.6), (163, 318), (167.4, 321), (171, 325), (172, 329), (168, 331), (160, 331.6), (155, 330.4)
NOTEBOOK_BOX = 464, 286, 66, 52
BACK_LEFT, BACK_RIGHT, FRONT_RIGHT, FRONT_LEFT = (472.4, 318.4), (506.6, 315.4), (519, 325.2), (484.6, 329.4)


# ---------------------------------------------------------------- pictures
@lru_cache
def chalk():
    """The lines of the skeleton."""
    x, y, w, h = FISH_PLACE
    lines = (FULL[..., 1] > 118) & (FINE_X > x) & (FINE_X < x + w) & (FINE_Y > y) & (FINE_Y < y + h)
    return grow(lines)


@lru_cache
def inside_jar(name):
    x, y = {"jar_light": LIGHT, "jar_snail": SNAIL, "jar_star": STAR}[name]
    r, b = FULL[..., 0], FULL[..., 2]
    if name == "jar_light":
        return np.hypot(FINE_X - x, FINE_Y - y) < 7.7
    if name == "jar_snail":
        return ellipse(FINE_X, FINE_Y, x, y, 8.9, 8.1, -0.2) < 0
    star = (r > b + 34) & (np.abs(FINE_X - x) < 10.6) & (FINE_Y > 125) & (FINE_Y < 146.4)
    return grow(grow(star))


def without_lockers(picture):
    """The corridor behind the door: its wall, pillar, skirting and floor go on where the lockers were."""
    out = picture.copy()
    hole = drawn_door() & box(550, 146, 587, 225)
    for y, x in zip(*np.nonzero(hole)):
        off = (y - 147) % 38
        up = 146 - (off if off < 19 else 37 - off)
        if y >= 221:
            out[y, x] = picture[446 - y + (y - 221) % 2, x]
        elif y >= 216:
            out[y, x] = picture[y, 534 + (x - 550) % 15]
        elif x < 561:
            out[y, x] = picture[y - 9 if y > 160 else y, x - 12]
        elif x < 570:
            out[y, x] = picture[up, x]
        else:
            out[y, x] = picture[up, x]
    r, b = out[..., 0].astype(int), out[..., 2].astype(int)
    out[box(578, 180, 590, 206) & (b > r + 30)] = picture[136, 578]
    return out


def wall_above(picture, hole, edge):
    """Heals only what is above the edge of a piece of furniture; its color must not run into the wall."""
    source, above = picture.copy(), hole & (ROWS < edge)
    source[edge : edge + 16] = picture[edge - 16 : edge][::-1]
    whole = above.copy()
    whole[edge : edge + 16] = above[edge - 16 : edge][::-1]
    return np.where(above[..., None], melted(source, whole), picture)


def drawn_door():
    """What is seen of the corridor, without the knob of the open door."""
    door = COLUMNS >= np.where(ROWS < 130, 588, 586)
    knob = box(582, 188, 590, 200)
    return ~door & ~knob


@lru_cache
def background_now():
    out = without_lockers(PICTURE)
    # what stood on the desk: the wall behind it, then the edge of the desk
    things = grow(coarse(np.logical_or.reduce([cut(BELL), *map(cut, BOOKS)])))
    out = wall_above(out, things, 206)
    for x in range(64, 133):
        off = (x - 64) % 22
        out[205:211, x] = PICTURE[205:211, 134 + (off if off < 11 else 21 - off)]
    # behind the skull: the wall, and the sill of the window goes on to its end
    sill = np.s_[156:174, 146:171]
    source = out.copy()
    source[sill] = out[156:174, 200 + np.abs(np.arange(25) % 12 - 6)]
    skull = grow(coarse(cut(CRANIUM) | cut(JAW))) & (ROWS < 200)
    clean = wall_above(source, skull | box(156, 156, 171, 174), 196)
    posts = box(163, 196, 167, 202) | box(171, 196, 186, 202)
    for y in range(196, 200):
        clean[y] = np.where((skull[y] & ~posts[y])[:, None], clean[195], clean[y])
    out = np.where((skull | box(166, 156, 171, 174))[..., None], clean, out)
    for x in range(156, 170):
        out[158:171, x] = PICTURE[158:171, 153 - (x - 156) % 14]
    out[159:170, 169] = (60, 32, 34)
    # behind the chart: the wall, and on the right the wooden post
    chart = grow(coarse(cut(SHEET))) & (ROWS < 207) & ~coarse(cut(ROLL), 0.5)
    wall = chart & (COLUMNS < 38)
    for y, x in zip(*np.nonzero(wall)):  # a clean piece of the same wall, in the shade
        off = (y - 108) % 68
        out[y, x] = PICTURE[178 + (off if off < 34 else 67 - off), 460 + (x - 8)] * 0.9
    for y, x in zip(*np.nonzero(chart & (COLUMNS >= 38))):
        off = (y - 107) % 12
        out[y, x] = PICTURE[101 + (off if off < 6 else 11 - off), x]
    lines = grow(grow(coarse(chalk(), 0.05)))
    out = calm(out, lines, ~lines & (out[..., 1] < 112) & (ROWS < 192))
    for name, (left, top, right, bottom) in INSIDE.items():
        thing = grow(grow(coarse(inside_jar(name), 0.05))) & box(left + 1, top, right - 1, bottom)
        r, b = out[..., 0].astype(int), out[..., 2].astype(int)
        out = calm(out, thing, ~thing & box(left + 1, top + 4, right - 1, bottom) & (b > r - 12) & (out.min(axis=2) > 60))
    shell = grow(grow(coarse(cut(SEASHELL)))) | box(146, 327, 175, 335)
    out = sideways(out, shell, 5)
    book = grow(grow(coarse(cut(notebook_shape()), 0.1))) | box(515, 324, 527, 338)
    return sideways(out, book, 9)


def notebook_shape():
    return (471.6, 318), (483, 317.4), (506, 314.4), (519.8, 325), (519.8, 334), (482, 336.4), (471.6, 326)


@lru_cache
def healed():
    return np.kron(background_now(), np.ones((FINE, FINE, 1))).astype(float)


def background():
    return layer(background_now())


def front():
    """The whole room; only the water behind the window is left out, fish swim there."""
    picture = background_now()
    r, g, b = (picture[..., i].astype(int) for i in range(3))
    water = (b > 165) & (b > r + 60) & (g > 95) & box(80, 80, 160, 154)
    start = np.zeros((H, W), bool)
    for x, y in ((100, 98), (138, 98), (105, 122), (128, 124), (92, 104), (148, 104)):
        start[y - 2 : y + 3, x - 2 : x + 3] = True
    for _ in range(2):  # single light or dark pixels in the water
        water |= sum(np.roll(water, s, a).astype(int) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) >= 3
    return layer(np.dstack([picture, ~flood(start & water, water) * np.uint8(255)]))


def small_eye(paint, x, y, size, look, closed, only):
    """For the smallest creatures: white with a dark dot, or a line when it is shut."""
    if closed > 0.7:
        paint.fill((np.abs(paint.Y - y) < 0.5) & (np.abs(paint.X - x) < size) & only, INK)
        return
    ball = ellipse(paint.X, paint.Y, x, y, size, size * 1.1)
    paint.fill((ball < 0.45) & only, INK)
    paint.fill((ball < 0) & (paint.Y > y - size * (1 - 2 * closed)) & only, (255, 255, 255))
    paint.fill((ellipse(paint.X, paint.Y, x + look * size * 0.42, y + 0.2, size * 0.5, size * 0.62) < 0) & only, INK)


# ------------------------------------------------------------------- chart
def chart(up):
    """The sheet pulled up by so many pixels into its roll."""
    paint = Paint(CHART_BOX)
    at = paint.X + up * 0.1, paint.Y + up
    below = paint.Y > 116 + (paint.X - 12) * 0.2
    paint.picture(looked_up(cut(SHEET), at) & below, FULL, at)
    paint.picture(paint.polygon(ROLL), FULL)
    return paint.frame()


def chart_react():
    """It snaps up, waits and comes down again in jerks."""
    ups = [0, -2, -3, -3, 10, 34, 58, 74, 78, 73, 78, 75, 78] + [78] * 9
    for start, end in ((78, 56), (56, 34), (34, 12), (12, 0)):
        ups += [start + (end - start) * ease(i / 5) for i in range(1, 6)] + [end] * 3
    return [chart(round(u, 1)) for u in (*ups, -2, 1, 0)]


# ------------------------------------------------------------------- books
WORM = ramp("#6a2c4c", "#b8587c", "#ee94a8", "#ffc8cc")


def books(lifts, worm=0.0, look=0.0, blink=0.0, wave=0.0):
    paint = Paint(BOOKS_BOX)
    X, Y = paint.X, paint.Y
    if worm > 0:  # it lives in the red book
        n = 14
        points = []
        for i in range(n + 1):
            t = i / n * worm
            points.append((93 + 15 * math.sin(min(t, 1) * 1.75) + 1.5 * wave * t * t, 195.6 + 1.2 * t - 20 * max(0, t - 0.22) ** 1.15))
        body = limb(X, Y, points, [2.7] * (n + 1))
        paint.solid(body, WORM, 3, only=X > 91)
        for i in range(2, n, 2):
            (x, y), (nx, ny) = points[i], points[i + 1]
            far = math.hypot(nx - x, ny - y) or 1
            along = ((X - x) * (nx - x) + (Y - y) * (ny - y)) / far
            paint.fill((np.abs(along) < 0.35) & (np.hypot(X - x, Y - y) < 2.5) & (X > 91), WORM[1])
        x, y = points[-1]
        head = ellipse(X, Y, x, y - 1.8, 5.8, 5.2)
        paint.solid(head, WORM, 4, only=X > 91)
        for side in (-1, 1):
            small_eye(paint, x + side * 2.5, y - 2.8, 2.0, look, blink, X > 91)
        paint.fill((np.abs(Y - y - 1.1) < 0.45) & (np.abs(X - x) < 1.4), WORM[0])
    for i in (2, 1, 0):
        at = turned(X, Y + lifts[i][0], (82, 196), lifts[i][1])
        paint.picture(looked_up(cut(BOOKS[i]), at), FULL, at)
    return paint.frame()


def books_react():
    calm_ = ((0, 0), (0, 0), (0, 0))
    out = [books(calm_)]
    for i in range(1, 12):  # something moves inside
        w = math.sin(i * 1.9) * (1 - i / 13)
        out.append(books(((round(abs(w) * 4, 1), round(w * 4, 1)), (round(abs(w) * 2, 1), round(-w * 2, 1)), (0, 0))))
    out += [books(calm_, ease(i / 9)) for i in range(1, 10)]
    looks = [0] * 4 + [0.5, 1, 1, 1, 1, 1, 0.3, -0.5, -1, -1, -1, -1, -1, 0, 0]
    out += [books(calm_, 1, look, 0.5 if i in (3, 17) else 0, round(math.sin(i * 0.5), 2)) for i, look in enumerate(looks)]
    out += [books(calm_, 1, 0, 0.9, round(math.sin(i * 0.9), 2)) for i in range(10)]
    return out + [books(calm_, 1 - ease(i / 5), 0, 0.5) for i in range(1, 5)] + [books(((2, 2), (1, 0), (0, 0))), books(calm_)]


# ------------------------------------------------------------------- skull
def skull(opened, guest=0.0, look=0.0, closed=0.0):
    paint = Paint(SKULL_BOX)
    X, Y = paint.X, paint.Y
    at = turned(X, Y, HINGE, -4 * opened)
    paint.picture(looked_up(cut(JAW), at), FULL, at)
    back = turned(X, Y, HINGE, 15 * opened)
    top = looked_up(cut(CRANIUM), back)
    paint.picture(top, FULL, back)
    if guest:  # somebody lives in the socket
        hole = top & (np.hypot(back[0] - SOCKET[0], back[1] - SOCKET[1]) < 5.6)
        paint.fill(hole, (58, 38, 42))
        y = SOCKET[1] + 11 * (1 - guest)
        paint.solid(ellipse(X, Y, SOCKET[0], y + 2.4, 4.6, 4.4), ramp("#2c4a6c", "#4f86b0", "#84c0dc"), 3, only=hole)
        for side in (-1, 1):
            small_eye(paint, SOCKET[0] + side * 2.3, y, 1.9, look, closed, hole)
    return paint.frame()


def skull_react():
    """Snaps three times; then the one who lives in it looks out."""
    out = [skull(0), skull(0.3), skull(0.8), skull(1), skull(0.45), skull(0)]
    for high in (0.8, 0.9):
        out += [skull(0), skull(high * 0.6), skull(high), skull(high * 0.5), skull(0)]
    out += [skull(0)] * 4 + [skull(0, ease(i / 5)) for i in range(1, 6)]
    looks = [0, 0, -0.5, -1, -1, -1, -1, 0, 0.8, 1, 1, 1, 0.4, 0, 0]
    out += [skull(0, 1, look, 0.5 if i in (1, 7, 14) else 0) for i, look in enumerate(looks)]
    return out + [skull(0, 1, 0, 0.95)] * 5 + [skull(0, 1 - ease(i / 4), 0, 0.4) for i in range(1, 4)] + [skull(0)]


# ----------------------------------------------------------------- drawers
def drawers(open_ones):
    """Drawers seen from the front: an open one comes nearer, so it is larger and lower, and its inside shows above it."""
    paint = Paint(DESK_BOX)
    X, Y = paint.X, paint.Y
    for (left, top, right, bottom), much in zip(DRAWERS, open_ones):
        middle = (left + right) / 2
        size, down = 1 + 0.09 * much, 5.2 * much
        if much > 0.02:
            paint.fill((X > left) & (X < right) & (Y > top) & (Y < bottom), (44, 24, 28))
            wide = (right - left) / 2
            for side in (-1, 1):
                edge = middle + side * wide * np.interp(Y, (top, top + down + 0.1), (0.9, size))
                paint.fill((np.abs(X - edge) < 1.1) & (Y > top) & (Y < top + down + 1), (150, 92, 58))
            paint.fill(paint.polygon([(middle - 7, top + down + 2), (middle - 6, top + 1.2 + (1 - much) * 5), (middle + 2, top + 0.8 + (1 - much) * 5), (middle + 3, top + down + 2)]) & (much > 0.5), (236, 220, 188))
        at = middle + (X - middle) / size, top + (Y - top - down) / size
        face = (at[0] > left) & (at[0] < right) & (at[1] > top) & (at[1] < bottom)
        paint.picture(face, FULL, at)
        if much > 0.02:
            rim = face & ((at[0] < left + 0.8) | (at[0] > right - 0.8) | (at[1] < top + 0.8) | (at[1] > bottom - 0.8))
            paint.fill(rim, INK)
    return paint.frame()


def drawers_react():
    """Whoever shuts one drawer opens the next."""
    order = 2, 1, 3, 0
    out, last = [], None
    for k in order:
        for much in (0.4, 0.85, 1.12, 1, 1, 1):
            now = [0.0] * 4
            now[k] = much
            if last is not None and much < 0.8:
                now[last] = 0.4
            out.append(drawers(now))
        last = k
    out += [drawers([0.5, 0, 0, 0]), drawers([0] * 4)] + [drawers([0] * 4)] * 5
    out += [drawers([m] * 4) for m in (0.5, 1.0, 1.12, 1, 1, 1, 1, 1, 1, 0.6, 0.2, 0)]
    return [drawers([0] * 4)] + out


# ------------------------------------------------------------- blackboard
def skeleton(go=0.0, power=0.0, phase=0.0, light=1.0, bob=0.0, wink=False, bite=0.0):
    """The drawing swims by `go` pixels to the left and comes in again on the right."""
    paint = Paint(BOARD_BOX)
    lap = BOARD_BOX[2] + 14
    for turn in (0, -lap):
        X = paint.X + go + turn
        far = np.clip((X - 262) / 100, 0, 1.2)
        Y = paint.Y - bob - power * (1.0 + 9 * far**1.5) * np.sin(phase - far * 3.6)
        if bite:  # the lower jaw drops
            jaw = (Y > 157.6) & (X < 274)
            Y = np.where(jaw, Y - bite * np.clip((274 - X) / 34, 0, 1), Y)
        at = X, Y
        lines = looked_up(chalk(), at)
        if wink:
            lines &= np.hypot(X - 262, Y - 147) > 9.4
        lines &= (paint.X > 219.5) & (paint.X < 393) & (paint.Y > 105) & (paint.Y < 193)
        paint.picture(lines, FULL, at)
        paint.rgb[lines] = np.clip(paint.rgb[lines] * light + (light - 1) * 30, 0, 255)
        if wink:
            lid = (np.abs(np.hypot(X - 262, Y - 143) - 8) < 0.9) & (Y > 146.4)
            paint.fill(lid & (paint.X > 219.5) & (paint.X < 393), (190, 240, 232))
    return paint.frame()


def skeleton_idle():
    out = []
    for i in range(48):
        t = i / 48 * math.tau
        out.append(skeleton(0, 0.16, t, round(1.04 + 0.09 * math.sin(t), 3)))
    return out


def skeleton_react():
    """Winks, swims once around and snaps with the jaw."""
    lap = BOARD_BOX[2] + 14
    out = [skeleton(light=1.15), skeleton(light=1.25), *[skeleton(light=1.25, wink=True)] * 4, skeleton(light=1.25), skeleton(light=1.2)]
    count = 60
    for i in range(1, count + 1):
        t = i / count
        power = min(1, 6 * t, 6 * (1 - t))
        out.append(skeleton(round(lap * ease(t), 1), round(0.9 * power, 2), i * 0.8, 1.2, round(5 * power * math.sin(t * math.tau), 1)))
    for bite in (3, 6, 7, 0, 0, 5, 7, 0, 0):
        out.append(skeleton(light=1.15, bite=bite))
    return out + [skeleton(0, 0.16, 0, 1.04)]


# -------------------------------------------------------------------- jars
def jar_light(high=0.0, side=0.0, size=1.0, light=1.0, sparks=None):
    paint = Paint((404, JARS_TOP, 42, 52))
    X, Y = paint.X, paint.Y
    left, top, right, bottom = INSIDE["jar_light"]
    glass = (X > left) & (X < right) & (Y > top + 3) & (Y < bottom)
    x, y = LIGHT[0] + side, LIGHT[1] - high
    halo = np.hypot(X - x, Y - y) - 7.6 * size
    glow = glass & (halo < 3.4 * light)
    paint.picture(glow, healed())
    paint.rgb[glow] = paint.rgb[glow] * 0.6 + np.array((120, 250, 250)) * 0.4
    at = LIGHT[0] + (X - x) / size, LIGHT[1] + (Y - y) / size
    ball = looked_up(inside_jar("jar_light"), at) & glass
    paint.picture(ball, FULL, at)
    paint.rgb[ball] = np.clip(paint.rgb[ball] * (0.86 + 0.14 * light) + 22 * (light - 1), 0, 255)
    for px, py, s in sparks or ():
        u, v = np.abs(X - px), np.abs(Y - py)
        paint.fill(np.sqrt(u) + np.sqrt(v) < 1.7 * s, (150, 250, 246))
        paint.fill(np.sqrt(u) + np.sqrt(v) < 1.0 * s, (255, 255, 255))
    return paint.frame()


def jar_light_idle():
    out = []
    for i in range(48):
        s = math.sin(i / 48 * math.tau)
        out.append(jar_light(round(0.8 * s, 2), 0, round(1 + 0.03 * s, 3), round(1 + 0.45 * s, 2)))
    return out


def jar_light_react():
    """The light jumps against the glass, sparks fly out through it."""
    seeds = np.random.default_rng(5).uniform(0, 1, (16, 3))
    out = []
    for i in range(54):
        power = min(1, i / 4, (53 - i) / 8)
        sparks = []
        for k, (a, b, c) in enumerate(seeds):
            age = i - 6 - k * 2.0
            if 0 < age < 14:
                angle = -math.pi * (0.1 + 0.8 * a)
                far = 9 + age * (0.9 + 0.7 * b)
                sparks.append((LIGHT[0] + math.cos(angle) * far, max(LIGHT[1] + math.sin(angle) * far * 1.1, JARS_TOP + 3), 1.25 * math.sin(math.pi * age / 14)))
        out.append(jar_light(round(3.4 * power * math.sin(i * 0.9), 1), round(1.7 * power * math.sin(i * 0.63), 1), round(1 - 0.12 * power * abs(math.sin(i * 0.45)), 2), round(1 + power * (0.9 + 0.5 * math.sin(i * 1.4)), 2), sparks))
    return out + [jar_light()]


SNAIL_SKIN = ramp("#4c5c34", "#8a9c50", "#c4d080", "#e8ecb0")


def jar_snail(out_=0.0, tilt=0.0, look=0.0, closed=0.0):
    paint = Paint((436, 112, 32, 38))
    X, Y = paint.X, paint.Y
    left, top, right, bottom = INSIDE["jar_snail"]
    glass = (X > left + 0.6) & (X < right - 0.6) & (Y < bottom)
    if out_:
        x, y = 446.6 - 1.2 * out_, 136.5 - 5.5 * out_
        neck = limb(X, Y, [(449, 141), (446.4, 138), (x, y)], [3.2, 2.8, 3.0])
        paint.solid(neck, SNAIL_SKIN, 3, only=glass)
        for side in (-1, 1):
            tip = x + side * 3.3 + 1.6, y - 5.4 * out_
            paint.solid(limb(X, Y, [(x + side, y - 1), tip], [0.9, 0.8]), SNAIL_SKIN, 1, only=glass, line=0.7)
            small_eye(paint, *tip, 1.8, look, closed, glass)
        paint.fill((np.abs(Y - y - 0.9) < 0.4) & (np.abs(X - x + 0.6) < 1.3) & glass, SNAIL_SKIN[0])
    at = turned(X, Y, (451.4, 145), tilt)
    paint.picture(looked_up(inside_jar("jar_snail"), at) & glass, FULL, at)
    return paint.frame()


def jar_snail_react():
    out = [jar_snail(0, t) for t in (0, 4, -4, 5, -5, 3, 0)]
    out += [jar_snail(ease(i / 6), -2) for i in range(1, 7)]
    looks = [0, 0, 0, -0.6, -1, -1, -1, -1, 0, 0.8, 1, 1, 1, 1, 0.5, 0, 0, 0]
    out += [jar_snail(1, -2, look, 0.5 if i in (2, 8, 16) else 0) for i, look in enumerate(looks)]
    out += [jar_snail(1, round(3 * math.sin(i), 1), 0, 0.95) for i in range(8)]
    return out + [jar_snail(1 - ease(i / 4), 0) for i in range(1, 4)] + [jar_snail(0, 4), jar_snail(0, -3), jar_snail()]


def jar_star(high=0.0, turn=0.0, bend=0.0):
    paint = Paint((464, 112, 32, 38))
    X, Y = paint.X, paint.Y
    left, top, right, bottom = INSIDE["jar_star"]
    glass = (X > left) & (X < right) & (Y < bottom)
    X, Y = turned(X, Y + high, STAR, turn)
    size = 0.93 if turn else 1.0
    X, Y = STAR[0] + (X - STAR[0]) / size, STAR[1] + (Y - STAR[1]) / size
    r = np.hypot(X - STAR[0], Y - STAR[1])
    at = turned(X, Y, STAR, bend, bend * 0.12 if bend else 0.0)
    mask = looked_up(inside_jar("jar_star"), at) & glass & (r < 14)
    paint.picture(mask, FULL, at)
    return paint.frame()


def jar_star_react():
    """Jumps and turns like a dancer."""
    out = []
    for i in range(48):
        power = min(1, i / 5, (47 - i) / 6)
        out.append(jar_star(round(2.2 * power * abs(math.sin(i * 0.5)), 1), round(24 * power * math.sin(i * 0.5), 1), round(9 * power * math.sin(i * 1.0), 1)))
    return out + [jar_star()]


# ------------------------------------------------------- the pupils' desks
CRAB = ramp("#6c2420", "#b84c38", "#ec8058", "#ffb088")


def seashell(high=0.0, go=0.0, step=0.0, look=0.0, closed=0.0):
    paint = Paint(SEASHELL_BOX)
    X, Y = paint.X, paint.Y
    x, ground = 160.6 + go, 331.4
    if high > 0.3:  # a small crab has it on the back
        for side in (-1, 1):
            for k in range(3):
                lift = max(0, math.sin(step + k * 2.1 + side)) * 1.8
                foot = x + side * (6.5 + k * 2.6) + 1.2 * math.cos(step + k * 2.1 + side), ground - lift
                paint.solid(limb(X, Y, [(x + side * (3 + k * 1.8), ground - high - 1), (x + side * (6 + k * 2.4), ground - high - 0.4), foot], [1.0, 0.9, 0.6]), CRAB, 1, line=0.6)
        paint.solid(ellipse(X, Y, x, ground - high + 0.4, 8, 3.0), CRAB, 3)
        if high > 3.4:
            for side in (-1, 1):
                small_eye(paint, x + side * 2.6, ground - high + 0.6, 2.0, look, closed, np.ones(X.shape, bool))
    at = X - go, Y + high
    paint.picture(looked_up(cut(SEASHELL), at), FULL, at)
    return paint.frame()


def seashell_react():
    """It has legs, runs to the crayons, looks at them and runs home."""
    out = [seashell()] + [seashell(h) for h in (0.8, 0, 1.6, 3.2, 5, 5)]
    out += [seashell(5, 0, 0, look) for look in (0, 0, 1, 1, 1, 0, -1, -1)]
    for i in range(1, 15):
        out.append(seashell(5 + 0.5 * (i % 2), -19 * ease(i / 14), i * 1.5, -1))
    out += [seashell(5, -19, 0, look, closed) for look, closed in ((-1, 0), (-1, 0), (-1, 0.5), (-1, 0), (-1, 0), (0, 0), (0, 0.9), (0, 0.9), (0, 0.9), (0, 0), (1, 0))]
    for i in range(1, 15):
        out.append(seashell(5 + 0.5 * (i % 2), -19 * (1 - ease(i / 14)), -i * 1.5, 1))
    return out + [seashell(5, 0, 0, 0), seashell(5, 0, 0, 0, 0.5)] + [seashell(h) for h in (3.4, 1.6, 0, 0.6, 0)]


PAPER = np.array((246, 230, 196))


def on_page(u, v):
    """A place on the open page: `u` from left to right, `v` from the back to the front."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = BACK_LEFT, BACK_RIGHT, FRONT_RIGHT, FRONT_LEFT
    back, near = (ax + (bx - ax) * u, ay + (by - ay) * u), (dx + (cx - dx) * u, dy + (cy - dy) * u)
    return back[0] + (near[0] - back[0]) * v, back[1] + (near[1] - back[1]) * v


def leaf(angle, u, v):
    """A place on a leaf turned around the back edge of the book by `angle` degrees."""
    a = math.radians(angle)
    x, y = on_page(u, 0)
    nx, ny = on_page(u, 1)
    return x + (nx - x) * v * math.cos(a), y + (ny - y) * v * math.cos(a) - 21 * v * math.sin(a)


def notebook(cover, page=0.0, seen=0):
    """`page` turns a leaf, `seen` is how much of the drawing of the missing pupil shows."""
    paint = Paint(NOTEBOOK_BOX)
    body = looked_up(cut(notebook_shape()), (paint.X, paint.Y))
    paint.picture(body, FULL)
    if cover <= 0:
        return paint.frame()
    quad = [on_page(*p) for p in ((0, 0), (1, 0), (1, 1), (0, 1))]
    paint.fill(paint.polygon(quad), INK)
    paint.fill(paint.polygon([on_page(*p) for p in ((0.03, 0.05), (0.97, 0.05), (0.97, 0.93), (0.03, 0.93))]), PAPER)
    if seen:
        way = [on_page(u, v) for u, v in ((0.1, 0.7), (0.24, 0.72), (0.4, 0.5), (0.56, 0.36), (0.72, 0.42))]
        for i, ((x, y), (nx, ny)) in enumerate(zip(way, way[1:])):
            for t in (0.1, 0.6):
                if i * 2 + (t > 0.5) < seen:
                    paint.fill(limb(paint.X, paint.Y, [(x + (nx - x) * t, y + (ny - y) * t), (x + (nx - x) * (t + 0.28), y + (ny - y) * (t + 0.28))], [0.5, 0.5]) < 0, (110, 70, 54))
        for (u, v, size), when in (((0.86, 0.5, 1.0), 9), ((0.28, 0.3, 0.7), 11), ((0.56, 0.74, 0.7), 12)):
            if seen >= when:
                x, y = on_page(u, v)
                for side in (-1, 1):
                    paint.fill(limb(paint.X, paint.Y, [(x - 3 * size, y - side * 2.0 * size), (x + 3 * size, y + side * 2.0 * size)], [0.75 * size + 0.2] * 2) < 0, (204, 44, 44))
    points = [leaf(cover, *p) for p in ((0, 0), (1, 0), (1, 1), (0, 1))]
    shape = paint.polygon(points)
    paint.fill(grow(grow(grow(grow(shape)))), INK)
    if cover < 90:
        paint.fill(shape, (84, 104, 192))
    else:
        paint.fill(shape, (60, 74, 150))
        paint.fill(paint.polygon([leaf(cover, *p) for p in ((0.06, 0.05), (0.94, 0.05), (0.94, 0.9), (0.06, 0.9))]), (222, 206, 178))
    if 0 < page < 180:
        points = [leaf(page, *p) for p in ((0.02, 0), (0.98, 0), (0.98, 0.95), (0.02, 0.95))]
        shape = paint.polygon(points)
        paint.fill(grow(grow(grow(shape))), (150, 116, 96))
        paint.fill(shape, PAPER * (0.9 if page < 90 else 0.97))
    return paint.frame()


def notebook_react():
    """Opens, a leaf turns, and there are the crosses."""
    wide = 104
    out = [notebook(0)] + [notebook(round(wide * ease(i / 8), 1)) for i in range(1, 9)] + [notebook(wide + 4), notebook(wide)] + [notebook(wide)] * 3
    out += [notebook(wide, round(100 * ease(i / 8), 1)) for i in range(1, 9)] + [notebook(wide, 100)] * 2
    out += [notebook(wide, 100, i // 2) for i in range(2, 27)] + [notebook(wide, 100, 13)] * 26
    return out + [notebook(round(wide * (1 - ease(i / 6)), 1), 0, 13) for i in range(1, 6)] + [notebook(4), notebook(0)]


# -------------------------------------------------------------------- parts
def still(draw):
    return lambda: ([draw()], 1, True)


def loop(frames):
    return lambda: (frames(), FPS, True)


def animated(name, idle, react):
    return lambda: save_animations(f"{CLASSROOM}/{name}", name, {"idle": idle(), "react": (react(), FPS, False)})


PARTS = {
    "background": lambda: save_parts({f"{CLASSROOM}/background": {"classroom": background, "front": front}}, []),
    "chart": animated("chart", still(lambda: chart(0)), chart_react),
    "books": animated("books", still(lambda: books(((0, 0),) * 3)), books_react),
    "skull": animated("skull", still(lambda: skull(0)), skull_react),
    "drawers": animated("drawers", still(lambda: drawers([0] * 4)), drawers_react),
    "skeleton": animated("skeleton", loop(skeleton_idle), skeleton_react),
    "jar_light": animated("jar_light", loop(jar_light_idle), jar_light_react),
    "jar_snail": animated("jar_snail", still(jar_snail), jar_snail_react),
    "jar_star": animated("jar_star", still(jar_star), jar_star_react),
    "seashell": animated("seashell", still(seashell), seashell_react),
    "notebook": animated("notebook", still(lambda: notebook(0)), notebook_react),
}
BOXES = {
    "chart": CHART_BOX, "books": BOOKS_BOX, "skull": SKULL_BOX, "drawers": DESK_BOX, "skeleton": BOARD_BOX, "jar_light": (404, JARS_TOP, 42, 52),
    "jar_snail": (436, 112, 32, 38), "jar_star": (464, 112, 32, 38), "seashell": SEASHELL_BOX, "notebook": NOTEBOOK_BOX,
}  # fmt: skip

if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
