"""Cuts the crab that guards the ship out of the user's picture and moves its parts.

python tools/characters/ship_crab.py [animation ...]

`reference/ship_crab.webp` is that picture. Every animation goes into its own folder in
`assets/characters/ship_crab/`: the sheet for the game and a GIF to look at. `ship_crab_frames.tres` joins them
for the scene. The cut parts are in `ship_crab_parts/`.
Outlines are measured on the picture enlarged four times, from its point 100, 60 on: see `UNIT`.
"""

import math
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import INK, Paint, ease, save_animations  # noqa: E402
from canvas import ASSETS, ramp  # noqa: E402

HERE = Path(__file__).parent
W, H = 156, 104  # art pixels of a frame
UNIT = 0.0762  # art pixels in one unit of the outlines
LEFT, TOP = 13.0, 27.5  # where the point 0, 0 of the outlines lies in the frame
GROUND = 935
FPS = 12
FOLDER = "characters/ship_crab"

CLAW = ((30, 700), (45, 620), (75, 575), (130, 545), (200, 530), (290, 545), (350, 580), (385, 625), (440, 650), (480, 700), (505, 770), (500, 860), (480, 935), (300, 945), (150, 900), (60, 820))  # fmt: skip
FINGER = ((296, 700), (300, 650), (330, 618), (385, 625), (440, 650), (480, 700), (505, 770), (500, 862), (476, 878), (452, 838), (425, 800), (392, 770), (352, 752), (318, 745))  # fmt: skip
ARM = ((70, 580), (110, 520), (180, 478), (330, 485), (385, 512), (430, 555), (520, 625), (580, 676), (565, 714), (480, 714), (440, 660), (385, 635), (350, 590), (290, 555), (200, 540), (130, 555))  # fmt: skip
BOWL = ((598, 100), (640, 68), (760, 36), (900, 16), (1042, 20), (1082, 58), (1074, 140), (1045, 185), (1000, 215), (940, 215), (870, 235), (845, 275), (790, 284), (720, 274), (690, 240), (655, 205), (620, 150))  # fmt: skip
LIDS = (
    ((526, 302), (543, 250), (590, 220), (650, 217), (702, 248), (718, 300), (713, 337), (700, 327), (650, 314), (560, 308), (535, 312)),
    ((826, 342), (833, 290), (858, 250), (920, 218), (980, 218), (1037, 253), (1057, 300), (1050, 314), (960, 317), (880, 332), (845, 347)),
)
EYES = ((623, 322, 87, 94), (944, 326, 100, 102))  # center and half size
LEGS = {  # outline, hip, foot
    "leg_a": (((1090, 700), (1098, 663), (1150, 643), (1200, 623), (1260, 623), (1302, 650), (1352, 730), (1363, 800), (1332, 862), (1272, 933), (1213, 938), (1218, 900), (1253, 850), (1238, 770), (1235, 748), (1180, 757), (1110, 742)), (1150, 700), (1235, 925)),
    "leg_b": (((1298, 660), (1340, 618), (1420, 597), (1470, 617), (1523, 690), (1553, 780), (1543, 850), (1492, 918), (1448, 923), (1453, 880), (1472, 820), (1440, 762), (1410, 718), (1350, 727), (1318, 692)), (1340, 670), (1470, 910)),
    "leg_c": (((1443, 610), (1490, 573), (1560, 562), (1622, 598), (1667, 680), (1712, 740), (1721, 800), (1703, 862), (1638, 901), (1632, 860), (1642, 790), (1608, 722), (1568, 682), (1543, 642), (1480, 628)), (1480, 610), (1650, 890)),
    "leg_d": (((1590, 738), (1612, 728), (1640, 790), (1632, 845), (1580, 874), (1563, 862), (1578, 800)), (1605, 700), (1580, 865)),
    "leg_e": (((518, 690), (612, 700), (602, 760), (582, 800), (600, 857), (570, 864), (528, 812), (513, 750)), (565, 690), (585, 858)),
    "leg_f": (((688, 735), (777, 750), (777, 800), (797, 852), (758, 853), (708, 802)), (735, 730), (780, 850)),
}  # fmt: skip
SHOULDER, ELBOW, HINGE, BOWL_FOOT, BELLY = (545, 680), (330, 560), (325, 670), (790, 272), (850, 760)

# in front of the pearls: everything of the bowl below the inner edge of its rim
RIM = ((600, 108), (640, 130), (720, 141), (850, 137), (980, 108), (1045, 68), (1080, 40))
PEARLS = ((758, 82), (926, 58), (842, -34))  # where they lie in the bowl
PEARL_SIZE = 80
PEARL = ramp("#6f5a86", "#a98fb4", "#d9c0d4", "#f2e2ea", "#fffafa")
BOWL_POINT = 842, 60  # where the flying pearls arrive

WHITE = ramp("#b9a48e", "#e6d8bc", "#f8f0dc", "#fffbee")
LID = ramp("#7c1626", "#a8242c", "#c8382c", "#dc5530")
IRIS = ramp("#0a4a52", "#0f7a7e", "#1fa6a2", "#63d4c4")


# ------------------------------------------------------------------- parts
def load():
    """The picture at twice its size without the green, and what of it is the crab."""
    image = Image.open(HERE / "reference" / "ship_crab.webp").convert("RGB").crop((100, 60, 540, 300))
    small = np.array(image).astype(int)
    r, g, b = (small[..., i] for i in range(3))
    green = (g > r + 45) & (g > b + 70) & (g > 120)
    for _ in range(2):  # the green edge of the lossy picture
        near = np.zeros(green.shape, bool)
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            near |= np.roll(green, shift, axis)
        green |= near & (g > r) & (g > b + 12)
    small[green] = (34, 14, 22)
    size = image.width * 2, image.height * 2
    picture = np.array(Image.fromarray(small.astype(np.uint8)).resize(size, Image.BICUBIC)).astype(float)
    crab = np.array(Image.fromarray((~green * 255).astype(np.uint8)).resize(size, Image.BICUBIC)) > 127
    return picture, crab


PICTURE, CRAB = load()
ROWS, COLUMNS = CRAB.shape


def outline(points):
    image = Image.new("1", (COLUMNS, ROWS))
    ImageDraw.Draw(image).polygon([(x / 2, y / 2) for x, y in points], fill=1)
    return np.array(image)


def cut_parts():
    """Every part as (colors, mask), whole also where another part covers it."""
    masks = {name: outline(points) & CRAB for name, (points, _, _) in LEGS.items()}
    masks |= {"claw": outline(CLAW) & CRAB, "finger": outline(FINGER) & CRAB, "arm": outline(ARM) & CRAB, "bowl": outline(BOWL) & CRAB}
    masks["arm"] &= ~masks["claw"]
    parts = {name: (PICTURE, mask) for name, mask in masks.items()}

    y, x = np.mgrid[:ROWS, :COLUMNS] * 2.0
    colors = PICTURE.copy()
    body = CRAB & ~np.logical_or.reduce(list(masks.values()))
    ink = np.array((44, 14, 26), float)
    # the shell under the bowl
    top = 118 + 62 * ((x - 850) / 300) ** 2
    hidden = masks["bowl"] & (y > top)
    shade = np.clip((y - top) / 170, 0, 1)[..., None]
    colors[hidden] = (np.array((206, 74, 34)) * (1 - shade) + np.array((112, 24, 34)) * shade)[hidden]
    colors[hidden & (y < top + 10)] = ink
    body |= hidden
    # the belly behind the hips
    behind = outline(((1080, 640), (1300, 590), (1512, 556), (1445, 645), (1335, 708), (1240, 748), (1080, 772)))
    hidden = behind & ~body
    colors[hidden] = (142, 72, 56)
    inner = outline(((1080, 630), (1300, 580), (1500, 550), (1437, 637), (1330, 698), (1237, 738), (1080, 760)))
    colors[hidden & ~inner] = ink
    body |= hidden
    parts["body"] = colors, body

    # the palm under the finger
    colors = PICTURE.copy()
    palm = masks["claw"] & ~masks["finger"]
    inside = outline(((290, 700), (296, 640), (345, 612), (400, 640), (420, 700), (410, 770), (400, 830), (345, 820), (330, 760)))
    hidden = inside & ~palm
    shade = np.clip((x + y - 940) / 260, 0, 1)[..., None]
    colors[hidden] = (np.array((150, 40, 34)) * (1 - shade) + np.array((74, 18, 34)) * shade)[hidden]
    parts["claw"] = colors, palm | hidden
    return parts


PARTS = cut_parts()
LID_MASKS = [outline(points) & CRAB for points in LIDS]


# -------------------------------------------------------------------- pose
def turned(X, Y, pivot, angle, move=(0, 0)):
    """Where the samples lay before the part was turned (clockwise) around the pivot and moved."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    dx, dy = X - pivot[0] - move[0], Y - pivot[1] - move[1]
    return pivot[0] + dx * c + dy * s, pivot[1] - dx * s + dy * c


def put(paint, part, X, Y, light=1.0):
    colors, mask = PARTS[part]
    rows, columns = np.floor(Y / 2).astype(int), np.floor(X / 2).astype(int)
    known = (rows >= 0) & (rows < ROWS) & (columns >= 0) & (columns < COLUMNS)
    rows, columns = np.clip(rows, 0, ROWS - 1), np.clip(columns, 0, COLUMNS - 1)
    paint.fill(known & mask[rows, columns], colors[rows, columns] * light)


def draw_eye(paint, X, Y, side, look, look_up, lid, slant, happy):
    """`lid` 0 is the stern look of the picture, 1 closed, -0.6 wide open."""
    x, y, rx, ry = EYES[side]
    ball = np.hypot((X - x) / rx, (Y - y) / ry)
    inside = ball < 1
    edge = np.interp(X, *zip(*(((530, 311), (560, 307), (650, 313), (713, 336)), ((828, 345), (880, 331), (960, 316), (1055, 312)))[side]))
    down = np.clip(lid * 100 + slant * 26 * (X - x) / rx * (1 if side else -1), -78, None)
    down = np.where(lid >= 0.95, np.maximum(down, y + ry - edge - 2), down)
    level = np.clip(0.85 - 0.5 * (ball > 0.86) - 0.45 * (Y < edge + down + 20), 0, 0.99)
    paint.fill(inside, WHITE[(level * len(WHITE)).astype(int)])
    px, py = x + 14 + look * 34, y + 22 + look_up * 34
    ring = np.hypot(X - px, (Y - py) * 0.94)
    paint.fill(inside & (ring < 50), IRIS[0])
    paint.fill(inside & (ring < 41), IRIS[1])
    paint.fill(inside & (ring < 40) & (Y > py + 8), IRIS[2])
    paint.fill(inside & (ring < 25), INK)
    paint.fill(inside & (np.hypot(X - px + 20, Y - py + 20) < 14), (255, 255, 255))
    # the painted lid is stretched over the eye
    high = y - ry - 12
    source = high + (Y - high) * (edge - high) / np.maximum(edge + down - high, 8)
    rows, columns = np.clip((source / 2).astype(int), 0, ROWS - 1), np.clip((X / 2).astype(int), 0, COLUMNS - 1)
    cover = LID_MASKS[side][rows, columns] & ((ball < 1.13) | (Y < y - 10))
    paint.fill(cover & (Y > high), PICTURE[rows, columns])
    if happy:
        level = 0.55 + 0.35 * np.clip((y + 10 - Y) / ry, -1, 1) - 0.25 * (ball > 0.84)
        paint.fill(ball < 1.0, LID[np.clip((level * len(LID)).astype(int), 0, len(LID) - 1)])
        arc = np.abs(np.hypot((X - x) / 1.1, Y - y - 52) - 62) < 10
        paint.fill(arc & (Y < y + 34), INK)


def draw_mouth(paint, X, Y, mouth):
    if mouth == "frown":
        return
    deep = {"flat": 4, "smile": 26, "laugh": 70, "oh": 58}[mouth]
    center, half = 764, {"oh": 52}.get(mouth, 112)
    u = (X - center) / half
    rows = np.full(X.shape, 226)
    columns = np.clip((X / 2).astype(int), 0, COLUMNS - 1)
    skin = PICTURE[rows, columns]
    face = (np.abs(X - 764) < 124) & (Y > 455) & (Y < 497 + 16 * (1 - ((X - 764) / 124) ** 2))
    paint.fill(face, skin)
    bottom = 500 + deep * np.sqrt(np.clip(1 - u**2, 0, 1)) if mouth in ("laugh", "oh") else 494 + deep * (1 - u**2)
    if mouth in ("laugh", "oh"):
        inside = (np.abs(u) < 1) & (Y > 494) & (Y < bottom)
        paint.fill((np.abs(u) < 1.07) & (Y > 485) & (Y < bottom + 9), INK)
        paint.fill(inside, (104, 20, 42))
        paint.fill(inside & (np.hypot((X - center) / half / 0.62, (Y - 500 - deep) / (deep * 0.55)) < 1), (226, 104, 96))
    else:
        paint.fill((np.abs(u) < 1) & (Y > 470) & (Y < bottom), skin)
        paint.fill((np.abs(u) < 1.02) & (np.abs(Y - bottom) < 7), INK)
    if mouth in ("smile", "laugh"):
        for side in (-1, 1):  # dimples
            paint.fill(np.abs(np.hypot(X - center - side * (half + 2), Y - 488) - 13) * (Y < 494) + 99 * (Y >= 494) < 6, INK)


def draw_pearl(paint, X, Y, x, y, visible):
    distance = (np.hypot(X - x, Y - y) - PEARL_SIZE) * UNIT
    paint.solid(distance, PEARL, 5.0, 0.10, line=0.8, only=visible, dark=(58, 38, 66))
    paint.fill((np.hypot(X - x + 28, (Y - y + 30) * 1.2) < 17) & visible, (255, 255, 255))


def outlined(frame):
    """An unbroken dark line along the edge; pixels that stick out alone are taken away."""
    def beside(mask):
        wide = np.pad(mask, 1).astype(int)
        return wide[:-2, 1:-1] + wide[2:, 1:-1] + wide[1:-1, :-2] + wide[1:-1, 2:]

    solid = frame[..., 3] > 0
    frame[solid & (beside(solid) < 2)] = 0
    solid = frame[..., 3] > 0
    edge = solid & (beside(solid) < 4)
    light = frame[..., :3].max(axis=2) > 84
    frame[edge & light, :3] = frame[edge & light, :3] * 0.22 + np.array((22, 8, 16))
    return frame


@lru_cache(maxsize=None)
def pose(
    x=0.0, y=0.0, tilt=0.0, squash=0.0,  # the body: moved, turned, pressed together
    raise_=0.0, wrist=0.0, snap=0.0,  # the claw: arm and wrist in degrees, the finger opens
    bowl=(0.0, 0.0), look=0.0, look_up=0.0, lids=(0.0, 0.0), slant=0.0, happy=False, mouth="frown",
    pearls=(), feet=(), jump=0.0,
):  # fmt: skip
    """One frame. Lengths are art pixels; `pearls` are places in the bowl (units), `feet` moves of the legs."""
    paint = Paint((0, 0, W, H))
    X, Y = (paint.X - LEFT) / UNIT, (paint.Y - TOP) / UNIT
    move = np.array((x, y - jump)) / UNIT
    feet = dict(feet)

    def on_body(X, Y):
        bx, by = turned(X, Y, BELLY, tilt, move)
        return BELLY[0] + (bx - BELLY[0]) * (1 + squash * 0.5), BELLY[1] + (by - BELLY[1]) / (1 - squash)

    def leg(name, light=1.0):
        _, hip, foot = LEGS[name]
        # the hip goes with the body, the foot stays on the ground or makes its own step
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        hx, hy = hip[0] - BELLY[0], (hip[1] - BELLY[1]) * (1 - squash)
        hip_move = BELLY[0] + hx * c - hy * s + move[0] - hip[0], BELLY[1] + hx * s + hy * c + move[1] - hip[1]
        fx, fy = feet.get(name, (0.0, 0.0))
        foot_move = fx / UNIT, (-fy - jump * 0.93) / UNIT
        long = foot[1] - hip[1]
        share = (Y - hip[1] - hip_move[1]) / (long + foot_move[1] - hip_move[1])
        part = np.clip(share, 0, 1)
        up = np.where(share < 0, Y - hip_move[1], np.where(share > 1, Y - foot_move[1], hip[1] + share * long))
        put(paint, name, X - hip_move[0] * (1 - part) - foot_move[0] * part, up, light)

    BX, BY = on_body(X, Y)
    for name in ("leg_d", "leg_e", "leg_f"):
        leg(name)
    AX, AY = turned(BX, BY, SHOULDER, raise_)
    paint.fill(np.hypot(BX - SHOULDER[0] - 16, BY - SHOULDER[1] - 2) < 32, (92, 22, 34))
    put(paint, "arm", AX, AY)
    put(paint, "body", BX, BY)
    # the bowl with the pearls between its back and its front wall
    lift, lean = bowl
    PX, PY = turned(BX, BY, BOWL_FOOT, lean, (0, -lift / UNIT))
    put(paint, "bowl", PX, PY)
    visible = PY < np.interp(PX, *zip(*RIM))
    for px, py in pearls:
        draw_pearl(paint, PX, PY, px, py, visible)
    for side in (0, 1):
        draw_eye(paint, BX, BY, side, look, look_up, lids[side], slant, happy)
    draw_mouth(paint, BX, BY, mouth)
    for name in ("leg_c", "leg_b", "leg_a"):
        leg(name)
    WX, WY = turned(AX, AY, ELBOW, wrist)
    put(paint, "claw", WX, WY)
    FX, FY = turned(WX, WY, HINGE, -snap)
    put(paint, "finger", FX, FY)

    frame = outlined(paint.frame())
    # its shadow on the sand
    gy, gx = np.mgrid[:H, :W]
    wide = 1 - 0.02 * jump
    shade = np.hypot((gx - LEFT - 880 * UNIT - x) / (62 * wide), (gy - TOP - (GROUND - 40) * UNIT) / (5.4 * wide)) < 1
    frame[shade & (frame[..., 3] == 0)] = (18, 34, 52, 105)
    return frame


# -------------------------------------------------------------- animations
FULL_BOWL = PEARLS


def breath(i, period, high=1.0):
    return round(high * (0.5 - 0.5 * math.cos(i / period * math.tau)) * 4) / 4


def blink(i, *starts):
    """How far the lids are down in frame i when a blink starts in one of the frames."""
    return max((0.0, *((0.5, 1.0, 1.0, 0.5)[i - s] for s in starts if 0 <= i - s < 4)))


def glide(i, *marks):
    """A value that eases from one (frame, value) to the next."""
    for (a, before), (b, after) in zip(marks, marks[1:]):
        if i < b:
            t = max(0.0, (i - a) / (b - a))
            return round(before + (after - before) * (3 - 2 * t) * t * t, 2)
    return marks[-1][1]


def idle(count=0):
    """On guard: it breathes, watches both sides without trust and clicks its claw."""
    out = []
    for i in range(96):
        look = glide(i, (0, 0), (14, 0), (18, -1), (38, -1), (43, 0.9), (62, 0.9), (67, 0), (96, 0))
        closed = blink(i, 40, 80)
        doubt = glide(i, (0, 0), (20, 0), (24, -0.3), (36, -0.3), (40, 0), (96, 0))
        down = breath(i, 32)
        snap = glide(i, (0, 0), (50, 0), (53, 16), (55, 0), (58, 16), (60, 0), (96, 0))
        out.append(
            pose(y=down, squash=0.02 * down, raise_=round(2 * down), snap=snap, look=look, bowl=(-0.5 * breath(i - 3, 32), 0.0), lids=(max(closed, doubt), closed), pearls=PEARLS[:count])
        )
    return out


def ask(count=0):
    """Raises the claw, snaps it, then nods with the bowl: put it here."""
    out = []
    for i in range(46):
        raised = glide(i, (0, 0), (2, -5), (7, 34), (9, 30), (32, 30), (38, -3), (41, 0))
        snap = glide(i, (0, 0), (4, 0), (8, 30), (10, 0), (13, 30), (15, 0), (18, 26), (32, 22), (38, 0), (46, 0))
        nod = glide(i, (0, 0), (18, 0), (21, -9), (24, 2), (27, -9), (31, 0), (46, 0))
        brow = glide(i, (0, 0), (3, 0), (7, -0.6), (34, -0.6), (40, 0), (46, 0))
        up = glide(i, (0, 0), (2, 1), (7, -2), (32, -1.5), (39, 0.5), (42, 0), (46, 0))
        look = glide(i, (0, 0), (4, -1), (17, -1), (20, 0), (30, 0), (33, -0.6), (41, 0), (46, 0))
        look_up = glide(i, (0, 0), (17, 0), (20, -1), (30, -1), (33, 0), (46, 0))
        out.append(
            pose(y=up, tilt=nod * 0.35, raise_=raised, wrist=raised * 0.4, snap=snap, look=look, look_up=look_up, lids=(brow, brow * 0.35), bowl=(0.0, nod), mouth="oh" if 7 <= i < 10 or 12 <= i < 15 else "frown", pearls=PEARLS[:count])
        )
    return out


def receive(before, after):
    """Holds the bowl still; it dips under each pearl, and the eyes grow. Fewer than three do not
    please it: it gives the player a doubtful look."""
    out = []
    # the frames in which the flying pearls arrive, see `Gatekeeper` and `InventoryUI`
    landings = {k: 9 + 5 * (k - before) for k in range(before, after)}
    enough = after == len(PEARLS)
    last = max(landings.values())
    count = last + (15 if enough else 23)
    for i in range(count):
        lying, dip, shake = list(PEARLS[:before]), 0.0, 0.0
        for k, start in landings.items():
            t = i - start
            if t < 0:
                continue
            px, py = PEARLS[k]
            hop = (0, 60, 78, 52, 0, 16, 0)[t] if t < 7 else 0  # it bounces once and rolls to its place
            roll = max(0.0, 1 - t / 4)
            lying.append((round(px + (BOWL_POINT[0] - px) * roll), round(py - hop + (BOWL_POINT[1] - 30 - py) * roll * (k < 2))))
            if t < 6:
                dip, shake = (2.0, 2.5, 1.0, -0.8, 0.5, 0)[t], (0, 4, -3, 2, -1, 0)[t] * (1, -1, 1)[k]
        raised = glide(i, (0, 0), (5, 8), (last + 9, 8), (count, 0))
        if enough:
            wide = glide(i, (0, 0), (3, -0.35), (8, -0.45), (last, -0.6), (count, -0.6))
            lids = (blink(i, last + 8) or wide,) * 2
            look, look_up = glide(i, (0, 0), (3, -0.5), (9, 0)), glide(i, (0, 0), (4, -1), (count, -1))
            mouth = "frown" if i < 9 else "flat" if i < last - 5 else "oh" if i < last + 5 else "smile"
        else:
            wide = glide(i, (0, 0), (3, -0.35), (last + 6, -0.45), (last + 10, 0.1), (count, 0))
            brow = glide(i, (0, 0), (last + 9, 0), (last + 12, -0.6), (count - 5, -0.6), (count, 0))
            lids = (blink(i, last + 7) or wide + brow, blink(i, last + 7) or wide)
            look = glide(i, (0, 0), (3, -0.5), (9, 0), (last + 8, 0), (last + 11, -1), (count - 5, -1), (count, 0))
            look_up = glide(i, (0, 0), (4, -1), (last + 7, -1), (last + 10, 0), (count, 0))
            mouth = "frown" if i < 9 or i > last + 8 else "flat"
        out.append(pose(y=dip, squash=0.02 * max(dip, 0), look=look, look_up=look_up, lids=lids, bowl=(0.0, shake), mouth=mouth, pearls=tuple(lying), raise_=raised))
    return out


def happy():
    """Crouches, jumps twice with the claw in the air and lets the pearls hop."""
    out = []
    for i in range(40):
        up, press = 0.0, 0.0
        for start in (4, 17):
            t = i - start
            if 0 <= t < 9:
                up = (3, 7, 9.5, 10.5, 9.5, 7, 3, 0, 0)[t]
                press = 0.07 if t >= 7 else -0.03
            elif -3 <= t < 0:
                press = (0.04, 0.09, 0.10)[t + 3]
        hop = (up * 0.18, 0.0)
        toss = tuple((px, py - round(max(0, up - 6) * (6, 9, 12)[k])) for k, (px, py) in enumerate(PEARLS))
        wave = glide(i, (0, 0), (3, -4), (7, 54), (30, 54), (37, 0), (40, 0)) + (7 * math.sin(i * 1.3) if 8 <= i < 30 else 0)
        joy = 2 <= i < 35
        lid = 0.0 if joy else glide(i, (0, -0.4), (2, 0.6), (35, 0.6), (40, -0.25))
        out.append(
            pose(y=press * 26, jump=up, squash=press, tilt=round(2.5 * math.sin(i / 13 * math.tau), 1) if joy else 0.0, raise_=round(wave, 1), wrist=round(wave * 0.35, 1), snap=glide(i, (0, 0), (6, 26), (30, 26), (37, 0)) if i % 6 < 3 or i > 30 else 4, bowl=hop, lids=(lid, lid), slant=0.8, happy=joy, mouth="laugh" if joy else "smile", pearls=toss)
        )
    return out


def walk():
    """Sideways: the legs take turns, the pearls jog in the bowl."""
    out = []
    order = {"leg_a": 0.0, "leg_c": 0.33, "leg_b": 0.62, "leg_d": 0.8, "leg_e": 0.15, "leg_f": 0.55}
    for i in range(16):
        feet = []
        for name, late in order.items():
            t = (i / 16 + late) % 1
            if t < 0.4:  # in the air, toward the left
                feet.append((name, (round(4.5 - 9 * t / 0.4, 2), round(5 * math.sin(math.pi * t / 0.4), 2))))
            else:
                feet.append((name, (round(-4.5 + 9 * (t - 0.4) / 0.6, 2), 0.0)))
        step = math.sin(i / 8 * math.tau)
        jog = tuple((px, py - (6 + 6 * k) * max(0, round(step, 1))) for k, (px, py) in enumerate(PEARLS))
        out.append(
            pose(y=round(-1 - 1.2 * step, 1), tilt=round(2 * math.sin(i / 16 * math.tau), 1), raise_=round(9 + 3 * step), snap=6, look=-1, lids=(-0.25, -0.25), slant=0.8, bowl=(0.0, round(2.5 * math.sin(i / 16 * math.tau - 0.8), 1)), mouth="smile", pearls=jog, feet=tuple(feet))
        )
    return out


def calm():
    """Paid: it rests, smiles and looks up at its pearls now and then."""
    out = []
    for i in range(96):
        down = breath(i, 48, 1.5)
        up = glide(i, (0, 0), (30, 0), (35, -1), (58, -1), (63, 0), (96, 0))
        look = glide(i, (0, -0.5), (12, -0.5), (16, 0.5), (28, 0.5), (34, 0), (60, 0), (66, -0.5), (96, -0.5))
        closed = blink(i, 14, 60, 86)
        rest = glide(i, (0, -0.1), (30, -0.1), (35, -0.4), (58, -0.4), (63, -0.1), (96, -0.1))
        jiggle = glide(i, (0, 0), (40, 0), (42, 3), (44, -3), (46, 2), (48, 0), (96, 0))
        out.append(pose(y=down + 0.5, squash=0.02 * down, raise_=round(1.5 * down), look=look, look_up=up, lids=(closed or rest,) * 2, slant=0.8, bowl=(0.0, jiggle), mouth="smile", pearls=FULL_BOWL))
    return out


ANIMATIONS = {
    "idle": (idle, True), "ask": (ask, False),
    **{f"receive_{a}_{b}": (partial(receive, a, b), False) for a, b in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))},
    "happy": (happy, False), "walk": (walk, True), "calm": (calm, True),
}  # fmt: skip
PILE = 54, 0, 102, 44  # the part of a frame in which pearls can lie; `Pile` in the scene stands at its middle


def save_gif(path, frames):
    """To look at, on the color of the water; the game does not use it."""
    pictures = []
    for frame in frames:
        shown = Image.new("RGBA", (frame.shape[1], frame.shape[0]), (58, 104, 116, 255))
        shown.alpha_composite(Image.fromarray(frame))
        pictures.append(shown.convert("RGB").resize((frame.shape[1] * 4, frame.shape[0] * 4), Image.NEAREST))
    pictures[0].save(path, save_all=True, append_images=pictures[1:], duration=round(1000 / FPS), loop=0)


def save_pile():
    """Until it is paid in full, the pearls of idle and ask are a layer of their own over the crab."""
    left, top, right, bottom = PILE
    wanted = [(draw, count) for draw in (idle, ask) for count in (0, 1, 2)]
    with ProcessPoolExecutor(6) as pool:
        drawn = dict(zip(wanted, pool.map(run, *zip(*wanted))))
    layers = {}
    for draw, count in wanted:
        if count == 0:
            continue
        name = f"{draw.__name__}_{count}"
        shown = []
        for bare, full in zip(drawn[draw, 0], drawn[draw, count]):
            changed = (bare != full).any(axis=2)
            layer = np.where(changed[..., None], full, 0).astype(np.uint8)
            assert changed.sum() == changed[top:bottom, left:right].sum() and (full[changed, 3] > 0).all()
            shown.append(layer[top:bottom, left:right])
        layers[name] = (shown, FPS, draw is idle)
    save_animations(f"{FOLDER}/pile", "pile", layers)
    for (draw, count), frames in drawn.items():
        if count:
            save_gif(ASSETS / FOLDER / "pile" / f"{draw.__name__}_{count}.gif", frames)


def run(draw, count):
    return draw(count)


def join_animations(folder, names):
    """One SpriteFrames for the scene out of the separate animations."""
    sheets, regions, animations = [], [], []
    for name in names:
        path = ASSETS / folder / name / f"{name}_frames.tres"
        if not path.exists():
            return print(f"not joined: {name} is missing")
        text = path.read_text(encoding="utf-8").replace('"sheet"', f'"{name}"').replace('"frame_', f'"{name}_')
        head, shown = text.split("[resource]\nanimations = [")
        sheets.append(re.search(r"\[ext_resource .*\]", head)[0])
        regions.append(head[head.index("[sub_resource") :])
        animations.append(shown.rstrip()[:-1])
    steps = len(sheets) + sum(r.count("[sub_resource") for r in regions) + 1
    text = f'[gd_resource type="SpriteFrames" load_steps={steps} format=3]\n\n' + "\n".join(sheets) + "\n\n" + "".join(regions)
    text += "[resource]\nanimations = [" + ", ".join(animations) + "]\n"
    (ASSETS / folder / f"{Path(folder).name}_frames.tres").write_text(text, encoding="utf-8", newline="\n")


def save_parts_apart():
    folder = HERE / "ship_crab_parts"
    folder.mkdir(exist_ok=True)
    for name, (colors, mask) in PARTS.items():
        Image.fromarray(np.dstack([colors, mask * 255]).astype(np.uint8)).save(folder / f"{name}.png", optimize=True)


if __name__ == "__main__":
    wanted = sys.argv[1:] or [*ANIMATIONS, "pile", "parts"]
    if "parts" in wanted:
        save_parts_apart()
    if "pile" in wanted:
        save_pile()
    for name, (draw, loops) in ANIMATIONS.items():
        if name in wanted:
            frames = draw()
            save_animations(f"{FOLDER}/{name}", name, {name: (frames, FPS, loops)})
            save_gif(ASSETS / FOLDER / name / f"{name}.gif", frames)
    join_animations(FOLDER, ANIMATIONS)
