"""Cuts the seahorse of the classroom out of the user's picture and moves it.

python tools/characters/seahorse_classmate.py [animation ...]

`reference/seahorse_classmate.webp` is that picture. Every animation goes into its own folder in
`assets/characters/seahorse_classmate/`: the sheet for the game and a GIF to look at;
`seahorse_classmate_frames.tres` joins them for the scene. Head, scarf, fins, jaw and tail are the picture, cut apart;
only eyes, eyebrows and the inside of the mouth are drawn anew after it. Outlines are measured in the picture.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import Paint, along, beside, bent, ellipse, limb, save_animations  # noqa: E402
from canvas import ASSETS  # noqa: E402
from cutout import Cutout, flowing, spread  # noqa: E402
from ship_crab import glide, join_animations, outlined, save_gif, turned  # noqa: E402

FOLDER = "characters/seahorse_classmate"
W, H = 84, 108  # art pixels of a frame; the seahorse itself is 46 x 83
UNIT = 17.0  # lengths of the outlines in one art pixel
LEFT, TOP = 1350 - W / 2 * UNIT, -104  # what lies in the corner of the frame
FPS = 12

INK, SKIN, SKIN_LIGHT, BROW = (22, 16, 74), (112, 178, 236), (158, 212, 248), (46, 88, 164)
WHITE, SHADE = (252, 246, 244), (196, 196, 224)
IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (92, 36, 24), (134, 66, 36), (190, 112, 66), (44, 2, 14)
MOUTH, TONGUE = (84, 16, 62), (222, 110, 130)

SCARF = ((1128, 678), (1138, 620), (1165, 572), (1185, 578), (1210, 605), (1290, 628), (1380, 642), (1460, 638), (1520, 622), (1552, 622), (1558, 735), (1520, 762), (1390, 768), (1290, 750), (1200, 726), (1130, 692))  # fmt: skip
FINS = {
    "scarf_end": ((1256, 742), (1290, 750), (1386, 766), (1382, 955), (1215, 936), (1245, 820)),
    "cheek_fin": ((985, 380), (1062, 380), (1130, 415), (1185, 443), (1200, 480), (1200, 545), (1180, 575), (1155, 598), (1120, 650), (1085, 640), (1080, 595), (1025, 585), (985, 500)),
    "back_fin": ((985, 722), (1060, 722), (1130, 765), (1190, 800), (1200, 850), (1195, 930), (1150, 955), (1100, 1025), (1060, 1025), (1015, 970), (965, 880)),
}  # fmt: skip
# where a fin is held, the way it hangs and how long it is
ROOTS = {
    "scarf_end": ((1330, 755), (-0.12, 0.993), 190),
    "cheek_fin": ((1200, 510), (-0.99, -0.14), 200),
    "back_fin": ((1200, 865), (-0.99, -0.14), 220),
}
UPPER_LIP = ((1505, 557), (1560, 578), (1625, 598), (1700, 596))
LOWER_LIP = ((1505, 557), (1560, 580), (1625, 606), (1662, 618), (1704, 614))
JAW = (*LOWER_LIP, (1712, 660), (1630, 660), (1570, 632), (1530, 622))
JAW_HINGE = (1512, 580)
EYE_HOLES = (
    ((1300, 340), (1330, 318), (1420, 318), (1465, 350), (1465, 500), (1440, 524), (1340, 524), (1300, 480)),
    ((1586, 350), (1660, 350), (1660, 478), (1610, 478), (1586, 450)),
)
BROW_HOLES = (((1296, 346), (1340, 280), (1420, 276), (1424, 316), (1350, 330), (1318, 352)), ((1586, 330), (1586, 292), (1650, 280), (1650, 330)))
EYES = ((1385, 444, 67, 70), (1622, 425, 25, 54))  # center and half size
BROWS = (((1318, 334), (1346, 304), (1382, 294), (1410, 296)), ((1600, 310), (1626, 302), (1640, 302)))
NECK, MIDDLE = (1350, 640), (1350, 900)
# the middle of the tail from the waist to its tip, and half its width there
TAIL = ((1210, 1210), (1205, 1260), (1232, 1325), (1290, 1382), (1352, 1412), (1412, 1412), (1484, 1388), (1514, 1312), (1509, 1255), (1478, 1224), (1430, 1220), (1388, 1242), (1380, 1274), (1397, 1302), (1422, 1306), (1434, 1284))  # fmt: skip
TAIL_WIDTH = (112, 106, 92, 84, 66, 64, 62, 52, 48, 44, 40, 34, 30, 26, 24, 24)
PIECES = 60


# ------------------------------------------------------------------- parts
CUT = Cutout("seahorse_classmate")
PICTURE, FISH, outline, put = CUT.picture, CUT.shape, CUT.outline, CUT.put


def cut_parts():
    y, x = np.mgrid[: CUT.rows, : CUT.columns] * 2.0
    bright = PICTURE.max(axis=2) > 150  # neither outline nor shadow
    blue = bright & (PICTURE[..., 2] > PICTURE[..., 0] + 50) & (PICTURE[..., 1] > PICTURE[..., 0] + 25)
    masks = {name: outline(points) & FISH for name, points in FINS.items()}
    masks["scarf"] = outline(SCARF) & FISH & ~masks["cheek_fin"]
    masks["scarf_end"] &= ~masks["scarf"]
    masks["jaw"] = outline(JAW) & FISH
    parts = {name: (PICTURE, mask) for name, mask in masks.items()}
    cut = np.logical_or.reduce(list(masks.values()))

    # the head, whole also under its fin and inside the scarf
    head = FISH & ~cut & (y < 662) & ~((x < 1165) & (y > 590))
    under_fin = outline(((1096, 372), (1200, 430), (1212, 600), (1165, 590), (1118, 480)))
    colors = spread(PICTURE, under_fin & masks["cheek_fin"], head & blue)
    head |= under_fin & masks["cheek_fin"]
    for points in (*EYE_HOLES, *BROW_HOLES):
        colors = spread(colors, outline(points) & head, head & blue)
    inside = (np.hypot((x - 1350) / 190, (y - 600) / 75) < 1) & ~head
    colors[inside] = (74, 136, 210)
    parts["head"] = colors, head | inside

    # the trunk under the fin and the end of the scarf
    tail = outline(((1040, 1210), (1320, 1210), (1345, 1160), (1640, 1160), (1640, 1500), (1040, 1500))) & FISH
    trunk = FISH & ~cut & ~head & ~(tail & (y > 1236)) & ~(tail & (x > 1330))
    under_fin = outline(((1150, 735), (1212, 770), (1212, 950), (1150, 985))) & masks["back_fin"]
    colors = spread(PICTURE, under_fin, trunk & blue)
    colors = spread(colors, masks["scarf_end"], trunk & bright)
    parts["trunk"] = colors, trunk | under_fin | masks["scarf_end"]
    parts["tail"] = PICTURE, tail
    return parts


CUT.parts = cut_parts()
REST = along(TAIL, PIECES)
WIDTH = np.interp(np.linspace(0, 1, PIECES + 1), np.linspace(0, 1, len(TAIL)), TAIL_WIDTH)


def put_tail(paint, X, Y, phase, curl, swing):
    """Bends the tail along its middle: `curl` rolls it up tighter or, below 0, opens it, in degrees at the tip."""
    s = np.linspace(0, 1, PIECES + 1)
    angles = swing * np.clip(s / 0.4, 0, 1) ** 1.5 + 5 * s * np.sin(phase - 2.4 * s) - curl * s**1.6
    moved = bent(REST, (angles[1:] + angles[:-1]) / 2)
    off, piece, share, _ = beside(moved, X, Y)
    share = np.clip(share, 0, 1)
    place = piece + share
    at = [np.interp(place, np.arange(PIECES + 1), line) for line in (moved[:, 0], moved[:, 1], REST[:, 0], REST[:, 1], WIDTH, np.radians(angles))]
    c, s = np.cos(at[5]), np.sin(at[5])
    dx, dy = X - at[0], Y - at[1]
    put(paint, "tail", (at[2] + dx * c + dy * s, at[3] - dx * s + dy * c), off < at[4])


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, side, look, look_up, lid, happy):
    """`lid`: 0 as in the picture, 1 closed, below 0 wide open."""
    x, y, rx, ry = EYES[side]
    ry = ry * (1 + 0.12 * max(0.0, -lid))
    if lid > 0.9 or happy:
        bow = -1 if happy else 1  # an arc of laughter or a closed lid
        middle = y + (22 if happy else -14)
        arc = np.abs(np.hypot((X - x) / (rx * 1.05), (Y - middle) / 52) - 0.9) * 48 < 10
        paint.fill(arc & ((Y - middle) * bow > 8), INK)
        return
    ball = ellipse(X, Y, x, y, rx, ry)
    inside = ball < 0
    paint.fill((ball < 9) | ((ellipse(X, Y, x, y - 10, rx + 6, ry + 4) < 6) & (Y < y - ry * 0.3)), INK)
    paint.fill(inside, WHITE)
    paint.fill(inside & (Y < y - ry * 0.55), SHADE)
    size, tall = ((49, 1.16), (18, 2.4))[side]
    small = 1 - 0.14 * max(0.0, -lid)  # fright makes the iris smaller
    px, py = x + (12, -1)[side] + look * rx * (0.42 if look < 0 else 0.22), y - 3 + look_up * 18
    iris = ellipse(X, Y, px, py, size * small, size * tall * small)
    paint.fill(inside & (iris < 0), IRIS)
    paint.fill(inside & (iris < 0) & (Y < py - 18), IRIS_DARK)
    paint.fill(inside & (iris < 0) & (Y > py + 26), IRIS_LIGHT)
    paint.fill(inside & (ellipse(X, Y, px, py - 4, size * 0.62 * small, size * tall * 0.66 * small) < 0), PUPIL)
    paint.fill(inside & (np.maximum(np.abs(X - px - (17, 1)[side]), np.abs(Y - py + 27)) < (16, 9)[side]), (255, 255, 255))
    if lid > 0.02:
        edge = y - ry + 2 * ry * lid + 6 * ((X - x) / rx) ** 2
        paint.fill((ball < 9) & (Y < edge), SKIN)
        paint.fill(inside & (Y < edge - 26), SKIN_LIGHT)
        paint.fill((ball < 9) & (np.abs(Y - edge) < 10), INK)


def draw_brow(paint, X, Y, side, up, tilt):
    points = np.array(BROWS[side], float)
    middle = points.mean(axis=0)
    a = math.radians(-tilt if side else tilt)
    points = [(middle[0] + (x - middle[0]) * math.cos(a) - (y - middle[1]) * math.sin(a), middle[1] + (x - middle[0]) * math.sin(a) + (y - middle[1]) * math.cos(a) - up) for x, y in points]
    paint.fill(limb(X, Y, points, [7, 11, 11, 8][: len(points)]) < 0, BROW)


def put_jaw(paint, X, Y, gap):
    """The lower lip turns down around the corner of the mouth; `gap` in degrees, 0 as in the picture."""
    x, y = turned(X, Y, JAW_HINGE, gap)
    above = y - np.interp(x, *zip(*LOWER_LIP))
    within = (X > 1505) & (x < 1698) & (Y > np.interp(X, *zip(*UPPER_LIP)))
    paint.fill(within & (above < 4), MOUTH)
    if gap > 9:
        paint.fill(within & (np.abs(above + 10) < 14) & (x > 1580) & (x < 1680), TONGUE)
    put(paint, "jaw", (x, y))
    paint.fill((np.abs(above) < 5) & (x > 1505) & (x < 1704), INK)


# -------------------------------------------------------------------- pose
# how far the mouth opens while it speaks, one value for two frames
WORDS = (11, 5, 17, -4, 13, 7, -4, 16, 9, -4, 18, 6)


def pose(
    phase=0.0, x=0.0, y=0.0, tilt=0.0, squash=0.0,  # all of it: moved (art pixels), turned, pressed
    nod=0.0, sink=0.0, fins=1.0, cheek=0.0, back=0.0,  # the head turned and lowered; fins: how lively, how far up
    curl=0.0, swing=0.0, look=0.0, look_up=0.0, lid=0.0, happy=False, brow=(0.0, 0.0), mouth=0.0,
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    X, Y = turned(X, Y, MIDDLE, tilt, (x * UNIT, y * UNIT))
    X, Y = MIDDLE[0] + (X - MIDDLE[0]) * (1 + squash * 0.5), MIDDLE[1] + (Y - MIDDLE[1]) / (1 - squash)
    put_tail(paint, X, Y, phase, curl, swing)
    put(paint, "trunk", (X, Y))
    put(paint, "back_fin", flowing(X, Y, ROOTS["back_fin"], 2 * phase, 22 * fins, back))
    hx, hy = turned(X, Y, NECK, nod, (0, sink * UNIT))
    put(paint, "head", (hx, hy))
    put_jaw(paint, hx, hy, mouth)
    for side in (0, 1):
        draw_eye(paint, hx, hy, side, look, look_up, lid, happy)
        draw_brow(paint, hx, hy, side, *brow)
    put(paint, "scarf_end", flowing(X, Y, ROOTS["scarf_end"], phase + 1.0, 16, 0.0))
    put(paint, "scarf", (X, Y))
    put(paint, "cheek_fin", flowing(hx, hy, ROOTS["cheek_fin"], 2 * phase + 1.2, 16 * fins, cheek))
    return outlined(paint.frame())


# -------------------------------------------------------------- animations
# every animation is a list of what pose() needs, so that the frames can be drawn side by side
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def blink(i, *starts):
    return max((0.0, *((0.45, 1.0, 1.0, 0.5)[i - s] for s in starts if 0 <= i - s < 4)))


def floating(i, lively=1.0):
    """Every loop is made of 24 frames, so that one can take over from another at any moment."""
    return dict(phase=round((i % 24) / 24 * math.tau, 4), fins=lively, y=round(1.5 * wave(i, 24), 1), squash=round(0.010 * wave(i, 24, 4), 3), nod=round(1.2 * wave(i, 24, 6), 1))


def words(i):
    return WORDS[i // 2 % len(WORDS)]


def added(move, **more):
    return move | {name: round(move.get(name, 0.0) + value, 2) for name, value in more.items()}


def idle():
    """Looks at the empty desk, sighs into its scarf, then peeps back whether anybody listens."""
    out = []
    for i in range(120):
        desk = glide(i, (0, 0), (18, 0), (24, 1), (46, 1), (52, 0), (120, 0))
        sigh = glide(i, (0, 0), (46, 0), (56, 1), (72, 1), (80, 0), (120, 0))
        peep = glide(i, (0, 0), (84, 0), (89, 1), (106, 1), (112, 0), (120, 0))
        move = added(floating(i), nod=-3 * desk + 5 * sigh - 2 * peep, sink=0.8 * sigh, curl=22 * sigh, cheek=0.12 * desk - 0.2 * sigh)
        lid = max(blink(i, 10, 50, 82, 112), 0.5 * sigh)
        out.append(dict(**move, look=desk - peep, look_up=round(-0.2 * desk + 0.6 * sigh, 2), lid=round(lid, 2), brow=(round(8 * desk + 4 * sigh, 1), -10 * max(desk, sigh)), mouth=-4 if sigh > 0.3 else 0))
    return out


def calm(speaks):
    return [dict(**floating(i), lid=blink(i, 15), mouth=words(i) if speaks else 0) for i in range(24)]


def whisper(speaks):
    """Leans forward, looks around and holds the fin up like a hand."""
    out = []
    for i in range(24):
        move = added(floating(i, 0.6), tilt=6, nod=5, sink=0.6, cheek=0.32, curl=10)
        out.append(dict(**move, look=-0.9, lid=max(0.22, blink(i, 9)), brow=(6, -8), mouth=words(i) * 0.5 if speaks else -4))
    return out


def worried(speaks):
    """Tail tight, eyes wide, fins trembling."""
    out = []
    for i in range(24):
        move = added(floating(i, 0.7), sink=0.8, nod=2, curl=48, cheek=-0.22 + 0.05 * wave(i, 4), back=-0.15, x=0.3 * wave(i, 6))
        out.append(dict(**move, look=0.2, look_up=0.2, lid=blink(i, 18) or -0.6, brow=(16, -20), mouth=words(i) * 0.8 if speaks else -4))
    return out


def surprised(speaks):
    """Stretched, the tail uncurled, the fins thrown up."""
    out = []
    for i in range(24):
        move = added(floating(i, 1.2), squash=-0.05, nod=-5, curl=-85, swing=-6, cheek=0.42, back=0.3)
        out.append(dict(**move, look_up=-0.1, lid=blink(i, 20) or -1.0, brow=(26, 0), mouth=max(7, words(i)) if speaks else 19))
    return out


def happy(speaks):
    """Bobs up and down with laughing eyes."""
    out = []
    for i in range(24):
        move = added(floating(i, 1.6), tilt=3 * wave(i, 24), nod=-4, cheek=0.25 + 0.2 * wave(i, 8), back=0.2 + 0.2 * wave(i, 8, 1), curl=-18 + 14 * wave(i, 12))
        move["y"] = round(-2.6 * abs(wave(i, 24)), 1)
        out.append(dict(**move, happy=True, brow=(12, 0), mouth=max(4, words(i)) if speaks else 15))
    return out


MOODS = {"calm": calm, "whisper": whisper, "worried": worried, "surprised": surprised, "happy": happy}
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
