"""Cuts the street out of the user's picture and draws what moves in it.

python tools/locations/street_reference.py [part ...]

`reference/street.png` is that picture on our grid, `street_full.webp` the same four times finer,
see `animation.py`. Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

from animation import INK, Paint, ease, ellipse, eye, limb, melt, save_animations
from canvas import ramp, save_parts
from reef_reference import calm, flood, grow

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "street.png").convert("RGB"))
FULL = np.array(Image.open(REFERENCE / "street_full.webp").convert("RGB")).astype(float)
H, W = PICTURE.shape[:2]
FINE = FULL.shape[0] // H
ROWS, COLUMNS = np.mgrid[:H, :W]
STREET = "locations/street"
FPS = 12

WOOD = ramp("#24140f", "#4a2c1e", "#75492c", "#a06c3e", "#c8935a", "#e6bd84")
BRASS = ramp("#4a2a14", "#8a5a20", "#c89038", "#f2ca6c", "#fff2b8")
DARK = np.array((24, 20, 40))


class Hanging(NamedTuple):
    """Something on the line: its outline, or a box to find it in, and where it hangs."""

    shape: tuple
    pin: tuple


# fmt: off
SCARVES = (
    Hanging(((196.4, 114), (198.6, 111.8), (217, 111.8), (218.2, 117), (217.6, 119.6), (214, 122.4), (212.4, 122.6), (211.8, 143), (212.2, 145.6), (212.2, 151), (207, 152.6), (200, 152.4), (195.2, 151), (195, 146), (196.8, 142), (197, 124), (198.4, 120.4), (196.4, 118)), (207, 112)),
    Hanging(((225.8, 114.6), (228, 112.4), (246.4, 112.4), (247, 118), (245.6, 119.6), (246.4, 142), (247.8, 148), (245, 149.8), (240, 150.6), (231, 151.4), (230.6, 145.2), (228, 145), (228, 138), (229.2, 122.4), (226.4, 121.8), (225.6, 118)), (236, 112)),
)
SOCKS = (  # left, top, right, bottom
    Hanging((256.6, 109.6, 274.4, 140.6), (264, 110.6)),
    Hanging((275.4, 104.4, 292, 137.4), (282.2, 106.2)),
    Hanging((290.8, 98.8, 308.4, 131.6), (295.4, 101.8)),
)
SHELLS = (
    Hanging(((84.6, 78), (87.4, 78), (87.4, 80.4), (89.4, 82.6), (90.6, 85.4), (90.4, 88), (88.4, 89), (86.8, 91), (81.6, 90.8), (80, 88.4), (78, 87.4), (77.8, 82.6), (82, 80.2), (84.6, 80)), (86, 79)),
    Hanging(((101.8, 89.4), (104, 89.4), (104.4, 92), (107.4, 95.2), (108.8, 97.4), (108.8, 100.2), (106, 103), (104, 104.9), (100, 104.9), (97, 102.8), (94.7, 100.2), (94.7, 96.4), (98, 93.2), (101.4, 92)), (103, 89.4)),
    Hanging(((132.4, 100.4), (135.4, 100.4), (136, 103), (139.6, 106.4), (140.5, 107.8), (140.3, 111.6), (137, 113.6), (135, 115.9), (130.4, 115.9), (128, 113.6), (125.3, 111.2), (125.3, 107.2), (128, 104.8), (132, 102.8)), (134, 100)),
    Hanging(((159.2, 107.6), (162.8, 107.6), (163, 109.8), (166, 112.8), (167.3, 114.8), (167.3, 118.8), (164, 120.6), (162.4, 122.5), (157.2, 122.5), (155, 120.4), (152.5, 118.2), (152.5, 113.4), (156, 111.2), (159, 109.8)), (161, 107.4)),
    Hanging(((181.4, 111.8), (184.8, 111.8), (185, 113.6), (188, 115.8), (189.3, 117.8), (189.2, 121.2), (186.4, 122.6), (185, 125), (179.4, 125), (178, 122.8), (175.8, 121.2), (175.2, 117.8), (177.6, 115.2), (181.4, 113.6)), (183, 111.4)),
)
# fmt: on
SCARVES_BOX = 184, 106, 74, 52
SOCKS_BOX = 238, 90, 88, 56
SHELLS_BOX = 70, 72, 128, 58

POST = 401, 412.6  # left and right side of the post of the signpost
BOARDS = (  # book, ray, clock
    ((377, 167.6), (385.4, 156), (423, 156), (425, 158), (425, 176), (423, 179), (385, 179), (377, 170)),
    ((397, 183), (399.4, 180.4), (442, 180.4), (451.6, 190), (451.6, 193.4), (442.6, 203.4), (399.4, 203.4), (397, 200)),
    ((375.4, 212), (384.6, 204), (422, 204), (424, 206), (424, 225), (422, 227.4), (384.6, 227.4), (375.4, 218)),
)
SIGN_BOX = 366, 150, 94, 82

WINDOW_BOX = 122, 137, 52, 54
WINDOW = 148.0, 163.6, 18.8, 19.8

MAIL_BOX = 254, 168, 72, 66
MAIL = (268.6, 200.6, 310, 232.6)
SLOT = 295.6, 214.4  # middle of the slot
FLOOR = 231.6  # the box stands here

# fmt: off
FAR = (  # as blue as the water, but solid: school, tower of the square, reef on the right, pole
    ((371, 57.4), (373, 57.4), (375, 61), (380.6, 65), (381, 67.4), (382.8, 68), (382.8, 70.4), (381.4, 71), (381.4, 81), (382.8, 82), (382.8, 84), (387.4, 85), (388.6, 86.6), (393, 87), (396, 90), (401, 92.4), (406, 97), (410.4, 103), (410.4, 106), (430, 122), (430, 150), (300, 150), (330, 116), (333, 108), (341, 108), (343, 106), (341, 105), (341, 101), (344, 97), (350, 92), (355.6, 89), (360, 85), (360, 82), (362.4, 81), (362.4, 71), (361, 70.4), (361, 68), (362.4, 67), (363, 64), (368, 60.6)),
    ((28.4, 104.8), (30.4, 104.8), (31, 109), (33, 111), (34.4, 114), (34.4, 118), (36.8, 121), (37.6, 126), (36.8, 128), (37, 135), (41.6, 138), (41.6, 141), (40.4, 142), (40.4, 152.4), (47, 152.4), (49, 156), (54, 159), (54, 212), (0, 212), (0, 129), (4, 130), (4.6, 122), (9, 120), (12, 126), (12, 136), (10, 146), (15, 144.6), (17, 146), (17, 141), (15, 140), (15, 138), (20.4, 135), (20.4, 122), (22, 120), (22, 116), (25, 111.4)),
    ((619, 115.6), (622, 116), (622.6, 121), (620, 124), (621, 132), (624, 132), (624, 128), (628, 127), (627.6, 120), (630, 117), (633, 118), (633, 125), (640, 121.6), (640, 212), (588, 212), (590, 188), (598, 186), (598.6, 176), (603, 170.6), (609.6, 170), (611, 160), (609, 157), (609, 144), (612, 141), (615, 141), (615, 134), (611.6, 133), (612, 126), (614, 121)),
    ((567.4, 136), (571.4, 136), (572.6, 139), (571.4, 142), (571.4, 200), (567.6, 200), (567.6, 142), (566.4, 139)),
)
# fmt: on

FLAG_BOX = 568, 132, 40, 38


# ------------------------------------------------------------------ shapes
def box(left, top, right, bottom):
    return (COLUMNS >= left) & (COLUMNS < right) & (ROWS >= top) & (ROWS < bottom)


def drawn(points):
    paint = Paint((0, 0, W, H))
    return paint.polygon(points).reshape(H, FINE, W, FINE).mean(axis=(1, 3)) > 0.3


@lru_cache
def outlined(left, top, right, bottom):
    """Fine mask of an object with a dark outline: all that cannot be reached from the edge of its box."""
    part = np.s_[round(top * FINE) : round(bottom * FINE), round(left * FINE) : round(right * FINE)]
    line = FULL[part].max(axis=2) < 104
    open_ = ~grow(grow(line))  # closes small gaps in the outline
    edge = np.zeros(open_.shape, bool)
    edge[[0, -1]] = edge[:, [0, -1]] = True
    mask = np.zeros((H * FINE, W * FINE), bool)
    inner = ~grow(grow(grow(flood(edge & open_, open_))))
    middle = np.zeros(inner.shape, bool)
    middle[inner.shape[0] // 2, inner.shape[1] // 2] = True
    mask[part] = grow(flood(middle, inner))  # without loose dots around it
    return mask


def coarse(mask):
    return mask.reshape(H, FINE, W, FINE).mean(axis=(1, 3)) > 0.2


@lru_cache
def cut_of(hanging):
    if isinstance(hanging.shape[0], tuple):
        return Paint((0, 0, W, H)).polygon(hanging.shape)
    return outlined(*hanging.shape)


def looked_up(mask, at):
    rows, columns = (np.clip((v * FINE).astype(int), 0, n * FINE - 1) for v, n in ((at[1], H), (at[0], W)))
    return mask[rows, columns]


# ------------------------------------------------------------------ layers
def sideways(picture, hole, border=None, reach=6):
    """Fills every row of a hole with what is beside it: left of `border` from the left, right of it from the right."""
    out = picture.copy()
    for y in np.flatnonzero(hole.any(axis=1)):
        columns = np.flatnonzero(hole[y])
        for run in np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1):
            left, right = run[0], run[-1]
            middle = (left + right) / 2 if border is None else border(y)
            for x in run:
                off = x - left if x < middle else right - x
                off = off % (2 * reach)
                off = off if off < reach else 2 * reach - 1 - off
                out[y, x] = picture[y, left - 1 - off if x < middle else right + 1 + off]
    return out


def roof_edge(x):
    """Lower edge of the roof of the shell house behind the scarves."""
    return np.interp(x, (186, 197, 212, 220, 229, 247, 256), (123, 123.4, 125.4, 127.6, 130, 136, 141))


def behind_scarves(picture, hole):
    """The roof with its curved edge goes on behind them, and so do the wall and the frame of the door."""
    out = picture.copy()
    wall = np.zeros(hole.shape, bool)
    for y, x in zip(*np.nonzero(hole)):
        # the clean piece of the roof between the scarves, there and back
        step = (x - 219) % 12
        source = 219 + (step if step < 6 else 11 - step)
        under = y - roof_edge(x)
        out[y, x] = picture[min(max(round(under + roof_edge(source)), 117), 146), source]
        wall[y, x] = under > 2
    arch = ellipse(COLUMNS + 0.5, ROWS + 0.5, 237.0, 176.0, 25.5, 25.6)
    out = calm(out, wall & (arch > 0), (picture.min(axis=2) > 104) & (ROWS > roof_edge(COLUMNS) + 3) & (arch > 0))
    out[wall & (arch <= 0)] = picture[153, 240]
    out[wall & (np.abs(arch + 0.5) < 0.45)] = INK
    return out


def background_picture():
    out = PICTURE.copy()
    scarves = grow(coarse(cut_of(SCARVES[0]) | cut_of(SCARVES[1])))
    out = behind_scarves(out, scarves & (ROWS > 113))
    socks = np.zeros((H, W), bool)
    for sock in SOCKS:
        x, y = sock.pin
        socks |= grow(grow(coarse(cut_of(sock)))) & ((ROWS > y + 0.6) | (ROWS > y - 3) & (np.abs(COLUMNS + 0.5 - x) > 2.4))
    roof = COLUMNS < np.interp(ROWS, (113, 119, 127, 133, 139), (252, 257, 260, 263, 267))
    out = sideways(out, socks & roof, lambda y: W, 4)
    r, b = out[..., 0].astype(int), out[..., 2].astype(int)
    out = calm(out, socks & ~roof, (b > r + 50) & ~roof)
    for shell in SHELLS:
        out = sideways(out, grow(coarse(cut_of(shell))) & (ROWS > shell.pin[1]), reach=5)
    boards = np.zeros((H, W), bool)
    for points in BOARDS:
        boards |= drawn(points)
    boards = grow(boards)
    post = box(401, 156, 413, 228)
    out = sideways(out, (boards | box(399, 154, 415, 230)), lambda y: 407, 9)
    # behind the arrows on the right: the wall of the small house, below it corals
    out = calm(out, boards & box(413, 158, 460, 197), box(425, 159, 451, 180) & ~boards)
    for y, x in zip(*np.nonzero(boards & box(413, 197, 460, 205))):
        off = (x - 413) % 36
        out[y, x] = PICTURE[206 + (y - 197), 428 + (off if off < 18 else 35 - off)]
    for y in range(154, 230):  # the post goes on behind the boards
        out[y, 401:413] = PICTURE[231 + (y - 154) % 14, 401:413]
    out[boards & post & (ROWS % 24 == 12)] = WOOD[1]
    mail = coarse(outlined(*MAIL))
    out = sideways(out, mail & (ROWS < 229), reach=6)
    out = calm(out, grow(coarse(flag_mask())), box(572, 134, 604, 166) & (PICTURE[..., 0] < 60))
    return out


@lru_cache
def background_now():
    return background_picture()


def layer(image):
    return Image.fromarray(np.pad(image, ((8, 8), (16, 16), (0, 0)), "edge"))


def background():
    return layer(background_now())


def front():
    """Everything that stands in the street: rays and fish swim behind it."""
    picture = background_now()
    r, g, b = (picture[..., i].astype(int) for i in range(3))
    water = (b > 176) & (b > r + 60) & (g > 128) & (b >= g - 12)
    water[:44] |= box(150, 0, W, H)[:44]  # the bright waves of the surface
    start = np.zeros((H, W), bool)
    for x, y in ((130, 30), (330, 60), (450, 70), (560, 100), (520, 140), (590, 140), (10, 100), (290, 60)):
        start[y - 2 : y + 3, x - 2 : x + 3] = True
    water = flood(start & water, water)
    for points in FAR:
        water &= ~drawn(points)
    for _ in range(2):  # single light or dark pixels in the water
        lone = sum(np.roll(water, s, a).astype(int) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) >= 3
        water |= lone
    water[196:] = False
    return layer(np.dstack([picture, ~water * np.uint8(255)]))


# --------------------------------------------------------- things on the line
def turned(paint, pin, angle, lag=0.0):
    """Where each sample was before the thing swung by `angle`; farther parts follow late by `lag` degrees a pixel."""
    dx, dy = paint.X - pin[0], paint.Y - pin[1]
    a = np.radians(angle - lag * np.hypot(dx, dy))
    return pin[0] + dx * np.cos(a) + dy * np.sin(a), pin[1] + dy * np.cos(a) - dx * np.sin(a)


def decay(i, count):
    return max(0.0, 1 - i / count) ** 1.5


def sock_frame(angles):
    paint = Paint(SOCKS_BOX)
    for sock, (angle, lag) in zip(SOCKS, angles):
        at = turned(paint, sock.pin, angle, lag)
        paint.picture(looked_up(cut_of(sock), at), FULL, at)
    pegs(paint, ((262.4, 104, 265.8, 111.6), (279.8, 99.4, 283.4, 107.2), (293.4, 94.6, 297.4, 102)))
    return paint.frame()


def pegs(paint, places):
    for left, top, right, bottom in places:
        paint.picture((paint.X > left) & (paint.X < right) & (paint.Y > top) & (paint.Y < bottom), FULL)


def socks_idle():
    out = []
    for i in range(48):
        t = i / 48 * math.tau
        out.append(sock_frame([(round(6 * math.sin(t - k * 0.8), 2), round(0.22 * math.cos(t - k * 0.8), 3)) for k in range(3)]))
    return out


def socks_react():
    out = []
    for i in range(42):
        moves = []
        for k in range(3):
            late = max(0, i - k)
            swing = 42 * decay(late, 40) * math.sin(late * 0.62)
            moves.append((round(swing, 2), round(1.5 * decay(late, 40) * math.cos(late * 0.62) * (late > 0), 3)))
        out.append(sock_frame(moves))
    return out


def scarf(paint, hanging, lift, phase):
    top = 119.0  # the fold over the line stays still
    bottom = 152.0
    down = np.clip((paint.Y - top) / (bottom - top), 0, 1.5)
    shift = lift * down**1.3 * (5.0 * np.cos(phase * 0.5) + 3.6 * np.sin(phase - down * 3.6))
    short = 1 - 0.13 * abs(lift) * down
    at = paint.X - shift, np.where(paint.Y > top, top + (paint.Y - top) / short, paint.Y)
    inside = looked_up(cut_of(hanging), at)
    paint.picture(inside, FULL, at)
    light = 1 - 0.13 * lift * np.cos(phase - down * 3.6) * down
    paint.rgb[inside] = np.clip(paint.rgb[inside] * light[inside][:, None], 0, 255)


def scarves_frame(moves):
    paint = Paint(SCARVES_BOX)
    for hanging, (lift, phase) in zip(SCARVES, moves):
        scarf(paint, hanging, lift, phase)
    pegs(paint, ((199, 108.4, 202.2, 114.6), (212.6, 109, 216, 115.6), (228.2, 108.6, 231.6, 115.8), (241, 108, 244.4, 113.6)))
    return paint.frame()


def scarves_idle():
    return [scarves_frame([(0.24, i / 48 * math.tau * 2 - k * 1.1) for k in range(2)]) for i in range(48)]


def scarves_react():
    """A gust lifts them; they start and end as in the idle loop."""
    out = []
    for i in range(48):
        t = i / 48
        strength = 0.24 + 1.7 * math.sin(math.pi * t**0.55) ** 1.4
        out.append(scarves_frame([(round(strength, 3), t * math.tau * 4 - k * 1.1) for k in range(2)]))
    return out


def shells_frame(angles, lights):
    paint = Paint(SHELLS_BOX)
    for hanging, angle, light in zip(SHELLS, angles, lights):
        at = turned(paint, hanging.pin, angle)
        inside = looked_up(cut_of(hanging), at)
        paint.picture(inside, FULL, at)
        if light:
            x, y = np.mean(hanging.shape[5:12], axis=0)
            glow = np.clip(1.25 - np.hypot(at[0] - x, at[1] - y) / 7.5, 0, 1) * light
            bright = inside & (paint.rgb.max(axis=2) > 90)
            mix = (glow[bright] * 0.8)[:, None]
            paint.rgb[bright] = paint.rgb[bright] * (1 - mix) + np.array((255, 236, 150)) * mix
    return paint.frame()


def shells_idle():
    return [shells_frame([round(4 * math.sin(i / 48 * math.tau - k * 0.9), 2) for k in range(5)], (0,) * 5) for i in range(48)]


def shells_react():
    """They light up one after another from the arch to the house and ring."""
    out = []
    for i in range(48):
        angles, lights = [], []
        for k in range(5):
            late = max(0, i - k * 3)
            angles.append(round(4 * math.sin(-k * 0.9) * decay(i, 6) + 30 * decay(late, 34) * math.sin(late * 0.8) + 4 * math.sin(i / 48 * math.tau - k * 0.9) * (i / 48), 2))
            lights.append(round(min(1, late / 2) * min(1, max(0, 46 - i + k) / 8), 2))
        out.append(shells_frame(angles, lights))
    return out


# ---------------------------------------------------------------- signpost
def board(paint, points, degrees):
    """The board turns around the post; half of the time its plain back is seen."""
    x = sum(POST) / 2
    c = math.cos(math.radians(degrees))
    if abs(c) < 0.10:
        c = 0.10
    at = x + (paint.X - x) / c, paint.Y
    y = sum(p[1] for p in points) / len(points)
    lean = (paint.X - x) * math.sin(math.radians(degrees)) * 0.06  # the near end is larger
    at = at[0], paint.Y - lean * 0.35
    whole = Paint((0, 0, W, H)).polygon(points)
    inside = looked_up(whole, at)
    light = 0.62 + 0.38 * abs(c)
    if c > 0:
        paint.picture(inside, FULL, at, light)
        return
    edge = ~looked_up(whole, (at[0] - 1.1, at[1])) | ~looked_up(whole, (at[0] + 1.1, at[1])) | ~looked_up(whole, (at[0], at[1] - 1)) | ~looked_up(whole, (at[0], at[1] + 1))
    grain = 0.10 * np.sin(at[1] * 2.1 + np.sin(at[0] * 0.21) * 1.6) + 0.05 * np.sin(at[1] * 0.9)
    tone = np.clip(0.52 + np.round(grain * 12) / 12, 0, 1)[..., None]
    paint.fill(inside, (WOOD[2] * (1 - tone) + WOOD[4] * tone) * light)
    for row in (-6, 6):  # two bars hold it at the post
        bar = np.maximum(np.abs(at[0] - x) - 11, np.abs(at[1] - y - row) - 1.7)
        paint.fill(inside & (bar < 0.9), INK)
        paint.fill(inside & (bar < 0), WOOD[4] * light)
        for nail in (-8.6, 8.6):
            paint.fill(inside & (np.hypot((at[0] - x - nail) * c, at[1] - y - row) < 0.9), WOOD[1])
    paint.fill(inside & edge, INK)


@lru_cache
def sign(first, second, third):
    paint = Paint(SIGN_BOX)
    for points, degrees in zip(BOARDS, (first, second, third)):
        board(paint, points, degrees)
    return paint.frame()


def sign_idle():
    """Now and then the current makes one of the boards creak."""
    small = (0, 8, 16, 22, 24, 20, 12, 2, -8, -14, -14, -8, 0, 5, 7, 4, 0)
    out = [sign(0, 0, 0)] * 30 + [sign(0, a, 0) for a in small] + [sign(0, 0, 0)] * 42 + [sign(a, 0, 0) for a in small]
    return out + [sign(0, 0, 0)] * 36 + [sign(0, 0, -a) for a in small] + [sign(0, 0, 0)] * 14


def sign_react():
    """They race around, each its own way, and end where they were."""
    out = []
    for i in range(50):
        angles = []
        for turns, late, way in ((3, 0, 1), (2, 3, -1), (3, 5, 1)):
            t = min(1, max(0, (i - late) / 34))
            angle = 360 * turns * (1 - (1 - t) ** 2.2)
            after = i - late - 34
            if after > 0:
                angle += 30 * math.sin(after * 0.95) * decay(after, 11)
            angles.append(round(way * angle) % 360)
        out.append(sign(*angles))
    return out + [sign(0, 0, 0)]


# ------------------------------------------------------ window of the neighbor
SHADE = ramp("#1a1630", "#2a2648", "#3a3560", "#4c4678", "#5c568c")
IRIS = np.array((112, 74, 20)), np.array((250, 196, 84))


@lru_cache
def shutters(opened, up=0.0, look=0.0, closed=0.0, glass=0.0, stare=0.0, wide=1.0):
    """Two leaves turn inward. Only eyes are seen in the dark: who lives here is not decided.
    `glass` lifts a brass spyglass before one of them, `stare` moves the eye in it."""
    paint = Paint(WINDOW_BOX)
    X, Y = paint.X, paint.Y
    x, y, rx, ry = WINDOW
    shape = ellipse(X, Y, *WINDOW) < 0
    if opened == 0:
        paint.picture(shape, FULL)
        return paint.frame()
    paint.fill(shape, DARK)
    if up:
        ey = y + 1 + (1 - up) * 22
        paint.solid(ellipse(X, Y, x, ey + 6.5, 15.5, 15), SHADE, 9, only=shape)
        for side in (-1, 1):
            eye(paint, x + side * 6.2, ey, 4.7, 5.4 * wide, look, 0, closed, IRIS, SHADE[3], shape)
            brow = ellipse(X, Y, x + side * 6.4, ey - 7.6 * wide - 0.4, 4.0, 1.0, side * 0.18)
            paint.fill((brow < 0) & shape, SHADE[0])
        if glass:
            gx, gy = x + 5.4, ey + (1 - glass) * 26
            paint.solid(ellipse(X, Y, gx + 1.4, gy + 1.6, 10.4, 10.4), BRASS[:3], 3, only=shape)
            paint.solid(ellipse(X, Y, gx, gy, 10.2, 10.2), BRASS, 3.4, only=shape)
            lens = ellipse(X, Y, gx, gy, 7.8, 7.8)
            paint.fill((lens < 0.7) & shape, INK)
            paint.fill((lens < 0) & shape, (214, 236, 240))
            inside = (lens < 0) & shape
            px = gx + stare * 2.6
            for radius, color in ((5.6, IRIS[0]), (4.9, IRIS[1]), (3.0, INK)):
                paint.fill(inside & (np.hypot(X - px, Y - gy) < radius), color)
            paint.fill(inside & (np.hypot(X - px + 2, Y - gy + 2.2) < 1.3), (255, 255, 255))
            paint.fill(inside & (np.abs(X - gx + (Y - gy) * 0.6 - 5.4) < 0.7), (240, 252, 252))
            if closed:
                paint.fill(inside & (Y < gy - 7.8 + 15.6 * closed), SHADE[3])
    # the leaves are in front of whoever looks out
    opened = min(opened, 0.94)
    for side, edge in ((-1, x - rx), (1, x + rx)):
        width = rx * (1 - opened)
        off = (X - edge) * -side
        here = shape & (off >= 0) & (off < width)
        paint.picture(here, FULL, (edge - side * off / (1 - opened), Y), 1 - 0.4 * opened)
        paint.fill(shape & (np.abs(off - width) < 0.5), INK)
    return paint.frame()


def window_idle():
    """Once in a while the leaves open a crack and somebody looks through it."""
    crack = [shutters(o, 1) for o in (0.12, 0.24)]
    out = [shutters(0)] * 54 + crack + [shutters(0.32, 1, -0.6)] * 9 + [shutters(0.32, 1, 0, 0.8)] + [shutters(0.32, 1, 0.6)] * 9
    return out + crack[::-1] + [shutters(0)] * 26


def window_react():
    o = 0.8
    out = [shutters(v) for v in (0.12, 0.3, 0.5, 0.68, o)] + [shutters(o, u) for u in (0.25, 0.55, 0.85, 1.0)]
    out += [shutters(o, 1, -0.9)] * 7 + [shutters(o, 1, 0, 0.7)] + [shutters(o, 1, 0.9)] * 7 + [shutters(o, 1, 0, 0.8), shutters(o, 1)]
    out += [shutters(o, 1, 0, 0, g) for g in (0.25, 0.55, 0.85, 1.06, 1.0)]
    out += [shutters(o, 1, 0, 0, 1, s) for s in (0, 0, -0.5, -1, -1, -1, -1, -0.4, 0.4, 1, 1, 1, 1, 0.5, 0, 0)]
    out += [shutters(o, 1, 0, c, 1) for c in (0.6, 1, 0.5)] + [shutters(o, 1, 0, 0, 1)] * 8  # it has seen the hero
    out += [shutters(o, 1, 0, 0, g) for g in (0.6, 0.2)] + [shutters(o, 1, wide=1.25)] * 5
    out += [shutters(o, u, wide=1.25) for u in (0.5, 0.1)] + [shutters(v) for v in (0.5, 0.15)]
    return out + [shutters(0), shutters(0.07), shutters(0)]


# -------------------------------------------------------------- letter box
LETTER = ramp("#6a5468", "#b8a0a4", "#ecdcc4", "#fff6e0", "#ffffff")


def letter(paint, x, y, turn, only=None):
    """An envelope with a red seal."""
    only = np.ones(paint.X.shape, bool) if only is None else only
    c, s = math.cos(turn), math.sin(turn)
    u, v = (paint.X - x) * c + (paint.Y - y) * s, (paint.Y - y) * c - (paint.X - x) * s
    edge = np.maximum(np.abs(u) - 7.4, np.abs(v) - 4.7)
    paint.fill((edge < 1) & only, INK)
    paint.fill((edge < 0) & only, LETTER[3])
    paint.fill((edge < 0) & (v > 3.4) & only, LETTER[1])
    flap = np.abs(v + 4.7 - (7.4 - np.abs(u)) * 0.82) < 0.5
    paint.fill((edge < 0) & flap & only, LETTER[0])
    paint.fill((np.hypot(u, v - 1.0) < 2.1) & only, (150, 28, 44))
    paint.fill((np.hypot(u + 0.4, v - 0.5) < 1.0) & only, (232, 84, 84))


@lru_cache
def mailbox(mouth=0.0, tall=1.0, lean=0.0, mail=None, before=True):
    """`mouth` opens the slot, `tall` stretches the box, `mail` is the place and the turn of the letter."""
    paint = Paint(MAIL_BOX)
    X, Y = paint.X, paint.Y
    wide = 1 / math.sqrt(tall)
    at = 289.6 + (X - 289.6 - lean * (FLOOR - Y) / 30) / wide, FLOOR + (Y - FLOOR) / tall
    if mail and not before:
        letter(paint, *mail)
    paint.picture(looked_up(outlined(*MAIL), at), FULL, at)
    if mouth > 0.12:
        # the clean front, then a wide mouth
        clean = (at[0] > 286.6) & (at[0] < 304.8) & (at[1] > 207.4) & (at[1] < 218)
        source = at[0], np.where(at[1] < 212, 206.6 - (at[1] - 207.4) * 0.12, 218.4 + (218 - at[1]) * 0.4)
        paint.picture(clean, FULL, source)
        high = 1.3 + 4.6 * mouth
        hole = ellipse(at[0], at[1], SLOT[0], SLOT[1], 7.4, high)
        paint.solid(hole, ramp("#1c0e1c", "#2a1428", "#3a1c34"), 3, dark=INK, line=1.3)
        paint.fill((hole < -0.4) & (ellipse(at[0], at[1], SLOT[0] + 0.6, SLOT[1] + high, 5.0, high * 0.75) < 0), (214, 92, 108))
        lid = ellipse(at[0], at[1], SLOT[0], SLOT[1] - high - 0.6, 7.6, 1.5)
        paint.solid(lid, BRASS, 1.6, dark=INK, line=0.7)
        # the little flag stands up
        paint.solid(limb(at[0], at[1], [(SLOT[0], SLOT[1] - high - 1), (SLOT[0], SLOT[1] - high - 5 * mouth - 1)], [1.5, 1.8]), BRASS, 1.8, dark=INK, line=0.9)
    if mail and before:
        x, y, turn = mail
        out = ~(ellipse(at[0], at[1], SLOT[0], SLOT[1], 7.4, 1.3 + 4.6 * mouth) >= 0) if y > 208 else None
        letter(paint, x, y, turn, out)
    return paint.frame()


def mailbox_idle():
    """Its lid clicks now and then, as if it were chewing on a letter."""
    chew = [mailbox(m, round(1 + m * 0.05, 3)) for m in (0.2, 0.45, 0.2)]
    return [mailbox()] * 52 + chew + [mailbox()] * 3 + chew + [mailbox()] * 40


def mailbox_react():
    out = [mailbox(0, 1.0, s) for s in (1.4, -1.6, 1.8, -1.6, 1.0)]
    out += [mailbox(0.15, 0.93), mailbox(0.1, 0.89), mailbox(0.1, 0.88), mailbox(0.5, 1.06)]
    out += [mailbox(1.0, 1.14, 0, (SLOT[0], 210, 0.3)), mailbox(1.1, 1.12, 0, (296, 199, 0.9)), mailbox(1.0, 1.06, 0, (298, 188, 1.8))]
    out += [mailbox(0.8, 1.02, 0, (300, 181, 2.6)), mailbox(0.6, 1.0, 0, (301, 178, 3.14))]
    for i in range(22):  # it flutters down like a leaf
        t = i / 21
        out.append(mailbox(round(0.35 + 0.65 * t, 2), 1.0, round(-1.2 * math.sin(t * 9) * (1 - t), 2), (round(296 + 13 * math.sin(t * 9 + 0.4) * (1 - t) ** 0.7, 1), round(178 + 32 * ease(t), 1), round(3.14 + 0.5 * math.cos(t * 9 + 0.4) * (1 - t), 2))))
    out += [mailbox(1.0, 1.04, 0, (SLOT[0], 214, 3.1)), mailbox(0.6, 1.0, 0, (SLOT[0], 219, 3.1)), mailbox(0.2, 0.92)]
    out += [mailbox(m, tall) for m, tall in ((0.45, 1.05), (0.1, 0.96), (0.45, 1.04), (0.1, 0.97), (0.35, 1.03), (0.1, 1.0))]
    return out + [mailbox(0, 1.0, 0.5), mailbox()]


# -------------------------------------------------------------------- flag
def flag_mask():
    mask = np.zeros((H * FINE, W * FINE), bool)
    part = np.s_[142 * FINE : 168 * FINE, 571 * FINE + 1 : 603 * FINE]
    fine = FULL[part]
    mask[part] = (fine[..., 2] < 172) | (fine[..., 0] > 84)
    return mask


def flag():
    """The seaweed at the stop of the rays waves without end."""
    mask, out = flag_mask(), []
    for i in range(36):
        t = i / 36 * math.tau
        paint = Paint(FLAG_BOX)
        far = np.clip((paint.X - 572) / 30, 0, 1.2)
        rise = far**0.8 * (3.2 * np.sin(t - far * 5) + 1.2 * np.sin(2 * t - far * 7))
        at = paint.X + 1.2 * far * np.sin(t - far * 3), paint.Y - rise
        paint.picture(looked_up(mask, at), FULL, at)
        out.append(paint.frame())
    return out


# -------------------------------------------------------------------- rays
RAY_FRAMES = 32


def ray(frame):
    """A manta far away, facing right and a little toward the viewer. Its wings beat up and down."""
    t = frame / RAY_FRAMES * math.tau
    paint = Paint((0, 0, 50, 32))
    size = 0.65  # the shape below is 76 pixels long
    X, Y = paint.X / size, paint.Y / size
    outline = lambda points: paint.polygon([(px * size, py * size) for px, py in points])
    y = 24 - 1.6 * math.sin(t)
    body = ramp("#0e3f74", "#175a94", "#2477b0", "#3f97c8")
    pale = ramp("#1c5f98", "#4a9cc8", "#8accde", "#b8e6ea")

    def wing(side):
        """`side` is -1 for the far wing. The tip follows the shoulder late."""
        steps = np.linspace(0, 1, 13)
        reach = 21 if side > 0 else 17
        points = []
        for s in steps:
            lift = 7.5 * s**1.35 * math.sin(t - s * 1.15)
            points.append((40 - 13 * s**1.7 + side * 2.4 * s, y + lift - (3.4 if side < 0 else -0.6) * (1 - s) * 0.4 - reach * 0.12 * s * (1 - s)))
        chord = [15.5 * (1 - s) ** 0.72 + 0.7 for s in steps]
        front_edge = [(px + c, py + side * 0.6) for (px, py), c in zip(points, chord)]
        back_edge = [(px - c * 0.72, py + side * reach * 0.05) for (px, py), c in zip(points, chord)]
        # the wings point away from the body: spread them over the height
        spread = lambda pts: [(px, py + side * reach * 0.72 * s) for (px, py), s in zip(pts, steps)]
        shape = outline(spread(front_edge) + spread(back_edge)[::-1])
        below = math.sin(t - 0.9) * side < -0.15 if side > 0 else math.sin(t - 0.9) < -0.15
        tone = pale[1] if below else body[2 if side > 0 else 1]
        paint.fill(shape, tone)
        inner = outline(spread([(px + (fx - px) * 0.55, py) for (px, py), (fx, _) in zip(points, front_edge)]) + spread(points)[::-1])
        paint.fill(inner & shape, pale[2] if below else body[3 if side > 0 else 2])

    wing(-1)
    tail = [(28, y), (18, y + 1.2 * math.sin(t - 1)), (9, y + 2.4 * math.sin(t - 1.8)), (1.5, y + 3.4 * math.sin(t - 2.6))]
    paint.fill(limb(X, Y, tail, [2.0, 1.4, 1.1, 0.9]) < 0, body[1])
    trunk = melt(ellipse(X, Y, 42, y, 15, 5.4), ellipse(X, Y, 53, y + 0.2, 5.4, 3.6), 3)
    paint.fill(trunk < 0, body[1])
    paint.fill((trunk < 0) & (Y < y - 0.8), body[2])
    paint.fill((trunk < 0) & (Y > y + 2.2), pale[1])
    wing(1)
    for off in (-1.8, 2.4):  # the two horns at the mouth
        paint.fill(limb(X, Y, [(56, y + off), (60.5, y + off * 1.25), (63.4, y + off * 0.9)], [1.6, 1.4, 1.1]) < 0, body[1])
    paint.fill(np.hypot(X - 55, Y - y + 0.6) < 1.2, INK)
    return paint.frame()


ANIMATED = {
    "scarves": lambda: {"idle": (scarves_idle(), FPS, True), "react": (scarves_react(), FPS, False)},
    "socks": lambda: {"idle": (socks_idle(), FPS, True), "react": (socks_react(), FPS, False)},
    "shell_lamps": lambda: {"idle": (shells_idle(), FPS, True), "react": (shells_react(), FPS, False)},
    "signpost": lambda: {"idle": (sign_idle(), FPS, True), "react": (sign_react(), 16, False)},
    "window": lambda: {"idle": (window_idle(), FPS, True), "react": (window_react(), FPS, False)},
    "letter_box": lambda: {"idle": (mailbox_idle(), FPS, True), "react": (mailbox_react(), FPS, False)},
    "flag": lambda: {"idle": (flag(), 10, True)},
}
SHARED = {"ray": lambda: {"swim": ([ray(i) for i in range(RAY_FRAMES)], 10, True)}}  # any location with open water
FOLDERS = {f"{STREET}/background": {"street": background, "front": front}}


if __name__ == "__main__":
    wanted = sys.argv[1:]
    still = [name for parts in FOLDERS.values() for name in parts]
    unknown = set(wanted) - set(still) - set(ANIMATED) - set(SHARED)
    if unknown:
        raise SystemExit(f"Unknown parts: {', '.join(sorted(unknown))}")
    if not wanted or set(wanted) & set(still):
        save_parts(FOLDERS, [name for name in wanted if name in still])
    for place, parts in ((STREET, ANIMATED), ("creatures", SHARED)):
        for name, animations in parts.items():
            if not wanted or name in wanted:
                save_animations(f"{place}/{name}", name, animations())
