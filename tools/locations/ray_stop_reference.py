"""Cuts the stop of the rays out of the user's picture and draws what moves in it.

python tools/locations/ray_stop_reference.py [part ...]

`reference/ray_stop_full.webp` is the picture as the user brought it, `reference/ray_stop.png` the same on its grid
of 960x540, like the library. Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from animation import Paint, ellipse, save_animations
from canvas import ASSETS, enlarge, save_parts
from library_reference import FINE_X, FINE_Y, H, ROWS, SCALE, W, box, coarse, cut, layer, light, looked_up, sparks, star
from reef_reference import grow
from school_corridor_reference import melted, sideways, turned
from to_grid import FINE, crop_wide

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "ray_stop.png").convert("RGB"))
FULL = np.array(crop_wide(Image.open(REFERENCE / "ray_stop_full.webp").convert("RGB")).resize((W * FINE, H * FINE), Image.Resampling.BICUBIC)).astype(float)
STOP = "locations/ray_stop"
FPS = 12

# ---- the bell
BELL_BOX = 118, 218, 92, 108
BELL = (160.4, 226.4), (168.6, 226.4), (170, 233), (175.6, 237.6), (178.4, 246), (179.4, 254), (184, 260), (184, 267), (178, 269.6), (150, 269.6), (144.4, 266.4), (144.4, 262), (150, 255), (151.2, 245), (152, 239), (156, 234), (159.6, 232)  # fmt: skip
ROPE = (158.6, 268), (169.6, 268), (169.6, 274), (167.4, 277.6), (167.6, 302), (169.4, 306), (169.4, 312), (165, 316), (160, 313), (158.6, 306), (161, 301), (161, 278), (158.6, 274)
BELL_PIN, ROPE_PIN = (164.6, 224), (164.6, 270)

# ---- the suitcases, from the lowest to the highest
CASES_BOX = 388, 268, 104, 122
CASES = (
    ((393.6, 351), (396, 346.4), (401, 345), (408, 346), (428, 349.4), (437, 351), (466, 348), (470, 345), (474, 345.4), (481, 347), (484, 351), (484, 377), (480, 381.6), (470, 382), (444, 386), (437, 387.6), (431, 385.6), (415, 381.6), (397, 379.6), (393.6, 376)),
    ((405, 323), (409, 320.4), (420, 319.4), (426, 321.4), (437, 323.4), (452, 322), (461, 320), (468, 321), (470.4, 325), (470.4, 344.6), (466, 347.6), (437, 350.6), (428, 349), (408, 346.4), (405, 343)),
    ((420, 306), (430, 304), (431.6, 300), (434, 298.6), (444, 298.6), (447.4, 303.4), (455, 304), (457.4, 307), (457.4, 319.6), (452, 322), (437, 323.6), (425, 321), (420, 319)),
)  # fmt: skip

# ---- the timetable: its six cards
BOARD_BOX = 468, 230, 98, 74
CARDS = [(x, y, 27.6, 30) for y in (234.4, 270) for x in (472.6, 503.6, 533.8)]

# ---- the bubble machine
MACHINE_BOX = 552, 232, 96, 146
GLOBE = 603.4, 275, 23.4
BALLS = (593, 274.4, 5.4), (604.6, 275.4, 6.4), (591.6, 283.4, 6.0), (617.4, 280.4, 6.8), (604.4, 286.6, 6.8)
GLINT = (611, 260.6), (618, 260), (621, 265), (620, 270), (616, 269), (611.6, 265)
CRANK = (613.4, 311.6), (628, 311), (630.4, 308), (629, 302), (627.6, 297), (631, 293.8), (638, 294), (641, 299), (639.4, 305), (640, 314), (637, 320), (631, 320), (629, 317.4), (617, 320), (613, 318)
CRANK_PIN, OUTLET = (613, 316), (599, 347)

# ---- the lamp
LAMP_BOX = 750, 138, 52, 64
LAMP = (770, 144), (775, 143), (779, 148), (783, 155), (789, 160), (792, 170), (796, 177), (796, 184), (792, 192), (785, 199), (767, 199), (760, 193), (755, 185), (755.6, 177), (761, 169), (761, 162), (766, 156)
LIT_WINDOW = 777, 187, 6.4

# ---- the flag of seaweed
FLAG_BOX = 814, 136, 82, 56

# ---- the road stones: middle and half size
STONES = (210.6, 428, 33, 12), (292.6, 438, 35, 13), (379, 442.6, 36, 13.4), (471, 442.6, 36, 13.4), (557.4, 438, 34.4, 12.6), (636, 428, 32, 12)
STONES_BOX = 174, 412, 500, 48
# What stands before the water on the right, where the light is too golden to tell it by its color
NEAR = (
    LAMP,
    ((764, 197), (788, 197), (788, 208), (781, 212), (781, 262), (771, 262), (771, 212), (764, 208)),
    ((811, 128), (819, 128), (820, 142), (817, 146), (817, 262), (810.6, 262), (810.6, 146), (809, 138)),
    ((464, 221), (499, 220), (500, 208), (508, 201), (524, 201), (534, 208), (536, 220), (571, 221), (571, 262), (464, 262)),
    ((578, 262), (579, 250), (592, 248), (592, 238), (614, 238), (615, 248), (627, 254), (628, 262)),
    ((866, 262), (872, 238), (890, 225), (912, 218), (960, 216), (960, 262)),
)  # fmt: skip
GATE_PLANTS = (860, 262), (870, 230), (890, 195), (916, 172), (940, 140), (960, 130), (960, 262)
WET_SAND = np.array((118, 78, 78))


# -------------------------------------------------------------- background
@lru_cache
def flag_mask():
    r, g, b = (FULL[..., i] for i in range(3))
    green = (g > b + 22) & (r < g + 26) & (FINE_X > 817.4) & (FINE_X < 887) & (FINE_Y > 143) & (FINE_Y < 185)
    dark = (FULL.sum(axis=2) < 250) & (g > b - 6) & (FINE_X > 819) & (FINE_X < 887) & (FINE_Y > 143) & (FINE_Y < 185)
    mask = green | dark
    return ~grow(~grow(mask))


@lru_cache
def background_now():
    """The picture without the parts that move, so that nothing is seen twice."""
    out = PICTURE
    out = melted(out, grow(grow(coarse(flag_mask(), 0.05))) & (np.arange(W) > 818))
    out = sideways(out, grow(coarse(cut(ROPE), 0.05)) & (ROWS > 269), 7)
    out = melted(out, grow(coarse(cut(BELL), 0.05)) & (ROWS > 225))
    out = sideways(out, grow(grow(coarse(cut(CASES[2]), 0.05))) & (ROWS < 319), 3)  # the board is close
    out = sideways(out, grow(grow(coarse(cut(CASES[1]), 0.05))) & (ROWS < 346), 7)
    return without_crank(out)


def without_crank(picture):
    """Behind the crank is plain water, taken from the right of it, and the red side of the machine, taken from below."""
    out, columns = picture.copy(), np.arange(W)
    crank = grow(grow(coarse(cut(CRANK), 0.05)))
    water = crank & ((columns >= 625) | (columns == 624) & (ROWS > 305))
    red = crank & (columns >= 620) & (columns < 624) & (ROWS > 305)
    out[water] = np.roll(picture, -19, axis=1)[water]
    out[red] = np.roll(picture, -15, axis=0)[red]
    return out


def background():
    return layer(background_now())


def front():
    """Everything that stands before the open water: the rays glide past behind it."""
    out = background_now()
    r, g, b = (out[..., i].astype(int) for i in range(3))
    columns = np.arange(W)
    blue = (b > r + 45) & (b > g + 12) & (r + g + b > 250)
    start = np.zeros((H, W), bool)
    start[70, 300:440] = True
    water = blue & (ROWS < 262)
    reached = start
    while True:  # only straight steps, so that nothing leaks through a slanting outline
        bigger = reached | np.roll(reached, 1, 0) | np.roll(reached, -1, 0) | np.roll(reached, 1, 1) | np.roll(reached, -1, 1)
        bigger = bigger & water | start
        if (bigger == reached).all():
            break
        reached = bigger
    open_water = np.where(columns < 445, reached, ROWS < 262) | (ROWS < np.select([columns < 66, columns < 110, columns < 262], [0, 44, 70], 100))
    near = np.logical_or.reduce([coarse(cut(points), 0.3) for points in NEAR])
    near |= coarse(cut(GATE_PLANTS), 0.3) & (r + g + b < 380)
    return layer(out, np.where(open_water & ~near, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------- tools
def decay(i, count):
    return max(0.0, 1 - i / count) ** 1.6


def hop(i, start, length, height):
    t = (i - start) / length
    return 4 * height * t * (1 - t) if 0 < t < 1 else 0.0


# -------------------------------------------------------------------- bell
def bell(angle=0.0, rope=0.0):
    paint = Paint(BELL_BOX)
    at = turned(paint.X, paint.Y, BELL_PIN, angle)
    hangs = turned(at[0], at[1], ROPE_PIN, rope, lag=-rope * 0.012)
    paint.picture(looked_up(cut(ROPE), hangs), FULL, hangs)
    paint.picture(looked_up(cut(BELL), at), FULL, at)
    return paint.frame()


def bell_react():
    out = []
    for i in range(60):
        power = decay(i, 60)
        out.append(bell(round(19 * power * math.sin(i / 14 * math.tau), 1), round(24 * power * math.sin((i - 3.5) / 14 * math.tau) if i > 3 else 0, 1)))
    return [*out, bell()]


# --------------------------------------------------------------- suitcases
def suitcases(middle=(0.0, 0.0), top=(0.0, 0.0)):
    """How high the two upper ones are in the air and how far they are turned."""
    paint = Paint(CASES_BOX)
    paint.picture(cut_here(paint, CASES[0]), FULL)
    lid = (paint.Y > 340) & (paint.Y < 350.4 - np.abs(paint.X - 437) * 0.10) & (paint.X > 407) & (paint.X < 470)
    if middle[0]:
        paint.fill(lid & (paint.Y > 345.4 - np.abs(paint.X - 437) * 0.05), (26, 98, 128))
    for points, (up, angle), pin in ((CASES[1], middle, (437, 340)), (CASES[2], (top[0] + middle[0], top[1]), (438, 314))):
        at = turned(paint.X, paint.Y + up, pin, angle)
        if points is CASES[2] and top[0]:
            shut = turned(paint.X, paint.Y + middle[0], (437, 340), middle[1])
            paint.fill((shut[1] > 319.6) & (shut[1] < 324) & (np.abs(shut[0] - 438) < 19), (196, 124, 34))
        paint.picture(looked_up(cut(points), at), FULL, at)
    return paint.frame()


def cut_here(paint, points):
    return looked_up(cut(points), (paint.X, paint.Y))


def suitcases_react():
    """Somebody has packed too much: they hop, the small one highest, and rock until they stand again."""
    out = []
    for i in range(44):
        middle = hop(i, 2, 9, 7) + hop(i, 13, 7, 3)
        top = hop(i, 3, 14, 20) + hop(i, 18, 8, 6)
        rock = decay(i - 26, 17) * math.sin((i - 26) / 6 * math.tau) if i >= 26 else 0
        out.append(suitcases((round(middle, 1), round(-3 * math.sin(i / 9 * math.pi) * (middle > 0), 1)), (round(top, 1), round(-14 * math.sin((i - 3) / 14 * math.pi) if 3 < i < 17 else 7 * rock, 1))))
    return [*out, suitcases()]


# --------------------------------------------------------------- timetable
def timetable(shown=None):
    """`shown`: for every card its picture and how far it is open, 1 flat to 0 edge on."""
    paint = Paint(BOARD_BOX)
    for i, (x, y, w, h) in enumerate(CARDS):
        inside = (paint.X > x) & (paint.X < x + w) & (paint.Y > y) & (paint.Y < y + h)
        if shown is None or shown[i] == (i, 1.0):
            paint.picture(inside, FULL)
            continue
        card, open_ = shown[i]
        paint.fill(inside, (74, 42, 44))
        paint.fill(inside & (paint.Y < y + 2), (44, 24, 34))
        middle = y + h / 2
        off = paint.Y - middle
        flat = inside & (np.abs(off) < h / 2 * open_)
        sx, sy, _, _ = CARDS[card]
        paint.picture(flat, FULL, (paint.X - x + sx, sy + h / 2 + off / max(open_, 0.05) * 0.95), 0.62 + 0.38 * open_)
    return paint.frame()


def timetable_react():
    """The cards turn over one after another, as at a big station, until every one has its picture again."""
    order, beat = (0, 2, 4, 5, 6), 5
    out = []
    for i in range(3 + 5 * 3 + beat * 4 + 3):
        shown = []
        for k in range(6):
            t = np.clip((i - 2 - 3 * k) / beat, 0, 4)
            turn, part = min(int(t), 3), t - min(int(t), 3)
            step = order[turn] if part < 0.5 else order[turn + 1]
            shown.append(((k + step) % 6, round(abs(math.cos(part * math.pi)), 2)))
        out.append(timetable(shown))
    return [*out, timetable()]


# ---------------------------------------------------------- bubble machine
@lru_cache
def glass():
    """The globe without its balls."""
    out = background_now()
    balls = np.logical_or.reduce([ellipse(FINE_X, FINE_Y, x, y, r + 1.4, r + 1.4) < 0 for x, y, r in (*BALLS, (593, 291, 4), (613, 290, 5))])
    globe = ellipse(FINE_X, FINE_Y, GLOBE[0], GLOBE[1], GLOBE[2] - 1.4, GLOBE[2] - 1.4) < 0
    clear = melted(out, coarse(balls & globe, 0.05))
    return clear.repeat(FINE, axis=0).repeat(FINE, axis=1).astype(float)


def machine(crank=0.0, jumps=None, bubble=None, pop=-1):
    """`jumps`: how high every ball is, `bubble`: place and size of the one that comes out."""
    paint = Paint(MACHINE_BOX)
    if jumps:
        x, y, r = GLOBE
        inside = ellipse(paint.X, paint.Y, x, y, r, r) < 0
        paint.picture(ellipse(paint.X, paint.Y, x, y, r - 1.4, r - 1.4) < 0, glass())
        for (bx, by, br), (side, up, turn) in zip(BALLS, jumps):
            at = turned(paint.X - side, paint.Y + up, (bx, by), turn)
            ball = ellipse(at[0], at[1], bx, by, br + 0.5, br + 0.5) < 0
            paint.fill(ball & inside, (58, 104, 156))
            paint.picture((ellipse(at[0], at[1], bx, by, br - 0.5, br - 0.5) < 0) & inside, FULL, at)
        paint.picture(cut_here(paint, GLINT), FULL)
    at = turned(paint.X, paint.Y, CRANK_PIN, crank)
    paint.picture(looked_up(cut(CRANK), at), FULL, at)
    if bubble:
        x, y, r = bubble
        off = np.hypot(paint.X - x, paint.Y - y)
        paint.fill(np.abs(off - r + 0.7) < 0.8, (214, 250, 255))
        paint.fill((np.abs(off - r + 2.0) < 0.6) & (paint.Y - y + paint.X - x > r * 0.4), (120, 214, 240))
        paint.fill(ellipse(paint.X, paint.Y, x - r * 0.38, y - r * 0.40, r * 0.24, r * 0.18) < 0, (255, 255, 255))
    sparks(paint, pop, 578, 246, ((214, 250, 255), (255, 255, 255)), 8, 12, 8, 0.0)
    return paint.frame()


def machine_react():
    """Two turns of the crank, the balls jump about, and a large bubble comes out and floats up until it bursts."""
    out = []
    for i in range(72):
        crank = 720 * float(np.clip((i - 1) / 25, 0, 1)) ** 1.2 if i < 26 else 0.0
        jumps = []
        for k in range(5):
            power = max(0.0, math.sin(np.clip((i - 3) / 34, 0, 1) * math.pi)) ** 0.7
            jumps.append((round(4 * power * math.sin(i * 0.5 + k * 1.7), 1), round(13 * power * abs(math.sin(i * 0.34 + k * 1.1)), 1), round(70 * power * math.sin(i * 0.3 + k), 0)))
        bubble = None
        if 24 <= i < 34:
            bubble = OUTLET[0], OUTLET[1] - (i - 24) * 0.2, 1.5 + 0.62 * (i - 24)
        elif 34 <= i < 62:
            t = (i - 34) / 27
            bubble = round(OUTLET[0] - 21 * min(1.0, 2 * t) + 2.4 * math.sin(i * 0.5) * t, 1), round(OUTLET[1] - 2 - 99 * t**1.2, 1), 7.6
        out.append(machine(crank, jumps if 3 < i < 37 else None, bubble, i - 62))
    return [*out, machine()]


# -------------------------------------------------------------------- lamp
def lamp(lit):
    paint = Paint(LAMP_BOX)
    paint.picture(cut_here(paint, LAMP), FULL)
    if lit:
        x, y, r = LIT_WINDOW
        near = np.clip(1.25 - np.hypot(paint.X - x, (paint.Y - y) * 0.9) / 34, 0, 1)
        light(paint, paint.alpha.copy(), near, (70, 56, 8))
        paint.fill(ellipse(paint.X, paint.Y, x, y, r, r) < 0, (255, 226, 112))
        paint.fill(ellipse(paint.X, paint.Y, x, y, r * 0.6, r * 0.6) < 0, (255, 252, 216))
    return paint.frame()


def save_lamp():
    folder = ASSETS / STOP / "lamp"
    folder.mkdir(parents=True, exist_ok=True)
    for name, lit in (("lamp_unlit", False), ("lamp_lit", True)):
        enlarge(Image.fromarray(lamp(lit)), SCALE).save(folder / f"{name}.png", optimize=True)


# -------------------------------------------------------------------- flag
def flag():
    out = []
    for i in range(32):
        paint = Paint(FLAG_BOX)
        t = np.clip((paint.X - 819) / 66, 0, 1.2)
        a = i / 32 * math.tau
        lift = 4.6 * t**1.2 * np.sin(a - 4.2 * t) + 1.8 * t * np.sin(2 * a - 7 * t)
        at = paint.X + 2.0 * t**2 * np.cos(a - 4.2 * t) - 0.6 * t, paint.Y - lift
        paint.picture(looked_up(flag_mask(), at), FULL, at)
        out.append(paint.frame())
    return out


# ------------------------------------------------------------- road stones
@lru_cache
def stone_shape(k):
    x, y, rx, ry = STONES[k]
    r, b = FULL[..., 0], FULL[..., 2]
    return (ellipse(FINE_X, FINE_Y, x, y, rx, ry) < 0) & ((r - b < 62) | (FULL.sum(axis=2) < 300) | (ellipse(FINE_X, FINE_Y, x, y, rx - 4, ry - 3) < 0))


@lru_cache
def stone(k, down, shine):
    """One stone in a box of its own: how deep it is pressed into the sand and how bright it shines."""
    x, y, rx, ry = STONES[k]
    paint = Paint((int(x) - 40, STONES_BOX[1], 80, STONES_BOX[3]))
    if down:
        paint.fill(looked_up(stone_shape(k), (paint.X, paint.Y)), WET_SAND)
    at = paint.X, paint.Y - down
    pressed = looked_up(stone_shape(k), at) & (paint.Y < y + ry + 0.6)
    paint.picture(pressed, FULL, at)
    if shine:
        flat = ellipse(paint.X, paint.Y, x, y - 1.5 + down, rx - 2, ry - 3.4)
        light(paint, pressed & (flat < 0), np.full(flat.shape, shine * 0.6), (40, 80, 92))
        for i in range(3):
            star(paint, x - 18 + 18 * i, y - 4 + down - 3 * (i == 1), 3.4 * shine)
    return paint.frame()


def stones(moves):
    frame = np.zeros((STONES_BOX[3], STONES_BOX[2], 4), np.uint8)
    for k, (down, shine) in enumerate(moves):
        one, left = stone(k, down, shine), int(STONES[k][0]) - 40 - STONES_BOX[0]
        start, end = max(left, 0), min(left + 80, STONES_BOX[2])
        one, place = one[:, start - left : end - left], frame[:, start:end]
        place[one[..., 3] > 0] = one[one[..., 3] > 0]
    return frame


def stones_react():
    """They light up one after another, like keys somebody plays on, and then all together."""
    out = []
    for i in range(48):
        moves = []
        for k in range(6):
            t = (i - 2 - 4 * k) / 9
            key = math.sin(t * math.pi) if 0 < t < 1 else 0.0
            end = math.sin((i - 33) / 13 * math.pi) if 33 < i < 46 else 0.0
            moves.append((round(3 * key), round(max(key, end), 1)))
        out.append(stones(moves))
    return [*out, stones([(0, 0)] * 6)]


# -------------------------------------------------------------------- parts
def animated(name, idle, react):
    return lambda: save_animations(f"{STOP}/{name}", name, {"idle": ([idle()], 1, True), "react": (react(), FPS, False)}, SCALE)


PARTS = {
    "background": lambda: save_parts({f"{STOP}/background": {"ray_stop": background, "front": front}}, [], scale=SCALE),
    "bell": animated("bell", bell, bell_react),
    "suitcases": animated("suitcases", suitcases, suitcases_react),
    "timetable": animated("timetable", timetable, timetable_react),
    "bubble_machine": animated("bubble_machine", machine, machine_react),
    "stones": animated("stones", lambda: stones([(0, 0)] * 6), stones_react),
    "flag": lambda: save_animations(f"{STOP}/flag", "flag", {"idle": (flag(), 10, True)}, SCALE),
    "lamp": save_lamp,
}

if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
