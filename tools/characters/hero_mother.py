"""Cuts the hero's mother out of the user's picture and moves her.

python tools/characters/hero_mother.py [animation ...]

`reference/hero_mother.webp` is that picture. Every animation goes into its own folder in
`assets/characters/hero_mother/`: the sheet for the game and a GIF to look at. `hero_mother_frames.tres` joins
them for the scene. Body and fins are the picture; the eyes, the glasses, the brows and the lips are drawn anew after
it, because they move and the picture has smaller pixels there. Outlines are measured in pixels of the picture.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import Paint, ellipse, limb, save_animations  # noqa: E402
from canvas import ASSETS  # noqa: E402
from ship_crab import glide, join_animations, outlined, save_gif, turned  # noqa: E402

HERE = Path(__file__).parent
FOLDER = "characters/hero_mother"
W, H = 126, 102  # art pixels of a frame
UNIT = 10.9  # pixels of the picture in one art pixel
LEFT, TOP = 158 - 18 * UNIT, 162 - 12 * UNIT  # the point of the picture in the corner of the frame
FPS = 12

INK = np.array((44, 10, 26))
SKIN, LID, CREAM = (np.array(c, float) for c in ((255, 190, 52), (243, 146, 50), (254, 236, 186)))
WHITE, SHADE = (240, 249, 250), (182, 200, 220)
IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (0, 84, 108), (0, 122, 128), (22, 172, 156), (8, 10, 40)
GOLD, GOLD_LIGHT, GOLD_DARK = (222, 146, 40), (255, 208, 104), (92, 40, 22)
LIP, LIP_LIGHT, LIP_DARK, MOUTH, TONGUE = (222, 52, 62), (250, 100, 86), (120, 18, 42), (82, 12, 38), (226, 92, 96)
GLASS = (216, 238, 240, 96)

TAIL = ((1000, 540), (1012, 500), (1050, 420), (1090, 355), (1150, 355), (1215, 500), (1220, 640), (1175, 755), (1140, 745), (1040, 665), (1052, 610), (1050, 560))
DORSAL = ((672, 262), (690, 232), (760, 155), (815, 155), (880, 220), (970, 325), (978, 395), (935, 402), (905, 376), (935, 352), (920, 344), (872, 374), (820, 318), (822, 292), (806, 292), (768, 296))  # fmt: skip
ANAL = ((815, 915), (850, 880), (893, 872), (925, 905), (915, 970), (880, 970), (830, 928))
FAR_FIN = ((160, 690), (222, 655), (236, 690), (244, 730), (222, 752), (262, 762), (268, 790), (284, 815), (240, 818), (178, 760))
NEAR_FIN = ((750, 735), (757, 690), (795, 640), (840, 620), (890, 628), (930, 665), (950, 715), (945, 765), (915, 825), (880, 868), (850, 862), (800, 815), (765, 775))
# the edge of the face behind the glasses
CHEEK = ((292, 405), (262, 432), (240, 480), (231, 515), (229, 625), (224, 668))
# everything of the face that is drawn anew
FACE = (
    ((210, 395), (290, 392), (345, 408), (356, 440), (354, 520), (420, 545), (455, 495), (478, 480), (505, 430), (540, 404), (600, 404), (625, 396), (705, 404), (705, 510), (668, 520), (664, 565), (742, 560), (742, 592), (640, 604), (600, 634), (578, 672), (440, 678), (410, 700), (380, 718), (330, 714), (302, 660), (150, 664), (150, 480)),
    ((286, 372), (300, 335), (372, 334), (372, 366), (345, 368)),
    ((526, 336), (610, 334), (656, 372), (656, 396), (630, 378), (600, 366), (526, 368)),
)  # fmt: skip
BELLY = ((200, 648), (300, 646), (440, 660), (480, 676), (560, 706), (640, 724), (760, 704), (950, 704))  # orange above, cream below

EYES = ((292, 517, 56, 92), (567, 533, 90, 100))  # center and half size
LASHES = (
    (((276, 424), (252, 396)), ((250, 446), (218, 424)), ((240, 474), (206, 462))),
    (((620, 440), (638, 400)), ((642, 456), (676, 418)), ((654, 488), (700, 462))),
)
BROWS = (((294, 366), (315, 350), (340, 344), (364, 352)), ((536, 358), (562, 346), (600, 348), (630, 362), (648, 382)))
LENSES = ((233, 571, 62, 64), (491, 586, 76, 74))
MIDDLE, TAIL_ROOT, NEAR_ROOT, FAR_ROOT = (620, 640), (1040, 590), (772, 735), (284, 738)
FAR_SIZE = 0.62


# ------------------------------------------------------------------- parts
def load():
    picture = np.array(Image.open(HERE / "reference" / "hero_mother.webp").convert("RGB")).astype(int)
    r, g, b = (picture[..., i] for i in range(3))
    green = (g > r + 60) & (g > b + 60) & (g > 110)
    for _ in range(3):  # its edge
        near = np.zeros(green.shape, bool)
        for shift, axis in ((2, 0), (-2, 0), (2, 1), (-2, 1)):
            near |= np.roll(green, shift, axis)
        green |= near & (g > r + 8) & (g > b)
    return picture.astype(float), ~green


PICTURE, FISH = load()
ROWS, COLUMNS = FISH.shape


def outline(points):
    image = Image.new("1", (COLUMNS, ROWS))
    ImageDraw.Draw(image).polygon(points, fill=1)
    return np.array(image)


def spread(colors, hole, known):
    """Fills the hole with the colors around it, without a seam."""
    k = 5
    rows, columns = (np.flatnonzero(hole.any(axis=a)) for a in (1, 0))
    around = tuple(slice(max(v[0] - 30, 0) // k * k, v[-1] + 30) for v in (rows, columns))
    colors, whole, hole, known = colors[around], colors.copy(), hole[around], known[around]
    small, holes, seen = colors[::k, ::k].copy(), hole[::k, ::k], known[::k, ::k] & ~hole[::k, ::k]
    small[~seen] = small[seen].mean(axis=0)
    weight = (seen | holes)[..., None].astype(float)
    sides = ((1, 0), (-1, 0), (1, 1), (-1, 1))
    near = np.maximum(sum(np.roll(weight, s, a) for s, a in sides), 1)
    for _ in range(700):
        small = np.where(holes[..., None], sum(np.roll(small * weight, s, a) for s, a in sides) / near, small)
    whole[around] = np.where(hole[..., None], np.kron(small, np.ones((k, k, 1)))[: hole.shape[0], : hole.shape[1]], colors)
    return whole


def larger(points, by):
    """The outline moved outward from its middle."""
    middle = np.mean(points, axis=0)
    away = np.array(points) - middle
    return [tuple(p) for p in middle + away * (1 + by / np.hypot(*away.T)[:, None])]


def cut_parts():
    masks = {"tail": TAIL, "dorsal": DORSAL, "anal": ANAL, "far_fin": FAR_FIN, "near_fin": larger(NEAR_FIN, 7)}
    masks = {name: outline(points) & FISH for name, points in masks.items()}
    parts = {name: (PICTURE, mask) for name, mask in masks.items()}
    y, x = np.mgrid[:ROWS, :COLUMNS]
    face = np.logical_or.reduce([outline(points) for points in FACE])
    outside = outline((*CHEEK, (0, 668), (0, 330), (372, 330), (345, 352), (320, 380)))
    behind = np.logical_or.reduce([masks[name] for name in ("tail", "dorsal", "anal", "far_fin")])
    body = ((FISH & ~behind) | face) & ~(outside & face) & ~(outside & (x < 292))
    low = y > np.interp(x, *zip(*BELLY))
    hole = (face | outline(larger(NEAR_FIN, 20))) & body
    skin = FISH & body & ~hole & (PICTURE.min(axis=2) < 215) & (PICTURE.sum(axis=2) > 330)
    colors = PICTURE.copy()
    orange = skin & (PICTURE[..., 2] < 90) & (PICTURE[..., 1] > 130)
    cream = skin & (PICTURE[..., 2] > 120)
    for half, seen in ((~low, orange), (low, cream)):
        colors = np.where((hole & half)[..., None], spread(PICTURE, hole & half, seen & half), colors)
    parts["body"] = colors, body
    return parts


PARTS = cut_parts()


def put(paint, name, at):
    colors, mask = PARTS[name]
    rows, columns = np.floor(at[1]).astype(int), np.floor(at[0]).astype(int)
    known = (rows >= 0) & (rows < ROWS) & (columns >= 0) & (columns < COLUMNS)
    rows, columns = np.clip(rows, 0, ROWS - 1), np.clip(columns, 0, COLUMNS - 1)
    inside = known & mask[rows, columns]
    paint.fill(inside, colors[rows, columns])
    return inside


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, side, look, look_up, lid, happy):
    """`lid`: 0 as in the picture, 1 closed, below 0 wide open."""
    x, y, rx, ry = EYES[side]
    ry = ry * (1 + 0.06 * max(0.0, -lid))
    ball = ellipse(X, Y, x, y, rx, ry)
    out = -1 if side == 0 else 1
    shut = lid > 0.9 or happy
    if not shut:
        paint.fill(ball < 9, INK)
        inside = ball < 0
        paint.fill(inside, WHITE)
        paint.fill(inside & (ellipse(X, Y, x, y + 16, rx, ry) > 0) & (Y < y), SHADE)
        size = rx * (0.80 if side else 0.88)
        px, py = x + (18 if side == 0 else 14) + look * rx * 0.34, y + 2 + look_up * 26
        iris = ellipse(X, Y, px, py, size, size * (1.6 if side == 0 else 1.06))
        paint.fill(inside & (iris < 0), IRIS)
        paint.fill(inside & (iris < 0) & (Y < py - 20), IRIS_DARK)
        paint.fill(inside & (iris < 0) & (Y > py + 34), IRIS_LIGHT)
        wide = 0.62 if side == 0 else 0.56
        paint.fill(inside & (ellipse(X, Y, px + 6, py - 2, size * wide, size * wide * (1.7 if side == 0 else 1.14)) < 0), PUPIL)
        paint.fill(inside & (np.maximum(np.abs(X - px + 2) / 17, np.abs(Y - py + 56) / 18) < 1), (255, 255, 255))
        edge = y - ry + 2 * ry * max(0.0, lid) + 0.1 * ((X - x) / rx) ** 2 * 60
        cover = (ball < 9) & (Y < edge)
        if lid > 0.02:
            paint.fill(cover, LID)
    drop = 2 * ry * np.clip(lid, 0, 1)
    if shut:
        paint.fill(ball < 4, LID if not happy else SKIN * 0.55 + LID * 0.45)
        if happy:
            arc = np.abs(np.hypot((X - x) / rx, (Y - y + 14) / 58) - 0.86) * 58 < 8.5
            paint.fill(arc & (Y < y - 20), INK)
            tips = [((x + out * rx * 0.72, y - 42), (x + out * (rx * 0.72 + 30), y - 62)), ((x + out * rx * 0.86, y - 26), (x + out * (rx * 0.86 + 32), y - 34))]
        else:
            arc = np.abs(np.hypot((X - x) / rx, (Y - y + 32) / 62) - 0.94) * 62 < 8
            paint.fill(arc & (Y > y - 20), INK)
            tips = [((x + out * rx * 0.55, y + 18), (x + out * (rx * 0.55 + 20), y + 42)), ((x + out * rx * 0.82, y + 4), (x + out * (rx * 0.82 + 30), y + 18))]
        for a, b in tips:
            paint.fill(limb(X, Y, [a, b], [7, 5]) < 0, INK)
        return
    # the thick upper line with the lashes
    if lid > 0.02:
        paint.fill((ball < 9) & (np.abs(Y - edge) < 13), INK)
    else:
        paint.fill((ball < 12) & (ellipse(X, Y, x - out * 4, y + 13, rx, ry) > 0) & (Y < y - ry * 0.05), INK)
    for a, b in LASHES[side]:
        paint.fill(limb(X, Y, [(a[0], a[1] + drop * 0.7), (b[0], b[1] + drop * 0.9)], [7, 6]) < 0, INK)


def draw_brow(paint, X, Y, side, up, tilt):
    points = np.array(BROWS[side], float)
    middle = points.mean(axis=0)
    a = math.radians(tilt if side else -tilt)
    c, s = math.cos(a), math.sin(a)
    points = [(middle[0] + (px - middle[0]) * c - (py - middle[1]) * s, middle[1] + (px - middle[0]) * s + (py - middle[1]) * c - up * (1 if side else 0.3)) for px, py in points]
    paint.fill(limb(X, Y, points, [5, 7, 7, 6, 5][: len(points)]) < 0, INK)


def draw_lips(paint, X, Y, mouth):
    """Width, how far the mouth is open and how far its corners are drawn up."""
    wide, gap, smile = mouth
    x, y = 366, 668
    u = (X - x) / wide
    corner = y - smile * u**2
    arch = np.sqrt(np.clip(1 - u**2, 0, 1))
    bow = 27 * (0.35 * arch + 0.65 * (1 - u**2).clip(0)) * (1 - 0.34 * np.exp(-((u / 0.17) ** 2)))  # with a dip in the middle
    top, bottom = corner - gap * 0.35 * arch, corner + gap * arch
    within = np.abs(u) < 1
    upper, lower = top - bow, bottom + 34 * (0.5 * arch + 0.5 * (1 - u**2).clip(0))
    paint.fill((np.abs(u) < 1.12) & (Y > np.where(within, upper, corner) - 8) & (Y < np.where(within, lower, corner) + 8), LIP_DARK)
    paint.fill(within & (Y > upper) & (Y < lower), LIP)
    paint.fill(within & (Y > bottom + 9) & (Y < bottom + 21 * arch) & (np.abs(u + 0.18) < 0.4), LIP_LIGHT)
    if gap < 4:
        paint.fill(within & (np.abs(Y - corner) < 5.5), LIP_DARK)
    else:
        paint.fill(within & (Y > top) & (Y < bottom), MOUTH)
        paint.fill(within & (Y < bottom) & (ellipse(X, Y, x, y + gap, wide * 0.55, gap * 0.5) < 0) & (Y > top), TONGUE)


def draw_glasses(paint, X, Y):
    """Returns the place of the glass."""
    glass = np.zeros(X.shape, bool)
    paint.fill(limb(X, Y, [(568, 590), (640, 584), (734, 575)], [13, 12, 12]) < 0, GOLD_DARK)
    paint.fill(limb(X, Y, [(568, 588), (640, 582), (728, 573)], [6, 6, 6]) < 0, GOLD)
    bridge = [(298, 575), (322, 552), (352, 545), (386, 554), (412, 580)]
    paint.fill(limb(X, Y, bridge, [13] * 5) < 0, GOLD_DARK)
    paint.fill(limb(X, Y, bridge, [6] * 5) < 0, GOLD)
    for x, y, rx, ry in LENSES:
        ring = ellipse(X, Y, x, y, rx, ry)
        inside = ring < 0
        glass |= inside
        seen = inside & paint.alpha
        paint.rgb[seen] = paint.rgb[seen] * 0.86 + np.array((255, 246, 214)) * 0.14
        paint.fill(seen & (np.abs((X - x) + (Y - y) * 0.5 + rx * 0.62) < 9) & (np.abs(Y - y + 10) < 32), (255, 250, 232))
        paint.fill((ring >= -2) & (ring < 21), GOLD_DARK)
        paint.fill((ring >= -2) & (ring < 12), GOLD)
        paint.fill((ring >= -2) & (ring < 12) & (X - x + 1.4 * (Y - y) < -20), GOLD_LIGHT)
    return glass


# -------------------------------------------------------------------- pose
CLOSED, SMILE, PURSED = (60, 0, 15), (66, 0, 22), (38, 0, -8)
# what the lips do while she speaks, one shape for two frames
WORDS = ((50, 22, 6), (54, 8, 10), (42, 32, 0), (56, 0, 13), (54, 28, 9), (46, 14, 2), (58, 0, 14), (38, 24, 0), (54, 18, 9), (52, 0, 10), (46, 32, 3), (56, 10, 10))


@lru_cache(maxsize=None)
def pose(
    y=0.0, tilt=0.0, squash=0.0,  # the body: lowered (art pixels), turned, pressed together
    tail=0.0, dorsal=0.0, near=0.0, far=(0.0, 1.0),  # turns in degrees; `far` also says how long the fin is
    look=0.0, look_up=0.0, lid=0.0, happy=False, brow=(0.0, 0.0), mouth=CLOSED, glasses=0.0,
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    X, Y = turned(X, Y, MIDDLE, tilt, (0, y * UNIT))
    X, Y = MIDDLE[0] + (X - MIDDLE[0]) * (1 + squash * 0.6), MIDDLE[1] + (Y - MIDDLE[1]) / (1 - squash)
    # the tail bends: its end turns farther than its root, and it looks shorter when it swings to the viewer
    bend = np.clip((X - TAIL_ROOT[0]) / 170, 0, 1)
    tx, ty = TAIL_ROOT[0] + (X - TAIL_ROOT[0]) * (1 + 0.012 * abs(tail)), Y - tail * 2.2 * bend**1.5
    put(paint, "tail", turned(tx, ty, TAIL_ROOT, tail * 0.5))
    put(paint, "dorsal", turned(X, Y, (760, 300), dorsal))
    put(paint, "anal", turned(X, Y, (850, 890), -dorsal * 1.5))
    turn, long = far
    fx, fy = turned(X, Y, FAR_ROOT, turn)  # the near fin in the mirror, farther away
    far_fin = put(paint, "near_fin", (NEAR_ROOT[0] - (fx - FAR_ROOT[0]) / FAR_SIZE / long, NEAR_ROOT[1] + (fy - FAR_ROOT[1]) / FAR_SIZE))
    paint.rgb[far_fin] *= 0.88
    body = put(paint, "body", (X, Y))
    paint.fill((limb(X, Y, CHEEK, [6] * len(CHEEK)) < 0) & ~body | (limb(X, Y, CHEEK, [6] * len(CHEEK)) < 0), INK)
    for side in (0, 1):
        draw_eye(paint, X, Y, side, look, look_up, lid, happy)
        draw_brow(paint, X, Y, side, *brow)
    draw_lips(paint, X, Y, mouth)
    solid = paint.alpha.copy()
    glass = draw_glasses(paint, X, Y - glasses * UNIT)
    put(paint, "near_fin", turned(X, Y, NEAR_ROOT, near))

    frame = outlined(paint.frame())
    clear = (glass & ~solid & ~paint.alpha).reshape(H, 4, W, 4).mean(axis=(1, 3)) > 0.5
    frame[clear & (frame[..., 3] == 0)] = GLASS
    return frame


# -------------------------------------------------------------- animations
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def blink(i, *starts):
    return max((0.0, *((0.45, 1.0, 1.0, 0.5)[i - s] for s in starts if 0 <= i - s < 4)))


def floating(i, lively=1.0):
    """Every loop is made of 24 frames, so that one can take over from another at any moment."""
    return dict(
        y=round(1.6 * wave(i, 24), 1), squash=round(0.012 * wave(i, 24, 4), 3), tail=round(9 * lively * wave(i, 24, 3), 1),
        dorsal=round(2 * wave(i, 24, 6), 1), near=round(12 * lively * wave(i, 12, 2), 1), far=(round(8 * wave(i, 12, 8), 1), 1.0),
    )  # fmt: skip


def words(i):
    return WORDS[i // 2 % len(WORDS)]


def idle():
    """Waits, looks at the pot over her glasses, sniffs and is pleased with the smell."""
    out = []
    for i in range(120):
        move = floating(i)
        up = glide(i, (0, 0), (30, 0), (35, -1), (62, -1), (67, 0), (120, 0))
        look = glide(i, (0, 0), (30, 0), (35, -0.6), (62, -0.6), (67, 0), (92, 0), (95, 0.5), (108, 0.5), (111, 0), (120, 0))
        sniff = 44 <= i < 60
        move["tilt"] = glide(i, (0, 0), (32, 0), (40, 3), (62, 3), (70, 0), (120, 0))
        out.append(pose(**move, look=look, look_up=up, lid=blink(i, 12, 84, 112), happy=sniff, mouth=SMILE if 40 <= i < 66 else CLOSED, brow=(glide(i, (0, 0), (40, 0), (44, 10), (60, 10), (66, 0), (120, 0)), 0.0)))
    return out


def calm(speaks):
    return [pose(**floating(i), lid=blink(i, 16), mouth=words(i) if speaks else CLOSED, brow=(4.0 if speaks and i % 12 < 5 else 0.0, 0.0)) for i in range(24)]


def happy(speaks):
    """Bounces with laughing eyes and beats her fins."""
    out = []
    for i in range(24):
        move = floating(i, 1.4)
        move |= dict(y=round(-2.4 * abs(wave(i, 24)), 1), tilt=round(2.5 * wave(i, 24), 1), near=round(-14 + 20 * wave(i, 8), 1), far=(round(24 + 18 * wave(i, 8, 2), 1), 1.15))
        out.append(pose(**move, happy=True, brow=(12.0, 0.0), mouth=words(i) if speaks else SMILE))
    return out


def worried(speaks):
    """Looks at the player over the glasses, brows raised, a fin at the cheek."""
    out = []
    for i in range(24):
        move = floating(i, 0.6)
        move |= dict(tilt=-1.5, far=(round(38 + 4 * wave(i, 12), 1), 1.1))
        lips = words(i) if speaks else PURSED
        out.append(pose(**move, look=-0.35, look_up=0.35, lid=blink(i, 6), brow=(9.0, 16.0), glasses=0.8, mouth=(lips[0] * 0.86, lips[1], -7)))
    return out


def give(speaks):
    """Holds the far fin out to the player."""
    out = []
    for i in range(24):
        move = floating(i)
        move |= dict(tilt=-3.0, far=(round(22 + 4 * wave(i, 24), 1), 1.55))
        out.append(pose(**move, look=-0.5, look_up=0.15, lid=blink(i, 16), mouth=words(i) if speaks else SMILE, brow=(6.0, 0.0)))
    return out


MOODS = {"calm": calm, "happy": happy, "worried": worried, "give": give}
ANIMATIONS = {"idle": idle}
for mood, draw_mood in MOODS.items():
    ANIMATIONS[mood] = lambda draw=draw_mood: draw(False)
    ANIMATIONS[f"{mood}_talk"] = lambda draw=draw_mood: draw(True)


if __name__ == "__main__":
    for name in sys.argv[1:] or ANIMATIONS:
        frames = ANIMATIONS[name]()
        save_animations(f"{FOLDER}/{name}", name, {name: (frames, FPS, True)})
        save_gif(ASSETS / FOLDER / name / f"{name}.gif", frames)
    join_animations(FOLDER, ANIMATIONS)
