"""Cuts the old turtle, the teacher, out of the user's picture and moves it.

python tools/characters/turtle_teacher.py [animation ...]

`reference/turtle_teacher.webp` is that picture. Every animation goes into its own folder in
`assets/characters/turtle_teacher/`: the sheet for the game and a GIF to look at;
`turtle_teacher_frames.tres` joins them for the scene. Shell, skin, flippers, eyebrows, glasses and bow tie are the
picture, cut apart; only the eyes and the inside of the mouth are drawn anew after it. Outlines are measured in the picture.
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

FOLDER = "characters/turtle_teacher"
W, H = 132, 96  # art pixels of a frame; the turtle itself is 109 x 78
UNIT = 13.0  # lengths of the outlines in one art pixel
MIDDLE = (1370, 790)
LEFT, TOP = MIDDLE[0] - W / 2 * UNIT, MIDDLE[1] - H / 2 * UNIT  # what lies in the corner of the frame
FPS = 12

INK, WHITE, SHADE = (24, 18, 12), (250, 250, 246), (196, 194, 190)
LID, LID_LIGHT = (142, 130, 88), (172, 158, 110)
IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (92, 46, 10), (146, 78, 14), (206, 128, 28), (14, 8, 6)
MOUTH, TONGUE = (78, 26, 34), (196, 98, 96)

SHELL = (
    (1205, 340), (1255, 395), (1290, 445), (1312, 500), (1345, 515), (1345, 585), (1400, 632), (1470, 718), (1500, 748), (1560, 788), (1640, 840),
    (1700, 897), (1725, 930), (1790, 950), (1985, 950), (2065, 925), (2065, 875), (2000, 835), (1995, 690), (1910, 490), (1800, 350), (1560, 280), (1400, 278), (1290, 312),
)  # fmt: skip
UNDER_HEAD = ((1130, 400), (1205, 340), (1255, 395), (1312, 500), (1345, 515), (1345, 585), (1420, 650), (1330, 640), (1180, 560))
FLIPPERS = {
    "far_front": ((990, 815), (1060, 850), (1060, 985), (1000, 985), (920, 1060), (860, 1120), (740, 1200), (650, 1200), (650, 1080), (740, 930), (880, 850)),
    "far_back": ((1295, 1075), (1500, 1095), (1545, 1250), (1420, 1255), (1330, 1180)),
    "back": ((1850, 1015), (1900, 952), (1995, 945), (2095, 1060), (2095, 1145), (1990, 1145), (1890, 1090)),
    "near_front": (
        (1484, 890), (1500, 858), (1545, 838), (1610, 848), (1665, 885), (1700, 935), (1712, 985), (1770, 1010), (1860, 1100), (1975, 1210),
        (1975, 1310), (1820, 1310), (1660, 1250), (1555, 1140), (1500, 1050), (1488, 960),
    ),
}  # fmt: skip
# where a flipper is held, the way it hangs and how long it is
ROOTS = {
    "far_front": ((1010, 890), (-0.80, 0.60), 430),
    "far_back": ((1370, 1090), (0.72, 0.69), 190),
    "back": ((1910, 975), (0.76, 0.65), 200),
    "near_front": ((1565, 920), (0.72, 0.69), 480),
}
UNDER_FLIPPER = ((1478, 850), (1610, 848), (1712, 940), (1830, 1030), (1700, 1080), (1545, 1115), (1480, 1112))
BOW = ((1042, 850), (1130, 868), (1200, 870), (1290, 842), (1310, 850), (1310, 960), (1290, 982), (1190, 950), (1140, 950), (1085, 978), (1060, 965))
BOW_KNOT = (1172, 910)
BROWS = (
    ((1033, 440), (1033, 390), (1060, 366), (1150, 362), (1240, 430), (1240, 470), (1226, 496), (1190, 484), (1140, 452), (1100, 440)),
    ((778, 448), (790, 385), (830, 362), (885, 366), (914, 395), (914, 440), (850, 442), (800, 456)),
)
EYE_HOLES = (
    ((1036, 512), (1060, 502), (1150, 502), (1167, 530), (1162, 580), (1100, 596), (1050, 588), (1036, 560)),
    ((818, 520), (850, 505), (888, 505), (888, 548), (874, 582), (840, 584), (818, 560)),
)
EYES = ((1100, 542, 62, 50), (858, 544, 38, 44))  # center and half size
GOLD, GOLD_LIGHT = (74, 50, 14), (176, 124, 40)
LENSES = ((1088, 551, 97, 102, 77, 79), (823, 546, 81, 97, 62, 76))  # center, half size outside and inside
LIPS = ((880, 694), (893, 697), (905, 709), (925, 706), (945, 691), (975, 682), (1005, 684), (1040, 700), (1075, 707), (1100, 702), (1130, 688))
NECK = (1300, 720)


# ------------------------------------------------------------------- parts
CUT = Cutout("turtle_teacher")
PICTURE, TURTLE, outline, put = CUT.picture, CUT.shape, CUT.outline, CUT.put


def ring(x, y, lens):
    cx, cy, wide, high, inner_wide, inner_high = lens
    return (np.hypot((x - cx) / wide, (y - cy) / high) < 1) & (np.hypot((x - cx) / inner_wide, (y - cy) / inner_high) > 1)


def cut_parts():
    y, x = np.mgrid[: CUT.rows, : CUT.columns] * 2.0
    r, b = PICTURE[..., 0], PICTURE[..., 2]
    parts = {name: (PICTURE, outline(points) & TURTLE) for name, points in FLIPPERS.items()}
    shell = outline(SHELL) & TURTLE
    behind = outline(UNDER_HEAD) & ~shell
    parts["shell"] = spread(PICTURE, behind, shell & (PICTURE.max(axis=2) > 60)), shell | behind
    bow = outline(BOW) & TURTLE & (r > b + 8) & (PICTURE[..., 1] < r * 0.62) | outline(BOW) & (PICTURE.max(axis=2) < 60)
    parts["bow"] = PICTURE, bow

    # skin and belly, whole also under the near flipper, the bow tie and the eyebrows
    skin = TURTLE & ~shell
    skin &= ~parts["back"][1] & ~(parts["far_back"][1] & (y > np.interp(x, (1300, 1400, 1550), (1094, 1107, 1118))))
    skin &= ~((x < 815) & (y > 452) & (y < 640))  # what is seen through the far lens
    skin &= ~(parts["far_front"][1] & (x < 1005))
    under = outline(UNDER_FLIPPER)
    skin &= ~(parts["near_front"][1] & ~under)
    bright = PICTURE.max(axis=2) > 70  # neither outline nor deep shadow
    known = skin & ~parts["near_front"][1] & ~bow & bright
    colors = spread(PICTURE, under & parts["near_front"][1], known & (y > 830))
    colors[under & parts["near_front"][1]] *= 0.82  # the shadow of the flipper
    colors = spread(colors, outline(BOW), known & (y > 800))
    white = (r - b < 46) & (PICTURE.min(axis=2) > 80)
    for side, points in enumerate(BROWS):
        area = outline(points)
        hair = area & TURTLE & white
        near = sum(np.roll(hair, step, axis).astype(int) for axis in (0, 1) for step in (-3, -2, -1, 0, 1, 2, 3))
        hair |= area & TURTLE & (near > 5)  # the dark gaps between the hairs belong to them
        parts[f"brow_{side}"] = np.maximum(PICTURE, (150, 134, 138)), hair
        colors = spread(colors, area, known & ~white)
    skin &= ~(outline(BROWS[1]) & (x < 835))
    for points in EYE_HOLES:
        colors = spread(colors, outline(points), known & ~white)
    parts["skin"] = colors, skin | under
    parts["glasses"] = PICTURE, TURTLE & ring(x, y, LENSES[0])
    return parts


CUT.parts = cut_parts()


def smooth(value):
    t = np.clip(value, 0, 1)
    return t * t * (3 - 2 * t)


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, side, look, look_up, lid, happy):
    """`lid`: 0 wide open, 0.3 as in the picture, 1 closed; `look` -1 is forward, to the left."""
    x, y, rx, ry = EYES[side]
    free = (X < 890) & ~((X > 876) & (Y > 560)) if side else True  # the beak hides a part of the far eye
    if lid > 0.9 or happy:
        bow = -1 if happy else 1  # an arc of laughter or a closed lid
        middle = y + (24 if happy else -12)
        arc = np.abs(np.hypot((X - x) / rx, (Y - middle) / 40) - 0.9) * 40 < 8
        paint.fill(arc & ((Y - middle) * bow > 6) & free, INK)
        return
    ball = ellipse(X, Y, x, y, rx, ry)
    inside = (ball < 0) & free
    paint.fill(inside, WHITE)
    size, tall = ((36, 1.05), (25, 1.35))[side]
    small = 1 - 0.22 * max(0.0, 0.15 - lid) / 0.15  # fright makes the iris smaller
    px, py = x + (-4, 10)[side] + look * rx * 0.36, y + 2 + look_up * 14
    iris = ellipse(X, Y, px, py, size * small, size * tall * small)
    paint.fill(inside & (iris < 0), IRIS)
    paint.fill(inside & (iris < 0) & (Y < py - 14), IRIS_DARK)
    paint.fill(inside & (iris < 0) & (Y > py + 16), IRIS_LIGHT)
    paint.fill(inside & (ellipse(X, Y, px, py - 2, size * 0.6 * small, size * tall * 0.62 * small) < 0), PUPIL)
    paint.fill(inside & (np.maximum(np.abs(X - px - 12), np.abs(Y - py + 12)) < 8), (255, 255, 255))
    edge = y - ry + 2 * ry * lid + 6 * ((X - x) / rx) ** 2
    paint.fill((ball < 3) & free & (Y < edge), LID)
    paint.fill(inside & (Y < edge - 20), LID_LIGHT)
    paint.fill((ball < 6) & free & (np.abs(Y - edge) < 8), INK)


def far_lens(hx, hy):
    """The thin frame that stands out from the face; drawn anew, because the outline would tear it."""
    paint = Paint((0, 0, W, H))
    cx, cy, wide, high = LENSES[1][:4]
    distance = (np.hypot((hx - cx) / (wide - 8), (hy - cy) / (high - 8)) - 1) * 80
    seen = ~((hx > 872) & (hy > 556)) & (hx < 905)
    frame = (np.abs(distance) < 8.5) & seen
    paint.fill(frame, GOLD)
    paint.fill(frame & (hy < cy - 62), GOLD_LIGHT)
    paint.fill((np.abs(hy - 534) < 9) & (hx > 726) & (hx < 752), GOLD)
    return paint.frame()


def put_brow(paint, X, Y, side, up, tilt):
    middle = ((1135, 420), (848, 408))[side]
    put(paint, f"brow_{side}", turned(X, Y, middle, -tilt if side else tilt, (0, -up)))


def jaw(X, Y, gap):
    """Where the skin of the lower jaw came from, and where one looks into the mouth. `gap`: how far it is open."""
    lips = np.interp(X, *zip(*LIPS))
    wide = 1 - smooth((X - 985) / 150)
    deep = Y - lips
    down = np.where(X < 880, smooth((Y - 640) / (60 + gap)), 1 - smooth((deep - 140) / 120)) * wide * gap
    lower = (deep > 0) | (X < 880)
    source = np.where(lower, Y - down, Y)
    inside = (X > 880) & (X < 1135) & (deep > 0) & (source < lips)
    return source, inside, deep, down


# -------------------------------------------------------------------- pose
# how far the mouth opens while it speaks, slowly: one value for three frames
WORDS = (30, 12, 44, 0, 34, 18, 40, 0)


def pose(
    phase=0.0, x=0.0, y=0.0, tilt=0.0, squash=0.0,  # all of it: moved (art pixels), turned, pressed
    nod=0.0, fins=1.0, far=0.0, near=0.0, bow=0.0,  # head turned, below 0 it sinks; flippers: how lively, how turned
    look=0.0, look_up=0.0, lid=0.3, happy=False, brow=((0, 0), (0, 0)), mouth=0.0,
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    X, Y = turned(X, Y, MIDDLE, tilt, (x * UNIT, y * UNIT))
    X, Y = MIDDLE[0] + (X - MIDDLE[0]) * (1 + squash * 0.5), MIDDLE[1] + (Y - MIDDLE[1]) / (1 - squash)

    def flipper(name, angle, late, bend):
        put(paint, name, flowing(*turned(X, Y, ROOTS[name][0], angle), ROOTS[name], phase + late, bend * fins, 0.0))

    flipper("far_back", 4 * fins * math.sin(phase + 2.0), 2.0, 12)
    flipper("back", 5 * fins * math.sin(phase + 0.8), 0.8, 12)
    flipper("far_front", far, 0.6, 22)
    put(paint, "shell", (X, Y))
    # the head turns, the wrinkled neck follows less and less
    share = 1 - smooth(((X - 1050 + Y - 550) * 0.707 - 150) / 230)
    hx, hy = turned(X, Y, NECK, nod)
    hx, hy = X + (hx - X) * share, Y + (hy - Y) * share
    source, inside, deep, down = jaw(hx, hy, mouth)
    put(paint, "skin", (hx, source))
    if mouth > 3:
        paint.fill(inside, MOUTH)
        paint.fill(inside & (deep > down * 0.55) & (hx > 940) & (hx < 1070), TONGUE)
    for side in (0, 1):
        draw_eye(paint, hx, hy, side, look, look_up, lid, happy)
    put(paint, "glasses", (hx, hy))
    for side in (0, 1):
        put_brow(paint, hx, hy, side, *brow[side])
    put(paint, "bow", turned(X, Y, BOW_KNOT, bow + nod * 0.4))
    flipper("near_front", near, 0.0, 26)
    frame, lens = outlined(paint.frame()), far_lens(hx, hy)
    return np.where(lens[..., 3:] > 0, lens, frame)


# -------------------------------------------------------------- animations
# every animation is a list of what pose() needs, so that the frames can be drawn side by side
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def blink(i, *starts):
    """Old eyelids are slow."""
    return max((0.3, *((0.6, 1.0, 1.0, 1.0, 0.6)[i - s] for s in starts if 0 <= i - s < 5)))


def floating(i, lively=1.0):
    """Every loop is made of 24 frames, so that one can take over from another at any moment."""
    return dict(
        phase=round((i % 24) / 24 * math.tau, 4), fins=lively, y=round(1.3 * wave(i, 24), 1), squash=round(0.008 * wave(i, 24, 4), 3),
        nod=round(0.8 * wave(i, 24, 6), 2), far=round(5 * lively * wave(i, 24, 3), 1), near=round(-5 * lively * wave(i, 24, 3), 1),
    )  # fmt: skip


def words(i):
    return WORDS[i // 3 % len(WORDS)]


def added(move, **more):
    return move | {name: round(move.get(name, 0.0) + value, 2) for name, value in more.items()}


def idle():
    """Nods off while waiting for the bell, starts up, looks around whether anybody saw it, and up to the bell."""
    out = []
    for i in range(144):
        doze = glide(i, (0, 0), (14, 0), (50, 1), (80, 1), (84, 0), (144, 0))
        start = glide(i, (0, 0), (80, 0), (84, 1), (92, 1), (100, 0), (144, 0))
        bell = glide(i, (0, 0), (106, 0), (113, 1), (130, 1), (138, 0), (144, 0))
        lid = 0.3 + 0.75 * doze - 0.3 * start - 0.1 * bell
        move = added(floating(i, 1 - 0.6 * doze), nod=-6 * doze + 4 * start + 3 * bell, far=-6 * doze + 16 * start)
        look = -0.8 * start * (1 if i < 90 else -0.6) - 0.6 * bell
        up = round(26 * start - 10 * doze + 12 * bell, 1)
        snore = 14 if doze > 0.9 and i % 24 < 12 else 0
        out.append(dict(**move, look=round(look, 2), look_up=round(-0.9 * bell + 0.4 * doze, 2), lid=round(max(lid, blink(i, 100) if i > 95 else 0), 2), brow=((up, 0), (up, 0)), mouth=16 if start > 0.5 else snore))
    return out


def calm(speaks):
    return [dict(**floating(i), lid=blink(i, 14), mouth=words(i) if speaks else 0) for i in range(24)]


def explain(speaks):
    """Lectures with a raised flipper and one raised eyebrow."""
    return [dict(**added(floating(i, 0.7), nod=2.5, far=48 + 5 * wave(i, 12)), lid=max(0.22, blink(i, 12) if i > 11 else 0), look=-0.2, brow=((20, -4), (2, 0)), mouth=words(i) if speaks else 0) for i in range(24)]


def sleepy(speaks):
    """The head sinks, the eyes are nearly closed."""
    return [dict(**added(floating(i, 0.4), nod=-4.5 + 0.8 * wave(i, 24), far=-6), lid=0.72 if 6 < i < 18 else 0.98, look_up=0.6, brow=((-8, 4), (-8, 4)), mouth=words(i) * 0.5 if speaks else (12 if i < 12 else 0)) for i in range(24)]


def surprised(speaks):
    """Wide awake at once: eyes round, eyebrows high, flippers spread."""
    return [dict(**added(floating(i, 0.7), nod=4, far=24, near=-10, squash=-0.02), lid=blink(i, 19) if i > 18 else 0.0, look=-0.2, brow=((36, 0), (32, 0)), bow=round(5 * wave(i, 8), 1), mouth=max(18, words(i)) if speaks else 34) for i in range(24)]


def happy(speaks):
    """Chuckles with laughing eyes, the bow tie hops."""
    out = []
    for i in range(24):
        move = added(floating(i, 1.4), nod=2 + 1.5 * wave(i, 8), far=16 + 8 * wave(i, 12), near=-6 * wave(i, 12))
        move["y"] = round(-2.0 * abs(wave(i, 24)), 1)
        out.append(dict(**move, happy=True, bow=round(6 * wave(i, 8), 1), brow=((14, 0), (12, 0)), mouth=max(10, words(i)) if speaks else 26))
    return out


MOODS = {"calm": calm, "explain": explain, "sleepy": sleepy, "surprised": surprised, "happy": happy}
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
