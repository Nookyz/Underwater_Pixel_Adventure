"""Cuts the hermit crab out of the user's picture and moves them.

python tools/characters/hermit_crab.py [animation ...]

`reference/hermit_crab.webp` is that picture. Every animation goes into its own folder in
`assets/characters/hermit_crab/`: the sheet for the game and a GIF to look at. `hermit_crab_frames.tres` joins
them for the scene. The can, the head, the claws and the legs are the picture; the eyes, the mouth and the antennae
are drawn anew after it because they move. The white dots are larger than in the picture, which has smaller pixels,
and the label of the can shows a wave. The clapper of the town bell hangs on an antenna and is a layer of its own:
`pose(clapper=False)` leaves it out. Outlines are measured in pixels of the picture.

`move` shows the crab changing the can for the shell of `crab_shell.py`; its frames are larger, with the same middle.
The folder `in_shell/` has all other animations again with the new home, `props/` the empty can, the clapper on the
sand, the shell in the street and the icons of both items.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import Paint, ellipse, limb, save_animations  # noqa: E402
from canvas import ASSETS, enlarge, ramp  # noqa: E402
from crab_shell import MOUTH as SHELL_MOUTH  # noqa: E402
from crab_shell import shell  # noqa: E402
from ship_crab import glide, join_animations, outlined, save_gif, turned  # noqa: E402

HERE = Path(__file__).parent
FOLDER = "characters/hermit_crab"
W, H = 120, 84  # art pixels of a frame
SMALL_BOX, LARGE_BOX = (0, 0, W, H), (-40, -20, W + 80, H + 40)
UNIT = 8.17  # pixels of the picture in one art pixel
LEFT, TOP = 258 - 10 * UNIT, 620 - 78 * UNIT  # the point of the picture in the corner of the frame
FPS = 12

INK = np.array((34, 12, 62))
SKIN, SKIN_LIGHT, SKIN_DARK = (94, 72, 204), (116, 112, 232), (62, 38, 152)
WHITE, SHADE, PUPIL = (255, 252, 240), (214, 186, 236), (34, 6, 66)
FAR_TIP = (112, 72, 176)
MOUTH, TONGUE, BLUSH = (74, 14, 72), (228, 104, 160), (196, 92, 196)
FEELER, FEELER_DARK = (238, 200, 246), (112, 62, 158)
GOLD, GOLD_LIGHT, GOLD_DARK = (226, 156, 44), (255, 224, 128), (92, 44, 26)
SEA, SEA_LIGHT, FOAM = (34, 112, 150), (84, 174, 188), (244, 250, 244)
DOT = (250, 246, 255)
SOFT = ramp("#6a3aa8", "#a070dc", "#d8aef4", "#fbe6ff")  # the tail that nobody may see
SHADOW = (52, 44, 92, 88)  # on the sand

# fmt: off
LEGS = (
    ((410, 427), (425, 408), (460, 394), (515, 386), (503, 408), (480, 438), (462, 460), (440, 463), (435, 477), (416, 502), (404, 520), (400, 545), (393, 578), (376, 578), (368, 550), (364, 505), (374, 473), (395, 447)),
    ((474, 440), (490, 415), (520, 391), (545, 382), (561, 390), (563, 420), (556, 442), (522, 466), (512, 472), (506, 492), (498, 512), (483, 536), (476, 577), (466, 600), (450, 577), (441, 535), (443, 503), (455, 468)),
    ((562, 425), (562, 395), (574, 374), (598, 370), (614, 395), (619, 440), (616, 466), (632, 490), (644, 530), (657, 550), (682, 588), (698, 622), (680, 622), (640, 604), (603, 567), (598, 550), (578, 515), (571, 477), (560, 470)),
)
LEG_ROOTS = ((505, 398), (548, 402), (588, 388))
BIG_ARM = ((625, 380), (630, 350), (652, 336), (690, 336), (722, 353), (740, 366), (706, 400), (690, 440), (668, 438), (648, 425), (632, 405))
BIG_HAND = ((728, 360), (700, 373), (680, 393), (671, 420), (671, 445), (677, 472), (690, 502), (712, 532), (745, 552), (790, 564), (860, 566), (895, 555), (916, 532), (920, 514), (905, 504), (880, 494), (853, 482), (836, 458), (829, 440), (820, 412), (826, 396), (810, 383), (780, 370), (745, 362))
BIG_FINGER = ((818, 398), (840, 395), (870, 400), (897, 418), (917, 448), (927, 475), (927, 505), (916, 517), (900, 506), (880, 493), (855, 486), (840, 473), (826, 452), (822, 430))
SMALL_ARM = ((740, 356), (762, 325), (788, 298), (800, 288), (822, 276), (850, 278), (882, 289), (850, 303), (841, 325), (848, 345), (822, 347), (800, 361), (785, 368), (755, 368))
SMALL_HAND = ((846, 343), (836, 320), (845, 299), (865, 287), (890, 284), (915, 286), (945, 301), (972, 325), (990, 350), (998, 375), (998, 397), (990, 417), (974, 409), (950, 391), (930, 376), (905, 373), (880, 371), (860, 361))
SMALL_FINGER = ((850, 356), (880, 370), (905, 372), (927, 377), (941, 395), (962, 404), (962, 422), (922, 424), (893, 407), (868, 386))
HEAD = ((577, 300), (575, 285), (584, 262), (598, 246), (620, 236), (650, 229), (680, 225), (702, 228), (727, 238), (747, 254), (759, 270), (768, 288), (768, 312), (758, 331), (741, 346), (720, 351), (690, 343), (650, 341), (617, 342), (595, 332), (583, 316))
FAR_LEGS = ((655, 520), (663, 480), (668, 440), (690, 440), (694, 490), (680, 508), (664, 520)), ((775, 366), (800, 358), (830, 366), (846, 382), (858, 402), (820, 402), (800, 388))
# what the moving parts hide
CAN = ((262, 420), (285, 475), (322, 520), (358, 536), (404, 530), (420, 521), (445, 517), (500, 508), (545, 502), (570, 507), (603, 507), (632, 478), (652, 440), (640, 380), (420, 370), (300, 400))
CHEST = ((500, 392), (560, 345), (590, 332), (590, 262), (612, 246), (700, 246), (738, 280), (744, 335), (768, 350), (735, 380), (690, 412), (668, 442), (600, 445))
LID = ((590, 165), (652, 158), (640, 182), (622, 205), (606, 226), (590, 226))
# the crab without its home, and the opening of the can
BODY = ((488, 284), (520, 266), (560, 248), (600, 240), (700, 246), (744, 335), (768, 350), (735, 380), (690, 412), (668, 442), (600, 450), (540, 438), (500, 402), (487, 392))
OPENING = ((487, 284), (500, 272), (545, 252), (592, 238), (574, 268), (574, 290), (590, 325), (596, 380), (606, 440), (600, 478), (584, 494), (545, 480), (514, 456), (496, 420), (487, 392))
EMPTY_CAN = ((250, 230), (490, 225), (500, 120), (652, 120), (652, 158), (612, 215), (606, 240), (592, 262), (590, 300), (604, 330), (606, 380), (618, 440), (612, 484), (594, 506), (545, 504), (500, 510), (445, 518), (420, 522), (404, 531), (358, 538), (250, 538))
TAIL = ((520, 335), (468, 345), (420, 378), (396, 425), (412, 466), (446, 470))
LABEL = ((322, 298), (352, 302), (400, 296), (424, 284), (408, 320), (410, 372), (416, 424), (411, 436), (380, 428), (365, 437), (344, 434), (320, 452), (326, 428), (305, 424), (318, 390), (320, 350), (328, 322))
WAVE = ((318, 412), (326, 384), (332, 352), (346, 326), (368, 316), (390, 326), (400, 346), (394, 362), (384, 350), (370, 346), (360, 358), (362, 378), (378, 390), (408, 388), (412, 424), (380, 426), (344, 430), (324, 424))
CREST = ((334, 356), (346, 326), (368, 316), (390, 326), (400, 346), (394, 362), (386, 348), (370, 336), (354, 342), (343, 362))
DOTS = {
    "leg_0": ((388, 482), (404, 452), (438, 420), (466, 406), (380, 520), (386, 548)),
    "leg_1": ((458, 500), (468, 470), (482, 454), (508, 424), (530, 400), (455, 545), (464, 566)),
    "leg_2": ((582, 398), (584, 428), (592, 470), (600, 496), (608, 520), (630, 552), (648, 574)),
    "big_arm": ((664, 356), (688, 352), (678, 374), (704, 364)),
    "big_hand": ((722, 408), (738, 392), (740, 416), (758, 402), (764, 424), (782, 398), (786, 418)),
    "small_arm": ((820, 296), (838, 292)),
    "small_hand": ((876, 310), (892, 300), (894, 318), (912, 304), (928, 318)),
    "head": ((608, 272), (628, 294), (604, 304)),
}
SHELL_SIZE, SHELL_AT = 372, (524, 352)  # where the middle of its opening is
# the eyes: center, half size, root and thickness of the stalk
EYES = ((651, 204, 41, 45, (660, 272), 15), (735, 181, 33, 41, (722, 246), 13))
FEELERS = (
    ((706, 270), (750, 240), (800, 187), (850, 147), (900, 126), (950, 118), (1000, 134)),
    ((745, 280), (800, 265), (860, 240), (920, 226), (960, 226), (1000, 236), (1038, 262)),
    ((757, 262), (780, 252), (806, 234), (832, 208)),
)
# fmt: on
SHOULDER, WRIST, KNUCKLE = (652, 385), (694, 412), (832, 416)
SMALL_SHOULDER, SMALL_WRIST, SMALL_KNUCKLE = (768, 345), (850, 320), (866, 366)


# ------------------------------------------------------------------- parts
def load():
    picture = np.array(Image.open(HERE / "reference" / "hermit_crab.webp").convert("RGB")).astype(int)
    r, g, b = (picture[..., i] for i in range(3))
    return picture.astype(float), ~((g > r + 60) & (g > b + 60) & (g > 110))


PICTURE, CRAB = load()
ROWS, COLUMNS = CRAB.shape
Y_AT, X_AT = np.mgrid[:ROWS, :COLUMNS]


def outline(points):
    image = Image.new("1", (COLUMNS, ROWS))
    ImageDraw.Draw(image).polygon(points, fill=1)
    return np.array(image)


def spread(colors, hole, known):
    """Fills the hole with the colors around it, without a seam."""
    if not hole.any():
        return colors.copy()
    k = 5
    around = tuple(slice(max(v[0] - 30, 0) // k * k, v[-1] + 30) for v in (np.flatnonzero(hole.any(axis=a)) for a in (1, 0)))
    colors, whole, hole, known = colors[around], colors.copy(), hole[around], known[around]
    small, holes, seen = colors[::k, ::k].copy(), hole[::k, ::k], known[::k, ::k] & ~hole[::k, ::k]
    small[~seen] = small[seen].mean(axis=0)
    weight = (seen | holes)[..., None].astype(float)
    sides = ((1, 0), (-1, 0), (1, 1), (-1, 1))
    near = np.maximum(sum(np.roll(weight, s, a) for s, a in sides), 1)
    for _ in range(300):
        small = np.where(holes[..., None], sum(np.roll(small * weight, s, a) for s, a in sides) / near, small)
    whole[around] = np.where(hole[..., None], np.kron(small, np.ones((k, k, 1)))[: hole.shape[0], : hole.shape[1]], colors)
    return whole


def paint_label(colors):
    """A wave instead of the sign that looked like a letter."""
    label = outline(LABEL) & CRAB
    teal = label & (colors[..., 2] > colors[..., 0] + 6)
    for _ in range(4):
        teal |= label & (np.roll(teal, 1, 0) | np.roll(teal, -1, 0) | np.roll(teal, 1, 1) | np.roll(teal, -1, 1))
    colors = spread(colors, teal, label & ~teal & (colors[..., 0] > 200))
    colors[outline(WAVE) & label] = SEA
    colors[outline(CREST) & label] = SEA_LIGHT
    for x, y in ((398, 352), (384, 326), (334, 398), (384, 402)):
        colors[(np.abs(X_AT - x) < 7) & (np.abs(Y_AT - y) < 5) & label] = FOAM
    return colors


def cut_homes(colors, base):
    """The empty can and the crab without it, then the shell in its place."""
    body, opening = outline(BODY), outline(OPENING)
    violet = body & base & (colors[..., 2] > colors[..., 0] + 34) & (colors[..., 2] > colors[..., 1] + 50)
    for _ in range(3):  # not the edge of the metal
        violet &= np.roll(violet, 2, 0) & np.roll(violet, -2, 0) & np.roll(violet, 2, 1) & np.roll(violet, -2, 1)
    skin = spread(colors, body & ~violet, violet)
    can, whole = colors.copy(), outline(EMPTY_CAN) & (base | opening)
    purple = whole & (X_AT > 484) & (colors[..., 2] > colors[..., 0] + 34) & (colors[..., 2] > colors[..., 1] + 44)
    dark = (opening & (violet | purple | ~base | (Y_AT > 345))) | purple
    depth = np.clip((X_AT - 480) / 130, 0, 1)[..., None]
    can = np.where(dark[..., None], (1 - depth) * (24, 20, 44) + depth * (74, 80, 108), can)
    rim = (limb(X_AT, Y_AT, OPENING[7:13], [6] * 6) < 0) & whole  # the lower edge, which the legs hid
    can[rim] = (176, 182, 184)
    parts = {"body": (skin, body), "can": (can, whole)}

    picture, mask, front = shell(SHELL_SIZE)
    top, left = round(SHELL_AT[1] - SHELL_MOUTH[1] * SHELL_SIZE), round(SHELL_AT[0] - SHELL_MOUTH[0] * SHELL_SIZE)
    place = slice(top, top + mask.shape[0]), slice(left, left + mask.shape[1])
    colors = np.zeros_like(PICTURE)
    colors[place] = picture
    for name, seen in (("shell", mask), ("shell_front", front)):
        whole = np.zeros(CRAB.shape, bool)
        whole[place] = seen
        parts[name] = colors, whole
    return parts


def cut_parts():
    shapes = {f"leg_{i}": points for i, points in enumerate(LEGS)}
    shapes |= {"big_arm": BIG_ARM, "big_hand": BIG_HAND, "big_finger": BIG_FINGER, "head": HEAD}
    shapes |= {"small_arm": SMALL_ARM, "small_hand": SMALL_HAND, "small_finger": SMALL_FINGER}
    masks = {name: outline(points) & CRAB for name, points in shapes.items()}
    masks["big_arm"] &= ~masks["big_hand"]
    masks["big_hand"] &= ~masks["big_finger"]
    masks["small_finger"] &= ~masks["small_hand"]
    feelers = np.logical_or.reduce([limb(X_AT, Y_AT, points, [11] * len(points)) < 0 for points in FEELERS])
    eyes = np.zeros(CRAB.shape, bool)
    for x, y, rx, ry, root, thick in EYES:
        eyes |= (ellipse(X_AT, Y_AT, x, y, rx + 6, ry + 7) < 0) | (limb(X_AT, Y_AT, [(x, y), root], [thick + 9] * 2) < 0)
    drawn = eyes | feelers
    far = np.logical_or.reduce([outline(points) for points in FAR_LEGS])

    parts = {name: (PICTURE.copy(), mask) for name, mask in masks.items() if name != "head"}
    for name in ("small_arm", "small_hand"):
        masks[name] &= ~feelers
    face = (Y_AT > 283) & (Y_AT < 314) & (X_AT > 660) & (X_AT < 764)
    # its own dark line may not run into the face
    inner = ellipse(X_AT, Y_AT, 672, 286, 80, 48) < 0
    head = masks["head"] | outline(HEAD)
    hole = head & (drawn | face)
    parts["head"] = spread(PICTURE, hole, inner & ~hole), head

    moving = np.logical_or.reduce(list(masks.values())) | drawn | far
    under = (outline(CAN) | outline(CHEST) | outline(LID)) & (moving | ~CRAB)
    under &= ~(~CRAB & ~outline(CAN))
    known = CRAB & ~moving
    colors = PICTURE
    for shape in (CAN, LID, CHEST):  # metal takes its color from the metal and skin from the skin
        zone = outline(shape)
        wide = zone | np.roll(zone, 25, 1) | np.roll(zone, -25, 1)
        colors = spread(colors, zone & under, known & wide)
    parts["base"] = paint_label(colors), (CRAB & ~moving) | under
    parts |= cut_homes(*parts["base"])

    for name, dots in DOTS.items():
        colors, mask = parts[name]
        old = mask & (PICTURE.min(axis=2) > 205)
        colors[old] = spread(colors, old, mask & ~old)[old]
        for x, y in dots:
            colors[(np.abs(X_AT - x) < 6.5) & (np.abs(Y_AT - y) < 6.5)] = DOT
    return parts


PARTS = cut_parts()


def put(paint, name, at):
    colors, mask = PARTS[name]
    rows, columns = np.floor(at[1]).astype(int), np.floor(at[0]).astype(int)
    known = (rows >= 0) & (rows < ROWS) & (columns >= 0) & (columns < COLUMNS)
    rows, columns = np.clip(rows, 0, ROWS - 1), np.clip(columns, 0, COLUMNS - 1)
    inside = known & mask[rows, columns]
    paint.rgb[inside] = colors[rows[inside], columns[inside]]
    paint.alpha |= inside
    return inside


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, side, look, look_up, lid, happy, stretch):
    """`lid`: 0 wide open, 0.35 as in the picture, 1 closed. `stretch` lifts the eye on its stalk."""
    x, y, rx, ry, root, thick = EYES[side]
    y -= stretch
    stalk = limb(X, Y, [(x + (root[0] - x) * 0.4, y + ry * 0.6), root], [thick, thick])
    paint.fill(stalk < 7, INK)
    paint.fill(stalk < 0, SKIN)
    paint.fill((stalk < 0) & (X > root[0] + 2), SKIN_LIGHT)
    ball = ellipse(X, Y, x, y, rx, ry)
    paint.fill(ball < 8, INK)
    paint.fill(ball < 0, SKIN)
    if happy or lid > 0.9:
        paint.fill((ball < 0) & ((Y < y - ry * 0.3) | happy), SKIN_LIGHT)
        bow = -1 if happy else 1
        line = np.abs(Y - y - bow * (9 - 26 * ((X - x) / rx) ** 2)) < 7
        paint.fill(line & (np.abs(X - x) < rx * 0.8), INK)
        return
    white = ellipse(X, Y, x + 2, y + 2, rx - 5, ry - 5) < 0
    paint.fill(white, WHITE)
    paint.fill(white & (X < x - rx * 0.5), SHADE)
    px, py = x + 8 + look * rx * 0.42, y + 3 + look_up * ry * 0.36
    paint.fill(white & (ellipse(X, Y, px, py, rx * 0.5, ry * 0.56) < 0), PUPIL)
    paint.fill(white & (np.abs(X - px - 5) < 6.5) & (np.abs(Y - py + 11) < 6.5), (255, 255, 255))
    if lid > 0.02:
        edge = y - ry + 2 * ry * lid - (X - x) * 0.14 * (1 if side == 0 else -0.4)
        paint.fill((ball < 0) & (Y < edge), SKIN)
        paint.fill((ball < 0) & (Y < edge - ry * 0.35) & (X > x - rx * 0.4), SKIN_LIGHT)
        paint.fill((ball < 4) & (np.abs(Y - edge) < 5), INK)


def draw_mouth(paint, X, Y, mouth):
    """Half its width, how far it is open and how far its corners are drawn up."""
    wide, gap, smile = mouth
    x, y = 712, 303
    u = (X - x) / wide
    corner = y - smile * u**2 + smile * 0.4
    arch = np.sqrt(np.clip(1 - u**2, 0, 1))
    within = np.abs(u) < 1
    if gap < 4:
        paint.fill(within & (np.abs(Y - corner) < 5), INK)
        return
    top, bottom = corner - gap * 0.3 * arch, corner + gap * arch
    paint.fill(within & (Y > top - 6) & (Y < bottom + 6), INK)
    paint.fill(within & (Y > top) & (Y < bottom), MOUTH)
    paint.fill(within & (Y > bottom - gap * 0.55) & (Y < bottom) & (np.abs(u) < 0.6), TONGUE)


def feeler(points, turn, droop):
    """The antenna swings, its tip more than its root; `droop` lets it hang."""
    x, y = points[0]
    out = []
    for i, (px, py) in enumerate(points):
        t = i / (len(points) - 1)
        a = math.radians(turn * t + droop * t)
        c, s = math.cos(a), math.sin(a)
        dx, dy = px - x, py - y
        out.append((x + dx * c - dy * s, y + dx * s + dy * c))
    return out


def draw_clapper(paint, X, Y, at, swing):
    X, Y = turned(X, Y, at, swing)
    x, y = at
    loop = np.abs(np.hypot(X - x, Y - y - 4) - 9)
    rod = limb(X, Y, [(x, y + 14), (x, y + 46)], [5, 6])
    ball = ellipse(X, Y, x, y + 60, 18, 18)
    tip = limb(X, Y, [(x, y + 76), (x, y + 84)], [6, 5])
    shape = np.minimum(np.minimum(rod, ball), np.minimum(tip, loop - 4))
    paint.fill(shape < 7, GOLD_DARK)
    paint.fill(shape < 0, GOLD)
    paint.fill((ellipse(X, Y, x - 6, y + 54, 8, 8) < 0) | ((rod < 0) & (X < x - 1)), GOLD_LIGHT)


# -------------------------------------------------------------------- pose
CLOSED, SMILE, SAD = (42, 0, 6), (44, 0, 14), (30, 0, -8)
# what the mouth does while the crab speaks, one shape for two frames
WORDS = ((34, 16, 6), (38, 7, 8), (28, 24, 2), (40, 0, 8), (36, 22, 6), (32, 10, 2), (42, 0, 8), (26, 20, 0), (36, 14, 6), (40, 0, 6), (30, 25, 2), (38, 8, 8))


def prop(paint, name, X, Y, dx, dy, turn=0.0, size=1.0):
    """The can or the shell away from the crab, turned around its middle. Returns its place."""
    middle = (400, 360)
    X, Y = turned(X, Y, middle, turn, (dx * UNIT, dy * UNIT))
    return put(paint, name, (middle[0] + (X - middle[0]) / size, middle[1] + (Y - middle[1]) / size))


@lru_cache(maxsize=None)
def pose(
    y=0.0, tilt=0.0, head=(0.0, 0.0),  # the body lowered (art pixels) and turned on its legs, the head moved
    big=(0.0, 0.0, 0.0), small=(0.0, 0.0, 0.0),  # turns of a claw in degrees: arm, hand, and how far it is open
    legs=(0.0, 0.0, 0.0), feelers=(0.0, 0.0), droop=0.0, swing=0.0,
    look=0.0, look_up=0.0, lid=0.35, happy=False, stretch=(0.0, 0.0), mouth=CLOSED, blush=False, clapper=True,
    home="can", at=(0.0, 0.0), box=SMALL_BOX,  # `home`: can, shell or none; `at`: the whole crab moved, in art pixels
    tail=0.0, can=None, loose=None, fallen=None, stars=(),  # the can, the shell and the clapper apart from the crab, see `prop`
):  # fmt: skip
    paint = Paint(box)
    w, h = box[2:]
    still = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    if can:
        prop(paint, "can", *still, *can)
    X0, Y0 = still[0] - at[0] * UNIT, still[1] - at[1] * UNIT
    X, Y = turned(X0, Y0, (520, 560), tilt, (0, y * UNIT))
    hx, hy = X - head[0] * UNIT, Y - head[1] * UNIT

    # the far legs, whole behind the big claw; they stand on the sand like the others
    for points, radii in ((((700, 400), (686, 455), (670, 540)), (19, 18, 9)), (((780, 366), (845, 400), (854, 470), (812, 546)), (17, 25, 24, 8))):
        shape = limb(X0, Y0 - y * UNIT * np.clip((570 - Y0) / 160, 0, 1), points, radii)
        paint.fill(shape < 0, INK)
        paint.fill(shape < -5, SKIN_DARK)
        paint.fill((shape < -5) & (Y0 > 470), FAR_TIP)
    if home == "can":
        put(paint, "base", (X, Y))
    elif home == "shell":
        put(paint, "shell", (X, Y))
        put(paint, "body", (X, Y))
        put(paint, "shell_front", (X, Y))
    else:
        tail = limb(*turned(X, Y, TAIL[0], tail), TAIL, (46, 52, 46, 34, 22, 9)) / UNIT
        for size in (0, 2.2, 4.4):  # rings of the soft skin
            tail += 0.25 * np.cos((X - Y * 0.6) / 11 + size)
        paint.solid(tail, SOFT, 6, 0.05, dark=INK)
        put(paint, "body", (X, Y))
    sx, sy = turned(X, Y, SMALL_SHOULDER, small[0])
    put(paint, "small_arm", (sx, sy))
    sx, sy = turned(sx, sy, SMALL_WRIST, small[1])
    put(paint, "small_finger", turned(sx, sy, SMALL_KNUCKLE, small[2]))
    put(paint, "small_hand", (sx, sy))
    draw_eye(paint, hx, hy, 1, look, look_up, lid, happy, stretch[1])
    put(paint, "head", (hx, hy))
    if blush:
        for x, rx in ((626, 21), (752, 11)):
            paint.fill(ellipse(hx, hy, x, 303, rx, 12) < 0, BLUSH)
    draw_mouth(paint, hx, hy, mouth)
    draw_eye(paint, hx, hy, 0, look, look_up, lid, happy, stretch[0])
    for i in (0, 1, 2):
        # the feet stay on the sand while the body moves
        firm = np.clip((570 - Y0) / 160, 0, 1)
        put(paint, f"leg_{i}", turned(X0 + (X - X0) * firm, Y0 + (Y - Y0) * firm, LEG_ROOTS[i], legs[i]))
    bx, by = turned(X, Y, SHOULDER, big[0])
    put(paint, "big_arm", (bx, by))
    bx, by = turned(bx, by, WRIST, big[1])
    put(paint, "big_hand", (bx, by))
    put(paint, "big_finger", turned(bx, by, KNUCKLE, -big[2]))
    hidden = np.zeros((h, w), bool)
    if loose:
        hidden = prop(paint, "shell", *still, *loose).reshape(h, 4, w, 4).mean(axis=(1, 3)) > 0.5
    frame = outlined(paint.frame())

    thin = Paint(box)  # the outline of the body would swallow the antennae
    lines = [feeler(FEELERS[0], feelers[0], droop), feeler(FEELERS[1], feelers[1], droop), feeler(FEELERS[2], feelers[0] * 2, droop * 0.5)]
    for points, thick in zip(lines, (5, 5, 3)):
        shape = limb(hx, hy, points, [thick + 1] * (len(points) - 1) + [thick - 1])
        thin.fill(shape < 7, FEELER_DARK)
        thin.fill(shape < 0, FEELER)
    if clapper:
        draw_clapper(thin, hx, hy, lines[0][-1], swing)
    over = thin.frame()
    over[hidden] = 0
    if fallen:
        above = Paint(box)
        draw_clapper(above, *still, fallen[:2], fallen[2])
        above = above.frame()
        over = np.where(above[..., 3:] > 0, above, over)
    for x, y, size in stars:
        x, y = round(x) - box[0], round(y) - box[1]
        for d in range(-size, size + 1):
            over[y + d, x] = over[y, x + d] = (*(FOAM if abs(d) < size or size < 2 else SEA_LIGHT), 255)
    seen = over[..., 3] > 0
    frame[seen] = over[seen]
    ground = ellipse(X0, still[1], 575, 590, 290, 30).reshape(h, 4, w, 4).mean(axis=(1, 3)) < 0
    frame[ground & (frame[..., 3] == 0)] = SHADOW
    return frame


# -------------------------------------------------------------- animations
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def blink(i, *starts):
    """How far the lids are lowered beyond their usual place."""
    return max((0.0, *((0.3, 0.65, 0.65, 0.35)[i - s] for s in starts if 0 <= i - s < 4)))


def snap(i, *starts):
    """The claw opens and shuts."""
    return max((0.0, *((9.0, 20.0, 24.0, 10.0)[i - s] for s in starts if 0 <= i - s < 4)))


def breathing(i):
    """Every loop is made of 24 frames, so that one can take over from another at any moment."""
    return dict(
        y=round(0.9 * wave(i, 24), 1), feelers=(round(5 * wave(i, 24, 4), 1), round(6 * wave(i, 24, 9), 1)), swing=round(13 * wave(i, 24, 8), 1),
        big=(round(2 * wave(i, 24, 3), 1), 0.0, 0.0), small=(round(3 * wave(i, 24, 6), 1), 0.0, 0.0),
    )  # fmt: skip


def words(i):
    return WORDS[i // 2 % len(WORDS)]


# how the crab looks in the animation that is being drawn
OUTFIT = {"home": "can", "clapper": True}


def show(**now):
    return pose(**(OUTFIT | now))


def idle():
    """Admires the clapper, snaps with both claws, taps with a leg and looks at the can."""
    out = []
    for i in range(120):
        move = breathing(i)
        up = glide(i, (0, 0), (22, 0), (28, 1), (50, 1), (56, 0), (120, 0))
        back = glide(i, (0, 0), (80, 0), (85, 1), (102, 1), (107, 0), (120, 0))
        tap = 7 * max(0.0, wave(i, 8)) if 60 <= i < 76 else 0.0
        move["big"] = (move["big"][0], 0.0, snap(i, 8, 13, 60, 68))
        move["small"] = (round(move["small"][0] - 12 * up, 1), round(-10 * up, 1), snap(i, 34, 39, 44))
        out.append(show(**move, legs=(0.0, round(tap, 1), 0.0), look=round(0.55 * up - 1.1 * back, 2), look_up=round(-0.7 * up + 0.4 * back, 2),
            lid=round(0.35 - 0.23 * up + blink(i, 4, 58, 92, 112), 2), stretch=(round(7 * up, 1), round(9 * up, 1)),
            head=(round(-1.2 * back, 1), round(-0.8 * up, 1)), mouth=SMILE if 24 <= i < 54 else SAD if 84 <= i < 104 else CLOSED))  # fmt: skip
    return out


def calm(speaks):
    out = []
    for i in range(24):
        move = breathing(i)
        move["small"] = (move["small"][0], round(4 * wave(i, 12), 1), snap(i, 6) if speaks else 0.0)
        out.append(show(**move, lid=round(0.25 + blink(i, 16), 2), mouth=words(i) if speaks else CLOSED))
    return out


def proud(speaks):
    """The big claw goes up and snaps, the eyes look down on everybody."""
    out = []
    for i in range(24):
        move = breathing(i)
        move |= dict(tilt=-3.0, big=(round(-14 + 3 * wave(i, 24, 3), 1), -20.0, snap(i, 2, 14)), small=(round(-10 + 4 * wave(i, 12), 1), -8.0, snap(i, 8)))
        out.append(show(**move, head=(0.6, -1.0), lid=round(0.42 + blink(i, 18), 2), stretch=(5.0, 7.0), mouth=words(i) if speaks else SMILE))
    return out


def embarrassed(speaks):
    """Shrinks back into the can, the eyes low and turned away, the antennae hanging."""
    out = []
    for i in range(24):
        move = breathing(i)
        move |= dict(y=round(1.6 + 0.4 * wave(i, 24), 1), droop=16.0, big=(round(5 + 2 * wave(i, 12), 1), 6.0, 0.0), small=(round(10 + 2 * wave(i, 12, 4), 1), 12.0, 0.0))
        lips = words(i) if speaks else SAD
        out.append(show(**move, head=(-2.6, 1.0), look=round(-0.85 + 0.1 * wave(i, 24), 2), look_up=0.6, lid=round(0.28 + blink(i, 6), 2), stretch=(-12.0, -14.0), mouth=(lips[0] * 0.8, lips[1] * 0.75, -6), blush=True))
    return out


def happy(speaks):
    """Bounces on the legs and clacks both claws in turn."""
    out = []
    for i in range(24):
        move = breathing(i)
        move |= dict(y=round(-2.2 * abs(wave(i, 24)), 1), tilt=round(2.0 * wave(i, 24), 1), swing=round(24 * wave(i, 12), 1))
        move |= dict(big=(-8.0, round(-10 + 4 * wave(i, 12), 1), snap(i, 0, 12)), small=(-12.0, round(-8 + 6 * wave(i, 12, 6), 1), snap(i, 6, 18)))
        out.append(show(**move, happy=True, stretch=(3.0, 4.0), mouth=words(i) if speaks else SMILE))
    return out


MOODS = {"calm": calm, "proud": proud, "embarrassed": embarrassed, "happy": happy}

CAN_AT, CLAPPER_AT = (-30.0, 7.5, -4.0), (1000, 588, -82)  # where the empty can and the clapper lie in the end


def move():
    """Out of the can, a moment without any home, and backwards into the new shell. `HermitCrab` knows some frames."""
    out = []
    for i in range(124):
        base = breathing(i) if i >= 116 else dict(feelers=(round(5 * wave(i, 12), 1), round(6 * wave(i, 12, 3), 1)), swing=round(16 * wave(i, 12), 1))
        now = dict(home="can" if i < 38 else "none" if i < 76 else "shell", box=LARGE_BOX, lid=0.12)
        # the shell sinks down in front of the crab
        if 8 <= i < 76:
            drop = glide(i, (8, -46), (24, 13), (26, 11), (28, 13), (69, 13), (75, 0))
            now["loose"] = (0.0, drop, glide(i, (8, -40), (24, 0), (70, 0), (73, -5), (76, 0)), glide(i, (8, 0.62), (20, 1), (76, 1)))
        # the can flies back
        if i >= 38:
            now["can"] = (glide(i, (38, 0), (52, -33), (56, CAN_AT[0])), glide(i, (38, 0), (43, -7), (50, 7.5), (52, 5), (55, 7.5)), glide(i, (38, 0), (46, -34), (54, 9), (60, CAN_AT[2])))
        x = glide(i, (36, 0), (43, 36), (64, 36), (75, 0))
        y = glide(i, (36, 0), (39, -12), (43, 0), (75, 0), (78, -4), (81, 0))
        now["at"] = (x, y)
        if 64 <= i < 75 or 90 <= i < 102:
            now["legs"] = tuple(round(9 * wave(i, 6, k * 2), 1) for k in range(3))
        if i < 24:  # what is coming there?
            now |= dict(look=glide(i, (0, 0), (6, 0.6), (14, 0.3), (24, -0.2)), look_up=glide(i, (0, 0), (6, -0.9), (14, -0.6), (24, 0.6)), stretch=(6.0, 8.0), mouth=(26, 16, 0) if i > 5 else SMILE)
        elif i < 32:  # for me?
            now |= dict(happy=True, mouth=(38, 24, 6), y=round(-1.5 * abs(wave(i, 8)), 1), big=(-8.0, -10.0, snap(i, 24, 28)), small=(-12.0, -8.0, snap(i, 26)))
        elif i < 38:  # takes a run
            now |= dict(y=glide(i, (32, 0), (37, 3)), head=(glide(i, (32, 0), (37, -2)), 1.0), lid=0.95, mouth=(30, 0, -6), stretch=(-10.0, -12.0))
        elif i < 44:
            now |= dict(mouth=(28, 26, 0), stretch=(9.0, 12.0), big=(-12.0, -14.0, 14.0), small=(-16.0, -10.0, 14.0), feelers=(-14.0, -10.0))
        elif i < 64:  # nobody look!
            now |= dict(blush=True, tail=round(9 * wave(i, 8), 1), look=glide(i, (44, 0), (46, -1), (52, -1), (55, 1), (61, 1), (63, -0.9)), look_up=0.2, stretch=(-4.0, -5.0), mouth=(26, 7, -6), droop=12.0, y=1.4, big=(6.0, 6.0, 0.0), small=(10.0, 10.0, 0.0))
        elif i < 75:
            now |= dict(blush=True, tail=round(6 * wave(i, 6), 1), look=-0.9, look_up=0.2, mouth=(26, 0, -4), y=round(0.8 * wave(i, 5), 1), lid=0.2)
        elif i < 90:  # wriggles in
            now |= dict(happy=True, mouth=(40, 24, 6), tilt=round(4 * wave(i, 6) * max(0, (88 - i) / 13), 1), big=(-10.0, -16.0, snap(i, 78, 83)), small=(-14.0, -10.0, snap(i, 80, 85)))
            shine = ((8, 28), (30, 18), (52, 34), (16, 50), (40, 44))
            now["stars"] = tuple((px, py, (1, 2, 3, 2, 1)[k]) for n, (px, py) in enumerate(shine) if 0 <= (k := i - 77 - 2 * n) < 5)
        elif i < 108:  # dances a little
            now |= dict(happy=True, mouth=SMILE, y=round(-1.0 * abs(wave(i, 6)), 1))
        elif i < 116:  # throws the clapper off
            now |= dict(lid=0.3, mouth=SMILE, feelers=(glide(i, (108, 0), (110, -12), (113, 14), (116, 0)), 0.0), swing=glide(i, (108, 0), (110, 40), (112, -40)))
        if i >= 112:
            now["clapper"] = False
            x, y, turn = CLAPPER_AT
            now["fallen"] = (glide(i, (112, 1010), (117, x)), glide(i, (112, 190), (117, y), (119, y - 40), (121, y)), glide(i, (112, 40), (117, turn)))
        if i >= 116:
            now |= dict(lid=0.35, mouth=SMILE)
        out.append(show(**(base | now)))
    return out


def save_props():
    """Things that lie in the street apart from the crab."""
    folder = ASSETS / FOLDER / "props"
    folder.mkdir(parents=True, exist_ok=True)

    def save(path, paint, line=True):
        frame = outlined(paint.frame()) if line else paint.frame()
        rows, columns = (np.flatnonzero(frame[..., 3].any(axis=a)) for a in (1, 0))
        frame = frame[rows[0] : rows[-1] + 1, columns[0] : columns[-1] + 1]
        enlarge(Image.fromarray(frame)).save(path)
        middle = [(v[0] + v[-1] + 1) / 2 + start - size / 2 for v, start, size in ((columns, paint.x, W), (rows, paint.y, H))]
        print(f"{path.name}: {frame.shape[1] * 3}x{frame.shape[0] * 3}, {middle[0] * 3:g}, {middle[1] * 3:g} from the middle of the crab")

    paint = Paint(LARGE_BOX)
    prop(paint, "can", paint.X * UNIT + LEFT, paint.Y * UNIT + TOP, *CAN_AT)
    save(folder / "old_can.png", paint)
    paint = Paint(LARGE_BOX)
    draw_clapper(paint, paint.X * UNIT + LEFT, paint.Y * UNIT + TOP, CLAPPER_AT[:2], CLAPPER_AT[2])
    save(folder / "clapper.png", paint, False)
    paint = Paint(LARGE_BOX)
    prop(paint, "shell", paint.X * UNIT + LEFT, paint.Y * UNIT + TOP, 0, 0)
    save(folder / "shell.png", paint)
    paint = Paint(LARGE_BOX)
    prop(paint, "shell", paint.X * UNIT + LEFT, paint.Y * UNIT + TOP, 0, 0, 0, 0.53)
    save(ASSETS / "items" / "crab_shell.png", paint)
    paint = Paint((0, 0, 40, 40))
    draw_clapper(paint, paint.X * 4.2, paint.Y * 4.2, (90, 30), -24)
    save(ASSETS / "items" / "bell_clapper.png", paint, False)


ANIMATIONS = {"idle": idle}
for mood, draw_mood in MOODS.items():
    ANIMATIONS[mood] = lambda draw=draw_mood: draw(False)
    ANIMATIONS[f"{mood}_talk"] = lambda draw=draw_mood: draw(True)


if __name__ == "__main__":
    wanted = sys.argv[1:] or [*ANIMATIONS, "move", *(f"in_shell/{name}" for name in ANIMATIONS), "props"]
    for path in wanted:
        folder, _, name = path.rpartition("/")
        if name == "props":
            save_props()
            continue
        OUTFIT = {"home": "shell", "clapper": False} if folder else {"home": "can", "clapper": True}
        frames = move() if name == "move" else ANIMATIONS[name]()
        save_animations(f"{FOLDER}/{path}", name, {name: (frames, FPS, name != "move")})
        save_gif(ASSETS / FOLDER / path / f"{name}.gif", frames)
    join_animations(FOLDER, [*ANIMATIONS, "move"])
    join_animations(f"{FOLDER}/in_shell", ANIMATIONS)
