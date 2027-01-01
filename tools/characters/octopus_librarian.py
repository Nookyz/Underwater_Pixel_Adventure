"""Cuts the old octopus, the librarian, out of the user's picture and lets him read in his armchair.

python tools/characters/octopus_librarian.py [animation ...]

`reference/octopus_librarian.webp` is that picture. Every animation goes into its own folder in
`assets/characters/octopus_librarian/`: the sheet for the game and a GIF to look at;
`octopus_librarian_frames.tres` joins them for the scene. The armchair stands still. Head, sweater, arms, book, eyebrows
and glasses are the picture, cut apart; eyes, mouth, the turning page and the bubbles over the mug are drawn anew after it.
Outlines are measured in the picture.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import Paint, ellipse, save_animations  # noqa: E402
from canvas import ASSETS  # noqa: E402
from cutout import Cutout, flowing, spread  # noqa: E402
from ship_crab import glide, join_animations, outlined, save_gif, turned  # noqa: E402

FOLDER = "characters/octopus_librarian"
SCALE = 2  # screen pixels in one art pixel: he belongs to the library and has its fine grid
W, H = 152, 176  # art pixels of a frame; he and his armchair are 146 x 168
UNIT = 8.0  # lengths of the outlines in one art pixel
MIDDLE = (1359, 775)
LEFT, TOP = MIDDLE[0] - W / 2 * UNIT, MIDDLE[1] - H / 2 * UNIT  # what lies in the corner of the frame
FPS = 12

INK, WHITE = (40, 50, 84), (250, 250, 246)
LID, LID_LIGHT = (134, 166, 194), (176, 205, 216)
IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (150, 74, 24), (206, 118, 38), (240, 168, 70), (30, 30, 56)
MOUTH, TONGUE = (70, 34, 66), (190, 110, 128)
PAPER, PAPER_SHADE, PAPER_LINE = (244, 226, 184), (214, 188, 146), (122, 84, 62)
FILM, GLINT = (240, 226, 232), (206, 226, 234)

HEAD = (
    (1216, 268), (1210, 298), (1201, 318), (1201, 362), (1210, 385), (1213, 400), (1218, 425), (1226, 445), (1228, 465), (1231, 487), (1242, 503), (1262, 517), (1285, 534), (1303, 546),
    (1367, 547), (1397, 539), (1432, 522), (1457, 507), (1467, 492), (1492, 477), (1500, 460), (1492, 448), (1490, 432), (1545, 428), (1577, 414), (1602, 388), (1614, 352), (1627, 322),
    (1627, 253), (1617, 213), (1592, 180), (1552, 146), (1502, 114), (1482, 108), (1395, 108), (1338, 122), (1288, 152), (1248, 198), (1223, 248),
)  # fmt: skip
BROWS = (
    ((1340, 325), (1345, 302), (1375, 300), (1425, 314), (1448, 340), (1460, 345), (1460, 376), (1438, 378), (1410, 362), (1345, 356)),
    ((1194, 340), (1208, 328), (1240, 306), (1276, 312), (1284, 335), (1280, 356), (1240, 358), (1214, 384), (1194, 376)),
)
EYES_AND_GLASSES = (
    ((1340, 366), (1400, 352), (1440, 395), (1436, 450), (1400, 474), (1355, 474), (1328, 440), (1328, 408)),
    ((1200, 360), (1250, 352), (1286, 366), (1288, 440), (1260, 470), (1215, 470)),
    ((1270, 440), (1285, 408), (1335, 408), (1340, 440), (1310, 430)),
)
EYES = ((1390, 394, 42, 36), (1250, 396, 35, 34))  # center and half size
GLASSES = ((1198, 412), (1280, 410), (1290, 404), (1325, 404), (1336, 411), (1426, 411), (1426, 440), (1400, 474), (1355, 474), (1326, 432), (1290, 428), (1262, 470), (1225, 472), (1198, 440))
LIPS = ((1276, 476), (1376, 476), (1376, 506), (1276, 506))
NECK = (1345, 530)
UNDER_CHIN = ((1229, 470), (1300, 440), (1490, 430), (1500, 460), (1480, 505), (1400, 552), (1300, 554), (1240, 515))
CHAIR_BEHIND = ((1150, 440), (1215, 385), (1290, 290), (1420, 250), (1560, 260), (1640, 290), (1640, 480), (1200, 560))

SWEATER = (
    (1212, 485), (1240, 500), (1300, 540), (1400, 535), (1480, 490), (1495, 435), (1530, 440), (1547, 520), (1602, 560), (1645, 640), (1668, 752),
    (1600, 805), (1565, 900), (1548, 962), (1480, 988), (1240, 978), (1150, 955), (1052, 915), (1040, 882), (978, 832), (978, 780), (1100, 680), (1216, 555),
)  # fmt: skip
TURNER = (
    (975, 800), (900, 800), (888, 760), (860, 715), (860, 640), (885, 575), (935, 538), (1000, 538), (1025, 592), (1056, 604), (1052, 632), (1012, 632),
    (985, 608), (955, 604), (945, 650), (955, 690), (985, 708), (990, 735), (970, 752),
)  # fmt: skip
TURNER_ROOT = (945, 785)
BOOK = (
    (950, 660), (962, 646), (995, 634), (1016, 645), (1016, 622), (1060, 620), (1135, 690), (1310, 648), (1338, 672), (1362, 680), (1385, 745), (1440, 752), (1462, 790), (1455, 845),
    (1415, 858), (1414, 878), (1235, 928), (1215, 925), (1215, 1000), (1160, 1000), (1166, 925), (1055, 872), (1036, 825), (965, 800), (965, 750), (985, 725),
)  # fmt: skip
SPINE, LEAF_FROM, LEAF_TO = (1130, 700), (1032, 624), (1312, 652)  # a page turns from one corner to the other
HANGING = {
    "first": ((1085, 975), (1040, 940), (985, 965), (940, 1060), (935, 1120), (865, 1130), (850, 1050), (800, 1080), (800, 1160), (850, 1215), (960, 1205), (1030, 1100), (1060, 1030), (1078, 1000)),
    "second": ((1180, 1015), (1120, 960), (1075, 985), (1038, 1060), (1045, 1160), (1100, 1260), (1095, 1290), (1045, 1275), (1000, 1290), (1005, 1350), (1045, 1385), (1115, 1380), (1172, 1310), (1170, 1180), (1145, 1100), (1160, 1060), (1215, 1030)),
    "third": ((1262, 1010), (1278, 1060), (1275, 1120), (1215, 1220), (1205, 1330), (1250, 1400), (1300, 1430), (1360, 1420), (1388, 1380), (1375, 1325), (1335, 1330), (1330, 1365), (1285, 1340), (1290, 1260), (1385, 1120), (1398, 1030), (1370, 980), (1300, 975)),
    "fourth": ((1385, 1010), (1395, 1060), (1385, 1200), (1400, 1280), (1480, 1310), (1560, 1270), (1568, 1190), (1535, 1170), (1500, 1180), (1530, 1230), (1470, 1235), (1465, 1180), (1500, 1100), (1500, 1040), (1470, 985), (1420, 990)),
}  # fmt: skip
# where an arm is held, the way it hangs and how long it is
ROOTS = {
    "first": ((1050, 975), (-0.62, 0.78), 270),
    "second": ((1125, 1000), (-0.10, 0.99), 370),
    "third": ((1325, 1000), (0.0, 1.0), 410),
    "fourth": ((1440, 1010), (0.10, 0.99), 280),
}
STEAM = ((1700, 575), (1830, 575), (1835, 690), (1700, 690))


# ------------------------------------------------------------------- parts
CUT = Cutout("octopus_librarian", green_by=45)
PICTURE, WHOLE, outline, put = CUT.picture, CUT.shape, CUT.outline, CUT.put


def across(colors, hole, axis):
    """Carries what lies on both sides of an arm straight on behind it: edges of cushions and wood stay unbroken."""
    colors, shape = colors.copy(), WHOLE.copy()
    lines = range(hole.shape[1 - axis])
    for line in lines:
        at = (slice(None), line) if axis == 0 else (line, slice(None))
        gaps, row, solid = hole[at], colors[at], shape[at]
        edges = np.flatnonzero(np.diff(np.concatenate([[0], gaps.astype(int), [0]])))
        for a, b in zip(edges[::2], edges[1::2]):
            a, b = a - 4, b + 4  # past the outline of the arm
            if a < 0 or b >= len(gaps):
                solid[max(a, 0) : b] = False
                continue
            solid[a:b] = solid[a] if solid[a] == solid[b] else np.arange(a, b) < (a + b) / 2 if solid[a] else np.arange(a, b) >= (a + b) / 2
            t = np.linspace(0, 1, b - a)[:, None]
            one, other = (row[a], row[b]) if solid[a] and solid[b] else (row[a], row[a]) if solid[a] else (row[b], row[b])
            row[a:b] = np.where(t < 0.5, one, other)
    return colors, shape


def cut_parts():
    y, x = np.mgrid[: CUT.rows, : CUT.columns] * 2.0
    r, g, b = (PICTURE[..., i] for i in range(3))
    blue = (b > r - 8) | (PICTURE.max(axis=2) < 70)
    parts = {}

    # the eyebrows are the only gray and white hair; what is under them is skin
    head = outline(HEAD) & WHOLE & (blue | outline([(MIDDLE[0] + (px - MIDDLE[0]) * 0.97 - 5, 330 + (py - 330) * 0.95) for px, py in HEAD]))
    face, holes = PICTURE, np.zeros_like(head)
    for side, points in enumerate(BROWS):
        hair = outline(points) & WHOLE & (r > b - 24) & (PICTURE.max(axis=2) > 95)
        parts[f"brow_{side}"] = PICTURE, hair
        holes |= outline(points)
    for points in (*EYES_AND_GLASSES, LIPS):
        holes |= outline(points)
    head &= ~(outline(BROWS[1]) & (x < 1206)) & ~(outline(GLASSES) & (x < 1219))
    for points in (*BROWS, *EYES_AND_GLASSES, LIPS):
        face = spread(face, outline(points), head & ~holes & (PICTURE.max(axis=2) > 120) & (b > r + 8))
    parts["head"] = face, head
    parts["glasses"] = PICTURE, outline(GLASSES) & WHOLE & (g > b + 12)

    turner = outline(TURNER) & WHOLE
    book = outline(BOOK) & WHOLE & ~(turner & (y < 735) & (x < 1000)) & ~((x > 1385) & (y < 860) & (r > b + 30) & (g > b + 20))
    paper_tip = outline(((1012, 628), (1062, 622), (1062, 660), (1012, 660)))
    book &= ~(paper_tip & (b > r + 8))
    book &= ~((y < 690) & (x > 1100) & (x < 1330) & (r > b + 78) & (r < 242))  # the sweater between the pages
    ribbon = outline(((1160, 928), (1218, 928), (1218, 1000), (1160, 1000)))
    book &= ~(ribbon & (r < g + 45)) & ~((g > b + 60) & (r > 150))  # blue arms and yellow wool beside it
    parts["turner"] = PICTURE, turner & ~((r > b + 25) & (x > 1005))
    parts["book"] = PICTURE, book

    yellow = (r > b + 24) & (g > b + 8) | outline(((1555, 600), (1655, 600), (1660, 705), (1570, 705)))
    sweater = outline(SWEATER) & WHOLE & yellow & ~head
    behind_book, chin = outline(BOOK) & outline(SWEATER), outline(UNDER_CHIN)
    wool = sweater & ~outline(BOOK) & (PICTURE.max(axis=2) > 130)
    colors = spread(PICTURE, behind_book, wool)
    colors = spread(colors, chin, wool & (y < 620))
    colors[chin] *= 0.72  # the shadow of the head
    parts["sweater"] = colors, sweater | behind_book | chin

    # the armchair without all that moves
    colors, shape = across(PICTURE, outline(HANGING["first"]), 0)
    arms = np.zeros_like(WHOLE)
    for name, points in HANGING.items():
        mask = outline(points) & WHOLE & (b > r * 0.62)  # red cushions and brown wood have much less blue
        near = sum(np.roll(mask, step, axis).astype(int) for axis in (0, 1) for step in (-2, -1, 1, 2))
        mask = (mask & (near > 3)) | (outline(points) & WHOLE & (near > 6))
        parts[name] = PICTURE, mask
        if name != "first":
            arms |= mask
    grown = arms | np.roll(arms, 2, 1) | np.roll(arms, -2, 1)
    rest, rest_shape = across(colors, grown & (y > 1030), 1)
    colors = np.where((grown & (y > 1030))[..., None] | (np.roll(grown, 4, 1) | np.roll(grown, -4, 1))[..., None] & (y > 1030)[..., None], rest, colors)
    shape = np.where(y > 1030, np.where(x < 1000, shape, rest_shape), shape)
    red = WHOLE & (r > g + 60) & (r > b + 50) & (r > 150)
    colors = spread(colors, outline(CHAIR_BEHIND) & (outline(HEAD) | outline(GLASSES)), red & (y < 700))
    colors = spread(colors, outline(STEAM), red & (x > 1690) & (r > 190))
    rest_of_turner = turner & (y > 768)
    colors = spread(colors, rest_of_turner, red & (x < 1000))
    shape &= ~(turner & (y < 768)) | outline(SWEATER)
    shape &= ~(outline(BOOK) & (x < 1000) & (y < 762))
    shape &= ~(outline(HEAD) | outline(BROWS[1]) | outline(GLASSES))
    shape |= outline(CHAIR_BEHIND) & (outline(HEAD) | outline(GLASSES))
    colors = spread(colors, ribbon, WHOLE & (b > r + 20) & (y > 955))
    parts["chair"] = colors, shape
    return parts


CUT.parts = cut_parts()


def smooth(value):
    t = np.clip(value, 0, 1)
    return t * t * (3 - 2 * t)


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, side, look, look_up, lid, happy):
    """`lid`: 0 wide open, 0.5 as in the picture, 1 closed; `look` -1 is to the left, `look_up` -1 is up."""
    x, y, rx, ry = EYES[side]
    free = (X > 1219) & (Y < 417)  # the glasses hide the rest
    if lid > 0.9 or happy:
        bow = -1 if happy else 1  # an arc of laughter or a closed lid
        middle = y + (16 if happy else -14)
        arc = np.abs(np.hypot((X - x) / rx, (Y - middle) / 30) - 0.86) * 30 < 5
        paint.fill(arc & ((Y - middle) * bow > 4) & free, INK)
        return
    ball = ellipse(X, Y, x, y, rx, ry)
    inside = (ball < 0) & free
    paint.fill((ball < 5) & free, INK)
    paint.fill(inside, WHITE)
    px, py = x + look * 15, y + look_up * 11
    iris = ellipse(X, Y, px, py, 21, 23)
    paint.fill(inside & (iris < 0), IRIS)
    paint.fill(inside & (iris < 0) & (Y < py - 9), IRIS_DARK)
    paint.fill(inside & (iris < 0) & (Y > py + 11), IRIS_LIGHT)
    paint.fill(inside & (ellipse(X, Y, px, py, 13, 15) < 0), PUPIL)
    paint.fill(inside & (np.maximum(np.abs(X - px + 9), np.abs(Y - py + 8)) < 6), (255, 255, 255))
    edge = y - ry + 2 * ry * lid + 9 * ((X - x) / rx) ** 2 - 2
    if lid > 0.05:
        paint.fill((ball < 5) & free & (Y < edge), LID)
        paint.fill(inside & (Y < edge - 16), LID_LIGHT)
        paint.fill((ball < 7) & free & (np.abs(Y - edge) < 5), INK)


def draw_mouth(paint, X, Y, gap, smile):
    middle, half = 1325, 40
    t = (X - middle) / half
    lips = 489 + smile * (8 - 12 * t**2) * (0.5 if gap > 5 else 1)
    if gap > 5:
        deep = gap * np.sqrt(np.clip(1 - (t / 0.8) ** 2, 0, 1))
        inside = (np.abs(t) < 0.8) & (Y > lips - 3) & (Y < lips + deep)
        paint.fill((np.abs(t) < 0.9) & (Y > lips - 5) & (Y < lips + deep + 6), INK)
        paint.fill(inside, MOUTH)
        paint.fill(inside & (Y > lips + gap * 0.62), TONGUE)
    paint.fill((np.abs(t) < 1) & (np.abs(Y - lips) < 4.5), INK)


# ------------------------------------------------------------------ things
def draw_leaf(paint, X, Y, turn):
    """A page on its way from the left to the right; its lower part is hidden behind the cover."""
    angle = math.pi * (0.80 - 0.66 * turn)
    far = (SPINE[0] + 190 * math.cos(angle) * (0.62 + 0.38 * turn), SPINE[1] - 128 * math.sin(angle) ** 0.8)
    if turn > 0.98:
        return
    xs = np.linspace(0, 1, 9)
    bulge = 26 * math.sin(math.pi * turn)
    top = [(SPINE[0] + (far[0] - SPINE[0]) * t - bulge * math.sin(math.pi * t) * 0.6, SPINE[1] + (far[1] - SPINE[1]) * t - 14 * math.sin(math.pi * t)) for t in xs]
    shape = [*top, (far[0], far[1] + 120), (SPINE[0], SPINE[1] + 30)]
    inside = paint_polygon(X, Y, shape)
    paint.fill(inside, PAPER if turn > 0.45 else PAPER_SHADE)
    for a, b in zip(top + [top[-1]], top[1:] + [(far[0], far[1] + 120)]):
        paint.fill(near_line(X, Y, a, b) < 4.5, PAPER_LINE)


def paint_polygon(X, Y, points):
    inside = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
        if ay != by:
            inside ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
    return inside


def near_line(X, Y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    return np.hypot(X - a[0] - dx * t, Y - a[1] - dy * t)


RINGS = {
    4: ("0110", "1201", "1001", "0110"),
    3: ("010", "101", "010"),
    2: ("11", "11"),
}  # the bubbles are so small that every pixel counts: 1 film, 2 highlight


def draw_steam(frame, time):
    """Three bubbles rise from the mug one after another and burst; `time` 0 to 1 is once around."""
    for k, (x, size) in enumerate(((126, 4), (129, 3), (124, 2))):
        t = (time + k / 3) % 1
        if t > 0.9:
            continue
        left, top = x + round(1.4 * math.sin(t * 9 + k)), round(74 - 21 * t)
        ring = RINGS[2 if t < 0.1 else size]
        for row, line in enumerate(ring):
            for column, mark in enumerate(line):
                if mark != "0":
                    frame[top + row, left + column] = (*(WHITE if mark == "2" else FILM), 255)
    return frame


# -------------------------------------------------------------------- pose
# how far the mouth opens while it speaks: one value for three frames
WORDS = (20, 8, 27, 0, 22, 12, 26, 0)


def pose(
    phase=0.0, breath=0.0, steam=0.0, arms=1.0,  # breath 0 to 1; arms: how lively the four hanging ones are
    nod=0.0, head=(0.0, 0.0), jump=0.0,  # head turned and moved, book lifted (art pixels)
    turner=0.0, leaf=None, look=0.0, look_up=0.0, lid=0.5, happy=False, brow=((0, 0), (0, 0)), mouth=0.0, smile=1.0, glasses=(0.0, 0.0),  # glasses: lifted, askew
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    put(paint, "chair", (X, Y))
    for k, name in enumerate(HANGING):
        put(paint, name, flowing(X, Y, ROOTS[name], phase + k * 1.7, 17 * arms, 0.0))
    # he grows from the hem up while he breathes in
    up = Y + breath * UNIT * 1.4 * smooth((985 - Y) / 380)
    wide = MIDDLE[0] + (X - MIDDLE[0]) * (1 - 0.006 * breath)
    put(paint, "sweater", (wide, up))
    hx, hy = turned(X, Y + breath * UNIT * 1.4, NECK, nod, (head[0] * UNIT, head[1] * UNIT))
    put(paint, "head", (hx, hy))
    for side in (0, 1):
        draw_eye(paint, hx, hy, side, look, look_up, lid, happy)
    gx, gy = turned(hx, hy, (1310, 425), glasses[1], (0, -glasses[0] * UNIT))
    for x in (1234, 1374):
        paint.fill((np.abs((gx - x) + (gy - 441) * 0.8) < 5) & (np.abs(gy - 441) < 13), GLINT)
    put(paint, "glasses", (gx, gy))
    for side in (0, 1):
        height, tilt = brow[side]
        put(paint, f"brow_{side}", turned(hx, hy, ((1400, 335), (1240, 335))[side], -tilt if side else tilt, (0, -height)))
    draw_mouth(paint, hx, hy, mouth, smile)
    # the arm in the cuff follows the book less and less
    by = up + jump * UNIT * (1 - smooth((X - 1400) / 60) * (Y > 735))
    if leaf is not None:
        draw_leaf(paint, X, by, leaf)
    put(paint, "book", (X, by))
    put(paint, "turner", turned(X, by, TURNER_ROOT, turner))
    return draw_steam(outlined(paint.frame()), steam)


# -------------------------------------------------------------- animations
# every animation is a list of what pose() needs, so that the frames can be drawn side by side
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def blink(i, usual, *starts):
    """Old eyelids are slow."""
    return max((usual, *((0.7, 1.0, 1.0, 0.7)[i - s] for s in starts if 0 <= i - s < 4)))


def sitting(i, lively=1.0):
    """Every loop is made of 24 frames, so that one can take over from another at any moment."""
    return dict(
        phase=round((i % 24) / 24 * math.tau, 4), breath=round(0.5 - 0.5 * math.cos(i / 24 * math.tau), 3), steam=round((i % 72) / 72, 4), arms=lively,
        nod=round(0.5 * wave(i, 24, 6), 2), turner=round(2.0 * wave(i, 24, 3), 1),
    )  # fmt: skip


def talking(i, lively=1.0):
    """A talk lasts as long as a loop, so the steam has to come around in it."""
    return sitting(i, lively) | dict(steam=round(i / 24, 4))


def words(i):
    return WORDS[i // 3 % len(WORDS)]


def added(move, **more):
    return move | {name: round(move.get(name, 0.0) + value, 2) for name, value in more.items()}


READING = dict(look_up=0.75, brow=((0, 0), (0, 0)))


def idle():
    """Reads line by line, turns the page, and is carried away by a thrilling place."""
    out = []
    for i in range(144):
        line = (i % 24) / 24  # the eyes follow a line and jump to the next one
        thrill = glide(i, (0, 0), (92, 0), (98, 1), (122, 1), (132, 0), (144, 0))
        lift = glide(i, (0, 0), (52, 0), (57, 1), (61, 1), (72, 0), (144, 0))
        leaf = glide(i, (0, 0), (54, 0), (68, 1), (144, 1)) if 54 <= i < 68 else None
        move = added(sitting(i, 1 + 0.7 * thrill), nod=-1.5 * thrill + 1.0 * lift, turner=12 * lift)
        lid = blink(i, 0.5 - 0.25 * thrill, 20, 76, 134)
        out.append(dict(**move, head=(0, round(1.2 * thrill, 1)), leaf=leaf, look=round(0.55 - 1.1 * line, 2), look_up=0.75, lid=round(lid, 2), brow=((round(15 * thrill, 1), 0), (round(15 * thrill, 1), 0)), mouth=12 if thrill > 0.9 else 0))
    return out


def bell():
    """The bell rings: he jumps, book and glasses hop, then he looks over the glasses to see who is there."""
    out = []
    for i in range(36):
        start = glide(i, (0, 0), (1, 0), (4, 1), (13, 1), (22, 0), (36, 0))
        up = glide(i, (0, 0), (2, 1), (10, 1), (16, 1), (36, 1))
        hop = math.sin(math.pi * min(1, max(0, (i - 1) / 9)))
        move = added(talking(i % 24, 1 + start), nod=-3 * start, turner=-16 * start)
        move["steam"] = round(i / 36, 4)
        out.append(dict(
            **move, head=(0, round(-2.2 * hop, 1)), jump=round(2.6 * hop, 1), look=round(-0.55 * up, 2), look_up=round(0.75 * (1 - up) - 0.05, 2), lid=round(max(0.5 - 0.5 * start - 0.22 * up * (1 - start), blink(i, 0, 26)), 2),
            brow=((round(26 * start, 1), 0), (round(24 * start, 1), 0)), mouth=round(24 * start, 1), glasses=(round(1.6 * hop, 1), round(-7 * start, 1)), smile=round(1 - start, 2),
        ))  # fmt: skip
    return out


def calm(speaks):
    return [dict(**talking(i), look=-0.55, look_up=-0.05, lid=blink(i, 0.28, 15), mouth=words(i) if speaks else 0) for i in range(24)]


def explain(speaks):
    """Lectures with a raised arm and one raised eyebrow."""
    return [dict(**added(talking(i), nod=-2, turner=-26 + 6 * wave(i, 12)), look=-0.55, look_up=-0.05, lid=blink(i, 0.22, 13), brow=((16, -4), (2, 0)), mouth=words(i) if speaks else 0) for i in range(24)]


def thoughtful(speaks):
    """What was it? He looks up past the glasses, the raised arm gropes for the word."""
    return [dict(**added(talking(i, 0.6), nod=3, turner=-14 + 9 * wave(i, 24)), look=0.5, look_up=-0.85, lid=blink(i, 0.1, 18), brow=((18, 6), (8, -4)), mouth=words(i) * 0.7 if speaks else 0, smile=-0.25) for i in range(24)]


def surprised(speaks):
    return [dict(**added(talking(i, 1.4), nod=-2, turner=-22), look=-0.55, look_up=-0.05, lid=blink(i, 0.0, 19), brow=((26, 0), (24, 0)), jump=0.6, glasses=(0, -5), mouth=max(14, words(i)) if speaks else 20, smile=0.2) for i in range(24)]


def happy(speaks):
    """Laughs with closed eyes and lifts the book; all tips dance."""
    return [dict(**added(talking(i, 2.0), nod=2 * wave(i, 12), turner=-20 + 9 * wave(i, 12)), head=(0, round(-0.8 * abs(wave(i, 24)), 1)), jump=round(1.1 * abs(wave(i, 24)), 1), happy=True, brow=((14, 0), (12, 0)), mouth=max(10, words(i)) if speaks else 17, smile=1.3) for i in range(24)]


def sad(speaks):
    """The eyebrows rise in the middle: his books are missing."""
    return [dict(**added(talking(i, 0.5), nod=-3), head=(0, 0.8), look=-0.45, look_up=0.35, lid=blink(i, 0.36, 15), brow=((2, 13), (2, 13)), mouth=words(i) * 0.7 if speaks else 0, smile=-0.8) for i in range(24)]


MOODS = {"calm": calm, "explain": explain, "thoughtful": thoughtful, "surprised": surprised, "happy": happy, "sad": sad}
ANIMATIONS = ["idle", "bell", *(name + end for name in MOODS for end in ("", "_talk"))]


def draw(frame):
    return pose(**frame)


def plan(name):
    return {"idle": idle, "bell": bell}[name]() if name in ("idle", "bell") else MOODS[name.removesuffix("_talk")](name.endswith("_talk"))


if __name__ == "__main__":
    names = sys.argv[1:] or ANIMATIONS
    with ProcessPoolExecutor(18) as pool:
        drawn = {name: pool.map(draw, plan(name), chunksize=4) for name in names}
        for name in names:
            frames = list(drawn[name])
            save_animations(f"{FOLDER}/{name}", name, {name: (frames, FPS, name != "bell")}, SCALE)
            save_gif(ASSETS / FOLDER / name / f"{name}.gif", frames)
    join_animations(FOLDER, ANIMATIONS)
