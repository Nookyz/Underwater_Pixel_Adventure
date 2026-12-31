"""Cuts the town square out of the user's picture and draws what moves in it.

python tools/locations/town_square_reference.py [part ...]

`reference/town_square.png` is that picture on our grid, `town_square_full.webp` the same four times finer,
see `animation.py`. Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from animation import FINE, INK, Paint, ease, ellipse, eye, limb, melt, save_animations
from canvas import ramp, save_parts
from reef_reference import calm, flood, grow

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "town_square.png").convert("RGB"))
FULL = np.array(Image.open(REFERENCE / "town_square_full.webp").convert("RGB")).astype(float)
H, W = PICTURE.shape[:2]
ROWS, COLUMNS = np.mgrid[:H, :W]
SQUARE = "locations/town_square"
FPS = 12

WOOD = ramp("#24140f", "#4a2c1e", "#75492c", "#a06c3e", "#c8935a", "#e6bd84")
PAPER = np.array((236, 214, 186))
PENCIL = np.array((112, 86, 92))
DARK = np.array((24, 20, 40))

CLOCK_BOX = 204, 66, 48, 52
CLOCK = 227.4, 91.6  # where the hands turn
FACE = 226.6, 91.2, 21.0, 22.5
HANDS = ((211, 80), (216, 79.6), (226, 87), (230, 87), (238, 79), (242, 79), (242, 84), (233, 92), (232, 98), (222, 98), (221, 92), (211, 86))  # fmt: skip

SHEET_BOX = 170, 216, 50, 54
SHEET = 182.6, 224.6, 205.6, 259.6  # left, top, right, bottom

GLASS_BOX = 366, 170, 32, 30
GLASS = 382.0, 184.6, 11.0, 9.6

GAP_BOX = 340, 264, 30, 20
GAP = ((344, 268.4), (365.4, 268.4), (365.4, 272), (366.6, 274), (364.6, 276), (364.6, 281.4), (344.4, 281.4), (344.4, 276), (342.8, 274))

DOOR_BOX = 130, 182, 34, 48
DOOR = ((135, 226.6), (135, 200), (136.4, 194), (139.4, 189), (143.4, 186.4), (147, 185.8), (151, 186.6), (155, 189.6), (157.4, 194), (158.4, 200), (158.4, 226.6))  # fmt: skip
SHUTTERS_BOX = 94, 182, 30, 30
SHUTTERS = 107.6, 196.2, 10.2, 10.4
WINDOW_BOX = 306, 194, 28, 30
WINDOW = ((311.6, 219.6), (311.6, 204), (313.4, 201), (316.6, 198.8), (320, 198.2), (323.6, 199), (327, 201.4), (328.6, 204), (328.6, 219.6))

CART_BOX = 420, 206, 104, 68
LID = ((431.6, 258.2), (431.6, 253), (434.4, 251.8), (441, 248.6), (451, 245.4), (458.6, 242.8), (463.4, 242.8), (467, 244), (480, 244), (490, 245.6), (500, 247), (509, 248), (515, 249), (515, 254.2), (508.6, 254.6), (500, 257.4), (490, 260.6), (483, 263.6), (474, 263), (464, 262), (450, 260.6), (440, 259.4))  # fmt: skip
HINGE = (460.0, 244.6), (512.0, 250.4)  # the back edge, left and right
FRONT = (434.0, 256.4), (480.4, 261.6)

SNAIL_BOX = 230, 208, 38, 27
SNAIL = ((239, 229), (239.6, 222), (242, 218.6), (246, 216.6), (250.4, 216.8), (253.6, 218.8), (255.8, 222), (256, 227), (254.6, 230), (251, 232), (243, 231.6))  # fmt: skip

GLOW_BOX = 556, 172, 84, 104


# ------------------------------------------------------------------ layers
def drawn(points):
    paint = Paint((0, 0, W, H))
    return paint.polygon(points).reshape(H, 4, W, 4).mean(axis=(1, 3)) > 0.35


def box(left, top, right, bottom):
    return (COLUMNS >= left) & (COLUMNS < right) & (ROWS >= top) & (ROWS < bottom)


def painted_fish():
    """The fish of the picture; living ones swim there in the game."""
    r, g, b = (PICTURE[..., i].astype(int) for i in range(3))
    gold = box(342, 66, 410, 102) & (r > 70)
    far = np.median(PICTURE[78:102, 100:170].astype(int), axis=(0, 1))
    pale = box(114, 76, 166, 104) & ~drawn(((163, 60), (170, 60), (170, 110), (163, 110))) & (r > far[0] + 34)
    return grow(grow(gold | pale))


def background_picture():
    out = PICTURE.copy()
    fish = painted_fish()
    for part in (box(342, 0, 410, H), box(100, 0, 170, H)):
        out = calm(out, fish & part, np.ones(fish.shape, bool))
    face = drawn(HANDS)
    out = calm(out, grow(face), PICTURE.min(axis=2) > 150)
    # behind the sheet: the boards it is pinned to
    left, top, right, bottom = (round(v) for v in SHEET)
    boards = box(left - 1, top, right, bottom)
    tone = 0.75 + 0.14 * (((COLUMNS - left) // 6) % 2) - 0.3 * ((COLUMNS - left) % 6 == 0) - 0.22 * (ROWS < top + 2)
    out[boards] = (np.array((112, 74, 54)) * tone[..., None])[boards]
    # the snail sits before the tower, the lid of the cart before sand and corals
    snail = drawn(((234, 233), (234, 226), (238.6, 226), (238.6, 218), (244, 215), (252, 215), (257, 219), (257, 226), (262, 226), (262, 233)))
    out = beside(out, snail)
    lid = drawn(LID)
    out = beside(out, lid | (grow(lid) & (ROWS < 253)))
    out[lid & ~np.roll(lid, -3, axis=0) & (ROWS > 253)] = (52, 30, 32)  # the shadow under the lid
    return out


def beside(picture, hole):
    """Fills every column of a hole with a mirror image of what is above it."""
    out = picture.copy()
    for x in np.flatnonzero(hole.any(axis=0)):
        rows = np.flatnonzero(hole[:, x])
        for y in rows:
            up = (y - rows[0]) % 10
            out[y, x] = picture[rows[0] - 1 - (up if up < 5 else 9 - up), x]
    return out


@lru_cache
def background_now():
    return background_picture()


def layer(image):
    return Image.fromarray(np.pad(image, ((8, 8), (16, 16), (0, 0)), "edge"))


def background():
    return layer(background_now())


def front():
    """Everything that stands on the square: fish swim behind it."""
    picture = background_now()
    r, g, b = (picture[..., i].astype(int) for i in range(3))
    water = (b > r + 62) & (b > 92) & (b >= g - 18)
    start = np.zeros((H, W), bool)
    for x, y in ((130, 60), (280, 80), (400, 100), (20, 175), (130, 100), (430, 150), (300, 150), (390, 175)):
        start[y - 2 : y + 3, x - 2 : x + 3] = True
    water = flood(start, water)
    water[:64] |= box(0, 0, 178, H)[:64] | box(236, 0, 600, H)[:64]  # the bright waves of the surface
    water &= ~box(0, 100, 72, H) | box(0, 152, 44, H)  # the rock of the arch is solid
    water[212:] = False
    return layer(np.dstack([picture, ~water * np.uint8(255)]))


# ------------------------------------------------------------------- clock
def hand(paint, degrees, length, wide):
    a = math.radians(degrees)
    x, y = CLOCK
    dx, dy = math.sin(a), -math.cos(a) * 1.06  # the face is a little higher than wide
    points = [(x, y), (x + dx * length * 0.66, y + dy * length * 0.66), (x + dx * length, y + dy * length)]
    shape = melt(limb(paint.X, paint.Y, points[:2], [wide, wide * 0.8]), ellipse(paint.X, paint.Y, x + dx * length * 0.8, y + dy * length * 0.8, length * 0.24, wide * 1.7, math.atan2(dy, dx)), 1.0)
    paint.fill(limb(paint.X - 0.8, paint.Y - 1.6, points, [wide * 1.3] * 3) < 0, (206, 178, 160))
    return shape


@lru_cache
def clock(minutes, hours):
    paint = Paint(CLOCK_BOX)
    steel = ramp("#1b1c28", "#33384a", "#56617a", "#8592a6")
    for shape in (hand(paint, hours, 14.5, 1.5), hand(paint, minutes, 18.0, 1.3)):
        paint.solid(shape, steel, 1.6, dark=INK)
    knob = ellipse(paint.X, paint.Y, *CLOCK, 3.0, 3.0)
    paint.solid(knob, steel, 3, dark=INK)
    paint.fill(ellipse(paint.X, paint.Y, CLOCK[0] - 0.4, CLOCK[1] - 0.6, 1.0, 1.0) < 0, (232, 176, 88))
    return paint.frame()


NOW = 51, -58  # degrees of the two hands in the picture


def clock_idle():
    """The long hand tries to move on, trembles and falls back."""
    push = {20: 2, 21: 5, 22: 7, 23: 6, 24: 7, 25: 6, 26: 7, 27: 6, 28: 3, 29: -2, 30: 1}
    return [clock(NOW[0] + push.get(i, 0), NOW[1]) for i in range(48)]


def clock_react():
    """Both hands race around and end where they were."""
    out = [clock(NOW[0] - k, NOW[1] - k / 3) for k in (4, 9, 12)]
    for i in range(1, 41):
        t = ease(i / 40)
        out.append(clock(round(NOW[0] - 12 + (3 * 360 + 12) * t) % 360, round(NOW[1] - 4 + 364 * t) % 360))
    return out + [clock(NOW[0] + k, NOW[1]) for k in (9, -6, 4, -2, 0)]


# ------------------------------------------------------------------ notice
# The missing boxfish after `characters/reference/missing_boxfish.webp`, drawn anew: scaled down it is not readable.
PORTRAIT_AT = 184, 228  # its upper left art pixel
PORTRAIT = (
    "........GY..........",
    ".....YG.GY.YG.......",
    "......YGGYYG........",
    "..KKKKKKKKKKKKK.....",
    ".KYYYYYYYYYDYYYK....",
    ".KKKYYYKKKYYYYGK..KK",
    "KBBWKYKBBWKYDDGK.KFK",
    "KBBWKYKBBWKGDDGKKFFK",
    "KBBWKYKBBWKGGGGGGFFK",
    ".KWKYYYKWKYGGGDGGFFK",
    ".KYYYYYYYYGGFFGKKFFK",
    ".KYKYYKYYYGFFFGK.KFK",
    ".KYYKKYYYGGFFGGK..KK",
    ".KYYYYYYYGGGGGGK....",
    ".KRRCCCRRRCCCRRR....",
    ".KRRCCCRRRCCCRRRCC..",
    ".KRRCCCRRRCCCRRKCCR.",
    "..KKKKKKKKKKKKK.RRR.",
    ".................RR.",
)
PORTRAIT_COLORS = {
    "K": (62, 70, 48),
    "Y": (196, 208, 52),
    "G": (138, 176, 48),
    "D": (38, 104, 84),
    "F": (186, 214, 104),
    "W": (252, 248, 236),
    "B": (84, 44, 24),
    "R": (190, 48, 38),
    "C": (244, 224, 184),
}


@lru_cache
def sheet_picture():
    """The sheet with the portrait of the missing boxfish in colored pencil."""
    paint = Paint((0, 0, W, H))
    X, Y = paint.X, paint.Y
    left, top, right, bottom = SHEET
    out = FULL.copy()
    plain = (X > left + 0.8) & (X < right - 0.8) & (Y > 254) & (Y < bottom)
    out[plain] = PAPER
    for row, line in enumerate(PORTRAIT):
        for column, key in enumerate(line):
            if key != ".":
                x, y = (PORTRAIT_AT[0] + column) * FINE, (PORTRAIT_AT[1] + row) * FINE
                out[y : y + FINE, x : x + FINE] = PORTRAIT_COLORS[key]
    x = 194.0
    for row, wide in ((248.6, 8.0), (251.2, 6.4), (253.8, 7.2)):  # scribbled lines
        out[(np.abs(Y - row - 0.4 * np.sin(X * 2.4)) < 0.42) & (np.abs(X - x) < wide)] = PENCIL
    return out


def notice(lift, phase):
    """The sheet hangs from its upper corners, `lift` tells how far the water moves its lower edge."""
    paint = Paint(SHEET_BOX)
    left, top, right, bottom = SHEET
    down = np.clip((paint.Y - top) / (bottom - top), 0, 1.4)
    wave = np.sin(phase - down * 3.4)
    shift = lift * down**1.4 * (3.4 + 3.2 * wave)
    short = 1 - 0.20 * abs(lift) * down
    at = left + (paint.X - left - shift) / (1 - 0.05 * abs(lift) * down), top + (paint.Y - top) / short
    inside = (at[0] > left) & (at[0] < right) & (at[1] > top) & (at[1] < bottom)
    rim = (at[0] > left - 0.9) & (at[0] < right + 0.9) & (at[1] > top) & (at[1] < bottom + 0.9)
    if lift:
        paint.fill(rim & (paint.Y > top + 3), (70, 46, 44))
    light = 1 - 0.16 * lift * np.cos(phase - down * 3.4) * down
    paint.picture(inside, sheet_picture() * 1.0, at)
    paint.rgb[inside] = np.clip(paint.rgb[inside] * light[inside][:, None], 0, 255)
    return paint.frame()


def notice_idle():
    return [notice(round(0.16 + 0.06 * math.sin(i / 48 * math.tau), 3), i / 48 * math.tau * 2) for i in range(48)]


def notice_react():
    out = []
    for i in range(36):
        t = i / 35
        strength = 0.16 + 1.15 * math.sin(math.pi * t**0.6) ** 1.5
        out.append(notice(round(strength, 3), i / 35 * math.tau * 4))
    return out


# -------------------------------------------------------------------- lamp
def lamp(lit):
    paint = Paint(GLASS_BOX)
    X, Y = paint.X, paint.Y
    glass = (ellipse(X, Y, *GLASS) < 0) & (Y > 174.8) & (Y < 193)
    paint.picture(glass, FULL)
    colors = paint.rgb[glass]
    if lit:
        far = np.hypot((X - 382) / 11, (Y - 185) / 10)[glass][:, None]
        warm = np.array((255, 214, 120)) * (1.12 - 0.35 * far)
        colors = colors * 0.32 + warm * 0.72 + 46 * (far < 0.45)
    else:
        gray = colors.mean(axis=1, keepdims=True)
        colors = np.minimum(colors * 0.5 + gray * 0.12, 168) * (0.62, 0.86, 0.98)
    paint.rgb[glass] = np.clip(colors, 0, 255)
    return Image.fromarray(paint.frame())


# ------------------------------------------------------------------- bench
GOBY = ramp("#12343c", "#1f6a66", "#3aa282", "#86d69a", "#d8f6b8", "#f6ffdc")


@lru_cache
def goby(x, look=0.0, closed=0.0, bob=0.0, flip=1, mouth=0.0):
    """A small fish under the bench; the legs of the bench hide it."""
    paint = Paint(GAP_BOX)
    X, Y = paint.X, paint.Y
    only = paint.polygon(GAP)
    paint.fill(only & (ellipse(X, Y, x - flip * 2, 280.6, 8, 1.1) < 0), (70, 92, 118))
    y = 275.6 + bob
    tail = limb(X, Y, [(x - flip * 6, y), (x - flip * 11, y - 1.4 + bob), (x - flip * 13.4, y - 2.8 - bob)], [2.4, 1.6, 2.2])
    paint.solid(tail, GOBY, 2, -0.05, only=only)
    paint.solid(limb(X, Y, [(x - flip * 3, y - 3.4), (x - flip * 7, y - 5.4)], [1.6, 0.8]), GOBY[2:], 1.6, only=only)
    stripes = 0.14 * (np.sin((X - x) * 1.5) > 0.45)
    paint.solid(ellipse(X, Y, x, y, 7.2, 4.5), GOBY, 5, -stripes, only=only)
    for side in (-1, 1):
        eye(paint, x + flip * 1.4 + side * 2.4, y - 1.5, 1.9, 2.1, look, 0, closed, ((128, 62, 20), (255, 176, 60)), GOBY[2], only)
    smile = ellipse(X, Y, x + flip * 2.4, y + 2.5, 1.5, 0.45 + mouth * 0.7)
    paint.fill((smile < 0) & only, INK)
    return paint.frame()


HIDDEN = 326.0


def bench_idle():
    """Now and then it looks out from behind the left leg."""
    out = [goby(HIDDEN)] * 40
    out += [goby(x) for x in (334, 338, 341)]
    out += [goby(341, look=0.8)] * 9 + [goby(341, closed=0.7)] + [goby(341, look=-0.4)] * 7
    return out + [goby(x) for x in (338, 334)] + [goby(HIDDEN)] * 20


def bench_react():
    out = [goby(x, look=0.6) for x in (336, 344, 352, 356)]
    out += [goby(355, bob=b, closed=c, mouth=m) for b, c, m in ((0, 0, 1.2), (-1, 0, 1.4), (0, 0, 1.2), (0, 0, 0), (0, 0.8, 0), (0, 0, 0))]
    out += [goby(355, look=-0.9)] * 5 + [goby(355, look=0.9)] * 5
    out += [goby(355, bob=-abs(math.sin(i * 0.8)) * 2, closed=1) for i in range(12)]
    out += [goby(355), goby(355, closed=0.7)]
    return out + [goby(x, flip=-1) for x in (352, 346, 339, 331, 322)]


# ------------------------------------------------------- windows and doors
SHADE = ramp("#1a1630", "#2a2648", "#3a3560", "#4c4678", "#5c568c")


def somebody(paint, x, y, up, look, closed, only, colors):
    """Only eyes in the dark: who lives here is not decided."""
    y += (1 - up) * 12
    paint.solid(ellipse(paint.X, paint.Y, x, y + 4, 9.4, 9.0), SHADE, 6, only=only)
    for side in (-1, 1):
        eye(paint, x + side * 3.9, y, 2.9, 3.4, look, 0, closed, colors, SHADE[3], only)


def leaves(paint, shape, middle, left, right, opened):
    """Two leaves turn inward; the picture on them gets narrower."""
    paint.fill(shape, DARK)
    if opened >= 1:
        opened = 0.94
    for side, edge in ((-1, left), (1, right)):
        wide = abs(middle - edge) * (1 - opened)
        off = (paint.X - edge) * -side  # from the hinge toward the middle
        here = shape & (off >= 0) & (off < wide)
        paint.picture(here, FULL, (edge - side * off / (1 - opened), paint.Y), 1 - 0.45 * opened)
        if opened > 0:
            paint.fill(shape & (np.abs(off - wide) < 0.5), INK)


@lru_cache
def door(opened, up=0.0, look=0.0, closed=0.0):
    paint = Paint(DOOR_BOX)
    shape = paint.polygon(DOOR)
    if opened == 0:
        paint.picture(shape, FULL)
        return paint.frame()
    paint.fill(shape, DARK)
    behind = shape & (np.abs(paint.X - 146.7) < 11.8 * opened)
    leaves(paint, shape, 146.7, 134.8, 158.6, opened)
    if up:
        somebody(paint, 146.7, 204, up, look, closed, behind, ((40, 92, 60), (142, 218, 120)))
    return paint.frame()


@lru_cache
def shutters(opened, up=0.0, look=0.0, closed=0.0):
    paint = Paint(SHUTTERS_BOX)
    x, y, rx, ry = SHUTTERS
    shape = ellipse(paint.X, paint.Y, *SHUTTERS) < 0
    if opened == 0:
        paint.picture(shape, FULL)
        return paint.frame()
    leaves(paint, shape, x, x - rx, x + rx, opened)
    if up:
        somebody(paint, x, y, up, look, closed, shape & (np.abs(paint.X - x) < rx * opened), ((120, 40, 90), (250, 140, 190)))
    return paint.frame()


@lru_cache
def window(up, look=0.0, closed=0.0):
    """Eyes rise behind the glass; the cross of the window stays before them."""
    paint = Paint(WINDOW_BOX)
    shape = paint.polygon(WINDOW)
    paint.picture(shape, FULL)
    if up:
        glass = shape & (paint.rgb[..., 0] < 84)
        somebody(paint, 320, 213.4, up, look, closed, glass, ((140, 80, 20), (255, 190, 70)))
    return paint.frame()


def visit(view, still):
    """Somebody opens, looks around, blinks and hides again."""
    out = [view(o) for o in (0.12, 0.3, 0.5, 0.66, 0.76)] + [view(0.76, u) for u in (0.3, 0.7, 1.0)]
    out += [view(0.76, 1, 0)] * 3 + [view(0.76, 1, -0.9)] * 7 + [view(0.76, 1, 0, 0.8)] + [view(0.76, 1, 0.9)] * 7
    out += [view(0.76, 1, 0, 0.7), view(0.76, 1, 0)] + [view(0.76, 1, 0, 1)] * 6 + [view(0.76, 1)]
    out += [view(0.76, u) for u in (0.6, 0.2)] + [view(o) for o in (0.6, 0.35, 0.1)]
    return out + [still, view(0.08), still]


def window_react():
    out = [window(u) for u in (0.2, 0.5, 0.8, 1.05, 1.0)] + [window(1, 0)] * 3 + [window(1, 0.9)] * 6 + [window(1, 0, 0.8)]
    out += [window(1, -0.9)] * 6 + [window(1, 0, 0.6)] + [window(1, 0, 1)] * 7 + [window(1)]
    return out + [window(u) for u in (0.7, 0.3, 0)]


def window_idle():
    """Once in a while somebody peeps over the sill."""
    return [window(0)] * 60 + [window(0.25), window(0.45)] + [window(0.5, -0.8)] * 6 + [window(0.5, 0.8)] * 6 + [window(0.3)] + [window(0)] * 34


# -------------------------------------------------------------------- cart
def between(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def shell(paint, x, y, size, colors, turn, only):
    """A scallop among the goods."""
    c, s = math.cos(turn), math.sin(turn)
    u, v = (paint.X - x) * c + (paint.Y - y) * s, (paint.Y - y) * c - (paint.X - x) * s
    around = np.arctan2(u, size * 0.7 - v)
    distance = np.maximum(np.hypot(u, v) - size + 0.25 * np.cos(around * 13), v - size * 0.72)
    paint.solid(distance, colors, size * 0.8, 0.10 * np.sign(np.cos(around * 13)), only=only)


GOODS = (
    (456, 252, 6.6, ramp("#6a1f4a", "#b24476", "#ee86a4", "#ffc8cc"), -0.3),
    (491, 253, 6.8, ramp("#7a3a1a", "#cc7a2c", "#f8bc58", "#ffeaa8"), 0.35),
    (473, 251, 7.6, ramp("#1d3f78", "#3a7cba", "#7cc4e4", "#d2f4f8"), 0.05),
)


@lru_cache
def cart(angle, hops=(0, 0, 0), shake=0.0):
    paint = Paint(CART_BOX)
    if angle == 0:
        at = paint.X - shake, paint.Y
        paint.picture(Paint(CART_BOX).polygon([(x + shake, y) for x, y in LID]), FULL, at)
        return paint.frame()
    a, (left, right) = math.radians(angle), HINGE
    far = [(front[0] - back[0], front[1] - back[1]) for front, back in zip(FRONT, HINGE)]
    up = 27 * math.sin(a)
    ends = [(back[0] + f[0] * math.cos(a), back[1] + f[1] * math.cos(a) - up) for back, f in zip(HINGE, far)]
    under = angle > 22  # its lower side is seen
    quad = paint.polygon((left, right, ends[1], ends[0]))
    frame = paint.polygon(((left[0], left[1] - 1.4), (right[0] + 1.4, right[1] - 1), (ends[1][0] + 1.4, ends[1][1] - 0.6), (ends[1][0] + 1, ends[1][1] + 3.6), (ends[0][0] - 1, ends[0][1] + 3.6), (ends[0][0] - 1.4, ends[0][1] - 0.6)))
    # how far a sample is along the hinge (s) and from it (t)
    hx, hy = right[0] - left[0], right[1] - left[1]
    fx, fy = ends[0][0] - left[0], ends[0][1] - left[1]
    size = hx * fy - hy * fx or 1e-6
    dx, dy = paint.X - left[0], paint.Y - left[1]
    s, t = (dx * fy - dy * fx) / size, (hx * dy - hy * dx) / size

    def lid():
        paint.fill(frame, INK)
        inner = paint.polygon(((left[0], left[1] - 0.6), (right[0] + 0.6, right[1]), (ends[1][0] + 0.6, ends[1][1] + 2.8), (ends[0][0] - 0.6, ends[0][1] + 2.8)))
        paint.fill(inner, WOOD[3])
        boards = t * 5
        tone = np.array((1.0, 0.92, 1.06, 0.96, 1.03))[np.floor(boards).astype(int) % 5]
        paint.fill(quad, (WOOD[2] if under else WOOD[4]) * tone[..., None])
        paint.fill(quad & (np.abs(boards - np.round(boards)) < 0.09), WOOD[0] if under else WOOD[2])
        for place in (0.12, 0.55, 0.9) if under else (0.18, 0.66):
            band = quad & (np.abs(s - place) < 0.028)
            paint.fill(band, WOOD[3] if under else (120, 118, 128))

    opening = paint.polygon((left, right, FRONT[1], FRONT[0]))
    rim = paint.polygon(((left[0] - 2, left[1]), (right[0] + 2, right[1]), (right[0] + 2, right[1] + 3.4), (FRONT[1][0] + 1.4, FRONT[1][1] + 2.6), (FRONT[0][0] - 1.6, FRONT[0][1] + 2.6), (FRONT[0][0] - 1.6, FRONT[0][1] - 0.6)))
    if under:
        lid()
    paint.fill(rim, INK)
    paint.fill(rim & ~paint.polygon((left, right, FRONT[1], FRONT[0])) & (paint.Y > left[1] + 1), WOOD[3])
    paint.fill(opening, (30, 18, 22))
    # the goods show above the near edge of the box
    near = np.interp(paint.X, (FRONT[0][0], FRONT[1][0], right[0]), (FRONT[0][1], FRONT[1][1], right[1] + 1))
    above = paint.Y < near
    for (x, y, r, colors, turn), hop in zip(GOODS, hops):
        shell(paint, x, y + 4 - hop, r, colors, turn + hop * 0.05, above)
    if not under:
        lid()
    return paint.frame()


def cart_react():
    out = [cart(0, shake=s) for s in (1, -1, 1, -1, 0)]
    out += [cart(angle, (hop, hop, hop)) for angle, hop in ((10, 0), (30, 2), (52, 6), (70, 10), (78, 13))]
    for i in range(22):
        hops = tuple(round(max(0.0, 13 * math.sin(math.pi * min(1, max(0, (i + 6 - k * 3) % 11 / 8)))), 1) if i < 19 else 0 for k in range(3))
        out.append(cart((74, 72, 73, 74)[i % 4], hops))
    out += [cart(angle) for angle in (66, 48, 26, 8)] + [cart(0), cart(7), cart(0, shake=0.6), cart(0)]
    return out


# ------------------------------------------------------------------- snail
SLUG = ramp("#5a2430", "#a04a3c", "#de8a58", "#ffc48a", "#ffe8c0")


@lru_cache
def snail(out=1.0, look=0.0, closed=0.0, sway=0.0, rock=0.0):
    paint = Paint(SNAIL_BOX)
    X, Y = paint.X, paint.Y
    foot = 232.0
    if out > 0.02:
        paint.solid(limb(X, Y, [(240 - 4 * out, foot - 1), (246, foot - 1.9), (255 + 2 * out, foot - 1.9)], [0.7, 2.0, 2.2]), SLUG, 2)
        hx, hy = 255 + 4.4 * out, foot - 3.8 - 1.2 * out
        for side in (-1, 1):
            ex, ey = hx + side * 2.0 + 0.8 * out + sway * 0.8, hy - 6.4 * out + side * 0.5
            paint.solid(limb(X, Y, [(hx + side, hy), (ex, ey)], [0.9, 0.7]), SLUG[1:], 1)
            eye(paint, ex, ey, 1.7, 1.9, look, 0, closed, ((40, 60, 110), (120, 170, 230)), SLUG[2], np.ones(X.shape, bool))
        paint.solid(ellipse(X, Y, hx, hy + 1, 3.0, 2.9), SLUG, 3)
        paint.fill((np.abs(np.hypot(X - hx - 0.8, Y - hy - 0.6) - 1.5) < 0.35) & (Y > hy + 1.4), INK)
    c, s = math.cos(math.radians(rock)), math.sin(math.radians(rock))
    at = 247.6 + (X - 247.6) * c + (Y - foot) * s, foot + (Y - foot) * c - (X - 247.6) * s
    whole = Paint((0, 0, W, H)).polygon(SNAIL)
    rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((at[1], H), (at[0], W)))
    paint.picture(whole[rows, columns], FULL, at)
    return paint.frame()


def snail_idle():
    out = []
    for i in range(72):
        t = i / 72 * math.tau
        out.append(snail(out=round(0.94 + 0.06 * math.cos(t * 2), 2), look=-0.9 if 20 <= i < 36 else 0.7 if 46 <= i < 60 else 0, closed=0.7 if i in (19, 45, 66) else 0, sway=round(math.sin(t * 2), 1)))
    return out


def snail_react():
    out = [snail(o, closed=0.6) for o in (0.7, 0.35, 0.1)] + [snail(0, rock=r) for r in (0, 7, -6, 4, -3, 0)] + [snail(0)] * 10
    out += [snail(o) for o in (0.12, 0.25, 0.3)] + [snail(0.3, look=0.9)] * 4 + [snail(0.3, look=-0.9)] * 5 + [snail(0.3, closed=0.7)]
    return out + [snail(o) for o in (0.5, 0.75, 1.0)]


# ------------------------------------------------------------ light at home
def home_light():
    """The light in the door and the window of the hero's home breathes a little."""
    paint = Paint(GLOW_BOX)
    x, y, w, h = GLOW_BOX
    part = FULL[y * 4 : (y + h) * 4, x * 4 : (x + w) * 4]
    bright = (part[..., 0] > 205) & (part[..., 0] > part[..., 2] + 92)
    door_, window_ = paint.X < 590, (paint.X > 616) & (paint.Y < 216)
    bright &= door_ | window_
    out = []
    for i in range(32):
        t = i / 32 * math.tau
        paint = Paint(GLOW_BOX)
        paint.picture(bright, FULL)
        for place, late in ((door_, 0.0), (window_, 1.7)):
            level = round(3 * (0.5 + 0.3 * math.sin(t + late) + 0.2 * math.sin(3 * t + late))) / 3
            paint.rgb[place] = np.clip(paint.rgb[place] * (1 + 0.10 * level) + (0, 12 * level, 0), 0, 255)
        out.append(paint.frame())
    return out


ANIMATED = {
    "clock": lambda: {"idle": (clock_idle(), FPS, True), "react": (clock_react(), FPS, False)},
    "notice": lambda: {"idle": (notice_idle(), FPS, True), "react": (notice_react(), FPS, False)},
    "bench": lambda: {"idle": (bench_idle(), FPS, True), "react": (bench_react(), FPS, False)},
    "door": lambda: {"idle": ([door(0)], FPS, True), "react": (visit(door, door(0)), FPS, False)},
    "shutters": lambda: {"idle": ([shutters(0)], FPS, True), "react": (visit(shutters, shutters(0)), FPS, False)},
    "window": lambda: {"idle": (window_idle(), FPS, True), "react": (window_react(), FPS, False)},
    "cart": lambda: {"idle": ([cart(0)], FPS, True), "react": (cart_react(), FPS, False)},
    "snail": lambda: {"idle": (snail_idle(), FPS, True), "react": (snail_react(), FPS, False)},
    "home_light": lambda: {"idle": (home_light(), 8, True)},
}
FOLDERS = {
    f"{SQUARE}/background": {"square": background, "front": front},
    f"{SQUARE}/lamp": {"lamp_unlit": lambda: lamp(False), "lamp_lit": lambda: lamp(True)},
}


if __name__ == "__main__":
    wanted = sys.argv[1:]
    still = [name for parts in FOLDERS.values() for name in parts]
    unknown = set(wanted) - set(still) - set(ANIMATED)
    if unknown:
        raise SystemExit(f"Unknown parts: {', '.join(sorted(unknown))}")
    if not wanted or set(wanted) & set(still):
        save_parts(FOLDERS, [name for name in wanted if name in still])
    for name, animations in ANIMATED.items():
        if not wanted or name in wanted:
            save_animations(f"{SQUARE}/{name}", name, animations())
