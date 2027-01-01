"""Cuts the library out of the user's picture and draws what moves in it.

python tools/locations/library_reference.py [part ...]

`reference/library_full.webp` is the picture as the user brought it, `reference/library.png` the same on its grid.
This is the first location on a grid of 960x540, as the user decided: an art pixel is 2x2 screen pixels here.
Coordinates are art pixels of the view. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from animation import INK, Paint, ease, ellipse, limb, save_animations
from canvas import save_parts
from reef_reference import grow
from school_corridor_reference import fade, melted, sideways, turned
from to_grid import FINE, crop_wide

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "library.png").convert("RGB"))
H, W = PICTURE.shape[:2]
FULL = np.array(crop_wide(Image.open(REFERENCE / "library_full.webp").convert("RGB")).resize((W * FINE, H * FINE), Image.Resampling.BICUBIC)).astype(float)
ROWS, COLUMNS = np.mgrid[:H, :W]
FINE_Y, FINE_X = ((v + 0.5) / FINE for v in np.mgrid[: H * FINE, : W * FINE])
LIBRARY = "locations/library"
SCALE = 2  # screen pixels per art pixel
MARGIN = 24, 12  # art pixels around the view that are never seen
FPS = 12

# ---- the globe
GLOBE = 198.3, 264.2, 41.6
AXIS = math.radians(-19)
GLOBE_BOX = 152, 212, 92, 98
PIN = (182, 211), (198, 211), (198, 225), (194, 227.5), (185, 227.5), (182, 224)

# ---- the ladder
LEFT_RAIL = (306, 88), (286.2, 200), (268, 300), (257.5, 358)
RIGHT_RAIL = (341, 84), (331, 150), (321.8, 200), (308.7, 300), (300, 358)
RUNGS = ((306, 336, 94.5), (302, 332, 116.8), (298, 328, 137.6), (294, 326, 158.2), (290, 322, 179.2), (286, 319, 200.4), (283, 315, 222.4), (279, 312, 244.4), (275, 308, 266.6), (271, 304, 289.6), (266, 300, 313), (262, 297, 335.8), (262, 294, 359.6))
KNOBS = (305.5, 89, 7.6, 8.4), (342, 84.6, 7.6, 8.2), (257.2, 364, 9.6, 9.6), (300.4, 364.3, 10.4, 9.8)
# behind it, from the top: where a board is seen left and right of the ladder, the shelf that is laid out anew,
# a clean piece of the board, the books that stand there; None is a gap, "lost" the place of the book that hides there
SHELVES = (
    ((295, 92), (352, 85), (297, 345), (352, 398), ()),
    ((280, 144), (346, 138), (297, 347), (398, 440), ("plum", "blue", "green", "purple")),
    ((262, 192), (334, 188), (286, 336), (334, 400), ("olive", "brown", "pair", "teal", None)),
    ((256, 241), (328, 237), (269, 328), (328, 392), ("crimson", "violet", "green", "red", "purple")),
    ((256, 286), (322, 285), (265, 323), (324, 392), ("blue", "brown", "olive", "gold", "green")),
    ((314, 338), (340, 338), (253, 318), (314, 360), ("orange", "violet", None, "moss", "lost", "teal")),
)
SPINES = {  # left, right, top, bottom
    "plum": (412, 428, 93, 134), "purple": (337, 348, 153, 187), "crimson": (348, 360, 155, 187), "blue": (329, 339, 203, 236), "teal": (339, 347, 208, 236),
    "olive": (347, 359, 205, 236), "gold": (411, 425, 206, 236), "violet": (324, 336, 251, 284), "pair": (336, 348, 255, 284), "green": (406, 418, 253, 284),
    "red": (438, 448, 253, 284), "brown": (351, 361, 303, 337), "moss": (399, 413, 300, 337), "orange": (417, 431, 297, 337),
}  # fmt: skip
LADDER_BOX = 246, 74, 186, 302
LADDER_GOES = 76

# ---- the cabinet
CABINET_BOX = 462, 212, 80, 122
GLASS = (467, 219), (522, 219), (522, 317), (518, 311.6), (471, 311.6), (467, 317)
BLUE_BOOK = (477, 264.6), (512, 265.4), (514.4, 268.4), (513.8, 274), (509.6, 312.4), (508, 313.4), (472, 312.8), (470, 310.6), (470.4, 303), (475.4, 268)
STAR = 492.4, 285.6, 13.2
LOCK = (524.4, 274), (537, 274), (538, 276), (538, 287), (536.6, 288.8), (525, 288.8), (524, 287)
LOCK_HANGS = 531, 275

# ---- on and beside the counter
BELL_BOX = 562, 264, 50, 48
BELL = (584.6, 292.4), (585, 288.6), (587.4, 286.6), (589.8, 288.6), (590, 292.4), (595, 294.6), (597.4, 298.6), (597.6, 301.8), (599.2, 303.4), (599, 306.2), (576, 306.2), (575.8, 303.4), (578, 301.6), (578.8, 296.6), (581, 293.8)
STACK_BOX = 690, 296, 92, 96
STACK = (  # from the lowest book to the highest
    ((704.4, 372), (708, 369), (764, 368), (766.6, 369.6), (766.4, 373.4), (764.6, 375), (764.6, 381.6), (767, 385), (746, 389.4), (732, 389.6), (704.4, 384.6)),
    ((707.6, 354), (760, 352), (764, 354.6), (762.6, 362), (762.2, 369.4), (709.6, 370.4), (710, 360), (707.8, 357)),
    ((711, 341), (763, 341), (765.8, 344), (765.8, 352), (752, 354), (712.6, 353.6), (713, 345)),
    ((714, 328.6), (761.6, 328.2), (762.4, 332.4), (760, 334), (760, 341), (713.6, 341.4), (712.6, 336), (713, 331)),
    ((717, 315.8), (757, 315.8), (759.4, 319), (759, 327.4), (756, 329.2), (718.6, 329.2), (718.8, 320)),
)

# ---- the corner for reading; the librarian has brought his own armchair, see tools/characters/octopus_librarian.py
CHAIR_BACK = (
    (803, 308), (798, 300), (796, 290), (797, 281), (803, 274), (811, 270.6), (812.4, 263), (819, 258.4), (825, 257.6), (831, 259), (834, 254),
    (842, 250), (850, 249), (858, 251.6), (863, 258), (872, 257), (879, 262), (883, 270.4), (890, 272), (896.4, 280), (898.4, 290), (893, 302), (888, 308), (882, 330), (808, 330),
)  # fmt: skip
LAMP_BOX = 862, 186, 98, 112
SHADE = (
    (898, 252), (892, 248), (885, 240), (883.6, 233), (886, 228), (891.4, 225), (892, 219), (899, 214.4), (903.6, 214), (907, 209.6), (914, 208.4),
    (920.6, 210), (923.6, 214), (930, 214), (936, 220), (937, 226), (942, 230), (943.6, 237), (941, 243), (931, 251), (929, 255), (925, 258), (902, 258),
)  # fmt: skip

# ---- the lamps shaped like jellyfish: the middle, where the glass begins, its rim, how far the arms reach
JELLYFISH = {"jelly_left": (193.4, 50, 79.6, 120), "jelly_middle": (493, 45.4, 75.8, 117), "jelly_right": (806.6, 60.4, 90.6, 133)}

# ---- the shining books: middle, half size, light and dark color
BOOKS = {
    "book_wave": ((378.6, 123.6), (10.2, 13), (150, 255, 240), (24, 132, 160)),
    "book_sun": ((549, 118.6), (11.6, 14.2), (255, 240, 150), (190, 108, 30)),
    "book_night": ((654, 178), (10.6, 12.8), (246, 200, 255), (110, 50, 176)),
    "book_tide": ((608.6, 224.6), (10.8, 13), (150, 255, 240), (24, 132, 160)),
}
PAGE, PAGE_SHADE = np.array((255, 250, 226)), np.array((214, 196, 176))


# ---- the door: the leaf that is taken away, and what of the corridor is seen (screen pixels there)
LEAF = (91.6, 372), (91.6, 214), (94, 203), (101, 193), (113, 190), (126, 189), (139, 196), (141, 216), (142, 280), (148, 288), (148, 301), (142, 306), (142, 376), (128, 376)
# where the front of the frame ends on the right, at the wall and at its depth; the picture shows it only above the leaf
FRAME_OUTER = (184, 190, 196, 204, 212, 222), (107, 109, 110.6, 112.4, 113.4, 114)
FRAME_INNER = (184, 190, 196, 204, 212, 222), (97.4, 99.4, 100.8, 102, 102.7, 103)
POST_EDGE = 117
CORRIDOR_AT, CORRIDOR_SIZE = (437, 737), 0.42
FLOOR_LINE = 317

# ---- the window, and the red, green and blue of its water at dusk and by day: corals, deep, middle, light
WINDOW = ((COLUMNS - 217) / 44) ** 2 + ((ROWS - 105) / 49) ** 2 < 1
WATER = ((15, 21, 26, 42), (61, 74, 86, 110)), ((72, 101, 127, 140), (136, 196, 214, 228)), ((117, 180, 199, 211), (185, 231, 239, 244))


# ------------------------------------------------------------------- tools
@lru_cache
def cut(points):
    image = Image.new("1", (W * FINE, H * FINE))
    ImageDraw.Draw(image).polygon([(x * FINE, y * FINE) for x, y in points], fill=1)
    return np.array(image)


def coarse(mask, share=0.2):
    return mask.reshape(H, FINE, W, FINE).mean(axis=(1, 3)) > share


def box(left, top, right, bottom):
    return (COLUMNS >= left) & (COLUMNS < right) & (ROWS >= top) & (ROWS < bottom)


def looked_up(mask, at):
    rows, columns = (np.clip((v * FINE).astype(int), 0, n * FINE - 1) for v, n in ((at[1], H), (at[0], W)))
    return mask[rows, columns]


def light(paint, mask, amount, color):
    """Adds light of a color to what is painted already."""
    amount = (np.floor(np.clip(amount, 0, 1) * 12) / 12)[..., None]
    paint.rgb = np.where(mask[..., None] & paint.alpha[..., None], np.clip(paint.rgb + amount * np.array(color, float), 0, 255), paint.rgb)


def star(paint, x, y, size, color=(255, 252, 226)):
    dx, dy = np.abs(paint.X - x), np.abs(paint.Y - y)
    paint.fill((dx * dy < 0.22 * size) & (dx + dy < size), color)


def sparks(paint, i, x, y, colors, count=9, reach=24.0, life=16, fall=0.10):
    """Stars that fly apart; `i` counts frames since they left."""
    if not 0 <= i < life:
        return
    for k in range(count):
        a = k * 2.4 + 0.4
        far = reach * (0.45 + 0.55 * ((k * 7) % 5) / 4) * (1 - (1 - i / life) ** 2)
        star(paint, x + math.cos(a) * far, y + math.sin(a) * far * 0.8 + fall * i * i * 0.3, 3.8 * fade(i, life) + 0.8, colors[k % len(colors)])


# -------------------------------------------------------------- background
@lru_cache
def ladder_mask():
    X, Y = FINE_X, FINE_Y
    mask = np.zeros(X.shape, bool)
    part = np.s_[74 * FINE : 376 * FINE, 244 * FINE : 354 * FINE]
    X, Y = X[part], Y[part]
    rails = np.minimum(limb(X, Y, LEFT_RAIL, [4.9] * len(LEFT_RAIL)), limb(X, Y, RIGHT_RAIL, [5.2] * len(RIGHT_RAIL))) < 0
    rungs = np.logical_or.reduce([(X > a) & (X < b) & (Y > y) & (Y < y + 7.6) for a, b, y in RUNGS])
    knobs = np.logical_or.reduce([ellipse(X, Y, *knob) < 0 for knob in KNOBS])
    mask[part] = rails | rungs | knobs
    return mask


@lru_cache
def jelly_mask(name):
    """The shining glass: the dome and the arms, told from what is behind them by their brightness."""
    x, top, rim, bottom = JELLYFISH[name]
    r, g, b = (FULL[..., i] for i in range(3))
    bright = (r > 118) & (b > 178) if name == "jelly_middle" else (g > 158) & (b > 158)
    dome = (np.abs(FINE_X - x) < 28) & (FINE_Y > top) & (FINE_Y <= rim)
    arms = (np.abs(FINE_X - x) < 19.4) & (FINE_Y > rim) & (FINE_Y < bottom)
    dome &= ellipse(FINE_X, FINE_Y, x, rim - 5, 27, rim - 3 - top) < 0
    return dome, bright & arms


def daylight(picture):
    """The water in the window as bright as in the other windows of the school; the picture has it as at dusk."""
    r, g, b = (picture[..., i].astype(int) for i in range(3))
    dome = grow(coarse(jelly_mask("jelly_left")[0], 0.05))
    water = WINDOW & (b > r + 50) & ~dome
    out = picture.copy()
    for i, (dusk, day) in enumerate(WATER):
        out[..., i] = np.where(water, np.interp(picture[..., i], dusk, day), picture[..., i])
    return out


@lru_cache
def opening():
    """What is seen through the door, row by row; its edge is smooth, without the crumbs of the picture."""
    r, b = (PICTURE[..., i].astype(int) for i in (0, 2))
    mask = np.zeros((H, W), bool)
    rows, edges = range(165, 372), []
    for y in rows:
        cool = np.flatnonzero(b[y, 16:84] > r[y, 16:84] - 12) + 16
        edges.append((cool[0], cool[-1]) if y < FLOOR_LINE - 8 and len(cool) > 3 else (None, None))
    known = [(y, *edge) for y, edge in zip(rows, edges) if edge[0] is not None]
    left = np.minimum.accumulate([np.median([k[1] for k in known[max(0, i - 2) : i + 3]]) for i in range(len(known))])
    right = np.maximum.accumulate([np.median([k[2] for k in known[max(0, i - 2) : i + 3]]) for i in range(len(known))])
    left, right = (np.convolve(np.pad(v.astype(float), 5, "reflect", reflect_type="odd"), np.ones(11) / 11, "valid") for v in (left, right))
    for (y, *_), a, c in zip(known, left, right):
        mask[y, round(max(a, 20)) : round(min(c, 78)) + 1] = True
    mask[known[-1][0] + 1 : 366, 20:79] = True
    return mask


def framed(out):
    """One unbroken dark line around the opening, and wood right beside it instead of crumbs of the old view."""
    inside = opening()
    line = grow(inside) & ~inside & (ROWS < 366)
    plant = (PICTURE[..., 1].astype(int) > PICTURE[..., 0].astype(int) + 8) & (ROWS > 346)
    line &= ~plant
    out = out.copy()
    beyond = grow(grow(grow(inside))) & ~inside & ~line & (ROWS < 366) & ~plant
    for y, x in zip(*np.nonzero(beyond)):
        red, green, blue = (int(v) for v in out[y, x])
        if blue > red - 18 or red + green + blue < 150:
            out[y, x] = out[y, x + (4 if x > 50 else -4)]
    out[line] = INK
    return out


def corridor_seen(out):
    """Through the door one sees the wall across the corridor: its window, the coats and bags and the bench."""
    full = Image.open(REFERENCE / "school_corridor_full.webp").convert("RGB")
    k = full.width / 1920  # their pixels per screen pixel
    step = SCALE / CORRIDOR_SIZE  # screen pixels of the corridor per art pixel here
    left, top, wide, high = 18, 160, 63, FLOOR_LINE - 160
    x0, y0 = CORRIDOR_AT[0] - wide / 2 * step, CORRIDOR_AT[1] - high * step
    x0, y0, x1, y1 = (v * k for v in (x0, max(y0, 0), x0 + wide * step, CORRIDOR_AT[1]))
    view = np.array(full.resize((wide, high), Image.Resampling.LANCZOS, (x0, y0, x1, y1))).astype(float)
    view = view * 0.88 + np.array((196, 190, 222)) * 0.12  # a little haze, it is farther away
    seen = opening() & (ROWS < FLOOR_LINE)
    laid = out.copy()
    laid[top : top + high, left : left + wide] = view.astype(np.uint8)
    out = np.where(seen[..., None], laid, out)
    # the floor there: what lay under the corals, and the shadow of the bench
    floor = opening() & (ROWS >= FLOOR_LINE) & (ROWS < FLOOR_LINE + 5)
    out = np.where(floor[..., None], out[np.clip(2 * FLOOR_LINE + 10 - ROWS, 0, H - 1), COLUMNS], out)
    shade = floor & (ROWS < FLOOR_LINE + 3) & (COLUMNS > 20) & (COLUMNS < 78)
    return np.where(shade[..., None], out * 0.80, out).astype(np.uint8)


def without_leaf(out):
    """The door opens into the corridor: here are only the frame, the post beside it, the wall and the floor."""
    source = out.copy()
    leaf = grow(coarse(cut(LEAF), 0.02))
    out = source.copy()
    new = source.copy()
    rows = np.arange(H)
    # the wall: the shades of a clean piece of it, in the color it has right beside the leaf
    beside = source[:, 143:146].astype(float).mean(axis=1)
    for a, b in ((284, 310),):  # not the knob
        beside[a:b] = np.linspace(beside[a - 1], beside[b], b - a)
    beside = np.array([beside[max(y - 7, 196) : y + 8].mean(axis=0) if y > 190 else beside[y] for y in rows])
    patch = source[168:206, 152:186].astype(float)
    patch -= patch.mean(axis=(0, 1))
    for y in range(188, 354):
        turn = (y - 188) % 76
        new[y, 112:150] = np.clip(beside[min(y, 350)] + np.pad(patch[turn if turn < 38 else 75 - turn], ((0, 4), (0, 0)), "reflect") * 0.8, 0, 255)
    for y in range(354, 364):  # the skirting board
        new[y, 112:150] = source[y, [143 + abs((x % 20) - 10) for x in range(112, 150)]]
    for y in range(188, 206):  # without a seam to the wall above the leaf
        share = (y - 187) / 19
        new[y, 120:150] = new[y, 120:150] * share + source[375 - y, 120:150] * (1 - share)
    for y in range(184, 364):  # the post goes on down to the floor
        turn = (y - 184) % 60
        new[y, 105:POST_EDGE] = source[150 + (turn if turn < 30 else 59 - turn), 105:POST_EDGE]
        new[y, POST_EDGE] = INK
        new[y, POST_EDGE + 1 : POST_EDGE + 4] = new[y, POST_EDGE + 1 : POST_EDGE + 4] * np.array((0.70, 0.82, 0.92))[:, None]
    # the frame: its depth of two boards, then its front with the wood of its left side; every edge is one line
    for y in range(184, 369):
        outer, inner = (round(float(np.interp(y, *edge))) for edge in (FRAME_OUTER, FRAME_INNER))
        turn = (y - 184) % 116
        row = 262 + (turn if turn < 58 else 115 - turn)
        if y >= 231:
            new[y, 80:91] = source[row, 80:91]
        for x in range(91, inner):
            grain = (0, 5, -4, 3, 7, -3, 2, -6)[x % 8] + (4 if (y + x * 37) % 97 < 26 else 0)  # the wood runs upright
            new[y, x] = np.array((86, 47, 48)) + grain - 1.6 * (x - 91)
        new[y, 91] = (58, 30, 36)
        for x in range(inner + 1, outer):
            t = (x - inner - 1) / max(outer - inner - 2, 1)
            new[y, x] = source[row, round(16 - 9 * t)]
        new[y, inner + 1] = np.minimum(new[y, inner + 1] * 1.0 + np.array((34, 26, 14)), 255)  # the light edge
        new[y, outer - 1] = new[y, outer - 1] * 0.74
        new[y, [inner, outer]] = INK
        if y < 364:
            new[y, outer + 1] = new[y, outer + 1] * 0.7
    new[366, 80:103] = INK
    new[367:369, 80:102] = source[372:374, 80:102]
    new[368, 103:115] = INK
    # the floor: lit below the line where the light from the corridor ends, in the shadow above it
    for y in range(364, 379):
        for x in range(80, 152):
            if x < 115 and y <= (368 if x >= 103 else 366):
                continue
            lit = y > 370 + 0.28 * (x - 115)
            new[y, x] = source[757 - y, x] if lit else source[y, 146 + abs(x % 28 - 14)]
    frame = leaf | (COLUMNS >= 80) & (COLUMNS < 104) & (ROWS > 230) & (ROWS < 369)
    return np.where(frame[..., None], new, out)


def board_top(x, guess):
    """The first bright row of a shelf board in this column of the picture."""
    tone = PICTURE[:, x - 2 : x + 3].astype(float).sum(axis=(1, 2))
    rows = range(round(guess) - 4, round(guess) + 5)
    return max(rows, key=lambda y: tone[y] + tone[y + 1] + tone[y + 2] - tone[y - 1] - tone[y - 2] - tone[y - 3])


def behind_ladder(out):
    """The ladder rolls away, so there are whole shelves behind it: boards like their right ends, books like other books."""
    source, out = PICTURE, out.copy()
    wall = np.median(source[296:301, 365:385].reshape(-1, 3), axis=0)
    lines = []
    for (x0, y0), (x1, y1), *_ in SHELVES:
        y0, y1 = board_top(x0, y0), board_top(x1, y1)
        lines.append(lambda x, x0=x0, y0=y0, x1=x1, y1=y1: round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)))
    for number, (_, _, (start, end), _, books) in enumerate(SHELVES):
        for x in range(start, end):  # the empty shelf, darkest under the board above it
            above = lines[number - 1](x) + 10 if number else 73
            floor = lines[number](x)
            if number == 0 and 313 <= x < 334:
                continue  # seen between the knobs of the ladder
            for y in range(above, floor):
                out[y, x] = wall * (0.8 if y - above < 4 else 1.0)
        x = start + 1
        for name in books:
            if name in (None, "lost"):
                x += 7 if name is None else 12  # see library_books.py
                continue
            left, right, top, bottom = SPINES[name]
            floor = lines[number](x + (right - left) // 2) - 1
            right = min(right, left + end - x)
            shade = 0.70 + 0.16 * (x - start) / (end - start)  # the corner behind the ladder lies in shadow
            out[floor - (bottom - top) : floor, x : x + right - left] = source[top:bottom, left:right] * shade
            x += right - left
    for number, ((x0, _), (x1, _), _, (clean, until), _) in enumerate(SHELVES[:-1]):  # the lowest books stand on the base
        wide = until - clean
        for x in range(x0 + 2, x1 + 1):
            turn = (x1 - x) % (2 * wide)
            column = clean + (turn if turn < wide else 2 * wide - 1 - turn)
            top, there = lines[number](x), board_top(column, lines[number](column))
            out[top - 1 : top + 10, x] = source[there - 1 : there + 10, column] * (0.84 + 0.16 * (x - x0) / (x1 - x0))
    for x in range(253, 313):  # the base
        out[336:367, x] = source[336:367, 314 + abs((312 - x) % 88 - 44)]
    return out


@lru_cache
def background_now():
    out = framed(corridor_seen(without_leaf(PICTURE)))
    # no crumb of the ladder stays: rungs from above and below, then the rails from both sides
    hole = grow(grow(coarse(ladder_mask(), 0.05)))
    hole[2:] |= hole[:-2].copy()  # the shadows of the rungs
    rails = np.zeros(hole.shape, bool)
    for y in range(76, 375):
        for rail in (LEFT_RAIL, RIGHT_RAIL):
            middle = np.interp(y, *zip(*[(b, a) for a, b in rail]))
            rails[y, round(middle) - 9 : round(middle) + 9] = True
    knobs = coarse(np.logical_or.reduce([ellipse(FINE_X, FINE_Y, *knob) < 2.5 for knob in KNOBS]), 0.05)
    rungs = hole & ~rails & ~knobs
    turned_over = sideways(out.transpose(1, 0, 2), rungs.T, 7).transpose(1, 0, 2)
    out = sideways(turned_over, (hole & rails) | knobs, 7)
    gold = (hole | knobs) & (out[..., 0] > 150) & (out[..., 2] < 100)  # crumbs of the ladder in what was laid over it
    out = sideways(out, grow(gold), 3)
    out[365:376, 246:312] = PICTURE[365:376, 322:388]  # the floor without the shadow of the wheels
    out = behind_ladder(out)
    for (x, y), (rx, ry), _, dark in BOOKS.values():  # the empty places of the shining books
        gap = box(round(x - rx), round(y - ry), round(x + rx), round(y + ry))
        shade = np.clip((ROWS - y + ry) / (2 * ry), 0, 1)[..., None]
        out = np.where(gap[..., None], (np.array((40, 29, 50)) * (1.15 - 0.35 * shade) + np.array(dark) * 0.10), out).astype(np.uint8)
    for name, (x, top, rim, bottom) in JELLYFISH.items():
        arms = grow(grow(coarse(jelly_mask(name)[1], 0.08))) & (ROWS >= math.ceil(rim))
        if name == "jelly_left":  # the left panes of the window are like the right ones
            panes = arms & (COLUMNS >= 175)
            out = np.where(panes[..., None], out[:, np.clip(435 - np.arange(W), 0, W - 1)], out)
            arms &= ~panes
        out = sideways(out, arms, 3)
    out = daylight(sideways(out, box(190, 114, 199, 123), 6))
    # behind the blue book its glow goes on
    book = grow(coarse(cut(BLUE_BOOK), 0.05)) & (ROWS < 312)
    out = np.where(book[..., None], melted(out, book), out)
    lock = grow(coarse(cut(LOCK), 0.05))
    for y in np.flatnonzero(lock.any(axis=1)):
        off = (y - 273) % 24
        out[y] = np.where(lock[y][:, None], out[291 + (off if off < 12 else 23 - off)], out[y])
    out = sideways(out, grow(coarse(cut(BELL), 0.05)), 8)
    # behind the stack: the end of the counter, like its other end, then the shelf
    stack = grow(coarse(np.logical_or.reduce([cut(points) for points in STACK]), 0.05))
    side = stack & (ROWS < 375)
    mirrored = out.copy()
    for x in range(700, 756):
        mirrored[:, x] = out[:, 569 + 755 - x]
    for x in range(756, 772):
        mirrored[:, x] = out[:, 769 + 769 - x]
    out = np.where(side[..., None], mirrored, out)
    out = sideways(out, stack & ~side, 8)
    # where the empty armchair peeks out behind the librarian: the shelf goes on, below it the wood and the floor
    out[260:334, 784:808] = out[260:334, 758:782]
    out[:360] = sideways(out, box(780, 334, 897, 360), 12)[:360]
    under = np.arange(780, 897)
    out[360:375, 780:897] = out[360:375, 768 + np.abs((under - 768) % 22 - 11)]  # the floor left of it, not the foot of the lamp
    shadow = ellipse(COLUMNS, ROWS, 842, 373, 60, 8) < 0
    return np.where((shadow & (ROWS >= 361))[..., None], out * 0.76, out).astype(np.uint8)


def layer(picture, alpha=None):
    x, y = MARGIN
    whole = np.pad(picture, ((y, y), (x, x), (0, 0)), "symmetric")
    if alpha is None:
        return Image.fromarray(whole)
    return Image.fromarray(np.dstack([whole, np.pad(alpha, ((y, y), (x, x)), "constant", constant_values=255)]).astype(np.uint8))


def background():
    return layer(background_now())


def front():
    """Everything before the window."""
    out = background_now()
    r, g = out[..., 0].astype(int), out[..., 1].astype(int)
    panes = WINDOW & (g > r + 75) & (g > 168) & ~grow(coarse(jelly_mask("jelly_left")[0], 0.05))
    return layer(out, np.where(panes, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------- globe
def globe(turn):
    """The front half of the ball, turned around its slanting axis; the back is made of the front."""
    paint = Paint(GLOBE_BOX)
    x, y, r = GLOBE
    u, v = (paint.X - x) / r, (paint.Y - y) / r
    inside = u * u + v * v < 1
    depth = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
    c, s = math.cos(AXIS), math.sin(AXIS)
    across, along = u * c + v * s, v * c - u * s
    # only the middle of the picture is sharp enough to be turned: beyond 60 degrees it is laid out once more, twice as wide
    round_there = np.sqrt(np.clip(1 - along * along, 0.0001, 1))
    around = (np.degrees(np.arctan2(across, depth)) - turn + 180) % 360 - 180
    around = np.where(np.abs(around) > 60, np.sign(around) * (180 - np.abs(around)) / 2, around)
    across = round_there * np.sin(np.radians(around))
    u, v = across * c - along * s, along * c + across * s
    far = np.maximum(np.hypot(u, v) / 0.93, 1)
    shown = (x + u / far * r, y + v / far * r) if turn % 360 else (paint.X, paint.Y)
    paint.picture(inside, FULL, shown)
    paint.picture(looked_up(cut(PIN), (paint.X, paint.Y)), FULL)
    return paint.frame()


def globe_react():
    """Three turns, slower and slower, and a little back at the end."""
    count = 62
    out = [globe(0), globe(-6), globe(-10)]
    out += [globe(round(-10 + 1098 * (1 - (1 - i / count) ** 2.4), 1)) for i in range(1, count + 1)]
    return out + [globe(a) for a in (1088, 1086, 1083, 1081, 1080)]


# ------------------------------------------------------------------ ladder
def ladder(go=0.0, lean=0.0, hop=0.0):
    paint = Paint(LADDER_BOX)
    X, Y = turned(paint.X - go, paint.Y + hop, (279, 366), lean)
    paint.picture(looked_up(ladder_mask(), (X, Y)), FULL, (X, Y))
    for i in (2, 3):  # the wheels turn
        x, y, rx, ry = KNOBS[i]
        a = go / 9
        x += 9 if i == 3 else 0
        for k in (0, math.pi):
            paint.fill(np.hypot(X - x - 4.4 * math.cos(a + k), Y - y - 4.8 * math.sin(a + k)) < 1.1, (104, 56, 20))
    return paint.frame()


def ladder_react():
    """Rolls away along the shelves, bumps, thinks it over and rolls home."""
    out = [ladder(), ladder(0, -0.6), ladder(-2, -1.0), ladder(-2, -0.6)]
    for i in range(1, 25):
        t = ease(i / 24)
        out.append(ladder(round(-2 + (LADDER_GOES + 2) * t), round(1.4 * math.sin(i / 24 * math.pi), 1), i // 2 % 2))
    out += [ladder(LADDER_GOES - 3, 1.6), ladder(LADDER_GOES - 6, 0.8), ladder(LADDER_GOES - 5, -0.6), ladder(LADDER_GOES - 4)]
    out += [ladder(LADDER_GOES - 4)] * 8 + [ladder(LADDER_GOES - 4, a) for a in (-0.6, 0.6, -0.6, 0.6)]
    for i in range(1, 27):
        t = ease(i / 26)
        out.append(ladder(round((LADDER_GOES - 4) * (1 - t)), round(-1.4 * math.sin(i / 26 * math.pi), 1), i // 2 % 2))
    return out + [ladder(-2, -0.8), ladder(1, 0.5), ladder(0, -0.2), ladder()]


# ----------------------------------------------------------------- cabinet
def cabinet(high=0.0, needle=0.0, glow=0.0, rattle=0.0, wave=0.0):
    paint = Paint(CABINET_BOX)
    glass = looked_up(cut(GLASS), (paint.X, paint.Y))
    paint.picture(glass, clean_glass())
    x, y, r = STAR
    halo = np.clip(1.15 - np.hypot((paint.X - x) / 42, (paint.Y - (288 - high)) / 54), 0, 1)
    light(paint, glass, halo * glow, (120, 92, 34))
    at = turned(paint.X, paint.Y + high, (x, 300), wave)
    book = looked_up(cut(BLUE_BOOK), at) & (looked_up(cut(GLASS), (paint.X, paint.Y)) | (paint.Y > 300))
    paint.picture(book, FULL, at)
    near = np.hypot(at[0] - x, at[1] - y)
    spun = turned(*at, (x, y), needle)
    paint.picture(book & (near < r), FULL, spun)
    light(paint, book & (near < r), glow * np.clip(1.2 - near / r, 0, 1), (120, 100, 40))
    lock_at = turned(paint.X, paint.Y, LOCK_HANGS, rattle)
    paint.picture(looked_up(cut(LOCK), lock_at), FULL, lock_at)
    return paint.frame()


@lru_cache
def clean_glass():
    return np.kron(background_now(), np.ones((FINE, FINE, 1))).astype(float)


def cabinet_idle():
    """The light breathes and the needle of the compass trembles."""
    out = []
    for i in range(48):
        t = i / 48 * math.tau
        out.append(cabinet(needle=round(5 * math.sin(3 * t) * math.sin(t) ** 2, 1), glow=round(0.16 + 0.16 * math.sin(t), 2)))
    return out


def cabinet_react():
    """The book rises, its compass races and points somewhere; the lock rattles, but it stays shut."""
    out = []
    for i in range(84):
        up = ease(min(i / 14, 1)) * (1 - ease(min(max(i - 62, 0) / 14, 1)))
        bob = 1.5 * math.sin(i / 5) * up
        needle = 900 * ease(min(i / 40, 1)) + (20 * math.exp(-(i - 40) / 9) * math.sin((i - 40) * 0.9) if i > 40 else 0)
        needle = needle + 180 * ease(min(max(i - 64, 0) / 14, 1))
        glow = 0.16 + 0.84 * up
        rattle = 16 * math.sin(i * 2.1) * math.exp(-(((i - 26) / 7) ** 2)) + 12 * math.sin(i * 2.1) * math.exp(-(((i - 48) / 5) ** 2))
        out.append(cabinet(round(17 * up + bob, 1), round(needle % 360, 1), round(glow, 2), round(rattle, 1), round(2.5 * math.sin(i / 7) * up, 1)))
    return out + [cabinet(glow=0.16)]


# -------------------------------------------------------------------- bell
def bell(high=0.0, lean=0.0, press=0.0, ring=-1.0):
    paint = Paint(BELL_BOX)
    X, Y = turned(paint.X, paint.Y + high, (587.4, 305), lean)
    knob = Y < 292.6
    shown = np.where(knob, Y - press, Y)
    mask = looked_up(cut(BELL), (X, shown)) & ~(knob & (shown < 280))
    paint.picture(mask, FULL, (X, shown))
    if ring >= 0:
        for k in range(3):
            r = 13 + ring * 2.2 + k * 5
            angle = np.degrees(np.arctan2(-(paint.Y - 296), np.abs(paint.X - 587.4)))
            if r < 27:
                paint.fill((np.abs(np.hypot(paint.X - 587.4, paint.Y - 296) - r) < 0.75) & (angle > 8) & (angle < 46), (255, 232, 150))
    return paint.frame()


def bell_react():
    out = [bell(), bell(press=2.4), bell(press=2.4)]
    for i in range(30):
        power = math.exp(-i / 10)
        out.append(bell(round(abs(math.sin(i * 1.0)) * 6 * power, 1), round(11 * math.sin(i * 1.7) * power, 1), 0, (i % 10) * 0.9 if i < 22 else -1))
    return out + [bell()]


# ------------------------------------------------------------------- stack
def stack(moves):
    """`moves` holds for every book how far it slid, how high it is and how it leans."""
    paint = Paint(STACK_BOX)
    for points, (side, high, lean) in zip(STACK, moves):
        middle = np.mean(points, axis=0)
        at = turned(paint.X - side, paint.Y + high, tuple(middle), lean)
        paint.picture(looked_up(cut(points), at), FULL, at)
    return paint.frame()


STILL = ((0.0, 0.0, 0.0),) * 5


def stack_react():
    """Sways more and more, all but falls, the highest book hops, and everything is as before."""
    out = [stack(STILL)]
    for i in range(1, 58):
        power = min(i / 26, 1) * (1 if i < 40 else fade(i - 40, 18))
        moves = [STILL[0]]
        for k in range(1, 5):
            side = 1.7 * k**1.45 * power * math.sin(i * 0.42 - k * 0.35)
            hop = 9 * math.sin((i - 38) / 9 * math.pi) if k == 4 and 38 <= i < 47 else 0
            hop += 3 * math.sin((i - 40) / 6 * math.pi) if k == 3 and 40 <= i < 46 else 0
            moves.append((round(side, 1), round(hop, 1), round(1.1 * k * power * math.cos(i * 0.42 - k * 0.35) + (hop * 1.2 if k == 4 else 0), 1)))
        out.append(stack(tuple(moves)))
    return out + [stack(STILL)]


# -------------------------------------------------------------------- lamp
def lamp(on):
    """What is near the lamp is painted once more in its light."""
    paint = Paint(LAMP_BOX)
    if on <= 0:
        return paint.frame()
    far = np.hypot(paint.X - 913.6, (paint.Y - 236) * 0.95)
    seen = (paint.X < W) & ~looked_up(cut(CHAIR_BACK), (paint.X, paint.Y))
    paint.picture(seen & (far < 46), clean_glass())
    light(paint, seen & (far < 46), on * np.clip(1.15 - far / 46, 0, 1) * 1.5, (120, 84, 30))
    shade = looked_up(cut(SHADE), (paint.X, paint.Y))
    paint.picture(shade, FULL)
    light(paint, shade, on * np.clip(1.25 - far / 34, 0, 1), (70, 74, 60))
    return paint.frame()


def lamp_react():
    steps = [0, 0.5, 0, 0, 0.7, 0.2, 0, 0.6, 1.0, 0.85] + [0.85 + 0.12 * math.sin(i / 3) for i in range(38)] + [0.6, 0.35, 0.15, 0]
    return [lamp(round(on, 1)) for on in steps]


# --------------------------------------------------------------- jellyfish
def jelly_box(name):
    x, top, _, bottom = JELLYFISH[name]
    return round(x) - 40, round(top) - 8, 80, round(bottom - top) + 26


def jelly(name, t, sway=1.0, pulse=0.0, shine=0.0, falling=-1):
    """`t` runs around once in the loop. A pulse widens the bell and pulls the arms up, as when it swims."""
    paint = Paint(jelly_box(name))
    x, top, rim, bottom = JELLYFISH[name]
    dome, arms = jelly_mask(name)
    s = np.clip((paint.Y - rim) / (bottom - rim), 0, 1.3)
    lane = np.round((paint.X - x) / 7.4)
    shift = s**1.2 * (4.2 * sway * np.sin(t - 2.4 * s + lane * 0.5) + 1.6 * sway * np.sin(2 * t - 3 * s + lane * 1.3))
    at = x + (paint.X - x - shift) / (1 + 0.22 * pulse * s), rim + (paint.Y - rim) / (1 - 0.20 * pulse)
    if name == "jelly_left":  # a dark edge, or its arms are lost before the bright window
        edge = np.logical_or.reduce([looked_up(arms, (at[0] + dx, at[1] + dy)) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))])
        paint.fill(edge & (paint.Y > rim - 1), (22, 104, 150))
    paint.picture(looked_up(arms, at) & (paint.Y > rim - 1), FULL, at)
    at = x + (paint.X - x) / (1 + 0.07 * pulse), rim + (paint.Y - rim) / (1 + 0.05 * pulse)
    paint.picture(looked_up(dome, at), FULL, at)
    violet = name == "jelly_middle"
    near = np.clip(1.2 - np.hypot(paint.X - x, paint.Y - rim + 8) / 40, 0, 1)
    light(paint, paint.alpha.copy(), near * (0.12 + 0.10 * math.sin(t) + shine), (70, 60, 50) if violet else (90, 50, 50))
    sparks(paint, falling, x, rim + 14, ((236, 190, 255), (255, 240, 255)) if violet else ((130, 255, 244), (236, 255, 252)), 10, 34, 20, 0.16)
    return paint.frame()


def jelly_idle(name):
    return [jelly(name, i / 48 * math.tau) for i in range(48)]


def jelly_react(name):
    """Three strokes, as if it wanted to swim away, and a shower of light."""
    out = []
    for i in range(48):
        beat = max(0.0, math.sin(i / 48 * 3 * math.tau)) if i < 48 else 0
        power = math.sin(i / 48 * math.pi) ** 0.5
        out.append(jelly(name, i / 48 * math.tau, round(1 + 0.8 * power, 2), round(beat * power, 2), round(0.75 * power, 2), i - 8 if i < 28 else i - 28))
    return out


# ---------------------------------------------------------- shining books
def book_box(name):
    (x, y), _, _, _ = BOOKS[name]
    return round(x) - 56, round(y) - 46, 112, 104


def shining_book(name, glow=0.0, move=(0.0, 0.0), size=1.0, narrow=1.0, wings=None, lean=0.0, burst=-1):
    """Closed as in the picture, or with `wings`: an open book whose halves beat, in degrees above the level."""
    paint = Paint(book_box(name))
    (x, y), (rx, ry), bright, dark = BOOKS[name]
    bright, dark = np.array(bright, float), np.array(dark, float)
    cx, cy = x + move[0], y + move[1]
    dx, dy = turned(paint.X, paint.Y, (cx, cy), lean)
    dx, dy = dx - cx, dy - cy
    if wings is None:
        at = x + dx / size / narrow, y + dy / size
        inside = (np.abs(at[0] - x) < rx - 0.4) & (np.abs(at[1] - y) < ry - 0.4)
        if size != 1 or narrow != 1 or move != (0.0, 0.0):
            paint.fill((np.abs(dx) < (rx * narrow + 0.8) * size) & (np.abs(dy) < (ry + 0.8) * size), dark * 0.5)
        paint.picture(inside, FULL, at)
        light(paint, inside, np.full(inside.shape, glow), (80, 80, 80))
    else:
        a = math.radians(wings)
        wide, up = 17 * size * math.cos(a), 17 * size * math.sin(a)
        half = ry * 0.86 * size
        for side in (-1, 1):
            t = np.clip(dx * side / max(wide, 1.5), 0, 1.02)
            on = (dx * side >= 0) & (dx * side < max(wide, 1.5))
            level = dy + up * t**0.8 - 2.5 * size * np.sin(t * math.pi)
            tall = half * (1 - 0.10 * t)
            paint.fill(on & (np.abs(level) < tall + 1.8), dark * 0.62)
            paint.fill(on & (np.abs(level) < tall + 0.9) & (t < 0.98), bright * 0.72 + dark * 0.28)
            page = on & (np.abs(level) < tall - 0.7) & (t < 0.9)
            paint.fill(page, np.where((t > 0.16)[..., None], PAGE * 0.72 + bright * 0.28, PAGE_SHADE))
            line = page & (np.abs((level / size + 20) % 4.2 - 2.1) < 0.5) & (t > 0.24) & (t < 0.78)
            paint.fill(line, dark * 0.5 + PAGE * 0.4)
        paint.fill((np.abs(dx) < 0.8) & (np.abs(dy) < half + 1.4), dark * 0.5)
    sparks(paint, burst, cx, cy, (tuple(bright), (255, 255, 246)), 9, 22, 14)
    return paint.frame()


def book_idle(name):
    return [shining_book(name, round(0.35 + 0.35 * math.sin(i / 24 * math.tau), 1)) for i in range(24)]


FLIGHTS = {  # how each one flies: width and height of its round, how often, which way
    "book_wave": (30, 15, 1, 1), "book_sun": (24, 18, 2, -1), "book_night": (26, 17, 1, -1), "book_tide": (30, 14, 2, 1),
}  # fmt: skip


def book_react(name):
    """Wriggles out of its row, opens, flies a round like a butterfly and slips back into its place."""
    far, high, rounds, way = FLIGHTS[name]
    out = [shining_book(name, 0.4, (d, 0.0)) for d in (0.0, 1.0, -1.0, 1.0, -1.0)]
    out += [shining_book(name, 0.6, (0.0, round(2.0 * i, 1)), round(1 + 0.05 * i, 2)) for i in range(1, 5)]
    out += [shining_book(name, 0.8, (0.0, 8.0), 1.2, n) for n in (0.7, 0.4)]
    count = 26 * rounds if rounds > 1 else 40
    for i in range(count):
        a = i / count * math.tau * rounds
        x, y = way * far * math.sin(a), 8 - high * (1 - math.cos(a)) * 0.9
        out.append(shining_book(name, 0, (round(x, 1), round(y, 1)), 1.1, 1, round(12 + 44 * math.sin(i * 1.15), 1), round(way * 13 * math.cos(a) - way * 13, 1) if rounds == 1 else round(way * 10 * math.sin(a), 1), i if i < 14 else (i - 20) % 14 if 20 <= i < 34 else -1))
    out += [shining_book(name, 0.8, (0.0, 8.0), 1.2, n) for n in (0.4, 0.7)]
    out += [shining_book(name, 0.6, (0.0, round(2.0 * i, 1)), round(1 + 0.05 * i, 2)) for i in (4, 3, 2, 1)]
    return out + [shining_book(name, 1.0, burst=i) for i in range(6)] + [shining_book(name, 0.4)]


# -------------------------------------------------------------------- parts
def still(draw):
    return lambda: ([draw()], 1, True)


def loop(frames, *args):
    return lambda: (frames(*args), FPS, True)


def animated(name, idle, react):
    return lambda: save_animations(f"{LIBRARY}/{name}", name, {"idle": idle(), "react": (react(), FPS, False)}, SCALE)


PARTS = {
    "background": lambda: save_parts({f"{LIBRARY}/background": {"library": background, "front": front}}, [], scale=SCALE),
    "globe": animated("globe", still(lambda: globe(0)), globe_react),
    "ladder": animated("ladder", still(ladder), ladder_react),
    "cabinet": animated("cabinet", loop(cabinet_idle), cabinet_react),
    "bell": animated("bell", still(bell), bell_react),
    "stack": animated("stack", still(lambda: stack(STILL)), stack_react),
    "lamp": animated("lamp", still(lambda: lamp(0)), lamp_react),
    **{name: animated(name, loop(jelly_idle, name), lambda name=name: jelly_react(name)) for name in JELLYFISH},
    **{name: animated(name, loop(book_idle, name), lambda name=name: book_react(name)) for name in BOOKS},
}
BOXES = {
    "globe": GLOBE_BOX, "ladder": LADDER_BOX, "cabinet": CABINET_BOX, "bell": BELL_BOX, "stack": STACK_BOX, "lamp": LAMP_BOX,
    **{name: jelly_box(name) for name in JELLYFISH}, **{name: book_box(name) for name in BOOKS},
}  # fmt: skip

if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
