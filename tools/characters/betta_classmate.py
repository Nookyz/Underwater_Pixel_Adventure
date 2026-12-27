"""Cuts the betta girl of the classroom out of the user's picture and moves her.

python tools/characters/betta_classmate.py [animation ...] [pearl]

`reference/betta_classmate.webp` is that picture. Every animation goes into its own folder in
`assets/characters/betta_classmate/`: the sheet for the game and a GIF to look at; `betta_classmate_frames.tres`
joins them for the scene. `pearl` is a layer for the clip, with the same animations, shown once she has got her pearl;
only `wear`, in which she puts it in, has it drawn in. Body and fins are the picture; the eyes, the mouth and the
setting of the clip are drawn anew after it, because the picture has smaller pixels. Outlines are measured in the
picture at 2576 pixels wide.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import Paint, ellipse, limb, save_animations  # noqa: E402
from canvas import ASSETS  # noqa: E402
from ship_crab import glide, join_animations, outlined, save_gif, turned  # noqa: E402

HERE = Path(__file__).parent
FOLDER = "characters/betta_classmate"
W, H = 140, 116  # art pixels of a frame; the fish itself is 109 x 90
UNIT = 13.48  # lengths of the outlines in one art pixel
LEFT, TOP = 600 - 15 * UNIT, 113 - 14 * UNIT  # what lies in the corner of the frame
FPS = 12
PEARL_BOX = (32, 28, 26, 26)  # the part of the frame the layer with the pearl covers

INK, WINE = np.array((44, 6, 24)), (112, 6, 34)
LID, LID_LIGHT = (206, 26, 44), (244, 72, 58)
WHITE, SHADE = (250, 246, 248), (206, 188, 214)
IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (112, 44, 14), (184, 86, 20), (238, 154, 44), (40, 8, 22)
GOLD, GOLD_LIGHT, GOLD_DARK = (232, 164, 36), (255, 224, 116), (122, 62, 14)
PEARL, PEARL_LIGHT, PEARL_SHADE = (240, 230, 236), (255, 255, 255), (190, 176, 210)
MOUTH, TONGUE = (92, 6, 34), (240, 116, 116)

FINS = {
    "tail": ((1365, 596), (1440, 582), (1470, 556), (1512, 508), (1562, 464), (1700, 330), (1900, 330), (2100, 480), (2110, 800), (1960, 1070), (1860, 1170), (1620, 1210), (1524, 1136), (1506, 1100), (1482, 1000), (1462, 900), (1440, 840), (1392, 782), (1425, 720), (1425, 650)),
    "dorsal": ((962, 402), (950, 300), (1050, 170), (1230, 80), (1400, 80), (1750, 220), (1750, 330), (1650, 400), (1600, 430), (1562, 464), (1512, 508), (1470, 556), (1440, 582), (1350, 572), (1262, 546), (1200, 520), (1112, 492), (1072, 476), (1040, 442), (990, 430)),
    "anal": ((985, 908), (1100, 905), (1200, 860), (1392, 782), (1440, 840), (1462, 900), (1482, 1000), (1506, 1100), (1524, 1136), (1740, 1210), (1720, 1340), (1300, 1340), (1150, 1200), (1086, 1130), (1070, 1080), (1050, 1010)),
    "ribbon_far": ((840, 900), (905, 903), (925, 960), (940, 1030), (946, 1100), (962, 1160), (1010, 1300), (940, 1300), (820, 1080), (820, 980)),
    "ribbon_near": ((905, 903), (985, 908), (1050, 1010), (1070, 1080), (1086, 1130), (1150, 1200), (1290, 1290), (1290, 1350), (1180, 1350), (1000, 1220), (946, 1100), (925, 960)),
}  # fmt: skip
# where a fin is held, the way it hangs and how long it is
ROOTS = {
    "tail": ((1400, 690), (0.99, 0.12), 640),
    "dorsal": ((1115, 474), (0.447, -0.894), 480),
    "anal": ((1190, 846), (0.31, 0.95), 460),
    "ribbon_far": ((875, 900), (0.26, 0.966), 380),
    "ribbon_near": ((945, 903), (0.57, 0.82), 460),
}
NEAR_FIN = ((1016, 772), (1100, 730), (1180, 734), (1210, 790), (1200, 858), (1120, 916), (1072, 912), (1030, 830))
NEAR_ROOT = (1036, 795)
# the edge of the face behind the far eye
CHEEK = ((700, 602), (672, 640), (656, 690), (648, 742), (654, 790))
FACE = (
    ((590, 570), (705, 596), (716, 660), (712, 735), (775, 742), (780, 800), (660, 800), (640, 750), (590, 700)),
    ((786, 640), (830, 606), (870, 592), (960, 592), (990, 640), (990, 690), (956, 740), (930, 782), (820, 784), (786, 740)),
)
EYES = ((676, 700, 36, 60), (872, 702, 76, 74))  # center and half size
LASHES = (
    (((655, 652), (622, 622)), ((646, 672), (604, 654))),
    (((900, 632), (912, 596)), ((926, 648), (956, 614)), ((942, 670), (984, 652))),
)
BROWS = (((660, 612), (680, 600), (700, 598)), ((812, 592), (850, 570), (900, 566), (936, 578)))
SETTING, SETTING_SIZE = (1012, 495), 38
MIDDLE, SPIN = (1080, 680), 600 - 15 * UNIT + W / 2 * UNIT


# ------------------------------------------------------------------- parts
def load():
    """Half as large as the outlines, which also calms the scales."""
    picture = np.array(Image.open(HERE / "reference" / "betta_classmate.webp").convert("RGB")).astype(int)
    r, g, b = (picture[..., i] for i in range(3))
    green = g > np.maximum(r, b) + 14
    premultiplied = np.dstack([np.where(green[..., None], 0, picture), ~green * 255]).astype(np.float32)
    layers = [np.array(Image.fromarray(premultiplied[..., i]).resize((1288, 723), Image.BOX)) for i in range(4)]
    solid = layers[3] / 255
    return np.dstack(layers[:3]) / np.maximum(solid, 0.02)[..., None], solid > 0.5


PICTURE, FISH = load()
ROWS, COLUMNS = FISH.shape


def outline(points):
    image = Image.new("1", (COLUMNS, ROWS))
    ImageDraw.Draw(image).polygon([(x / 2, y / 2) for x, y in points], fill=1)
    return np.array(image)


def spread(colors, hole):
    """Fills the hole with the colors around it, without a seam."""
    colors = colors.copy()
    rows, columns = (np.flatnonzero(hole.any(axis=a)) for a in (1, 0))
    around = slice(rows[0] - 4, rows[-1] + 5), slice(columns[0] - 4, columns[-1] + 5)
    part, inside = colors[around].copy(), hole[around]
    part[inside] = part[~inside].mean(axis=0)
    for _ in range(1500):
        near = sum(np.roll(part, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4
        part[inside] = near[inside]
    colors[around] = part
    return colors


def cut_parts():
    parts = {name: (PICTURE, outline(points) & FISH) for name, points in FINS.items()}
    near = outline(NEAR_FIN) & FISH
    parts["near_fin"] = PICTURE, near & (PICTURE[..., 0] > 60)
    face = np.logical_or.reduce([outline(points) for points in FACE])
    outside = outline(((560, 560), (700, 560), *CHEEK, (560, 790)))
    body = (FISH | face) & ~outside & ~np.logical_or.reduce([mask for name, (_, mask) in parts.items() if name != "near_fin"])
    colors = PICTURE.copy()
    # what is not skin must not flow into the holes
    for hole, known in ((face & body, body & (PICTURE[..., 0] > 190)), (near, body & ~near & (PICTURE[..., 0] < 215))):
        hole = np.logical_or.reduce([np.roll(hole, s, a) for s, a in ((0, 0), (2, 0), (-2, 0), (2, 1), (-2, 1))]) & body
        filled = np.where((known & ~hole)[..., None], colors, colors[known & ~hole].mean(axis=0))
        colors = np.where(hole[..., None], spread(filled, hole), colors)
    parts["body"] = colors, body
    return parts


PARTS = cut_parts()


def put(paint, name, at, light=1.0):
    colors, mask = PARTS[name]
    rows, columns = np.floor(at[1] / 2).astype(int), np.floor(at[0] / 2).astype(int)
    known = (rows >= 0) & (rows < ROWS) & (columns >= 0) & (columns < COLUMNS)
    rows, columns = np.clip(rows, 0, ROWS - 1), np.clip(columns, 0, COLUMNS - 1)
    paint.fill(known & mask[rows, columns], colors[rows, columns] * light)


def flowing(X, Y, name, phase, amount, lean, wide):
    """Silk in the water: a wave runs from the root to the end. `lean` tips the fin over, `wide` opens or folds it."""
    (x, y), (ax, ay), length = ROOTS[name]
    along, beside = (X - x) * ax + (Y - y) * ay, (Y - y) * ax - (X - x) * ay
    t = np.clip(along / length, 0, 1.2)
    beside = beside - amount * t**1.4 * np.sin(phase - 2.6 * t) - lean * length * t**1.5
    beside = beside / (1 + wide * t)
    along = along - amount * 0.25 * t**1.4 * np.cos(phase - 2.6 * t)
    return x + along * ax - beside * ay, y + along * ay + beside * ax


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, side, look, look_up, lid, happy):
    """`lid`: 0 as in the picture, 1 closed, below 0 wide open."""
    x, y, rx, ry = EYES[side]
    ry = ry * (1 + 0.10 * max(0.0, -lid))
    out = 1 if side else -1
    ball = ellipse(X, Y, x, y, rx, ry)
    if lid > 0.9 or happy:
        bow = -1 if happy else 1  # an arc of laughter or a closed lid
        middle = y + (24 if happy else -26)
        arc = np.abs(np.hypot((X - x) / rx, (Y - middle) / 56) - 0.9) * 50 < 9
        paint.fill(arc & ((Y - middle) * bow > 12), INK)
        for near, far in ((0.62, 1.02), (0.88, 1.32)):
            height = middle + bow * 56 * 0.9 * math.sqrt(max(0.0, 1 - near**2))
            tip = height + (-26 if happy else 20) * (1.25 - near)
            paint.fill(limb(X, Y, [(x + out * rx * near, height), (x + out * rx * far, tip)], [8, 6]) < 0, INK)
        return
    inside = ball < 0
    paint.fill(ball < 8, INK)
    paint.fill(inside, WHITE)
    paint.fill(inside & (Y < y - ry * 0.45), SHADE)
    size = 27 if side == 0 else 54
    px, py = x + (4 if side == 0 else 10) + look * rx * 0.34, y + 4 + look_up * 22
    tall = 1.75 if side == 0 else 1.05
    iris = ellipse(X, Y, px, py, size, size * tall)
    paint.fill(inside & (iris < 0), IRIS)
    paint.fill(inside & (iris < 0) & (Y < py - 16), IRIS_DARK)
    paint.fill(inside & (iris < 0) & (Y > py + 22), IRIS_LIGHT)
    paint.fill(inside & (ellipse(X, Y, px, py - 2, size * 0.54, size * 0.54 * tall) < 0), PUPIL)
    glint = 9 if side == 0 else 15
    paint.fill(inside & (np.maximum(np.abs(X - px + size * 0.4), np.abs(Y - py + 28)) < glint), (255, 255, 255))
    edge = y - ry + 2 * ry * max(0.0, lid) + 6 * ((X - x) / rx) ** 2
    if lid > 0.02:
        paint.fill((ball < 8) & (Y < edge), LID)
        paint.fill((ball < 0) & (Y < edge - 26) & (Y > y - ry + 12), LID_LIGHT)
        paint.fill((ball < 9) & (np.abs(Y - edge) < 11), INK)
    else:
        paint.fill((ball < 13) & (ellipse(X, Y, x - out * 6, y + 15, rx, ry) > 0) & (Y < y - ry * 0.05), INK)
    drop = 2 * ry * max(0.0, lid)
    for a, b in LASHES[side]:
        paint.fill(limb(X, Y, [(a[0], a[1] + drop * 0.7), (b[0], b[1] + drop * 0.85)], [9, 7]) < 0, INK)


def draw_brow(paint, X, Y, side, up, tilt):
    points = np.array(BROWS[side], float)
    middle = points.mean(axis=0)
    a = math.radians(tilt if side else -tilt)
    points = [(middle[0] + (x - middle[0]) * math.cos(a) - (y - middle[1]) * math.sin(a), middle[1] + (x - middle[0]) * math.sin(a) + (y - middle[1]) * math.cos(a) - up) for x, y in points]
    paint.fill(limb(X, Y, points, [6, 9, 8, 6][: len(points)]) < 0, WINE)


def draw_mouth(paint, X, Y, mouth):
    """Half the width, how far it is open and how far its corners are drawn up."""
    wide, gap, smile = mouth
    x, y = 706, 772
    u = (X - x) / wide
    corner = y - smile * u**2
    arch = np.sqrt(np.clip(1 - u**2, 0, 1))
    within = np.abs(u) < 1
    paint.fill(within & (Y > corner - 27 * arch) & (Y < corner), LID_LIGHT)  # the small upper lip
    if gap < 4:
        paint.fill((np.abs(u) < 1.1) & (np.abs(Y - corner) < 8), INK)
        return
    bottom = corner + gap * arch
    paint.fill((np.abs(u) < 1.12) & (Y > corner - 9) & (Y < bottom + 9), INK)
    paint.fill(within & (Y > corner) & (Y < bottom), MOUTH)
    paint.fill(within & (Y > corner + gap * 0.5) & (Y < bottom - 2) & (np.abs(u) < 0.62), TONGUE)


def draw_setting(paint, X, Y, pearl):
    x, y = SETTING
    far = np.hypot(X - x, Y - y)
    paint.fill(far < SETTING_SIZE + 25, GOLD_DARK)
    paint.fill(far < SETTING_SIZE + 15, GOLD)
    paint.fill((far < SETTING_SIZE + 15) & (X - x + Y - y < -34), GOLD_LIGHT)
    paint.fill(far < SETTING_SIZE, WINE)
    if pearl:
        paint.fill(far < SETTING_SIZE + 9, PEARL_SHADE)
        paint.fill(np.hypot(X - x + 6, Y - y + 7) < SETTING_SIZE, PEARL)
        paint.fill(np.maximum(np.abs(X - x + 13), np.abs(Y - y + 14)) < 13, PEARL_LIGHT)


# -------------------------------------------------------------------- pose
CLOSED, SMILE, SMALL = (46, 0, 12), (52, 0, 20), (30, 0, -8)
# what the mouth does while she speaks, one shape for two frames
WORDS = ((40, 26, 6), (44, 14, 10), (34, 36, 0), (46, 0, 12), (44, 32, 8), (36, 18, 2), (48, 0, 14), (30, 28, 0), (44, 22, 9), (42, 0, 10), (38, 36, 3), (46, 16, 10))


@lru_cache(maxsize=None)
def pose(
    phase=0.0, x=0.0, y=0.0, tilt=0.0, squash=0.0, spin=0.0,  # the body: moved (art pixels), turned, pressed, spun
    silk=1.0, wide=0.0, lean=0.0, near=0.0, reach=1.0,  # the fins: how lively, open, thrown up; the front fin turned, longer
    look=0.0, look_up=0.0, lid=0.0, happy=False, brow=None, mouth=CLOSED, pearl=False,
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    side = math.cos(math.radians(spin))
    X = SPIN + (X - SPIN) / (math.copysign(max(abs(side), 0.16), side))
    X, Y = turned(X, Y, MIDDLE, tilt, (x * UNIT, y * UNIT))
    X, Y = MIDDLE[0] + (X - MIDDLE[0]) * (1 + squash * 0.6), MIDDLE[1] + (Y - MIDDLE[1]) / (1 - squash)
    put(paint, "ribbon_far", flowing(X, Y, "ribbon_far", phase + 0.8, 34 * silk, lean * 0.6, 0), 0.86)
    put(paint, "tail", flowing(X, Y, "tail", phase, 46 * silk, 0, wide))
    put(paint, "anal", flowing(X, Y, "anal", phase + 2.1, 34 * silk, -lean * 0.4, wide))
    put(paint, "dorsal", flowing(X, Y, "dorsal", phase + 3.6, 34 * silk, -lean * 0.4, wide))
    put(paint, "ribbon_near", flowing(X, Y, "ribbon_near", phase + 1.6, 40 * silk, lean * 0.6, 0))
    put(paint, "body", (X, Y))
    paint.fill(limb(X, Y, CHEEK, [7] * len(CHEEK)) < 0, INK)
    for eye in (0, 1):
        draw_eye(paint, X, Y, eye, look, look_up, lid, happy)
        if brow:
            draw_brow(paint, X, Y, eye, *brow)
    draw_mouth(paint, X, Y, mouth)
    draw_setting(paint, X, Y, pearl)
    fx, fy = turned(X, Y, NEAR_ROOT, near)
    put(paint, "near_fin", (NEAR_ROOT[0] + (fx - NEAR_ROOT[0]) / reach, fy))
    return outlined(paint.frame())


# -------------------------------------------------------------- animations
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def blink(i, *starts):
    return max((0.0, *((0.45, 1.0, 1.0, 0.5)[i - s] for s in starts if 0 <= i - s < 4)))


def floating(i, lively=1.0):
    """Every loop is made of 24 frames, so that one can take over from another at any moment."""
    return dict(phase=round((i % 24) / 24 * math.tau, 4), silk=lively, y=round(1.6 * wave(i, 24), 1), squash=round(0.012 * wave(i, 24, 4), 3), near=round(11 * lively * wave(i, 12, 2), 1))


def words(i):
    return WORDS[i // 2 % len(WORDS)]


def idle(pearl=False):
    """Waits, admires the shell below her, then opens all her fins."""
    out = []
    for i in range(120):
        down = glide(i, (0, 0), (28, 0), (33, 1), (56, 1), (61, 0), (120, 0))
        proud = glide(i, (0, 0), (74, 0), (81, 1), (102, 1), (110, 0), (120, 0))
        lid = max(blink(i, 12, 62, 114), 0.45 * proud)
        out.append(pose(**floating(i) | dict(tilt=round(4 * proud - 3 * down, 1), wide=round(0.16 * proud, 2)), look=-0.3 * down, look_up=round(0.9 * down - 0.3 * proud, 2), lid=round(lid, 2), mouth=SMILE if down > 0.5 or proud > 0.5 else CLOSED, pearl=pearl))
    return out


def calm(speaks, pearl=False):
    return [pose(**floating(i), lid=blink(i, 16), mouth=words(i) if speaks else CLOSED, pearl=pearl) for i in range(24)]


def proud(speaks, pearl=False):
    """Chin up, eyes half closed, all fins open."""
    return [pose(**floating(i) | dict(tilt=5.0, wide=0.18), look_up=-0.2, lid=max(0.42, blink(i, 14)), mouth=words(i) if speaks else SMILE, pearl=pearl) for i in range(24)]


def worried(speaks, pearl=False):
    """Fins folded, brows raised, a fin at her chest."""
    out = []
    for i in range(24):
        lips = words(i) if speaks else SMALL
        out.append(pose(**floating(i, 0.6) | dict(tilt=-3.0, wide=-0.2, near=round(-26 + 5 * wave(i, 12), 1)), look=-0.2, look_up=0.35, lid=blink(i, 6) or -0.5, brow=(4.0, 14.0), mouth=(lips[0] * 0.85, lips[1], -8), pearl=pearl))
    return out


def happy(speaks, pearl=False):
    """Bounces with laughing eyes and throws up her fins."""
    out = []
    for i in range(24):
        move = floating(i, 1.4) | dict(y=round(-2.6 * abs(wave(i, 24)), 1), tilt=round(2.5 * wave(i, 24), 1), wide=0.1, lean=0.12, near=round(-20 + 24 * wave(i, 8), 1))
        out.append(pose(**move, happy=True, mouth=words(i) if speaks else (46, 26, 10), pearl=pearl))
    return out


def give(speaks, pearl=False):
    """Leans forward and points down with the front fin: there it is."""
    return [pose(**floating(i) | dict(tilt=-6.0, near=round(92 + 6 * wave(i, 24), 1), reach=1.3), look=-0.4, look_up=0.2, lid=blink(i, 16), mouth=words(i) if speaks else SMILE, pearl=pearl) for i in range(24)]


ARRIVAL = 13  # the pearl is in its place


def wear():
    """The pearl comes flying, clicks into the clip; she squints with joy, spins around and shows herself."""
    out = []
    for i in range(84):
        move = floating(i, glide(i, (0, 1), (14, 1), (22, 1.8), (52, 1.8), (62, 1)))
        move["y"] = round(move["y"] + glide(i, (0, 0), (ARRIVAL, 0), (ARRIVAL + 1, 2.5), (ARRIVAL + 4, 0), (24, 2), (34, -4), (46, -4), (54, 0)), 1)
        move["tilt"] = glide(i, (0, 0), (5, 6), (ARRIVAL, 6), (19, 0), (54, 0), (60, 6), (76, 6), (83, 0))
        move["wide"] = glide(i, (0, 0), (24, 0), (34, 0.14), (54, 0.14), (60, 0.2), (76, 0.2), (83, 0))
        spin = glide(i, (0, 0), (26, 0), (52, 720), (84, 720)) % 360
        waits, laughs = i < ARRIVAL, 17 <= i < 56
        lid = -0.9 if waits and i > 2 else (0.42 if 58 <= i < 80 else blink(i, 80))
        out.append(pose(**move, spin=spin, look=0.5 if waits else 0.0, look_up=-1.0 if waits else 0.0, lid=lid, happy=laughs, mouth=(34, 30, 0) if i < 17 else (46, 26, 10) if laughs else SMILE, pearl=i >= ARRIVAL))
    return out


MOODS = {"calm": calm, "proud": proud, "worried": worried, "happy": happy, "give": give}


def draw(name, pearl=False):
    if name == "wear":
        return wear()
    if name == "idle":
        return idle(pearl)
    return MOODS[name.removesuffix("_talk")](name.endswith("_talk"), pearl)


LOOPS = ["idle", *(name + end for name in MOODS for end in ("", "_talk"))]
ANIMATIONS = [*LOOPS, "wear"]


def pearl_layer(bare, full):
    """Only what the pearl changes in the frame."""
    x, y, w, h = PEARL_BOX
    changed = (bare != full).any(axis=2)
    part = slice(y, y + h), slice(x, x + w)
    assert changed.sum() == changed[part].sum(), "the box of the pearl is too small"
    return np.where(changed[part][..., None], full[part], 0).astype(np.uint8)


if __name__ == "__main__":
    wanted = sys.argv[1:] or [*ANIMATIONS, "pearl"]
    names = [name for name in wanted if name != "pearl"]
    with ProcessPoolExecutor(18) as pool:
        bare = {name: pool.submit(draw, name) for name in dict.fromkeys(names + LOOPS * ("pearl" in wanted))}
        full = {name: pool.submit(draw, name, True) for name in LOOPS} if "pearl" in wanted else {}
        for name in names:
            frames = bare[name].result()
            save_animations(f"{FOLDER}/{name}", name, {name: (frames, FPS, name != "wear")})
            save_gif(ASSETS / FOLDER / name / f"{name}.gif", frames)
        if full:
            layers = {name: [pearl_layer(*pair) for pair in zip(bare[name].result(), full[name].result())] for name in LOOPS}
            save_animations(f"{FOLDER}/pearl", "pearl", {name: (frames, FPS, True) for name, frames in layers.items()})
    join_animations(FOLDER, ANIMATIONS)
