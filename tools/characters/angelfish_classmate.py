"""Cuts the angelfish of the classroom out of the user's picture and moves it.

python tools/characters/angelfish_classmate.py [animation ...]

`reference/angelfish_classmate.webp` is that picture. Every animation goes into its own folder in
`assets/characters/angelfish_classmate/`: the sheet for the game and a GIF to look at;
`angelfish_classmate_frames.tres` joins them for the scene. Body, fins and bow tie are the picture, cut apart;
only eyes, eyebrows and mouth are drawn anew after it. Outlines are measured in the picture.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import Paint, ellipse, limb, save_animations  # noqa: E402
from canvas import ASSETS  # noqa: E402
from cutout import Cutout, flowing, spread  # noqa: E402
from ship_crab import glide, join_animations, outlined, save_gif, turned  # noqa: E402

FOLDER = "characters/angelfish_classmate"
W, H = 104, 100  # art pixels of a frame; the fish itself is 83 x 76
UNIT = 17.0  # lengths of the outlines in one art pixel
LEFT, TOP = 1431 - W / 2 * UNIT, 779 - H / 2 * UNIT  # what lies in the corner of the frame
FPS = 12

INK, NAVY = (10, 12, 58), (18, 38, 98)
SKIN, SKIN_LIGHT, UNDER_FIN = (250, 218, 84), (255, 242, 138), (238, 190, 48)
WHITE, SHADE = (252, 250, 255), (198, 192, 232)
IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (46, 16, 128), (84, 34, 200), (132, 84, 244), (6, 4, 20)
MOUTH, TONGUE = (92, 18, 56), (232, 112, 122)

FINS = {
    "dorsal": ((1505, 137), (1640, 420), (1768, 690), (1800, 690), (1815, 420), (2170, 200), (2170, 100), (1490, 100)),
    "belly_fin": ((1762, 892), (1650, 1100), (1505, 1372), (1500, 1470), (2170, 1470), (2170, 1380), (1810, 1060), (1788, 902)),
    "tail": ((1790, 680), (2030, 570), (2030, 1000), (1790, 905)),
}  # fmt: skip
# where a fin is held, the way it goes and how long it is
ROOTS = {
    "dorsal": ((1640, 420), (0.902, -0.431), 565),
    "belly_fin": ((1650, 1100), (0.88, 0.475), 530),
    "tail": ((1790, 795), (1.0, 0.0), 215),
    "near_fin": ((1345, 910), (1.0, 0.0), 290),
}
NEAR_FIN = ((1334, 858), (1440, 800), (1560, 780), (1652, 782), (1646, 830), (1610, 960), (1545, 1042), (1480, 1062), (1415, 1046), (1334, 968))
BOW = ((915, 1080), (960, 1080), (1020, 1114), (1075, 1120), (1130, 1110), (1170, 1084), (1210, 1084), (1218, 1110), (1218, 1260), (915, 1260))  # fmt: skip
BOW_KNOT = (1060, 1155)
HOLES = (
    ((970, 690), (1005, 636), (1080, 616), (1170, 626), (1218, 690), (1228, 846), (1170, 866), (1040, 866), (980, 800)),
    ((768, 660), (790, 632), (850, 626), (894, 660), (894, 800), (862, 826), (800, 820), (772, 780)),
    ((972, 572), (1100, 566), (1182, 556), (1182, 598), (1080, 618), (1010, 642), (972, 642)),
    ((818, 560), (850, 560), (894, 588), (894, 628), (860, 610), (818, 592)),
)
MOUTH_HOLE = ((752, 888), (850, 900), (905, 884), (958, 880), (958, 928), (900, 928), (870, 948), (790, 944), (760, 924))
EYES = ((1095, 748, 92, 92), (835, 737, 43, 68))  # center and half size
BROWS = (((996, 618), (1040, 612), (1100, 590), (1160, 580)), ((834, 578), (860, 584), (880, 604)))
MIDDLE = (1400, 790)


# ------------------------------------------------------------------- parts
CUT = Cutout("angelfish_classmate")
put = CUT.put


def cut_parts():
    y, x = np.mgrid[: CUT.rows, : CUT.columns] * 2.0
    picture, fish, outline = CUT.picture, CUT.shape, CUT.outline
    masks = {name: outline(points) & fish for name, points in FINS.items()}
    masks |= {"near_fin": outline(NEAR_FIN) & fish, "bow": outline(BOW) & fish}
    parts = {name: (picture, mask) for name, mask in masks.items()}
    # around the front fin lies the stripe, which does not belong to it
    navy = (picture[..., 2] > picture[..., 0]) & (picture.max(axis=2) > 70)
    parts["near_fin"] = picture, masks["near_fin"] & ~(navy & ((x < 1346) | (y < 800)))

    body = fish & ~np.logical_or.reduce([mask for name, mask in masks.items() if name != "near_fin"])
    colors = picture.copy()
    # the stripes go on under the front fin
    hidden = outline([(1345 + (a - 1345) * 1.04 - 4, 910 + (b - 910) * 1.08) for a, b in NEAR_FIN]) & fish
    first, second = np.interp(y, (785, 1050), (1457, 1400)), np.interp(y, (780, 940, 1060), (1603, 1592, 1575))
    colors[hidden] = NAVY
    colors[hidden & (x > first) & (x < second)] = UNDER_FIN
    skin = body & (picture[..., 0] > 205)
    for points in HOLES:
        colors = spread(colors, outline(points) & body, skin)
    colors = spread(colors, outline(MOUTH_HOLE) & body, skin)
    # the chin behind the bow tie
    chin = masks["bow"] & (y < 1085 + (x - 960) * 0.44)
    colors = spread(colors, chin, body & (picture.max(axis=2) > 70))
    parts["body"] = colors, body | chin
    return parts


CUT.parts = cut_parts()


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, side, look, look_up, lid, happy):
    """`lid`: 0 as in the picture, 1 closed, below 0 wide open; `look` -1 is forward, to the left."""
    x, y, rx, ry = EYES[side]
    ry = ry * (1 + 0.10 * max(0.0, -lid))
    if lid > 0.9 or happy:
        bow = -1 if happy else 1  # an arc of laughter or a closed lid
        middle = y + (24 if happy else -16)
        arc = np.abs(np.hypot((X - x) / rx, (Y - middle) / 58) - 0.9) * 54 < 10
        paint.fill(arc & ((Y - middle) * bow > 10), INK)
        return
    ball = ellipse(X, Y, x, y, rx, ry)
    inside = ball < 0
    paint.fill((ball < 9) | ((ellipse(X, Y, x, y - 14, rx + 5, ry + 4) < 6) & (Y < y - ry * 0.25)), INK)
    paint.fill(inside, WHITE)
    paint.fill(inside & (Y < y - ry * 0.6), SHADE)
    size, tall = ((63, 1.12), (28, 2.05))[side]
    small = 1 - 0.16 * max(0.0, -lid)  # surprise makes the iris smaller
    px, py = x + (17, 6)[side] + look * rx * (0.46 if look < 0 else 0.12), y - 2 + look_up * 22
    iris = ellipse(X, Y, px, py, size * small, size * tall * small)
    paint.fill(inside & (iris < 0), IRIS)
    paint.fill(inside & (iris < 0) & (Y < py - 30), IRIS_DARK)
    paint.fill(inside & (iris < 0) & (Y > py + 36), IRIS_LIGHT)
    paint.fill(inside & (ellipse(X, Y, px + 4, py - 4, size * 0.64 * small, size * tall * 0.68 * small) < 0), PUPIL)
    paint.fill(inside & (np.maximum(np.abs(X - px + (18, 4)[side]), np.abs(Y - py + 26)) < (18, 11)[side]), (255, 255, 255))
    if lid > 0.02:
        edge = y - ry + 2 * ry * lid + 6 * ((X - x) / rx) ** 2
        paint.fill((ball < 9) & (Y < edge), SKIN)
        paint.fill(inside & (Y < edge - 28), SKIN_LIGHT)
        paint.fill((ball < 9) & (np.abs(Y - edge) < 10), INK)


def draw_brow(paint, X, Y, side, up, tilt):
    points = np.array(BROWS[side], float)
    middle = points.mean(axis=0)
    a = math.radians(-tilt if side else tilt)
    points = [(middle[0] + (x - middle[0]) * math.cos(a) - (y - middle[1]) * math.sin(a), middle[1] + (x - middle[0]) * math.sin(a) + (y - middle[1]) * math.cos(a) - up) for x, y in points]
    paint.fill(limb(X, Y, points, [10, 12, 11, 9][: len(points)]) < 0, NAVY)


def draw_mouth(paint, X, Y, mouth):
    """Half the width, how far it is open and how far the corners are drawn up; the clever one, on the right, more."""
    wide, gap, smile = mouth
    x, y = 852, 912
    u = (X - x) / wide
    line = y + 6 - smile * (u**2 + 0.35 * u)
    if gap < 4:
        paint.fill((np.abs(u) < 1) & (np.abs(Y - line) < 9), INK)
        return
    arch = np.sqrt(np.clip(1 - u**2, 0, 1))
    line = line - 8
    bottom = line + gap * arch
    paint.fill((np.abs(u) < 1.08) & (Y > line - 9) & (Y < bottom + 9), INK)
    paint.fill((np.abs(u) < 0.96) & (Y > line + 4) & (Y < bottom), MOUTH)
    paint.fill((np.abs(u) < 0.62) & (Y > line + gap * 0.5) & (Y < bottom - 2), TONGUE)


# -------------------------------------------------------------------- pose
CLEVER, SMALL, PUSHED = (86, 0, 20), (50, 0, -8), (46, 0, 14)
# what the mouth does while it speaks, one shape for two frames
WORDS = ((66, 40, 12), (72, 22, 16), (52, 54, 6), (80, 0, 18), (68, 46, 14), (56, 28, 8), (80, 0, 18), (48, 52, 4), (70, 34, 14), (76, 0, 16), (56, 56, 8), (70, 24, 14))


def pose(
    phase=0.0, x=0.0, y=0.0, tilt=0.0, squash=0.0,  # all of it: moved (art pixels), turned, pressed
    fins=1.0, wide=0.0, near=0.0, reach=1.0, bow=0.0,  # fins: how lively, how far spread; the front one turned, longer
    look=0.0, look_up=0.0, lid=0.0, happy=False, brow=((0, 0), (0, 0)), mouth=CLEVER,
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    X, Y = turned(X, Y, MIDDLE, tilt, (x * UNIT, y * UNIT))
    X, Y = MIDDLE[0] + (X - MIDDLE[0]) * (1 + squash * 0.6), MIDDLE[1] + (Y - MIDDLE[1]) / (1 - squash)
    put(paint, "tail", flowing(X, Y, ROOTS["tail"], phase * 2, 34 * fins, 0.0))
    put(paint, "dorsal", flowing(X, Y, ROOTS["dorsal"], phase + 0.6, 30 * fins, -wide))
    put(paint, "belly_fin", flowing(X, Y, ROOTS["belly_fin"], phase + 2.4, 30 * fins, wide))
    put(paint, "body", (X, Y))
    put(paint, "bow", turned(X, Y, BOW_KNOT, bow))
    for side in (0, 1):
        draw_eye(paint, X, Y, side, look, look_up, lid, happy)
        draw_brow(paint, X, Y, side, *brow[side])
    draw_mouth(paint, X, Y, mouth)
    root = ROOTS["near_fin"][0]
    fx, fy = turned(X, Y, root, near)
    fx = root[0] + (fx - root[0]) / reach
    put(paint, "near_fin", flowing(fx, fy, ROOTS["near_fin"], phase * 2 + 1.2, 14 * fins, 0.0))
    return outlined(paint.frame())


# -------------------------------------------------------------- animations
# every animation is a list of what pose() needs, so that the frames can be drawn side by side
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def blink(i, *starts):
    return max((0.0, *((0.45, 1.0, 1.0, 0.5)[i - s] for s in starts if 0 <= i - s < 4)))


def floating(i, lively=1.0):
    """Every loop is made of 24 frames, so that one can take over from another at any moment."""
    return dict(phase=round((i % 24) / 24 * math.tau, 4), fins=lively, y=round(1.4 * wave(i, 24), 1), squash=round(0.010 * wave(i, 24, 4), 3), near=round(7 * lively * wave(i, 12, 2), 1))


def words(i):
    return WORDS[i // 2 % len(WORDS)]


def idle():
    """Looks down at the notebook, has an idea, then puts its bow tie straight."""
    out = []
    for i in range(120):
        down = glide(i, (0, 0), (16, 0), (21, 1), (42, 1), (47, 0), (120, 0))
        idea = glide(i, (0, 0), (43, 0), (47, 1), (62, 1), (68, 0), (120, 0))
        tidy = glide(i, (0, 0), (76, 0), (84, 1), (102, 1), (110, 0), (120, 0))
        move = floating(i)
        move["near"] = round(move["near"] * (1 - tidy) - 62 * idea + tidy * (138 + 5 * wave(i, 6)), 1)
        lid = max(blink(i, 10, 44, 74, 112), 0.4 * tidy, -0.6 * idea if idea > 0.5 else 0, key=abs)
        out.append(dict(**move, tilt=round(-4 * down + 2 * idea + 3 * tidy, 1), wide=round(0.07 * idea, 3), reach=round(1 + 0.12 * tidy, 2), bow=round(7 * tidy * wave(i, 6), 1), look=round(-0.4 * down, 2), look_up=round(0.9 * down - 0.6 * idea, 2), lid=round(lid, 2), brow=((round(20 * idea, 1), 0), (round(20 * idea, 1), 0)), mouth=SMALL if down > 0.5 else CLEVER))
    return out


def calm(speaks):
    return [dict(**floating(i), lid=blink(i, 15), mouth=words(i) if speaks else CLEVER) for i in range(24)]


def explain(speaks):
    """Lectures: chin up, the front fin raised like a finger."""
    return [dict(**floating(i) | dict(near=round(-68 + 10 * wave(i, 12), 1)), tilt=4, wide=0.05, reach=1.12, look_up=-0.1, lid=max(0.24, blink(i, 13)), brow=((16, -6), (4, 0)), mouth=words(i) if speaks else CLEVER) for i in range(24)]


def thinking(speaks):
    """Eyes up, the front fin at the chin."""
    out = []
    for i in range(24):
        lips = words(i) if speaks else PUSHED
        out.append(dict(**floating(i, 0.7) | dict(near=round(152 + 5 * wave(i, 12), 1)), tilt=-2, reach=1.15, look=-0.35, look_up=-1.0, lid=blink(i, 8), brow=((22, -4), (-2, 6)), mouth=(lips[0] * 0.8, lips[1] * 0.7, lips[2])))
    return out


def surprised(speaks):
    """All fins spread stiffly."""
    out = []
    for i in range(24):
        lips = words(i)
        out.append(dict(**floating(i, 0.5) | dict(near=round(-34 + 4 * wave(i, 6), 1), squash=-0.03), tilt=3, wide=0.14, bow=6 * wave(i, 6), look=-0.3, lid=blink(i, 19) or -1.0, brow=((34, 0), (30, 0)), mouth=(50, max(24, lips[1]), 0) if speaks else (42, 54, 0)))
    return out


def happy(speaks):
    """Bounces with laughing eyes and waves the front fin."""
    out = []
    for i in range(24):
        move = floating(i, 1.5) | dict(y=round(-2.6 * abs(wave(i, 24)), 1), near=round(-36 + 26 * wave(i, 8), 1))
        out.append(dict(**move, tilt=round(3 * wave(i, 24), 1), wide=0.09, bow=5 * wave(i, 8), happy=True, brow=((14, 0), (12, 0)), mouth=words(i) if speaks else (76, 44, 16)))
    return out


MOODS = {"calm": calm, "explain": explain, "thinking": thinking, "surprised": surprised, "happy": happy}
ANIMATIONS = ["idle", *(name + end for name in MOODS for end in ("", "_talk"))]


def draw(frame):
    return pose(**frame)


def plan(name):
    return idle() if name == "idle" else MOODS[name.removesuffix("_talk")](name.endswith("_talk"))


if __name__ == "__main__":
    names = sys.argv[1:] or ANIMATIONS
    with ProcessPoolExecutor(18) as pool:
        drawn = {name: pool.map(draw, plan(name), chunksize=4) for name in names}
        for name in names:
            frames = list(drawn[name])
            save_animations(f"{FOLDER}/{name}", name, {name: (frames, FPS, True)})
            save_gif(ASSETS / FOLDER / name / f"{name}.gif", frames)
    join_animations(FOLDER, ANIMATIONS)
