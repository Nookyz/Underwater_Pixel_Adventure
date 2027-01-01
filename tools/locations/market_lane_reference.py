"""Cuts the market lane out of the user's picture and draws what moves in it.

python tools/locations/market_lane_reference.py [part ...]

`reference/market_lane_full.webp` is the picture as the user brought it, `reference/market_lane.png` the same on its
grid of 960x540, like the library. Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from animation import Paint, ellipse, save_animations
from canvas import save_parts
from library_reference import COLUMNS, FINE_X, FINE_Y, H, ROWS, SCALE, W, coarse, cut, layer, light, looked_up, star
from reef_reference import grow
from school_corridor_reference import melted, sideways, turned
from to_grid import FINE, crop_wide

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "market_lane.png").convert("RGB"))
FULL = np.array(crop_wide(Image.open(REFERENCE / "market_lane_full.webp").convert("RGB")).resize((W * FINE, H * FINE), Image.Resampling.BICUBIC)).astype(float)
LANE = "locations/market_lane"
FPS = 12

# ---- the signs: board, its two chains, where they hang and where the board begins, clean wood left and right
SIGNS = {
    "sign_pretzel": dict(
        box=(126, 100, 100, 88),
        board=((139.4, 129), (145, 121), (205, 120.8), (211.6, 127), (211.6, 170.6), (204, 178.6), (148, 180), (139.4, 172)),
        chains=(((149.4, 110), (159.4, 110), (159.6, 118), (158.4, 122.4), (150, 122.4), (149.4, 117)), ((190.6, 109), (199.6, 109), (199.6, 122), (190.8, 122))),
        hangs=(109, 121), wood=((144, 147.6), (200, 203.6)), reach=4,
    ),
    "sign_scissors": dict(
        box=(412, 162, 82, 80),
        board=((424.6, 185.6), (430, 180.8), (476, 180.8), (481.2, 186.6), (481.2, 230), (475.6, 236.4), (430, 236.4), (424.6, 230.6)),
        chains=(((433.8, 170.2), (441.4, 170.2), (441.4, 182), (434.4, 182)), ((465, 170.2), (472, 170.2), (472, 182), (465, 182))),
        hangs=(170, 181), wood=((431, 434.6), (472.6, 476)), reach=3,
    ),
    "sign_teapot": dict(
        box=(794, 142, 88, 82),
        board=((807.2, 172), (813, 166), (864.4, 166), (870.2, 172), (870.2, 211), (863.6, 217), (814, 217), (807.2, 210.4)),
        chains=(((818, 153.8), (825.2, 153.8), (825.2, 167), (818, 167)), ((852, 153.8), (860.2, 153.8), (860.2, 167), (852, 167))),
        hangs=(153, 166), wood=((812.6, 815.6), (863, 865.6)), reach=1,
    ),
}  # fmt: skip
PRETZEL = 173.8, 149.4
RIVET = 453.8, 207.6
BLADES = (
    ((441.4, 188), (446.4, 187), (455, 201), (458.6, 207), (461.4, 213.4), (468, 213.6), (471.4, 220), (470.4, 226), (464, 229), (458, 226), (456.4, 217), (452.6, 210.4), (449, 206), (441.4, 196)),
    ((466.4, 188), (461.4, 187), (452.8, 201), (449, 207), (446.4, 213.4), (439.6, 213.6), (436, 220), (437.4, 226), (443, 229), (449.6, 226), (451.2, 217), (455, 211.4), (459, 206), (466.4, 196)),
)  # fmt: skip
TEAPOT = (816, 184), (822, 182.6), (827.6, 188.6), (828, 183), (834.6, 178.4), (835, 173.4), (842.6, 173.4), (843.4, 178.4), (850, 183), (851, 183.6), (857, 181.4), (862.6, 186), (862.6, 192), (858.6, 198.6), (853, 201), (849.6, 206), (848.6, 208.8), (830.6, 208.8), (828.6, 205.6), (822.6, 201.6), (819.6, 196), (819.6, 190), (816, 187.4)  # fmt: skip
LID, POT_MIDDLE, SPOUT = 185, (839, 196), (818, 182)

# ---- the toys in the window
WINDOW_BOX = 138, 206, 150, 104
BOAT = (168, 236), (173, 236), (174, 239.6), (183, 239.6), (183, 245.4), (175, 245.4), (196.4, 279), (196.4, 283), (174.6, 283), (174.6, 286.4), (184, 285.6), (198.2, 286.6), (198.2, 293.4), (194.4, 296), (188, 305), (159, 305), (152, 296), (147.4, 293.4), (147.4, 286.8), (167.4, 286), (167.4, 283), (151, 282.6), (151.6, 277), (166.8, 251), (166.8, 245), (163, 244.6), (163, 239.4), (168, 239)  # fmt: skip
TOP = (212.6, 282), (218.4, 282), (218.8, 288), (224, 290.6), (226.2, 296), (224.4, 300), (219.4, 303), (218, 305.4), (211, 305.4), (209, 303), (204.4, 300), (202.8, 295), (206, 290.4), (211.4, 288)  # fmt: skip
WHALE = (231.6, 284), (236, 279.4), (243, 276.6), (250, 276.6), (257, 279.6), (262, 286), (267, 285.6), (268.6, 283), (263.6, 279), (262.8, 275), (266, 273.4), (270, 275), (273, 277), (276, 274.4), (279.2, 276), (278.6, 282.4), (274, 285), (273, 293), (268, 299), (262, 303.4), (240, 304.6), (233.4, 300), (231.2, 294)  # fmt: skip
KEY = (243.4, 271), (246, 268.8), (251.8, 268.8), (253, 272), (251.4, 274.8), (251, 278), (245.8, 278), (245.8, 275), (243.6, 274.4)
SHELF = 304

# ---- the fruit cart: the fruits that jump
CART_BOX = 428, 284, 170, 118
FRUITS = (471.6, 306.4, 5.6), (522.6, 307.6, 6.6), (497, 306.8, 5.8), (537, 311.6, 5.6), (487, 311.4, 5.0)
WHOLE = (469.3, 329.4, 5.7), (527.5, 328.2, 6.0), (500.3, 329.2, 5.7), (527.5, 328.2, 6.0), (500.3, 329.2, 5.7)  # of the same kind, seen whole
RUNAWAY = 1  # the one that falls out of the cart

# ---- the lanterns on the rope
LAMPS = (396.3, 110.6), (457.8, 128), (521, 138.8), (586.2, 144.6), (652.2, 145.2), (714.8, 139.8), (773.5, 131.8)
LAMP_R = 16.8
GARLAND_BOX = 370, 90, 430, 78


# -------------------------------------------------------------- background
@lru_cache
def lamp_mask(k):
    x, y = LAMPS[k]
    return (ellipse(FINE_X, FINE_Y, x, y, LAMP_R, LAMP_R) < 0) & (FINE_Y > y - 14.6)


@lru_cache
def fruit_mask(k):
    x, y, r = FRUITS[k]
    return ellipse(FINE_X, FINE_Y, x, y, r, r) < 0


def without_toys(picture):
    """The wall behind the toys goes on down to the shelf; the dark line of the shelf must not run into it."""
    wall, clean = picture.copy(), (144, 200, 229, 280)  # columns between the toys
    for c in range(3):
        wall[SHELF : SHELF + 8, :, c] = np.interp(np.arange(W), clean, [picture[294:300, x - 1 : x + 2, c].mean() for x in clean])
    toy = np.logical_or.reduce([cut(points) for points in (BOAT, TOP, WHALE, KEY)])
    wall = melted(wall, grow(grow(coarse(toy, 0.05))) & (ROWS < SHELF))
    return np.where((ROWS < SHELF)[..., None], wall, picture)


@lru_cache
def background_now():
    """The picture without the parts that move, so that nothing is seen twice."""
    out = PICTURE
    for sign in SIGNS.values():
        hole = np.logical_or.reduce([cut(points) for points in (sign["board"], *sign["chains"])])
        out = sideways(out, coarse(hole, 0.05), sign["reach"])
    out = without_toys(out)
    for k in range(len(FRUITS)):
        hole = grow(coarse(fruit_mask(k), 0.05))
        out = sideways(out, hole & (ROWS < FRUITS[k][1]), 3)
        out = melted(out, hole & (ROWS >= FRUITS[k][1]))
    for k in range(len(LAMPS)):
        out = melted(out, grow(coarse(lamp_mask(k), 0.05)) & (ROWS > LAMPS[k][1] - 14))
    return out


def background():
    return layer(background_now())


def front():
    """Everything that stands before the open water: the fish pass behind it."""
    out = background_now()
    r, g, b = (out[..., i].astype(int) for i in range(3))
    region = (ROWS < 250) & (COLUMNS > 200) & (COLUMNS < 880)
    start = np.zeros((H, W), bool)
    start[70, 420:760] = True
    water = spread(start, (b > r + 45) & (b > g + 12) & (r + g + b > 230) & region)
    water |= (ROWS < 58) & (COLUMNS > 345) & (COLUMNS < 850)  # the bright surface
    for k in range(len(LAMPS)):
        water |= coarse(lamp_mask(k), 0.05)
    solid = spread(~region & ~water, ~water)  # what is not joined to a house or the ground is far away, like lit windows
    return layer(out, np.where(solid, 255, 0).astype(np.uint8))


def spread(start, allowed):
    """Only straight steps, so that nothing leaks through a slanting outline."""
    reached = start
    while True:
        bigger = reached | np.roll(reached, 1, 0) | np.roll(reached, -1, 0) | np.roll(reached, 1, 1) | np.roll(reached, -1, 1)
        bigger = bigger & allowed | start
        if (bigger == reached).all():
            return reached
        reached = bigger


# ------------------------------------------------------------------- tools
def decay(i, count):
    return max(0.0, 1 - i / count) ** 1.6


def part(i, start, length):
    """From 0 to 1 while the frames of a part run."""
    return float(np.clip((i - start) / length, 0, 1))


def bubble(paint, x, y, r):
    off = np.hypot(paint.X - x, paint.Y - y)
    paint.fill(np.abs(off - r + 0.6) < 0.75, (214, 250, 255))
    if r > 2.6:
        paint.fill(ellipse(paint.X, paint.Y, x - r * 0.35, y - r * 0.38, r * 0.26, r * 0.22) < 0, (255, 255, 255))


# ------------------------------------------------------------------- signs
@lru_cache
def pretzel_mask():
    r, g, b = (FULL[..., i] for i in range(3))
    x, y = PRETZEL
    hull = ellipse(FINE_X, FINE_Y, x, y, 26.6, 20.6) < 0
    return hull & ((r - b > 128) | (r + g + b < 250))


@lru_cache
def empty_board(name):
    """The picture with the bare wood of a board: every row goes on from its clean ends."""
    out = FULL.copy()
    (a, b), (c, d) = SIGNS[name]["wood"]
    points = SIGNS[name]["board"]
    top, bottom = min(y for _, y in points) + 7, max(y for _, y in points) - 7.4
    left, right = round(b * FINE), round(c * FINE)
    share = np.linspace(0, 1, right - left)[:, None]
    for y in range(round(top * FINE), round(bottom * FINE)):
        out[y, left:right] = out[y, round(a * FINE) : left].mean(axis=0) * (1 - share) + out[y, right : round(d * FINE)].mean(axis=0) * share
    return out


def sign(name, swing=0.0, emblem=None):
    """The board hangs on two chains, so it glides to the side without turning. `emblem` draws what moves on the wood."""
    s = SIGNS[name]
    paint = Paint(s["box"])
    y0, y1 = s["hangs"]
    at = paint.X - swing * np.clip((paint.Y - y0) / (y1 - y0), 0, 1), paint.Y + 0.10 * abs(swing) * (paint.Y > y1 - 4)
    for points in s["chains"]:
        paint.picture(looked_up(cut(points), at), FULL, at)
    paint.picture(looked_up(cut(s["board"]), at), empty_board(name) if emblem else FULL, at)
    for points in s["chains"]:  # the hooks reach over the edge of the board
        paint.picture(looked_up(cut(points), at), FULL, at)
    if emblem:
        emblem(paint, at)
    return paint.frame()


def swing(i, size, beat, count):
    return round(size * decay(i, count) * math.sin(i / beat * math.tau), 1)


def pretzel_react():
    """The pretzel turns like a wheel, twice around, and overshoots a little."""
    out = []
    for i in range(48):
        t = part(i, 3, 32)
        angle = 720 * (1 - (1 - t) ** 2.4) + 9 * math.sin(max(i - 35, 0) / 5 * math.tau) * decay(i - 35, 13) * (i > 35)

        def wheel(paint, at):
            turn = turned(*at, PRETZEL, angle % 360)
            paint.picture(looked_up(pretzel_mask(), turn), FULL, turn)

        out.append(sign("sign_pretzel", swing(i, 5, 15, 48), wheel if t > 0 else None))
    return [*out, sign("sign_pretzel")]


def scissors_react():
    """Three quick snips in the air and a slow one."""
    out = []
    for i in range(44):
        close = sum(math.sin(math.pi * part(i, a, n)) for a, n in ((4, 5), (10, 5), (16, 5), (25, 11)))

        def snip(paint, at):
            for points, side in zip(BLADES, (1, -1)):
                turn = turned(*at, RIVET, side * 23 * close)
                paint.picture(looked_up(cut(points), turn), FULL, turn)

        out.append(sign("sign_scissors", swing(i, 5, 13, 44), snip if close > 0.01 else None))
    return [*out, sign("sign_scissors")]


def teapot_react():
    """It rocks as if it boiled, the lid hops, and bubbles come out of the spout."""
    out = []
    for i in range(56):
        power = math.sin(math.pi * part(i, 2, 40)) ** 0.6 if 2 < i < 42 else 0.0
        tilt, hop = -9 * power + 3 * power * math.sin(i * 1.1), 3.6 * power * abs(math.sin(i * 0.62))

        def boil(paint, at):
            turn = turned(*at, POT_MIDDLE, tilt)
            pot = looked_up(cut(TEAPOT), turn)
            lid = np.abs(turn[0] - 839) < 11.4
            paint.picture(pot & ~(lid & (turn[1] < LID)), FULL, turn)
            if hop > 0.4:
                paint.fill((np.abs(turn[0] - 839) < 10.4) & (turn[1] > LID - hop - 0.8) & (turn[1] < LID + 0.6), (14, 34, 84))
            up = turn[0], turn[1] + hop
            paint.picture(looked_up(cut(TEAPOT), up) & lid & (up[1] < LID), FULL, up)

        frame_paint = sign("sign_teapot", swing(i, 4, 14, 56), boil if power else None)
        steam = Paint(SIGNS["sign_teapot"]["box"])
        for k in range(8):
            t = (i - 8 - 4 * k) / 17
            if 0 < t < 1:
                bubble(steam, SPOUT[0] - 3 - 6 * t + 2.4 * math.sin(k * 2 + t * 7), SPOUT[1] - 2 - 33 * t, (1.8 + 0.8 * (k % 3)) * min(1, 0.5 + 2 * t))
        over = steam.frame()
        out.append(np.where(over[..., 3:] > 0, over, frame_paint))
    return [*out, sign("sign_teapot")]


# ------------------------------------------------------------------ window
def toys(boat=(0.0, 0.0), top=None, whale=(0.0, 0.0), key=1.0, spray=-1):
    """`boat`: height and tilt; `top`: way to the side, tilt and how far it has spun; `whale`: height and tilt."""
    paint = Paint(WINDOW_BOX)
    at = turned(paint.X, paint.Y + boat[0], (173, 300), boat[1])
    paint.picture(looked_up(cut(BOAT), at), FULL, at)
    side, tilt, spun = top or (0.0, 0.0, None)
    at = turned(paint.X - side, paint.Y, (214.6, 305), tilt)
    shape = looked_up(cut(TOP), at)
    if spun is not None:  # the stripes run around: every row takes its colors from another side
        wide = 10.4 * np.sqrt(np.clip(1 - ((at[1] - 295) / 9.4) ** 2, 0.02, 1))
        around = np.arcsin(np.clip((at[0] - 214.6) / wide, -1, 1)) / math.pi + 0.5
        striped = shape & (np.abs(at[1] - 295) < 6) & (np.abs(at[0] - 214.6) < wide - 1.2)
        paint.picture(shape, FULL, at)
        seen = 1 - np.abs((around + spun) % 2 - 1)  # there and back, so that no seam shows
        paint.picture(striped, FULL, (214.6 + (seen - 0.5) * 2 * (wide - 1.8), at[1]))
    else:
        paint.picture(shape, FULL, at)
    at = turned(paint.X, paint.Y + whale[0], (252, 304), whale[1])
    if key > 0.98:
        paint.picture(looked_up(cut(KEY), at), FULL, at)
    else:
        thin = 248.4 + (at[0] - 248.4) / max(abs(key), 0.22), at[1]
        paint.picture(looked_up(cut(KEY), thin), FULL, thin)
    paint.picture(looked_up(cut(WHALE), at), FULL, at)
    for k in range(26):  # the fountain: drops fly up and fall to both sides
        t = (spray - k * 0.9) / 13
        if 0 < t < 1:
            way = (k * 5 % 9 - 4) / 4
            drop = ellipse(paint.X, paint.Y, 248.4 + way * 17 * t, 268 - 88 * t * (1 - t) * (0.75 + 0.25 * (k % 3)) + 26 * t * t, 2.3, 2.6) < 0
            paint.fill(drop, ((226, 250, 255), (120, 220, 255), (170, 240, 255))[k % 3])
    return paint.frame()


def toys_react():
    """The boat rides on waves nobody sees, the top spins, and the wound-up whale jumps and blows a fountain."""
    out = []
    for i in range(80):
        power = math.sin(math.pi * part(i, 1, 66)) ** 0.7 if 1 < i < 67 else 0.0
        sail = round(2.6 * power * (0.5 + 0.5 * math.sin(i * 0.42)), 1), round(8 * power * math.sin(i * 0.42 + 1), 1)
        top = None
        if 2 < i < 70:
            spun, slow = part(i, 2, 66), decay(i - 48, 22) if i > 48 else 1.0
            way = 5 * math.sin(math.pi * 2 * spun)
            wobble = (3 + 9 * (i > 48) * (1 - slow)) * math.sin(i * (0.5 + 0.2 * (i > 48))) * min(1, (70 - i) / 8)
            top = round(way, 1), round(wobble, 1), round(16 * (1 - (1 - spun) ** 1.7), 2)
        key = math.cos((i - 4) / 6 * math.pi) if 4 < i < 28 else 1.0
        jump = 6 * abs(math.sin((i - 28) / 7 * math.pi)) if 28 <= i < 42 else 0.0
        tilt = -7 * math.sin((i - 28) / 7 * math.pi) if 28 <= i < 42 else -3 * math.sin(math.pi * part(i, 42, 30)) if 42 <= i < 72 else 0.0
        out.append(toys(sail, top, (round(jump, 1), round(tilt, 1)), key, i - 42 if i >= 42 else -1))
    return [*out, toys()]


# -------------------------------------------------------------------- cart
def fruits(places=None):
    """`places`: how far every fruit is from its pile and how far it has turned."""
    paint = Paint(CART_BOX)
    order = [k for k in range(len(FRUITS)) if k != RUNAWAY] + [RUNAWAY]
    for k in order:
        x, y, _ = FRUITS[k]
        side, up, turn = places[k] if places else (0.0, 0.0, 0.0)
        if side or up:  # in the air one sees all of it
            wx, wy, wr = WHOLE[k]
            off = np.hypot(paint.X - x - side, paint.Y - y + up)
            paint.fill(off < wr + 0.9, (48, 24, 44))
            paint.picture(off < wr - 0.2, FULL, turned(paint.X - side - x + wx, paint.Y + up - y + wy, (wx, wy), turn))
        else:
            paint.picture(looked_up(fruit_mask(k), (paint.X, paint.Y)), FULL)
    return paint.frame()


def fruits_react():
    """They jump on the heap; one leaps out, bounces on the paving and finds the way back."""
    out = []
    # the way of the runaway: frame, x, y; between two points it flies in an arc of the given height
    way = ((4, 0, 0, 0), (17, 45, -78, 9), (25, 52, -79, 15), (30, 55, -80, 5), (38, 55, -80, 0), (56, 0, 0, 13))
    for i in range(62):
        places = []
        for k in range(len(FRUITS)):
            if k == RUNAWAY:
                side = up = 0.0
                for (a, x0, y0, _), (b, x1, y1, high) in zip(way, way[1:]):
                    if a <= i < b:
                        t = (i - a) / (b - a)
                        side, up = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 4 * high * t * (1 - t)
                        if (a, b) == (4, 17):  # first over the edge of the cart, then down
                            up = y1 * t**2.2 + 4 * 8 * t * (1 - t)
                        if (a, b) == (38, 56):
                            up = y0 * (1 - t) ** 2.2 + 4 * high * t * (1 - t)
                places.append((round(side, 1), round(up, 1), round(side * 9, 0)))
            else:
                up = sum(4 * high * t * (1 - t) for a, n, high in ((1 + k, 11, 11 - k), (13 + k, 8, 5), (55 + k, 7, 4)) for t in [(i - a) / n] if 0 < t < 1)
                places.append((0.0, round(up, 1), round(14 * math.sin(i * 0.7 + k), 0) if up else 0.0))
        out.append(fruits(places))
    return [*out, fruits()]


# ----------------------------------------------------------------- garland
@lru_cache
def lamp(k, bright, angle, twinkle):
    """One lantern in a box of its own; `bright`: 0 out, 1 as in the picture, above that a flash."""
    x, y = LAMPS[k]
    paint = Paint((int(x) - 24, GARLAND_BOX[1], 48, GARLAND_BOX[3]))
    at = turned(paint.X, paint.Y, (x, y - 17), angle)
    mask = looked_up(lamp_mask(k), at)
    paint.picture(mask, FULL, at, 0.40 + 0.60 * min(bright, 1))
    if bright < 1:  # dark glass is a little blue
        paint.rgb[mask] += np.array((4, 10, 26)) * (1 - bright)
    if bright > 1:
        light(paint, mask, np.clip(1.3 - np.hypot(paint.X - x, paint.Y - y) / 15, 0, 1) * (bright - 1), (120, 120, 110))
    if twinkle:
        for sx, sy, size in ((-13, -9, 5.0), (14, 8, 4.0), (0, 0, 6.0)):
            star(paint, x + sx, y + sy, size * twinkle)
    return paint.frame()


def garland(states):
    frame = np.zeros((GARLAND_BOX[3], GARLAND_BOX[2], 4), np.uint8)
    for k, state in enumerate(states):
        one, left = lamp(k, *state), int(LAMPS[k][0]) - 24 - GARLAND_BOX[0]
        place = frame[:, left : left + 48]
        place[one[..., 3] > 0] = one[one[..., 3] > 0]
    return frame


def garland_react():
    """The lanterns go out one after another, light up again in turn, and at the end all flash together."""
    out = []
    for i in range(74):
        states = []
        for k in range(len(LAMPS)):
            off, on = part(i, 1 + 3 * k, 3), part(i, 28 + 4 * k, 3)
            flash = 1 - part(i, 31 + 4 * k, 9) if i >= 31 + 4 * k else 0.0
            together = math.sin(math.pi * part(i, 62, 10))
            bright = 1 - off + on + max(flash if on == 1 else 0, together)
            twinkle = max(math.sin(math.pi * part(i, 30 + 4 * k, 7)), together)
            angle = 7 * decay(i - 28 - 4 * k, 26) * math.sin((i - 28 - 4 * k) / 11 * math.tau) if i >= 28 + 4 * k else 0.0
            states.append((round(bright, 1), round(angle * min(1, (73 - i) / 8), 0), round(twinkle, 1)))
        out.append(garland(states))
    return [*out, garland([(1.0, 0.0, 0.0)] * len(LAMPS))]


# -------------------------------------------------------------------- parts
def animated(name, idle, react):
    return lambda: save_animations(f"{LANE}/{name}", name, {"idle": ([idle()], 1, True), "react": (react(), FPS, False)}, SCALE)


PARTS = {
    "background": lambda: save_parts({f"{LANE}/background": {"market_lane": background, "front": front}}, [], scale=SCALE),
    "sign_pretzel": animated("sign_pretzel", lambda: sign("sign_pretzel"), pretzel_react),
    "sign_scissors": animated("sign_scissors", lambda: sign("sign_scissors"), scissors_react),
    "sign_teapot": animated("sign_teapot", lambda: sign("sign_teapot"), teapot_react),
    "toys": animated("toys", toys, toys_react),
    "fruits": animated("fruits", fruits, fruits_react),
    "garland": animated("garland", lambda: garland([(1.0, 0.0, 0.0)] * len(LAMPS)), garland_react),
}

if __name__ == "__main__":
    for name in sys.argv[1:] or PARTS:
        PARTS[name]()
