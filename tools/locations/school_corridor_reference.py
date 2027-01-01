"""Cuts the school corridor out of the user's picture and draws what moves in it.

python tools/locations/school_corridor_reference.py [part ...]

`reference/school_corridor.png` is that picture on our grid, `school_corridor_full.webp` the same four times finer,
see `animation.py`. The bell hangs smaller than in the picture and has no clapper, as the user asked;
`bell_ringing` is the same bell once the hero has put the clapper back.
Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from animation import INK, Paint, curl, ease, ellipse, eye, limb, save_animations
from canvas import ramp, save_parts
from reef_reference import calm, flood, grow

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "school_corridor.png").convert("RGB"))
FULL = np.array(Image.open(REFERENCE / "school_corridor_full.webp").convert("RGB")).astype(float)
H, W = PICTURE.shape[:2]
FINE = FULL.shape[0] // H
ROWS, COLUMNS = np.mgrid[:H, :W]
FINE_Y, FINE_X = ((v + 0.5) / FINE for v in np.mgrid[: H * FINE, : W * FINE])
CORRIDOR = "locations/school_corridor"
FPS = 12

# ---- the bell
BELL_BOX = 184, 62, 98, 60
BELL = (
    (230.2, 80.5), (230.2, 75.5), (233, 74), (235, 74.8), (236, 72), (238, 72.5), (238, 75.5), (240, 76.5), (241.3, 79), (241.3, 81.5),
    (243, 83.5), (248, 86.8), (251, 90.5), (252.3, 97), (254.5, 101), (256.5, 104.5), (259.5, 107.5), (261.3, 110.5), (261.8, 113),
    (261.6, 115.2), (258, 118.5), (252, 121.5), (247, 123), (241.5, 124.4), (232, 124.2), (225, 123.3), (219, 121.5), (215.5, 118.5),
    (214.3, 117), (214.3, 114), (216.5, 110.5), (219.5, 106), (220.3, 102), (220.8, 94), (222, 91), (225, 87.5), (228, 85.5), (227.6, 82), (229, 81),
)  # fmt: skip
UNDERSIDE = ((215.5, 96), (218.5, 91), (221, 85.5), (224, 81.5), (227, 78), (230, 76), (232, 74.8), (236, 73.8), (240, 75.6))
BRACKET = (
    (202.5, 65.5), (204, 65), (214, 65), (215.3, 67.5), (225.5, 67.5), (226, 66), (230, 65), (233.5, 64), (247, 64), (250, 65), (251.8, 67),
    (252, 73), (250.5, 75.5), (248.5, 76.2), *reversed(UNDERSIDE), (215.5, 100.5), (214, 103.8), (203, 104), (203, 76), (202.3, 75.5),
)  # fmt: skip
BEHIND_BELL = ((199, 62), (254, 61), (255, 78), (258, 98), (264, 108), (264, 118), (252, 126), (218, 126), (212, 120), (206, 110), (199, 106))
HOOK = 236.8, 73.0  # in the picture
HANGS = 233.0, 74.0  # in the game
SMALLER = 0.76
MOUTH = (
    (218.3, 116.4), (219.5, 114), (223, 111.6), (230, 110.3), (237, 109.9), (245, 109.2), (253, 108.9), (257.5, 110), (258.6, 113),
    (257, 116), (250, 119.5), (243, 122.2), (234, 122.8), (225, 121.3), (219.5, 119),
)  # fmt: skip
CLAPPER_PIN = 237.7, 94.0  # deep inside the bell
CLAPPER_ROD, CLAPPER_BALL = (235.4, 240.0), (238.0, 117.7, 4.1, 4.1)
MAX_LEAN = 24.0  # there the clapper hits the wall
SHADOW = 0.88, 0.83, 0.87  # what a shadow leaves of the color of the wall

# ---- the coat rack
RED_SCARF = (
    (107, 149), (114, 149), (116, 150.5), (117.3, 161), (118.6, 168), (118.6, 180), (116.7, 182), (116.5, 188), (116.7, 195), (103, 195),
    (103, 189), (103.5, 183), (102, 182), (101, 179.5), (101, 166), (102.5, 160), (103, 153), (104.5, 150),
)  # fmt: skip
YELLOW_SCARF = (
    (127, 149), (137, 149), (138.7, 153), (139.5, 157), (139.9, 165), (140.3, 183), (139, 186), (138.6, 203), (125.2, 203.2), (125.5, 191),
    (123.2, 190.5), (123.2, 181), (122.5, 176), (123, 167), (124, 158), (125, 151),
)  # fmt: skip
BLUE_BAG = (
    ((144.5, 162), (150, 160.5), (157, 161), (161, 164), (162.3, 171), (162.8, 179), (161, 182), (156, 185), (147, 185), (142.5, 181.5), (140.7, 176), (140.5, 171), (141, 166.5)),
    ((147.3, 148.5), (150, 149.8), (148.5, 155), (147.8, 162), (144.8, 162), (145.3, 156)),
    ((154, 149), (156.3, 150), (158.3, 157), (158.6, 162.5), (155.8, 162.5), (155, 155)),
)  # fmt: skip
GREEN_BAG = (
    ((165, 162.5), (170, 160.5), (177, 161), (181, 164.5), (183, 170), (184.8, 171), (184.5, 180), (181, 183), (177, 185), (168.5, 185), (164.5, 181.5), (162.9, 177), (162.6, 165)),
    ((167.5, 148.5), (170, 149.8), (168.8, 155), (168, 162), (165, 162.5), (165.6, 156)),
    ((174, 149), (176, 150), (178.2, 157), (179, 162.5), (176, 162.5), (175, 155)),
)  # fmt: skip
PEGS = (110.4, 146.4), (131.6, 146.4), (151.4, 146.4), (171.6, 146.4)
SCARVES_BOX = 90, 140, 64, 70
BAGS_BOX = 128, 140, 70, 54

# ---- the lockers: how far right each stands, its color, the box of its animation
LOCKERS = {
    "locker_eyes": (199.5, ramp("#12383e", "#1f6a72", "#3fa3a6", "#66c4c0"), (186, 180, 48, 70)),
    "locker_bubbles": (230.0, ramp("#46201c", "#8a4234", "#d87e5c", "#ee9a76"), (208, 138, 64, 112)),
    "locker_tentacle": (259.8, ramp("#2a1c4c", "#54398c", "#9a72cc", "#b892e0"), (236, 176, 74, 74)),
    "locker_sock": (290.0, ramp("#1c3c30", "#3a7058", "#7cb890", "#9ccc9e"), (276, 150, 58, 100)),
    "locker_stuck": (334.7, ramp("#50300c", "#94601c", "#e0a040", "#f6bc58"), (326, 184, 48, 66)),
}
DOOR = (4.2, 240.2), (4.2, 206), (6, 202.4), (9, 199.4), (12.5, 197.8), (20, 197.8), (23.5, 199.8), (26, 202.8), (26.9, 206), (26.9, 240.2)
HINGE, DOOR_WIDE = 4.4, 22.5
ALGAE = (347.5, 194.5), (361.5, 194.5), (361.5, 211), (354.8, 211), (354.8, 216.6), (349.5, 216.6)

# ---- the drawings on the board: the place of each in the picture
SUN, OCTOPUS, CRAB, BOAT = (236, 146, 22, 23), (264, 147, 22, 21), (296, 148, 22, 20), (328, 147, 20, 23)

# ---- the trophies
GLASS_BOX = 380, 152, 68, 74
CUPS = (
    ((382, 162), (386, 161), (387, 160.5), (400, 160.5), (401, 162), (404, 161.5), (404.8, 165), (402.5, 171), (399.5, 174), (396, 175.5),
     (395, 178), (395.5, 181), (399, 185), (400.7, 186), (401, 191), (402, 194), (384.7, 194), (386, 191), (386, 185), (391.5, 181),
     (391.7, 177), (387, 174.5), (385, 173.5), (382, 167)),
    ((405.5, 168.5), (408, 168), (409, 167.5), (421, 167.5), (422, 168), (424.7, 168.5), (424.8, 173), (421, 178.5), (417, 181.5), (417.5, 184),
     (419, 187.5), (421, 189), (421, 191.5), (422.5, 194), (408.3, 194), (409.6, 191.5), (409.8, 189), (412, 187.5), (413.3, 183), (412.5, 181),
     (409, 178.5), (405.7, 173)),
    ((426.3, 173), (429, 172), (439.5, 172), (442.5, 173), (442.8, 176), (440, 180.5), (436.5, 183), (437, 186), (440, 189), (440.5, 192),
     (441, 194), (428.3, 194), (429.5, 189), (432, 186.5), (432.5, 183.5), (429.5, 181), (427, 177)),
)  # fmt: skip
CUP_MIDDLES = 393.2, 415.2, 434.6
RING = 414.8, 212.6, 9.2

# ---- the things on the floor
BALL_BOX = 112, 196, 42, 66
BALL = 132.7, 251.4, 8.0
CRAYONS_BOX = 142, 226, 92, 42
BLUE_CRAYON = (147.4, 258), (156, 255.4), (158.6, 256.6), (158.6, 258.4), (150, 261.2), (147.4, 260.4)
RED_CRAYON = (157.8, 261), (169.4, 257), (171.8, 258), (171.6, 260), (163, 263.4), (158.4, 263.2)
SHEET = 210.0, 258.8


# ------------------------------------------------------------------ tools
@lru_cache
def cut(points):
    return Paint((0, 0, W, H)).polygon(points)


def coarse(mask, share=0.2):
    return mask.reshape(H, FINE, W, FINE).mean(axis=(1, 3)) > share


def box(left, top, right, bottom):
    return (COLUMNS >= left) & (COLUMNS < right) & (ROWS >= top) & (ROWS < bottom)


def looked_up(mask, at):
    rows, columns = (np.clip((v * FINE).astype(int), 0, n * FINE - 1) for v, n in ((at[1], H), (at[0], W)))
    return mask[rows, columns]


def turned(X, Y, pin, angle, lag=0.0):
    """Where each sample was before the thing swung by `angle` degrees; farther parts follow late by `lag` degrees a pixel."""
    dx, dy = X - pin[0], Y - pin[1]
    a = np.radians(angle - lag * np.hypot(dx, dy))
    return pin[0] + dx * np.cos(a) + dy * np.sin(a), pin[1] + dy * np.cos(a) - dx * np.sin(a)


def sideways(picture, hole, reach=6):
    """Fills every row of a hole with what is beside it, from both sides to the middle."""
    out = picture.copy()
    for y in np.flatnonzero(hole.any(axis=1)):
        columns = np.flatnonzero(hole[y])
        for run in np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1):
            left, right = run[0], run[-1]
            for x in run:
                near_left = x < (left + right) / 2
                off = (x - left if near_left else right - x) % (2 * reach)
                off = off if off < reach else 2 * reach - 1 - off
                out[y, x] = picture[y, left - 1 - off if near_left else right + 1 + off]
    return out


def melted(picture, hole):
    """Fills a large hole with a smooth change between the colors around it, then in the shades the wall has."""
    rows, columns = np.nonzero(hole)
    part = np.s_[rows.min() - 6 : rows.max() + 7, columns.min() - 6 : columns.max() + 7]
    piece, inside = picture[part].astype(float), hole[part]
    around = piece[~inside]
    piece[inside] = around.mean(axis=0)
    for _ in range(4000):
        near = sum(np.roll(piece, step, axis) for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4
        piece[inside] = near[inside]
    piece[inside] = around[np.abs(piece[inside][:, None] - around[None]).sum(axis=2).argmin(axis=1)]
    out = picture.copy()
    out[part] = piece
    return out


def fade(i, count):
    return max(0.0, 1 - i / count) ** 1.5


# ---------------------------------------------------------------- pictures
@lru_cache
def without_clapper():
    """The bell of the picture; where the clapper was, every row goes on from what is beside it."""
    out = FULL.copy()
    left, right = round(232.4 * FINE), round(243.4 * FINE)
    share = np.linspace(0, 1, right - left)[:, None]
    for y in range(round(109.4 * FINE), round(122 * FINE)):
        out[y, left:right] = out[y, left - 5 : left].mean(axis=0) * (1 - share) + out[y, right : right + 5].mean(axis=0) * share
    return out


def drawing_mask(place):
    """What is drawn on the sheet, told from the paper by its color."""
    x, y, w, h = place
    r, g, b = (FULL[..., i] for i in range(3))
    colored = {SUN: r - b > 96, OCTOPUS: b > r - 12, CRAB: r - g > 62, BOAT: (b > r - 6) & (r < 226) | (FULL.sum(axis=2) < 545)}[place]
    mask = colored & (FINE_X > x) & (FINE_X < x + w) & (FINE_Y > y) & (FINE_Y < y + h)
    return ~grow(~grow(mask))


drawing_mask = lru_cache(drawing_mask)


@lru_cache
def cup_mask(i):
    """A cup without the glass that is seen through its handles."""
    bright = FULL.max(axis=2)
    glass = (bright < 135) & (bright - FULL.min(axis=2) < 46) & (FINE_Y < 183)
    return cut(CUPS[i]) & ~glass


@lru_cache
def algae_mask():
    return cut(ALGAE) & (FULL[..., 1] > FULL[..., 0] - 14)


def bracket(paint):
    """The bracket, smaller, without the ring of the bell in front of it."""
    at = HOOK[0] + (paint.X - HANGS[0]) / SMALLER, HOOK[1] + (paint.Y - HANGS[1]) / SMALLER
    mask = looked_up(cut(BRACKET), at)
    paint.picture(mask, FULL, at)
    paint.fill(mask & (at[0] > 231) & (at[0] < 240.4) & (at[1] > 71.4), (92, 52, 44))
    paint.fill(limb(*at, UNDERSIDE, [0.8] * len(UNDERSIDE)) < 0, INK)
    return mask


def hanging_bell(paint, angle, lean=None):
    """`lean` is the angle of the clapper to the bell; without it there is no clapper."""
    X, Y = turned(paint.X, paint.Y, HANGS, angle)
    at = HOOK[0] + (X - HANGS[0]) / SMALLER, HOOK[1] + (Y - HANGS[1]) / SMALLER
    mask = looked_up(cut(BELL), at)
    paint.picture(mask, without_clapper(), at)
    if lean is not None:
        clapper(paint, at, lean)
    return mask


def clapper(paint, at, lean):
    """The clapper of the picture; its rod goes on above the rim, where the picture hides it."""
    x, y = turned(*at, CLAPPER_PIN, lean)
    left, right = CLAPPER_ROD
    rod = (x > left) & (x < right) & (y > CLAPPER_PIN[1]) & (y < CLAPPER_BALL[1])
    ball = ellipse(x, y, *CLAPPER_BALL) < 0
    paint.picture((rod | ball) & looked_up(cut(MOUTH), at), FULL, (x, np.maximum(y, 111.4)))


@lru_cache
def background_now():
    out = melted(PICTURE, coarse(cut(BEHIND_BELL)))
    paint = Paint((0, 0, W, H))
    shadow = np.roll(coarse(bracket(paint), 0.5), (3, -3), (0, 1))
    out[shadow] = out[shadow] * SHADOW
    paint = Paint((0, 0, W, H))
    bracket(paint)
    frame = paint.frame()
    out = np.where(frame[..., 3:] > 0, frame[..., :3], out)
    # the coat rack goes on behind what hangs on it, below it the wall
    things = [cut(RED_SCARF), cut(YELLOW_SCARF), *map(cut, BLUE_BAG), *map(cut, GREEN_BAG)]
    hung = grow(coarse(np.logical_or.reduce(things)))
    pegs = np.logical_or.reduce([np.hypot(COLUMNS + 0.5 - x, ROWS + 0.5 - y) < 4.1 for x, y in PEGS])
    out = sideways(out, hung & (ROWS < 156) & ~pegs, 4)
    hung = grow(hung) & (ROWS >= 156)
    out = calm(out, hung, ~hung & (out.min(axis=2) > 90) & (ROWS >= 158))
    for place in (SUN, OCTOPUS, CRAB, BOAT):
        x, y, w, h = place
        drawn = grow(coarse(drawing_mask(place), 0.05))
        out = calm(out, drawn, box(x - 1, y - 1, x + w + 1, y + h + 1) & ~drawn & (out.min(axis=2) > 130))
    cups = grow(coarse(cup_mask(0) | cup_mask(1) | cup_mask(2))) & (ROWS < 194)
    out = calm(out, cups, box(383, 157, 445, 194) & ~cups & (out.max(axis=2) < 125))
    algae = grow(coarse(algae_mask(), 0.1))
    out = calm(out, algae, ~algae & (out[..., 0] > 190))
    ball = np.hypot(COLUMNS + 0.5 - BALL[0], ROWS + 0.5 - BALL[1]) < BALL[2] + 1.7
    out[ball] = out[ROWS[ball], COLUMNS[ball] - 19] * 0.94  # the stones beside it
    leg = ball & (ROWS < 247)
    out = calm(out, leg, ~ball & (ROWS > 243) & (out.min(axis=2) > 90))
    red = grow(coarse(cut(RED_CRAYON)))
    return calm(out, red, ~red & (ROWS > 253) & (out.min(axis=2) > 90) & ~coarse(cut(BLUE_CRAYON)))


@lru_cache
def healed():
    """The background for the fine drawings."""
    return np.kron(background_now(), np.ones((FINE, FINE, 1))).astype(float)


def layer(image):
    return Image.fromarray(np.pad(image, ((8, 8), (16, 16), (0, 0)), "edge"))


def background():
    return layer(background_now())


def front():
    """The whole corridor; only the water behind the windows and the door is left out, fish swim there."""
    picture = background_now()
    r, g, b = (picture[..., i].astype(int) for i in range(3))
    water = (b > r + 50) & (b > 120) & (g > 80)
    water &= box(112, 52, 182, 122) | box(336, 52, 404, 122) | box(8, 100, 60, 152)
    start = np.zeros((H, W), bool)
    for x, y in ((135, 76), (157, 76), (135, 98), (157, 98), (358, 76), (380, 76), (358, 98), (380, 98), (35, 122), (22, 134), (48, 130)):
        start[y - 2 : y + 3, x - 2 : x + 3] = True
    for _ in range(3):  # single light or dark pixels in the water
        water |= sum(np.roll(water, s, a).astype(int) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) >= 3
    return layer(np.dstack([picture, ~flood(start & water, water) * np.uint8(255)]))


# -------------------------------------------------------------------- bell
def bell_frame(angle, lean=None):
    paint = Paint(BELL_BOX)
    in_front = bracket(Paint(BELL_BOX))
    shadow = Paint(BELL_BOX)
    shadow.X, shadow.Y = paint.X + 3, paint.Y - 3
    paint.picture(hanging_bell(shadow, angle) & ~in_front, healed(), tint=np.array(SHADOW))
    hanging_bell(paint, angle, lean)
    return paint.frame()


def bell_idle():
    return [bell_frame(round(1.8 * math.sin(i / 48 * math.tau), 2)) for i in range(48)]


def bell_react():
    return [bell_frame(round(40 * fade(i, 54) * math.sin(i * 0.56), 1)) for i in range(55)]


def ringing_idle():
    return [bell_frame(round(1.8 * math.sin(a), 2), round(3 * math.sin(a - 0.9), 1)) for a in (i / 48 * math.tau for i in range(48))]


def ringing_react():
    """The clapper is late and hits the wall whenever the bell turns back; the sound "school_bell" has the same beats."""
    out = []
    for i in range(41):
        swing, lean = 30 * fade(i, 40) * math.sin(i * 0.56), 1.7 * MAX_LEAN * fade(i, 40) ** 0.5 * math.sin(i * 0.56 - 0.9)
        out.append(bell_frame(round(swing, 1), round(max(-MAX_LEAN, min(MAX_LEAN, lean * min(1, i / 2))), 1)))
    return out


# --------------------------------------------------------------- coat rack
def scarf(paint, points, peg, lift, phase):
    top, bottom = 150.0, 200.0
    down = np.clip((paint.Y - top) / (bottom - top), 0, 1.4)
    shift = lift * down**1.2 * (5.5 * np.cos(phase * 0.5) + 4.0 * np.sin(phase - down * 3.6))
    short = 1 - 0.12 * abs(lift) * down
    at = paint.X - shift, np.where(paint.Y > top, top + (paint.Y - top) / short, paint.Y)
    inside = looked_up(cut(points), at)
    paint.picture(inside, FULL, at)
    paint.rgb[inside] *= (1 - 0.12 * lift * np.cos(phase - down * 3.6) * down)[inside][:, None]
    peg_over(paint, peg)


def peg_over(paint, peg):
    paint.picture(np.hypot(paint.X - peg[0], paint.Y - peg[1]) < 3.7, FULL)


def scarves_frame(lift, phase):
    paint = Paint(SCARVES_BOX)
    scarf(paint, RED_SCARF, PEGS[0], lift, phase)
    scarf(paint, YELLOW_SCARF, PEGS[1], lift, phase - 0.9)
    return paint.frame()


def scarves_idle():
    return [scarves_frame(0.17, i / 60 * 2 * math.tau) for i in range(60)]


def scarves_react():
    """A strong current lifts them; at the end they are back where the idle loop starts."""
    count = 48
    return [scarves_frame(round(0.17 + 1.3 * math.sin(math.pi * min(1, i / count)) ** 1.5, 3), i / count * 3 * 2 * math.tau) for i in range(count + 1)]


def bag(paint, parts, peg, angle):
    at = turned(paint.X, paint.Y, peg, angle)
    paint.picture(np.logical_or.reduce([looked_up(cut(part), at) for part in parts]), FULL, at)
    peg_over(paint, peg)


def bags_frame(blue, green):
    paint = Paint(BAGS_BOX)
    bag(paint, BLUE_BAG, PEGS[2], blue)
    bag(paint, GREEN_BAG, PEGS[3], green)
    return paint.frame()


def bags_react():
    """The green one swings out and knocks at the blue one, which passes the knock back."""
    out = []
    for i in range(56):
        swing = math.sin(i * 0.42)
        power = 34 * fade(i, 52)
        out.append(bags_frame(round(max(0, -swing) * power, 1), round(-max(0, swing) * power, 1)))
    return out + [bags_frame(0, 0)]


# ----------------------------------------------------------------- lockers
def door_points(left):
    return tuple((left + x, y) for x, y in DOOR)


def locker_frame(name, angle, inside=None, over=None, shake=0.0):
    """The locker with its door turned by `angle` degrees. `inside` draws behind the frame, `over` in front of everything."""
    left, colors, place = LOCKERS[name]
    paint = Paint(place)
    X, Y = paint.X, paint.Y
    opening = paint.polygon(door_points(left))
    door = cut(door_points(left))
    if angle > 0.5:
        paint.fill(opening, colors[0] * 0.55)
        back = paint.polygon([(left + 8, 235), (left + 8, 204), (left + 12, 200), (left + 20, 200), (left + 24, 204), (left + 24, 235)])
        paint.fill(opening & back, colors[0] * 0.8)
        paint.fill(opening & (Y > 235), colors[1] * 0.8)
        paint.fill(opening & (np.abs(Y - 235) < 0.4), INK)
        if inside:
            inside(paint, opening)
        paint.fill(opening & ~looked_up(~grow(grow(grow(~door))), (X, Y)), INK)
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    far, middle = 210.0, 186.0  # the eye: how far away and how high
    dx = X - left - HINGE - shake
    across = dx * far / np.where(np.abs(far * c + dx * s) < 1e-3, 1e-3, far * c + dx * s)
    near = far / np.maximum(far - across * s, 1)
    at = left + HINGE + across, middle + (Y - middle) / near
    shown = (across >= 0) & (across <= DOOR_WIDE) & (dx * c >= -0.01) & looked_up(door, at)
    if angle < 88:
        paint.picture(shown, FULL if name != "locker_stuck" else healed(), at, 1 - 0.28 * s * (angle > 0.5))
    else:  # seen from inside
        paint.fill(shown, colors[1] * 0.9 + colors[2] * 0.1)
        paint.fill(shown & (across % 7.5 < 1.0), colors[0])
        paint.fill(shown & ((np.abs(at[1] - 208) < 1.4) | (np.abs(at[1] - 231) < 1.4)), colors[2])
    if angle > 0.5:
        paint.fill(shown & ~looked_up(~grow(grow(~door)), at), INK)
        paint.fill(shown & ((across > DOOR_WIDE - 1.0 / max(abs(c), 0.18)) | (across < 0.8)), INK)
    if over:
        over(paint)
    return paint


OPEN = 113.0
OPENING = (6, 22, 48, 80, 104, 118, 110)


def closing(name, inside=None):
    return [locker_frame(name, a, inside).frame() for a in (100, 78, 50, 22, 0, 6, 0)]


def eyes_react():
    """Two eyes in the dark look around, get shy and the door closes."""
    name = "locker_eyes"
    left = LOCKERS[name][0]
    iris, body = ramp("#5a2c10", "#f0a43c", "#ffd278"), ramp("#0c2026", "#173a42", "#235058", "#2f666c")

    def who(rise, look, up, closed):
        def draw(paint, only):
            y = 219 + 32 * (1 - rise)
            paint.solid(ellipse(paint.X, paint.Y, left + 15.6, y + 9, 9.6, 15), body, 9, only=only)
            for side in (-1, 1):
                eye(paint, left + 15.6 + side * 4.5, y, 4.2, 4.8, look, up, closed, iris, body[1], only)

        return draw

    # rise, look to the side, look up, lids
    keys = [(0, 0, 0, 0.5)] * 5 + [(ease(i / 6), 0, 0, 0.4) for i in range(1, 7)] + [(1, 0, 0, c) for c in (0.5, 0.8, 0.5, 0, 0, 0, 0)]
    keys += [(1, -k, 0, 0) for k in (0.4, 0.8, 1, 1, 1, 1, 1, 1)] + [(1, k, 0, 0) for k in (-0.4, 0.3, 0.8, 1, 1, 1, 1, 1, 1)]
    keys += [(1, k, 0, c) for k, c in ((0.6, 0.5), (0.2, 0.8), (0, 0.4), (0, 0), (0, 0), (0, 0), (0, 0.5), (0, 0.8), (0, 0.4))] + [(1, 0, 0, 0.9)] * 9
    keys += [(1 - ease(i / 5), 0, 0, 0.3) for i in range(1, 6)]
    out = [locker_frame(name, a, who(0, 0, 0, 0.5)).frame() for a in OPENING]
    return [locker_frame(name, 0).frame()] + out + [locker_frame(name, OPEN, who(*key)).frame() for key in keys] + closing(name, who(0, 0, 0, 0.5))


BUBBLE = ramp("#3f7fae", "#8fd4ee", "#d8f6ff", "#ffffff")


def bubbles_react():
    """A crowd of bubbles was waiting behind the door."""
    name = "locker_bubbles"
    left = LOCKERS[name][0]
    seeds = np.random.default_rng(12).uniform(0, 1, (26, 4))

    def crowd(t):
        def draw(paint, only):
            for i, (a, b, c, d) in enumerate(seeds):
                age = t - 1 - i * 1.05
                size = 1.6 + 3.0 * d
                if age < 0:
                    x, y, seen = left + 9 + 13 * a, 208 + 23 * b, only
                else:
                    x = left + 9 + 13 * a + 3.4 * math.sin(age * 0.42 + b * 6) * min(1, age / 6) + (a - 0.5) * age * 0.55
                    y, seen = 208 + 23 * b - age * (2.0 + 1.1 * c), None
                    if y < 150 + 22 * c:
                        continue
                ring = np.abs(np.hypot(paint.X - x, paint.Y - y) - size + 0.6)
                seen = np.ones(ring.shape, bool) if seen is None else seen
                paint.fill((ring < 0.62) & seen, BUBBLE[1])
                paint.fill((ring < 0.62) & (paint.X + paint.Y > x + y + size * 0.5) & seen, BUBBLE[0])
                paint.fill((np.hypot(paint.X - x + size * 0.36, paint.Y - y + size * 0.36) < size * 0.24) & seen, BUBBLE[3])

        return draw

    out = [locker_frame(name, 0).frame()]
    for i in range(64):
        angle = OPENING[i] if i < len(OPENING) else OPEN
        if i >= 57:
            angle = (100, 78, 50, 22, 0, 6, 0)[i - 57]
        paint = locker_frame(name, angle, crowd(-100) if i < 1 else None)
        crowd(i)(paint, paint.polygon(door_points(left)) & (angle > 60))
        out.append(paint.frame())
    return out


ARM = ramp("#5c1a2c", "#a83a48", "#e0685c", "#f89a78", "#ffc8a0")


def tentacle_react():
    """An arm looks out, waves and pulls the door shut."""
    name = "locker_tentacle"
    left = LOCKERS[name][0]

    def arm(length, angle, bends):
        def draw(paint):
            only = (paint.Y < 238) & ((paint.X > left + 5) | (paint.Y < 236))
            points, radii = curl(left + 17, 240, angle, length, bends, 4.6, 1.5, 22)
            paint.solid(limb(paint.X, paint.Y, points, radii), ARM, 4, only=only)
            for i in range(3, len(points) - 2, 3):  # suckers on the inner side
                (x, y), (nx, ny), r = points[i], points[i + 1], radii[i]
                far = math.hypot(nx - x, ny - y)
                side = 1 if bends[-1] > 0 else -1
                x, y = x + (ny - y) / far * r * 0.45 * side, y - (nx - x) / far * r * 0.45 * side
                paint.fill((np.hypot(paint.X - x, paint.Y - y) < r * 0.34) & only, ARM[4])

        return draw if length > 1 else None

    out = [locker_frame(name, 0).frame()] + [locker_frame(name, a).frame() for a in (*OPENING, OPEN, OPEN, OPEN, OPEN)]
    for i in range(1, 9):  # out
        t = ease(i / 8)
        out.append(locker_frame(name, OPEN, over=arm(48 * t, 96, (0, -40, 150 * t))).frame())
    for i in range(34):  # waves
        w = math.sin(i / 34 * 4 * math.tau)
        out.append(locker_frame(name, OPEN, over=arm(48, 96 - 9 * w, (-26 * w, -40 - 70 * w, 150 - 80 * w))).frame())
    for i in range(1, 8):  # reaches for the door
        t = ease(i / 7)
        out.append(locker_frame(name, OPEN, over=arm(48 - 6 * t, 96 + 16 * t, (0, -40 + 100 * t, 150 - 90 * t))).frame())
    for i, a in enumerate((104, 86, 62, 36, 16)):
        out.append(locker_frame(name, a, over=arm(42 - 8 * i, 112 - 4 * i, (0, 60, 60))).frame())
    return out + [locker_frame(name, a).frame() for a in (0, 6, 0)]


SOCK = ramp("#4c2c3c", "#8c5468", "#c08c98", "#e4bcbc")
SMELL = ramp("#6f9c3a", "#93c04a", "#d0e88a")


def sock_react():
    """Somebody forgot a sock. It smells."""
    name = "locker_sock"
    left = LOCKERS[name][0]

    def draw_sock(angle):
        def draw(paint, only):
            pin = left + 16.5, 203
            X, Y = turned(paint.X, paint.Y, pin, angle)
            shape = np.minimum(limb(X, Y, [(left + 16.5, 207), (left + 16.5, 222)], [4.0, 3.8]), limb(X, Y, [(left + 16.5, 222), (left + 10.8, 226.5)], [4.0, 3.4]))
            paint.fill((limb(X, Y, [(left + 16.5, 200), (left + 16.5, 205)], [0.7, 0.7]) < 0) & only, SOCK[3])
            inside = paint.solid(shape, SOCK, 5, only=only)
            paint.fill(inside & ((np.abs(Y - 211) < 1.0) | (np.abs(Y - 216) < 1.0)), (108, 150, 74))
            paint.fill(inside & (np.hypot(X - left - 10.4, Y - 226.4) < 1.5), (60, 34, 46))  # a hole at the toe

        return draw

    def smell(t):
        def draw(paint):
            for k, (x, late) in enumerate(((13, 0), (19, 7), (16, 15), (22, 22), (11, 28))):
                age = t - late
                if not 0 < age < 34:
                    continue
                head = 222 - age * 2.1
                long = 20 * math.sin(math.pi * age / 34) + 1
                ys = np.linspace(head, head + long, 12)
                points = [(left + x + 3.4 * math.sin(y * 0.34 + k) + (x - 16) * (222 - y) * 0.02, y) for y in ys]
                radii = np.interp(np.linspace(0, 1, 12), (0, 0.3, 1), (1.3, 1.1, 0.4)) * math.sin(math.pi * age / 34) ** 0.5
                line = limb(paint.X, paint.Y, points, radii)
                paint.fill(line < 0, SMELL[1])
                paint.fill(line < -0.6, SMELL[2])

        return draw

    out = [locker_frame(name, 0).frame()]
    out += [locker_frame(name, a, draw_sock(0)).frame() for a in OPENING]
    out += [locker_frame(name, OPEN, draw_sock(round(13 * math.sin(i * 0.33), 1)), smell(i)).frame() for i in range(60)]
    return out + closing(name, draw_sock(0))


def stuck(shake, sway):
    paint = locker_frame("locker_stuck", 0, shake=shake)
    down = np.clip(paint.Y - 196, 0, 24)
    at = paint.X - shake - sway * (down / 20) ** 1.3 * (1 + 0.5 * np.sin(down * 0.4)), paint.Y
    paint.picture(looked_up(algae_mask(), at), FULL, at)
    return paint.frame()


def stuck_idle():
    return [stuck(0, round(1.7 * math.sin(i / 60 * math.tau), 2)) for i in range(60)]


def stuck_react():
    """It does not open; only the algae swings."""
    out = []
    for i in range(44):
        shake = (0.9, -0.9)[i % 2] if i in (1, 2, 3, 4, 5, 12, 13, 14, 15, 16, 17) else 0
        out.append(stuck(shake, round(6 * fade(i, 44) * math.sin(i * 0.6), 2)))
    return out


# --------------------------------------------------------- drawings that live
def drawing_box(place, more):
    x, y, w, h = place
    return x - more, y - more, w + 2 * more, h + 2 * more


def sun(turn, size, smile):
    paint = Paint(drawing_box(SUN, 1))
    x, y = 246.4, 157.2
    mask = drawing_mask(SUN)
    X, Y = turned(paint.X, paint.Y, (x, y), turn)
    out = 1 + (size - 1) * 0.6
    at = x + (X - x) / out, y + (Y - y) / out
    paint.picture(looked_up(mask & (np.hypot(FINE_X - x, FINE_Y - y) > 5.7), at), FULL, at)
    at = x + (paint.X - x) / size, y + (paint.Y - y) / size
    paint.picture(looked_up(mask & (np.hypot(FINE_X - x, FINE_Y - y) <= 5.7), at), FULL, at)
    if smile:
        dark = (142, 74, 18)
        for side in (-1, 1):
            paint.fill(ellipse(paint.X, paint.Y, x + side * 1.9 + 0.1, y - 1.1, 0.62, 0.95 if smile > 1 else 0.6) < 0, dark)
        off = np.abs(paint.X - 246.5)
        paint.fill((off < 1.5) & (np.abs(paint.Y - 159.5) < 0.5) | (off > 1.5) & (off < 2.5) & (np.abs(paint.Y - 158.5) < 0.5), dark)
    return paint.frame()


def sun_react():
    out = [sun(0, 1, 0), sun(0, 0.94, 0), sun(3, 1.08, 1)]
    for i in range(48):
        out.append(sun(round(360 / 8 * 5 * ease(i / 47), 1), round(1.06 + 0.07 * math.sin(i * 0.7), 3), 1 if i % 20 in (8, 9) else 2))
    return out + [sun(0, 1.04, 1), sun(0, 1, 0)]


def octopus(hop, squash, wave, phase):
    paint = Paint(drawing_box(OCTOPUS, 4))
    x, ground = 275.0, 167.0
    y = ground - (ground - paint.Y - hop) / squash
    at_x = x + (paint.X - x) * squash**0.6
    low = np.clip((y - 157) / 8, 0, 1)
    out = np.clip(np.abs(at_x - x) / 9 - 0.35, 0, 1)
    at = at_x - wave * low * 1.6 * np.sin(phase - y * 0.7), y - wave * out * 2.6 * np.sin(phase + np.sign(at_x - x) * 1.2 - np.abs(at_x - x) * 0.4)
    paint.picture(looked_up(drawing_mask(OCTOPUS), at), FULL, at)
    return paint.frame()


def octopus_react():
    out = []
    for i in range(56):
        t = i / 55
        power = min(1, 6 * t, 6 * (1 - t))
        jump = abs(math.sin(t * 4 * math.pi)) * power
        out.append(octopus(round(2.4 * jump, 2), round(1 + power * 0.10 * (jump - 0.5), 3), round(power, 2), i * 0.6))
    return out + [octopus(0, 1, 0, 0)]


def crab(step, tilt, left_claw, right_claw):
    paint = Paint(drawing_box(CRAB, 3))
    X, Y = turned(paint.X - step, paint.Y, (307, 163), tilt)
    mask = drawing_mask(CRAB)
    left, right = (FINE_X < 302.8) & (FINE_Y < 155.6), (FINE_X > 311.0) & (FINE_Y < 155.6)
    paint.picture(looked_up(mask & ~left & ~right, (X, Y)), FULL, (X, Y))
    for part, pin, angle in ((left, (302.6, 156), left_claw), (right, (311.2, 156), right_claw)):
        at = turned(X, Y, pin, angle)
        paint.picture(looked_up(mask & part, at), FULL, at)
    return paint.frame()


def crab_react():
    """Dances: two steps aside and back, the claws in the air."""
    out = []
    for i in range(60):
        t = i / 59
        power = min(1, 7 * t, 7 * (1 - t))
        out.append(crab(round(3 * power * math.sin(t * 3 * math.tau), 2), round(9 * power * math.sin(t * 6 * math.tau), 1), round(-20 * power * max(0, math.sin(i * 0.8)), 1), round(20 * power * max(0, -math.sin(i * 0.8)), 1)))
    return out + [crab(0, 0, 0, 0)]


def boat(tilt, lift, flow, power):
    paint = Paint(drawing_box(BOAT, 2))
    mask = drawing_mask(BOAT)
    r, b = FULL[..., 0], FULL[..., 2]
    water = (FINE_Y > 164.2) & (b > r - 6)
    X, Y = turned(paint.X, paint.Y + lift, (336.6, 164), tilt)
    paint.picture(looked_up(mask & ~water, (X, Y)), FULL, (X, Y))
    at = paint.X - power * 1.6 * math.sin(flow), paint.Y - power * 0.9 * np.sin(paint.X * 0.75 - flow)
    paint.picture(looked_up(mask & water, at), FULL, at)
    return paint.frame()


def boat_react():
    out = []
    for i in range(60):
        t = i / 59
        power = min(1, 5 * t, 5 * (1 - t))
        out.append(boat(round(15 * power * math.sin(t * 5 * math.tau), 1), round(power * (0.6 + 1.4 * math.sin(t * 5 * math.tau + 1.4)), 2), i * 0.52, round(power, 2)))
    return out + [boat(0, 0, 0, 0)]


# ---------------------------------------------------------------- trophies
def trophies(hops, tilts, light=None, sparkle=0.0):
    paint = Paint(GLASS_BOX)
    X, Y = paint.X, paint.Y
    glass = (X > 382) & (X < 445) & (Y > 156.4) & (Y < 223)
    if light is not None:
        band = glass & (np.abs(X + (Y - 190) * 0.6 - light) < 5) | glass & (np.abs(X + (Y - 190) * 0.6 - light - 9) < 1.6)
        paint.picture(band, healed())
        paint.rgb[band] = paint.rgb[band] * 0.72 + np.array((190, 225, 235)) * 0.28
    if sparkle:
        x, y, r = RING
        ring = np.abs(np.hypot(X - x, Y - y) - r)
        paint.fill(ring < 0.4 + 0.7 * sparkle, (246, 196, 92))
        paint.fill(ring < 0.7 * sparkle - 0.3, (255, 240, 178))
        for k in range(6):
            a = k / 6 * math.tau + sparkle * 1.2
            px, py = x + math.cos(a) * (r + 3 * sparkle), y + math.sin(a) * (r * 0.8 + 2 * sparkle)
            u, v = np.abs(X - px), np.abs(Y - py)
            paint.fill(glass & (np.sqrt(u) + np.sqrt(v) < 1.7 * sparkle), (255, 250, 214))
    for i, (hop, tilt) in enumerate(zip(hops, tilts)):
        at = turned(X, Y + hop, (CUP_MIDDLES[i], 194), tilt)
        mask = looked_up(cup_mask(i), at) & (Y < 194.2)
        paint.picture(mask, FULL, at)
    return paint.frame()


def trophies_react():
    """The cups jump one after another, then the empty place lights up."""
    out = []
    for i in range(74):
        hops, tilts = [], []
        for k in range(3):
            t = (i - 3 - k * 6) / 9
            second = (i - 27) / 9
            jump = math.sin(math.pi * t) if 0 < t < 1 else math.sin(math.pi * second) if 0 < second < 1 else 0
            hops.append(round((3.4 if k == 0 else 7) * jump, 2))
            wobble = i - 12 - k * 6
            tilts.append(round(7 * fade(wobble, 14) * math.sin(wobble * 1.2), 1) if 0 < wobble < 14 else 0)
        light = 372 + (i - 36) * 7 if 36 <= i < 48 else None
        sparkle = round(math.sin(math.pi * (i - 46) / 26) * (0.8 + 0.2 * math.sin(i * 1.3)), 2) if 46 < i < 72 else 0
        out.append(trophies(hops, tilts, light, max(0, sparkle)))
    return out


# ------------------------------------------------------------------- floor
def ball_frame(high, turn, squash=1.0):
    paint = Paint(BALL_BOX)
    x, y, r = BALL
    ground = y + r
    Y = ground - (ground - paint.Y - high) / squash
    X = x + (paint.X - x) * squash
    at = turned(X, Y, (x, y), turn)
    paint.picture(np.hypot(X - x, Y - y) < r - 0.1, FULL, at)
    paint.fill(np.abs(np.hypot(X - x, Y - y) - r + 0.45) < 0.5, (70, 34, 34))
    return paint.frame()


def ball_react():
    out = [ball_frame(0, 0), ball_frame(0, 0, 0.86), ball_frame(0, 0, 0.78)]
    turn = 0.0
    for height, count in ((40, 17), (24, 13), (12, 9), (5, 6)):
        for i in range(1, count + 1):
            turn += 720 / 45
            out.append(ball_frame(round(4 * height * (i / count) * (1 - i / count), 1), round(turn, 1), 1.05 if 0 < i < count else 0.84))
    return out + [ball_frame(0, 0, 0.94), ball_frame(0, 0)]


def on_sheet(u, v):
    """The place of a point of the sheet, which lies on the floor."""
    return SHEET[0] + u, SHEET[1] + v * 0.42


FISH = [(8 * math.cos(a) - 1, 6 * math.sin(a)) for a in np.linspace(math.pi * 1.12, -math.pi * 1.12, 40)] + [(-13, -6), (-12.4, 0), (-13, 6), (-8, 2)]


def crayon(paint, x, y, angle):
    """The red crayon with its tip at (x, y)."""
    tip = 158.6, 262.2
    at = turned(paint.X - x + tip[0], paint.Y - y + tip[1], tip, angle)
    paint.picture(looked_up(cut(RED_CRAYON), at), FULL, at)


def sheet_frame(pen=None, drawn=0, slide=0.0, wag=0.0):
    """`pen` is the tip of the crayon and its turn; `drawn` counts the pieces of the fish that are on the sheet."""
    paint = Paint(CRAYONS_BOX)
    if drawn > 1:
        points = []
        for u, v in FISH[:drawn]:
            bend = math.sin(wag + u * 0.25) * 1.6 * (wag > 0)
            points.append(on_sheet(u + slide, v + bend - 0.3 * slide))
        white = looked_up(FULL.min(axis=2) > 150, (paint.X, paint.Y)) & (np.abs(paint.X - SHEET[0]) < 22)
        page = white if slide < 1 else np.ones(white.shape, bool)
        red = (206, 52, 48)
        paint.fill((limb(paint.X, paint.Y, points, [0.95] * len(points)) < 0) & page, red)
        if drawn >= len(FISH):
            x, y = on_sheet(3.4 + slide, -1.6 - 0.3 * slide)
            paint.fill(ellipse(paint.X, paint.Y, x, y, 0.95, 0.8) < 0, red)
    crayon(paint, *(pen or (158.6, 262.2, 0)))
    return paint.frame()


def sheet_react():
    """The red crayon jumps up and draws a fish, the fish swims off the sheet."""
    home, upright = (158.6, 262.2), -62
    out = [sheet_frame(), sheet_frame((158.6, 263, 4))]
    first = on_sheet(*FISH[0])
    for i in range(1, 12):
        t = ease(i / 11)
        out.append(sheet_frame((home[0] + (first[0] - home[0]) * t, home[1] + (first[1] - home[1]) * t - 15 * math.sin(math.pi * t), upright * t)))
    for i in range(2, len(FISH) + 1):
        x, y = on_sheet(*FISH[i - 1])
        out.append(sheet_frame((x, y, upright + 6 * math.sin(i)), i))
    x, y = on_sheet(3.4, -1.6)
    out += [sheet_frame((x, y - 2, upright), len(FISH) - 1), sheet_frame((x, y, upright), len(FISH)), sheet_frame((x, y - 3, upright), len(FISH))]
    for i in range(1, 12):
        t = ease(i / 11)
        out.append(sheet_frame((x + (home[0] - x) * t, y + (home[1] - y) * t - 15 * math.sin(math.pi * t), upright * (1 - t)), len(FISH)))
    for i in range(1, 24):  # it wakes up and leaves
        out.append(sheet_frame(None, len(FISH) if i < 22 else 0, max(0, (i - 8)) ** 1.6 * 0.25, 0.8 * i))
    return out + [sheet_frame()]


# -------------------------------------------------------------------- parts
def still(frame):
    return [frame], 1, True


def animated(folder, name, idle, react):
    return lambda: save_animations(f"{CORRIDOR}/{folder}", name, {"idle": idle(), "react": (react(), FPS, False)})


def loop(frames):
    return lambda: (frames(), FPS, True)


PARTS = {
    "background": lambda: save_parts({f"{CORRIDOR}/background": {"corridor": background, "front": front}}, []),
    "bell": animated("bell", "bell", loop(bell_idle), bell_react),
    "bell_ringing": animated("bell", "bell_ringing", loop(ringing_idle), ringing_react),
    "scarves": animated("scarves", "scarves", loop(scarves_idle), scarves_react),
    "bags": animated("bags", "bags", lambda: still(bags_frame(0, 0)), bags_react),
    "locker_eyes": animated("locker_eyes", "locker_eyes", lambda: still(locker_frame("locker_eyes", 0).frame()), eyes_react),
    "locker_bubbles": animated("locker_bubbles", "locker_bubbles", lambda: still(locker_frame("locker_bubbles", 0).frame()), bubbles_react),
    "locker_tentacle": animated("locker_tentacle", "locker_tentacle", lambda: still(locker_frame("locker_tentacle", 0).frame()), tentacle_react),
    "locker_sock": animated("locker_sock", "locker_sock", lambda: still(locker_frame("locker_sock", 0).frame()), sock_react),
    "locker_stuck": animated("locker_stuck", "locker_stuck", loop(stuck_idle), stuck_react),
    "drawing_sun": animated("drawing_sun", "drawing_sun", lambda: still(sun(0, 1, 0)), sun_react),
    "drawing_octopus": animated("drawing_octopus", "drawing_octopus", lambda: still(octopus(0, 1, 0, 0)), octopus_react),
    "drawing_crab": animated("drawing_crab", "drawing_crab", lambda: still(crab(0, 0, 0, 0)), crab_react),
    "drawing_boat": animated("drawing_boat", "drawing_boat", lambda: still(boat(0, 0, 0, 0)), boat_react),
    "trophies": animated("trophies", "trophies", lambda: still(trophies((0, 0, 0), (0, 0, 0))), trophies_react),
    "ball": animated("ball", "ball", lambda: still(ball_frame(0, 0)), ball_react),
    "sheet": animated("sheet", "sheet", lambda: still(sheet_frame()), sheet_react),
}

if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
