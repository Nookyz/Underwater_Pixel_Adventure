"""Cuts the hero's home out of the user's picture and draws what moves in it.

python tools/locations/home_reference.py [part ...]

`reference/home.png` is that picture on our grid, `home_full.webp` the same four times finer, see `animation.py`.
Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from animation import INK, Paint, ease, ellipse, limb, melt, save_animations
from canvas import ramp, save_parts
from reef_reference import calm, flood, grow

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "home.png").convert("RGB"))
FULL = np.array(Image.open(REFERENCE / "home_full.webp").convert("RGB")).astype(float)
H, W = PICTURE.shape[:2]
ROWS, COLUMNS = np.mgrid[:H, :W]
HOME = "locations/home"
FPS = 12

WOOD = ramp("#24140f", "#4a2c1e", "#75492c", "#a06c3e", "#c8935a", "#e6bd84")
NIGHT = np.array((30, 18, 26))

BED_BOX = 92, 162, 118, 102
BED = (
    (96.6, 214), (96.6, 208), (99, 204.6), (100.6, 203), (100.6, 196), (104, 191.6), (109, 188.6), (113, 186.6), (116, 182.6), (119, 179.6),
    (125, 178.6), (129, 178.6), (133, 175), (137, 173.6), (143.6, 173.6), (147, 176.6), (153, 176.2), (158.4, 177.6), (162.4, 180.6),
    (164.4, 184), (168.4, 184.6), (171.6, 187), (174, 190.6), (175, 195.6), (178.6, 198.6), (180.8, 203), (180.8, 208), (178.6, 212.8),
    (175, 217), (172, 219.6), (180, 220.6), (186, 222.2), (192, 224.6), (196.6, 227.6), (199.6, 231), (203.4, 232.6), (204.6, 236.6),
    (201.6, 243), (197.6, 249), (193.6, 253.8), (186, 258), (175, 260.8), (164, 261.4), (142, 261.4), (130, 259.4), (121, 256), (113, 250),
    (107, 242), (105.2, 236), (105.6, 232.6), (108.6, 230.6), (103, 226.8), (98.8, 221),
)  # fmt: skip
BED_FOOT = 260.6

CHEST_BOX = 174, 160, 90, 72
LID = ((204, 227), (206.6, 214), (204, 206), (199, 201.6), (247, 201), (252, 203), (255.4, 207), (258, 214), (258.6, 227))

SHELL_BOX = 244, 128, 90, 92
HORN = (
    (265.4, 183), (265.6, 178), (267.6, 173.6), (269.6, 168.6), (273.6, 164), (279, 160.4), (284, 159), (290.4, 161.4), (295.6, 165), (299.6, 169.6),
    (304.6, 172.6), (309.6, 177), (314.6, 180.6), (318.8, 185.6), (320, 191), (319.6, 198.4), (317, 202.6), (311.4, 204.6), (298.6, 205), (298.6, 199.2),
    (303, 198.6), (309.6, 199.2), (311, 195), (309.6, 192.2), (305, 192.6), (299.4, 196.6), (295.4, 199.6), (291.4, 204.2), (286.4, 206.6), (281, 206),
    (274.6, 203.6), (269.6, 198.6), (267, 192),
)  # fmt: skip
NECK = 314.0, 197.0  # the horn does not move here
CRANK = 321.4, 212.4

POT_BOX = 434, 140, 48, 40
POT_LID = (
    (441.6, 175.6), (442, 171.4), (446.6, 168.2), (453, 167), (453, 164.8), (454.4, 163.4), (459.8, 163.4), (461.4, 165), (461, 167),
    (466.4, 168), (471, 171.4), (472.4, 175.6),
)  # fmt: skip
CUPS_BOX = 440, 110, 86, 31
CUPS = 454.6, 472.6, 492.0, 511.4

ARCH_BOX = 566, 102, 64, 168
ARCH = (
    (570.6, 266), (570.6, 126), (574, 119.6), (578, 113.6), (584, 109), (590, 106.4), (597, 105.2), (604, 105.6), (609, 107), (613, 111), (617, 116),
    (621, 122), (624.6, 128), (627, 135), (627.6, 150), (627.6, 262), (622, 269), (600, 269), (585, 267),
)  # fmt: skip

FIRE_BOX = 352, 190, 54, 50
FIRE = ((355.4, 238), (355.4, 212), (358, 206), (363, 200.4), (370, 196.4), (378, 194), (386, 194.4), (394, 197.4), (400, 202.6), (403.4, 209), (403.6, 238))
STOVE_BOX = 440, 205, 26, 24
STOVE = ((444.6, 227), (444.6, 214), (447, 210.6), (451.6, 208.6), (457, 209), (460.6, 212.4), (461.8, 217), (461.8, 227))

PHOTO_BOX = 212, 138, 42, 44


# ------------------------------------------------------------------ layers
def drawn(points):
    return Paint((0, 0, W, H)).polygon(points).reshape(H, 4, W, 4).mean(axis=(1, 3)) > 0.3


def box(left, top, right, bottom):
    return (COLUMNS >= left) & (COLUMNS < right) & (ROWS >= top) & (ROWS < bottom)


def shrunk(mask, by):
    for _ in range(by):
        mask = ~grow(~mask)
    return mask


def rim_gone(picture, points, wide):
    """What moves a little keeps its middle in the background; only its rim gives way to what is around it."""
    whole = grow(drawn(points))
    return calm(picture, whole & ~shrunk(whole, wide), ~whole)


@lru_cache
def background_now():
    out = rim_gone(PICTURE, BED, 7)
    out = rim_gone(out, HORN, 5)
    crank = box(320, 202, 333, 216)
    out = calm(out, crank, ~crank & box(322, 196, 336, 222))
    lid = box(440, 161, 474, 175)
    out = calm(out, lid, box(430, 155, 484, 175) & ~lid)
    inside = ellipse(COLUMNS + 0.5, ROWS + 0.5, 457, 175.8, 14.6, 2.7)
    out[inside < 1] = (150, 62, 34)
    out[inside < 0] = (62, 30, 34)
    cups = box(446, 125, 521, 141)
    out = calm(out, cups, box(438, 119, 530, 141) & ~cups)
    photo = box(212, 139, 252, 181)
    out = calm(out, photo, box(204, 132, 260, 190) & ~photo & (out.min(axis=2) > 70))
    pale = box(217, 146, 247, 174)  # the wall has faded around the photo
    out[pale] = np.clip(out[pale] * 1.035 + 2, 0, 255)
    out[box(231, 141, 233, 144)] = (74, 44, 40)
    return out


def layer(image):
    return Image.fromarray(np.pad(image, ((8, 8), (16, 16), (0, 0)), "edge"))


def background():
    return layer(background_now())


def front():
    """The whole room; only the water behind the window and the door is left out, fish swim there."""
    picture = background_now()
    r, g, b = (picture[..., i].astype(int) for i in range(3))
    water = (b > r + 45) & (b > 105) & (g > 70) & (box(250, 68, 326, 142) | box(38, 90, 76, 226))
    start = np.zeros((H, W), bool)
    for x, y in ((270, 90), (305, 90), (262, 112), (297, 114), (55, 110), (48, 160), (280, 118), (320, 112)):
        start[y - 2 : y + 3, x - 2 : x + 3] = True
    return layer(np.dstack([picture, ~flood(start, water) * np.uint8(255)]))


# --------------------------------------------------------------------- bed
@lru_cache
def bed(high, lean):
    """The soft bed: `high` stretches it, `lean` moves its upper shell sideways."""
    paint = Paint(BED_BOX)
    whole = Paint((0, 0, W, H)).polygon(BED)
    y = BED_FOOT - (BED_FOOT - paint.Y) / (1 + high)
    wide = 1 - high * 0.35
    x = 154 + (paint.X - 154 - lean * np.clip((232 - y) / 58, 0, 1) ** 1.2) / wide
    rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((y, H), (x, W)))
    paint.picture(whole[rows, columns], FULL, (x, y))
    return paint.frame()


def bed_react():
    out = [bed(-0.03, 0), bed(-0.08, 0), bed(-0.11, 0)]
    for i in range(1, 34):
        fade = math.exp(-i * 0.105)
        out.append(bed(round(-0.11 * math.cos(i * 0.95) * fade, 3), round(3.4 * math.sin(i * 0.95) * fade, 2)))
    return out + [bed(0, 0)]


# ------------------------------------------------------------------- chest
PLUSH = ramp("#3a1c5a", "#6a3a9a", "#a066cc", "#cfa0ec", "#f0d8ff")
SPRING = ramp("#3c3244", "#7a6c80", "#b8aab4", "#efe6e0")

TOY = 224  # the middle of the open chest


def toy(paint, up, lean, only, squash=1.0):
    """An octopus made of cloth on a spring, with button eyes and a stitched smile."""
    X, Y = paint.X, paint.Y
    x, y = TOY + lean, 231 - up
    turns = 6
    for k in range(turns):
        a, b = k / turns, (k + 1) / turns
        left, right = (TOY + lean * a - 5, 230 - (up - 6) * a), (TOY + lean * b + 5, 230 - (up - 6) * b)
        paint.solid(limb(X, Y, [left, right], [1.2, 1.2]), SPRING, 1.4, only=only)
    for side, reach in ((-1, 10), (-0.4, 11), (0.4, 11), (1, 10)):
        tip = x + side * 11, y + reach + 1.6 * math.sin(up * 0.3 + side * 3)
        paint.solid(limb(X, Y, [(x + side * 6, y + 3), (x + side * 9, y + 7), tip], [3.4, 2.8, 2.2]), PLUSH, 3, only=only)
    head = melt(ellipse(X, Y, x, y - 4, 11.5 / squash, 11 * squash), ellipse(X, Y, x, y + 3, 9, 5), 3)
    paint.solid(head, PLUSH, 9, only=only)
    paint.fill((ellipse(X, Y, x + 5, y - 10, 3.6, 2.8, 0.5) < 0) & only, (238, 158, 92))  # a patch
    for side in (-1, 1):
        paint.solid(ellipse(X, Y, x + side * 4.4, y - 3, 2.7, 2.7), ramp("#1c1826", "#3a3450", "#7c78a0"), 2, only=only)
        paint.fill((np.hypot(X - x - side * 4.4 + 0.8, Y - y + 3.8) < 0.7) & only, (255, 255, 255))
    smile = np.abs(np.hypot((X - x) / 1.2, Y - y - 0.2) - 3.4) < 0.55
    paint.fill(smile & (Y > y + 1.6) & only, INK)


# The chest is seen from the front and a little from the left. Its lid is half a barrel and turns on the back edge.
# In its own space: `across` from the left end, `deep` from the front, `high` above the seam.
CORNER = 207.6, 227.8  # the front left end of the seam
LONG, DEEP, HIGH = 50.6, 34.0, 24.6
AWAY = -18.6 / DEEP, -5.0 / DEEP  # one step deeper goes left and up in the picture
THICK = 2.4
OPEN = 100  # degrees


@lru_cache
def wall_behind_chest():
    """The wall as it looks without the lid: the colors around run together, the strokes come from the wall above."""
    wall = background_now().astype(float)
    around = slice(170, 232), slice(180, 268)
    rows, columns = ROWS[around], COLUMNS[around]
    hole = (rows > 198) & (columns > 186) & (columns < 260)
    solid = drawn(BED)[around] | (rows > 221) & (columns < 260)
    known = ~hole & ~solid
    out = wall[around].copy()
    out[~known] = out[known].mean(axis=0)
    weight = np.where(known | hole, 1.0, 0.0)[..., None]
    for _ in range(3000):
        total = sum(np.roll(out * weight, step, axis) for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
        near = sum(np.roll(weight, step, axis) for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
        out = np.where(hole[..., None], total / np.maximum(near, 1), out)
    mirrored = np.clip(396 - rows, 170, 198)
    soft = sum(wall[mirrored + a, columns + b] for a in range(-3, 4) for b in range(-3, 4)) / 49
    wall[around] = np.where(hole[..., None], out + (wall[mirrored, columns] - soft) * 0.8, wall[around])
    return np.kron(wall.clip(0, 255), np.ones((4, 4, 1)))


def look_at_lid(X, Y, angle):
    """For every sample what of the turned lid is seen there, and which place of the closed lid that is.

    1 outside, 2 left end, 3 rim, 4 inside, 5 right end from inside
    """
    turn = math.radians(angle)
    c, s = math.cos(turn), math.sin(turn)
    kind, places = np.zeros(X.shape, int), np.zeros((3, *X.shape))
    for deep in np.arange(-6, DEEP + HIGH + 6, 0.25):  # from the viewer into the picture
        across = X - CORNER[0] - AWAY[0] * deep
        high = CORNER[1] - Y + AWAY[1] * deep
        back = deep - DEEP
        d, h = back * c - high * s + DEEP, back * s + high * c  # turned back to the closed lid
        u, v = (d - DEEP / 2) / (DEEP / 2), h / HIGH
        round_ = np.hypot(u, v)
        lid = (h >= 0) & (round_ <= 1) & (across >= 0) & (across <= LONG)
        hollow = (np.hypot((d - DEEP / 2) / (DEEP / 2 - THICK), h / (HIGH - THICK)) < 1) & (across > THICK) & (across < LONG - THICK)
        hit = lid & ~hollow & (kind == 0)
        if not hit.any():
            continue
        inner = np.hypot((d - DEEP / 2) / (DEEP / 2 - THICK), h / (HIGH - THICK)) < 1
        look = np.where(across < 0.7, 2, np.where(h < 0.6, 3, np.where(inner, 5, np.where(round_ > 0.96, 1, 4))))
        kind[hit] = look[hit]
        for i, place in enumerate((across, d, h)):
            places[i][hit] = place[hit]
    return kind, places


def edge_of(kind, wide):
    """Samples beside another surface."""
    out = np.zeros(kind.shape, bool)
    padded = np.pad(kind, wide, mode="edge")
    rows, columns = kind.shape
    for step in range(1, wide + 1):
        for down, right in ((step, 0), (-step, 0), (0, step), (0, -step)):
            out |= padded[wide + down : wide + down + rows, wide + right : wide + right + columns] != kind
    return out


def paint_lid(paint, angle, here):
    X, Y = paint.X, paint.Y
    kind, (across, deep, high) = look_at_lid(X, Y, angle)
    inward = DEEP / 2 + (deep - DEEP / 2) * 0.9  # the outline in the picture is not wood
    closed = CORNER[0] + np.clip(across, 0, LONG - 1.5) + AWAY[0] * inward, CORNER[1] - 0.8 - high * 0.93 + AWAY[1] * inward
    paint.fill((kind == 0) & edge_of(kind > 0, 4) & here, INK)
    for look in (1, 2):  # the same wood as in the picture
        paint.picture((kind == look) & here, FULL, closed)
    around = np.degrees(np.arctan2(high / HIGH, (deep - DEEP / 2) / (DEEP / 2)))  # 0 at the hinge, 180 at the front
    paint.fill((kind == 1) & (around < 80) & here, WOOD[2])
    planks = np.clip((around / 30).astype(int), 0, 5)
    shades = np.array([WOOD[0] * 0.8 + WOOD[1] * 0.2, WOOD[0] * 0.4 + WOOD[1] * 0.6, WOOD[1], WOOD[1] * 0.8 + WOOD[2] * 0.2, WOOD[1], WOOD[0] * 0.5 + WOOD[1] * 0.5])
    paint.fill((kind == 4) & here, shades[planks])
    paint.fill((kind == 4) & (around % 30 < 3.4) & here, WOOD[0])
    paint.fill((kind == 5) & here, WOOD[1] * 0.75 + WOOD[2] * 0.25)
    paint.fill((kind == 3) & here, WOOD[3])
    paint.fill((kind == 3) & (deep < THICK) & here, WOOD[4])
    paint.fill((kind != 3) & (kind > 0) & edge_of(kind == 3, 4) & here, INK)


@lru_cache
def chest(opened, up=0.0, lean=0.0, squash=1.0, shake=0.0):
    paint = Paint(CHEST_BOX)
    X, Y = paint.X, paint.Y
    if opened == 0:
        here = ~paint.polygon(BED)
        whole = Paint((0, 0, W, H)).polygon(LID)
        rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((Y, H), (X - shake, W)))
        paint.picture(whole[rows, columns] & here, FULL, (X - shake, Y))
        return paint.frame()
    (x, y), (ax, ay) = CORNER, (AWAY[0] * DEEP, AWAY[1] * DEEP)
    body = paint.polygon([(x + ax, y + ay), (x, y), (x + LONG + 1.4, y), (x + LONG + 1.4, 240), (x + ax, 240)])
    paint.picture((X > 187) & (X < 260) & (Y > 199) & (Y < 228) & ~body, wall_behind_chest())
    inside = paint.polygon([(x, y), (x + LONG, y), (x + LONG + ax, y + ay), (x + ax, y + ay)])
    paint.fill(inside, NIGHT)
    right = limb(X, Y, [(x + LONG, y), (x + LONG + ax, y + ay)], [1.0, 1.0])
    paint.fill((right < 0.9) & ~body, INK)
    paint.fill((right < 0) & ~body, WOOD[2])
    paint_lid(paint, OPEN * opened, ~body)  # the bed in front is a sprite above this one
    if up:
        toy(paint, up, lean, ~body, squash)
    rim = limb(X, Y, [(x + ax, y + ay), (x, y), (x + LONG, y)], [0.7, 0.7, 0.7])
    paint.fill(rim < 0, WOOD[4])
    return paint.frame()


def chest_react():
    out = [chest(0, shake=s) for s in (1, -1, 1, 0)] + [chest(o) for o in (0.2, 0.55)]
    out += [chest(0.85, 12, 0, 1.1), chest(1, 30, 1, 1.2), chest(1, 41, 2, 1.12), chest(1, 38, 1, 0.94)]
    for i in range(1, 30):
        fade = math.exp(-i * 0.05)
        out.append(chest(1, round(32 + 7 * math.cos(i * 0.9) * fade, 1), round(5 * math.sin(i * 0.45) * fade, 1), round(1 + 0.09 * math.cos(i * 0.9 + 0.6) * fade, 2)))
    out += [chest(1, u, 0, 0.94) for u in (22, 10)] + [chest(o) for o in (0.8, 0.45, 0.15)]
    return out + [chest(0), chest(0.06), chest(0)]


# ----------------------------------------------------------- musical shell
NOTES = ((0, 268, 172, 0), (9, 272, 178, 1), (18, 266, 168, 2), (27, 273, 176, 0), (36, 268, 170, 1), (45, 270, 175, 2))
NOTE_COLORS = ((255, 214, 120), (255, 160, 176), (140, 232, 220))


def note(paint, x, y, size, color):
    head = ellipse(paint.X, paint.Y, x, y, 2.7 * size, 2.0 * size, -0.35)
    stem = limb(paint.X, paint.Y, [(x + 2.2 * size, y - 0.6), (x + 2.2 * size, y - 9 * size)], [0.6, 0.6])
    flag = limb(paint.X, paint.Y, [(x + 2.2 * size, y - 9 * size), (x + 5.4 * size, y - 6 * size)], [1.1, 0.6])
    shape = np.minimum(np.minimum(head, stem), flag)
    paint.fill(shape < 1.0, INK)
    paint.fill(shape < 0, color)


def music(turn=0.0, swell=0.0, rock=0.0, time=-1):
    paint = Paint(SHELL_BOX)
    X, Y = paint.X, paint.Y
    metal = ramp("#1c1826", "#4a4450", "#7c7470", "#b4a898")
    a = math.radians(turn)
    hx, hy = CRANK[0] + 2.8 + 1.6 * math.sin(a), CRANK[1] - 8 * math.cos(a)
    paint.solid(limb(X, Y, [(CRANK[0] - 1.6, CRANK[1]), CRANK, (hx, hy)], [1.1, 1.2, 1.0]), metal, 1.4)
    paint.solid(limb(X, Y, [(hx, hy), (hx + 5, hy)], [1.3, 1.7]), WOOD[1:], 1.6)
    x, y = NECK
    far = np.clip((np.hypot(X - x, Y - y) - 8) / 40, 0, 1)
    size, angle = 1 + swell * far, math.radians(rock) * far
    dx, dy = (X - x) / size, (Y - y) / size
    at = x + dx * np.cos(angle) + dy * np.sin(angle), y + dy * np.cos(angle) - dx * np.sin(angle)
    whole = Paint((0, 0, W, H)).polygon(HORN)
    rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((at[1], H), (at[0], W)))
    paint.picture(whole[rows, columns], FULL, at)
    for start, nx, ny, color in NOTES:
        t = (time - start) / 20
        if 0 <= t < 1:
            note(paint, nx - 13 * t + 3 * math.sin(t * 7), ny - 32 * ease(t) + 2, 0.55 + 0.45 * min(1, t * 4) - 0.35 * max(0, t - 0.75) * 4, NOTE_COLORS[color])
    return paint.frame()


def music_react():
    out = []
    for i in range(66):
        power = min(1, i / 5, (65 - i) / 8)
        beat = abs(math.sin(i * math.pi / 4.5))
        out.append(music(i * 360 / 11, round(0.075 * power * beat, 3), round(3 * power * math.sin(i * math.pi / 9), 2), i))
    return out + [music()]


# --------------------------------------------------------------------- pot
@lru_cache
def pot(up, tilt=0.0, foam=0.0, phase=0):
    paint = Paint(POT_BOX)
    X, Y = paint.X, paint.Y
    if foam:
        for k in range(7):
            size = 1.4 + 1.5 * abs(math.sin(k * 2.1 + phase * 0.9))
            y = 174.6 - foam * (1.5 + 3.5 * abs(math.sin(k * 1.3 + phase * 0.6)))
            bubble = ellipse(X, Y, 446 + k * 3.7, y, size * 1.2, size)
            paint.fill((bubble < 0.7) & (Y < 176), (58, 104, 120))
            paint.fill((bubble < 0) & (Y < 176), (150, 222, 220))
            paint.fill(np.hypot(X - 445.4 - k * 3.7, Y - y + size * 0.4) < 0.6, (244, 255, 250))
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    x, y = 457, 174 - up
    at = 457 + (X - x) * c + (Y - y) * s, 174 + (Y - y) * c - (X - x) * s
    whole = Paint((0, 0, W, H)).polygon(POT_LID)
    rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((at[1], H), (at[0], W)))
    paint.picture(whole[rows, columns], FULL, at)
    return paint.frame()


def pot_idle():
    """It simmers: now and then the lid trembles."""
    shake = {30: (0.6, 2), 31: (0, 0), 32: (1.2, -3), 33: (0.4, 1), 34: (1.4, 3), 35: (0, 0), 58: (1, -2), 59: (0, 0), 60: (1, 2)}
    return [pot(*shake.get(i, (0, 0)), 0.35 if i in shake else 0, i % 4) for i in range(84)]


def pot_react():
    out = [pot(u, t, 0.4, i) for i, (u, t) in enumerate(((0.6, 2), (0, -2), (1.4, 3), (0.6, -3)))]
    for i in range(36):
        hop = abs(math.sin(i * math.pi / 9))
        out.append(pot(round(1.5 + 15 * hop * (1 - i / 60), 1), round(14 * math.sin(i * math.pi / 9 + 0.5) * hop, 1), 1.0 if i < 30 else 0.6, i))
    return out + [pot(2, 3, 0.4, 1), pot(0, 0), pot(1, -2), pot(0, 0)]


# -------------------------------------------------------------------- cups
def cups(ups, tilts):
    paint = Paint(CUPS_BOX)
    for x, up, tilt in zip(CUPS, ups, tilts):
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        X, Y = paint.X - x, paint.Y - 140 + up
        at = x + X * c + Y * s, 140 + Y * c - X * s
        dx, dy = np.abs(at[0] - x), at[1]
        cup = (dy > 125.4) & (dy < 140.6) & (dx < np.interp(dy, (126, 133, 140.6), (7.9, 7.9, 4.8)))
        paint.picture(cup, FULL, at)
    return paint.frame()


STILL = cups((0,) * 4, (0,) * 4)


def cups_react():
    """They hop one after another, and back again."""
    out = []
    for i in range(44):
        ups, tilts = [], []
        for k in range(4):
            up = tilt = 0.0
            for start in (k * 4, 38 - k * 4 - 10):
                t = (i - start) / 9
                if 0 < t < 1:
                    up, tilt = 10 * math.sin(math.pi * t), 13 * math.sin(math.tau * t)
            ups.append(up)
            tilts.append(tilt)
        out.append(cups(ups, tilts))
    return out + [STILL]


# --------------------------------------------------------- mother's bedroom
def curtain(time, power, rustle=0.0):
    """The kelp hangs from the frame and moves more the lower it is."""
    paint = Paint(ARCH_BOX)
    X, Y = paint.X, paint.Y
    r, g, b = (FULL[102 * 4 : 270 * 4, 566 * 4 : 630 * 4, i] for i in range(3))
    coral = (r > 130) & (r > g + 55) & (b > 80) & (X > 614) & (Y > 248)
    for shift in range(1, 5):
        coral |= np.roll(coral, shift, 0) | np.roll(coral, -shift, 0) | np.roll(coral, shift, 1) | np.roll(coral, -shift, 1)
    down = np.clip((Y - 106) / 150, 0, 1)
    free = 1 - np.clip((X - 604) / 8, 0, 1) * np.clip((Y - 236) / 10, 0, 1)
    edges = np.clip((X - 570) / 6, 0, 1) * np.clip((628 - X) / 6, 0, 1)
    wave = np.sin(time - Y * 0.045 + X * 0.10) + 0.5 * np.sin(2 * time - Y * 0.07 - X * 0.21)
    quick = np.sin(5 * time - Y * 0.06 + X * 0.05)
    at = X + (power * wave + rustle * quick) * down * free * (0.3 + 0.7 * edges), Y + 0.4 * rustle * down * free * np.sin(5 * time + X * 0.2)
    paint.picture(paint.polygon(ARCH) & ~coral, FULL, at)
    return paint.frame()


def curtain_idle():
    return [curtain(i / 60 * math.tau, 1.7) for i in range(60)]


def curtain_react():
    out = []
    for i in range(48):
        t = i / 48
        out.append(curtain(t * math.tau, 1.7 + 1.5 * math.sin(math.pi * t), 5.0 * math.sin(math.pi * t**0.55) ** 1.4))
    return out


# -------------------------------------------------------------------- fire
def flames(where, points, bottom, high, time, stretch=0.0, sparks=3):
    paint = Paint(where)
    X, Y = paint.X, paint.Y
    h = np.clip((bottom - Y) / high, 0, 1)
    x = X + 1.5 * h * np.sin(0.42 * Y + time) + 0.7 * h * np.sin(0.8 * Y + 2 * time)
    y = bottom - (bottom - Y) / (1 + stretch * np.clip((bottom - Y) / 6, 0, 1))
    y = y + h * (1.3 * np.sin(0.55 * X + time) + 1.0 * np.sin(0.33 * X - 2 * time))
    inside = paint.polygon(points)
    y = np.minimum(y, bottom + 6)
    paint.picture(inside, FULL, (x, y))
    hole = Paint((0, 0, W, H)).polygon(points)
    rows, columns = (np.clip((v * 4).astype(int), 0, n * 4 - 1) for v, n in ((y, H), (x, W)))
    paint.fill(inside & ~hole[rows, columns], NIGHT)  # the stones around do not move with the fire
    glow = np.clip((paint.rgb[..., 0] - 90) / 120, 0, 1)
    light = 1 + glow * (0.09 * np.sin(2 * time + X * 0.2) + 0.06 * np.sin(3 * time - X * 0.13) + 0.12 * stretch)
    paint.rgb = np.clip(paint.rgb * light[..., None], 0, 255)
    middle = where[0] + where[2] / 2
    for k in range(sparks):
        t = (time / math.tau + k / sparks) % 1
        sx, sy = middle + (k * 7.3 % 1 - 0.5) * where[2] * 0.5 + 2 * math.sin(t * 9 + k), bottom - 4 - (high + 14 + 8 * stretch) * t
        paint.fill((np.hypot(X - sx, Y - sy) < 0.9 * (1 - t * 0.5)) & inside, (255, 214, 110) if t < 0.6 else (240, 120, 50))
    return paint.frame()


def fire_idle():
    return [flames(FIRE_BOX, FIRE, 231, 22, i / 36 * math.tau) for i in range(36)]


def fire_react():
    return [flames(FIRE_BOX, FIRE, 231, 22, i / 36 * math.tau * 2, 0.75 * math.sin(math.pi * (i / 36) ** 0.6) ** 1.3, 9) for i in range(36)]


def stove_idle():
    return [flames(STOVE_BOX, STOVE, 226, 12, i / 30 * math.tau, sparks=1) for i in range(30)]


# ------------------------------------------------------------- class photo
# The class, drawn anew pixel by pixel after the pictures of the characters: scaled down they are not readable.
HERO = (
    "....h.h...",
    "...hHHH...",
    "h.HHHHHH..",
    "hhHHHWBWB.",
    "hhHhHWBWB.",
    "h.HhHHHHP.",
    "..PPPPPP..",
    "...PPPP...",
)
BOXFISH = (
    "....G.G....",
    ".YYYYYYYY..",
    ".YYYYYDYG.F",
    ".BWYBWGDGFF",
    ".BWYBWGGGGF",
    ".YYYYYGDGFF",
    ".YKKYYGGG.F",
    ".rrCCrrCC..",
    ".rrCCrrCCr.",
    "..........r",
)
ANGELFISH = (
    ".....AA.",
    "..NNAA..",
    ".ANAN...",
    "AAANANA.",
    "WBANANAA",
    "WAANANA.",
    ".ANAN...",
    "..NNAA..",
    ".....AA.",
)
SEAHORSE = (
    ".VV..",
    ".SSS.",
    "VSBSS",
    ".NWN.",
    "VSCC.",
    ".SCC.",
    ".SS..",
    "..S.S",
    "..SS.",
)
BETTA = (
    "...ORRO..",
    "..RRRO.RR",
    ".URRRRRRO",
    "WBRRRRORR",
    "RRRRRRRRO",
    ".RRRRO.RR",
    "..OROR.RO",
    "..O.RO...",
)
CLASS_COLORS = {
    "H": (240, 152, 44), "h": (206, 92, 34), "P": (250, 236, 206),
    "Y": (184, 200, 44), "G": (124, 166, 46), "D": (38, 104, 84), "F": (150, 186, 76), "r": (190, 48, 38), "C": (250, 236, 206),
    "A": (232, 194, 50), "N": (34, 44, 92),
    "S": (92, 148, 214), "V": (158, 122, 200),
    "R": (214, 44, 40), "O": (140, 22, 40), "U": (240, 190, 70),
    "W": (255, 252, 244), "B": (48, 26, 26), "K": (62, 70, 48),
}  # fmt: skip


def classmate(paint, lines, x, y, only=True):
    """Shows a pupil of the class; x, y is the upper left art pixel."""
    for row, line in enumerate(lines):
        for column, key in enumerate(line):
            if key != ".":
                here = (np.floor(paint.X) == x + column) & (np.floor(paint.Y) == y + row)
                paint.fill(here & only, CLASS_COLORS[key])


def photo():
    paint = Paint(PHOTO_BOX)
    whole = paint.polygon(((214.6, 141.8), (229.6, 141.8), (229.6, 140.4), (234, 140.4), (234, 141.8), (249.6, 141.8), (249.6, 177), (214.6, 177)))
    paint.picture(whole, FULL)
    for lines, x, y in ((ANGELFISH, 221, 149), (SEAHORSE, 229, 149), (BETTA, 234, 149), (HERO, 221, 160), (BOXFISH, 232, 159)):
        classmate(paint, lines, x, y)
    return Image.fromarray(paint.frame())


def photo_icon():
    paint = Paint((0, 0, 27, 27))
    X, Y = paint.X, paint.Y
    board = np.maximum(np.abs(X - 13.5) - 10.5, np.abs(Y - 13.5) - 9)
    paint.solid(board, WOOD[1:], 3)
    paper = np.maximum(np.abs(X - 13.5) - 8, np.abs(Y - 13.5) - 6.4)
    paint.fill(paper < 0.7, WOOD[0])
    paint.fill(paper < 0, (244, 222, 180))
    classmate(paint, HERO, 3, 7, paper < 0)  # only the two friends fit
    classmate(paint, BOXFISH, 11, 10, paper < 0)
    return Image.fromarray(paint.frame())


ANIMATED = {
    "bed": lambda: {"idle": ([bed(0, 0)], FPS, True), "react": (bed_react(), FPS * 2, False)},
    "chest": lambda: {"idle": ([chest(0)], FPS, True), "react": (chest_react(), FPS, False)},
    "music": lambda: {"idle": ([music()], FPS, True), "react": (music_react(), FPS, False)},
    "pot": lambda: {"idle": (pot_idle(), FPS, True), "react": (pot_react(), FPS, False)},
    "cups": lambda: {"idle": ([STILL], FPS, True), "react": (cups_react(), FPS * 2, False)},
    "curtain": lambda: {"idle": (curtain_idle(), FPS, True), "react": (curtain_react(), FPS, False)},
    "fire": lambda: {"idle": (fire_idle(), FPS, True), "react": (fire_react(), FPS, False)},
    "stove": lambda: {"idle": (stove_idle(), FPS, True)},
}
FOLDERS = {
    f"{HOME}/background": {"room": background, "front": front},
    f"{HOME}/photo": {"photo": photo},
    "items": {"class_photo": photo_icon},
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
            save_animations(f"{HOME}/{name}", name, animations())
