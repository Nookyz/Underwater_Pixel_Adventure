"""Cuts the gatekeeper of the market, a parrotfish, out of the user's picture and lets it sleep in its bubble.

python tools/characters/market_gatekeeper.py [animation ...]

`reference/market_gatekeeper.webp` is that picture. Every animation goes into its own folder in
`assets/characters/market_gatekeeper/`: the sheet for the game and a GIF to look at;
`market_gatekeeper_frames.tres` joins them for the scene. Body, cap, fins, eyebrow and jaw are the picture, cut apart;
eyes, the inside of the mouth and the bubble are drawn by us. Outlines are measured in the picture.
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

FOLDER = "characters/market_gatekeeper"
SCALE = 2  # screen pixels in one art pixel: he belongs to the market lane and has its fine grid
W, H = 216, 204  # art pixels of a frame; the fish is 123 x 83, the bubble 164 x 172
UNIT = 16.0  # lengths of the outlines in one art pixel
STEP = 24.0  # what `x` and `y` of the fish are counted in
MIDDLE = (1410, 780)
LEFT, TOP = MIDDLE[0] - W / 2 * UNIT, MIDDLE[1] - H / 2 * UNIT  # what lies in the corner of the frame
FPS = 12

INK = (28, 30, 66)
WHITE, IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (250, 250, 246), (150, 78, 26), (232, 152, 40), (252, 212, 84), (26, 22, 44)
LID, LID_LIGHT = (62, 146, 170), (104, 204, 200)
MOUTH = (84, 22, 58)

CAP = ((655, 415), (690, 330), (730, 300), (700, 225), (685, 180), (760, 105), (880, 95), (1100, 175), (1190, 240), (1175, 305), (1130, 350), (1015, 352), (940, 412), (800, 402))
UNDER_CAP = ((672, 420), (760, 362), (880, 326), (1000, 308), (1150, 303), (1150, 366), (1000, 420), (700, 440))
FINS = {
    "side": ((1235, 905), (1300, 865), (1480, 765), (1625, 760), (1645, 790), (1625, 905), (1575, 1025), (1480, 1105), (1385, 1112), (1290, 1065), (1238, 1042), (1290, 1000), (1290, 935)),
    "tail": ((2085, 600), (2200, 490), (2300, 455), (2400, 455), (2350, 600), (2350, 960), (2400, 1130), (2280, 1135), (2150, 1040), (2085, 960)),
    "belly_far": ((960, 1282), (1140, 1290), (1125, 1435), (1060, 1430)),
    "belly_near": ((1125, 1262), (1370, 1272), (1445, 1440), (1330, 1440), (1200, 1370)),
}  # fmt: skip
# where a fin is held, the way it hangs and how long it is
ROOTS = {
    "side": ((1290, 960), (0.98, -0.20), 340),
    "tail": ((2100, 780), (1.0, 0.0), 290),
    "belly_far": ((1050, 1285), (0.35, 0.94), 140),
    "belly_near": ((1190, 1272), (0.75, 0.66), 250),
}
BROW = ((748, 672), (748, 590), (800, 575), (880, 545), (960, 548), (1008, 580), (1008, 612), (925, 615), (880, 635), (838, 660), (838, 676))
EYE_HOLE = ((800, 640), (850, 610), (940, 610), (975, 650), (975, 740), (930, 760), (840, 760), (800, 710))
EYE = (890, 684, 60, 54)
FAR_EYE = (512, 654, 24, 40)
LIPS = ((420, 936), (640, 932), (700, 946), (830, 938))
CAP_SEAT = (900, 380)


# ------------------------------------------------------------------- parts
CUT = Cutout("market_gatekeeper", green_by=45)
PICTURE, FISH, outline, put = CUT.picture, CUT.shape, CUT.outline, CUT.put


def cut_parts():
    y, x = np.mgrid[: CUT.rows, : CUT.columns] * 2.0
    parts = {name: (PICTURE, outline(points) & FISH) for name, points in FINS.items()}
    cap = outline(CAP) & FISH
    parts["cap"] = PICTURE, cap
    body = FISH & ~cap & ~(parts["tail"][1] & (x > 2130)) & ~((parts["belly_far"][1] | parts["belly_near"][1]) & (y > 1290))
    bright = PICTURE.max(axis=2) > 95
    blue = bright & (PICTURE[..., 2] > PICTURE[..., 0] + 30)
    side = parts["side"][1]
    known = body & ~side & blue
    under = outline(UNDER_CAP) & (cap | ~FISH)
    colors = spread(PICTURE, under, known & (y > 330))
    colors = spread(colors, side, body & ~side & bright)
    colors = spread(colors, outline(EYE_HOLE) | outline(BROW), known & (x < 1010))
    brow = outline(BROW) & (PICTURE[..., 0] < PICTURE[..., 1] - 5) | outline(BROW) & (PICTURE.max(axis=2) < 110)
    parts["brow"] = PICTURE, brow
    parts["body"] = colors, body | under
    return parts


CUT.parts = cut_parts()


def smooth(value):
    t = np.clip(value, 0, 1)
    return t * t * (3 - 2 * t)


# -------------------------------------------------------------------- face
def draw_eyes(paint, X, Y, look, lid):
    """`lid`: 0 wide open, 1 closed; `look` -1 is forward, to the left."""
    x, y, rx, ry = EYE
    fx, fy, frx, fry = FAR_EYE
    far = (ellipse(X, Y, fx, fy, frx, fry) < 0) & (X < 545)
    if lid > 0.9:
        arc = np.abs(np.hypot((X - x) / rx, (Y - y + 10) / 40) - 0.9) * 40 < 13
        paint.fill(arc & (Y > y - 4), INK)
        paint.fill(far, LID)
        paint.fill(far & (np.abs(Y - fy - 14) < 11), INK)
        return
    ball = ellipse(X, Y, x, y, rx, ry)
    inside = ball < 0
    paint.fill(ball < 14, INK)
    paint.fill(inside, WHITE)
    px, py = x - 4 + look * 20, y + 2
    iris = ellipse(X, Y, px, py, 44, 46)
    paint.fill(inside & (iris < 0), IRIS)
    paint.fill(inside & (iris < 0) & (Y < py - 18), IRIS_DARK)
    paint.fill(inside & (iris < 0) & (Y > py + 18), IRIS_LIGHT)
    paint.fill(inside & (ellipse(X, Y, px, py, 25, 28) < 0), PUPIL)
    paint.fill(inside & (np.maximum(np.abs(X - px + 16), np.abs(Y - py + 18)) < 12), (255, 255, 255))
    paint.fill(far, IRIS)
    paint.fill(far & (ellipse(X, Y, fx + 6 + look * 8, fy, 13, 24) < 0), PUPIL)
    for area, middle, half in ((ball < 6, y, ry), (far, fy, fry)):
        edge = middle - half + 2 * half * lid
        if lid > 0.05:
            paint.fill(area & (Y < edge), LID)
            paint.fill(area & (Y < edge - 40), LID_LIGHT)
            paint.fill(area & (np.abs(Y - edge) < 12), INK)


def jaw(X, Y, gap):
    """Where the skin of the lower jaw came from, and where one looks into the mouth. `gap`: how far it is open."""
    lips = np.interp(X, *zip(*LIPS))
    deep = Y - lips
    down = np.where(deep > 0, 1 - smooth((deep - 130) / 220), 0) * (1 - smooth((X - 560) / 280)) * gap
    source = Y - down
    return source, (deep > 0) & (source < lips) & (X > 455) & (X < 800)


# -------------------------------------------------------------------- fish
def fish(
    phase=0.0, x=0.0, y=0.0, tilt=0.0, squash=0.0,  # all of it: moved (art pixels), turned, pressed
    fins=1.0, side=0.0, cap=(0.0, 0.0, 0.0),  # how lively the fins are, how far the side fin is turned; cap: moved, turned
    look=0.0, lid=1.0, brow=(0.0, 0.0), mouth=0.0,
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = paint.X * UNIT + LEFT, paint.Y * UNIT + TOP
    X, Y = turned(X, Y, MIDDLE, tilt, (x * STEP, y * STEP))
    X, Y = MIDDLE[0] + (X - MIDDLE[0]) * (1 + squash * 0.5), MIDDLE[1] + (Y - MIDDLE[1]) / (1 - squash)
    put(paint, "belly_far", flowing(X, Y, ROOTS["belly_far"], phase + 1.4, 18 * fins, 0.0))
    put(paint, "tail", flowing(X, Y, ROOTS["tail"], phase, 40 * fins, 0.0))
    source, inside = jaw(X, Y, mouth)
    put(paint, "body", (X, source))
    if mouth > 6:
        paint.fill(inside, MOUTH)
    put(paint, "belly_near", flowing(X, Y, ROOTS["belly_near"], phase + 0.8, 22 * fins, 0.0))
    draw_eyes(paint, X, Y, look, lid)
    put(paint, "brow", turned(X, Y, (880, 610), brow[1], (0, -brow[0])))
    put(paint, "cap", turned(X, Y, CAP_SEAT, cap[2], (cap[0], cap[1])))
    put(paint, "side", flowing(*turned(X, Y, ROOTS["side"][0], side), ROOTS["side"], phase + 0.4, 24 * fins, 0.0))
    return outlined(paint.frame())


# ------------------------------------------------------------------ bubble
CENTER, RADII = (W / 2, H / 2), (82, 86)  # as wide as the archway, in art pixels
LIPS_AT = ((430 - LEFT) / UNIT, (935 - TOP) / UNIT)


def over(frame, color, alpha, mask):
    """Lays a clear color over the frame."""
    below = frame[..., 3] / 255 * (1 - alpha)
    share = np.where(mask, alpha, 0)
    total = np.where(mask, alpha + below, frame[..., 3] / 255)
    mixed = (np.asarray(color, float) * share[..., None] + frame[..., :3] * np.where(mask, below, frame[..., 3] / 255)[..., None]) / np.maximum(total, 1e-6)[..., None]
    return np.dstack([mixed, total * 255])


def bubble(frame, size=1.0, phase=0.0, wobble=0.02, at=CENTER):
    """A clear film with a rim that shimmers and two highlights. `size` 1 fills the archway."""
    rows, columns = np.mgrid[:H, :W] + 0.5
    rx, ry = RADII[0] * size, RADII[1] * size
    dx, dy = (columns - at[0]) / rx, (rows - at[1]) / ry
    angle = np.arctan2(dy, dx)
    edge = 1 + wobble * (np.sin(2 * angle + phase) + 0.6 * np.sin(3 * angle - 2 * phase))
    far = np.hypot(dx, dy) / edge  # 1 on the rim
    inner = (1 - far) * min(rx, ry)  # art pixels from the rim
    out = frame.astype(float)
    out = over(out, (150, 226, 240), 0.16, inner > 0)
    out = over(out, (190, 244, 248), 0.20, (inner > 0) & (inner < 10 * size + 1))
    shimmer = np.sin(2 * angle + phase * 0.5 + 0.8)
    rim = np.where((shimmer > 0.45)[..., None], (255, 196, 232), np.where((shimmer < -0.55)[..., None], (150, 200, 255), (214, 252, 252)))
    line = (inner > 0) & (inner < 2.0)
    out = np.where(line[..., None], np.dstack([rim, np.full((H, W), 235)]), out)
    out = over(out, (112, 176, 226), 0.55, (inner >= 2.0) & (inner < 3.4) & (dy > 0.2))
    if size > 0.12:
        turn = np.degrees(angle)
        out = over(out, (255, 255, 255), 0.85, (np.abs(inner - 10 * size) < 2.4 * size + 0.3) & (turn > -152) & (turn < -122))
        out = over(out, (255, 255, 255), 0.85, (np.abs(inner - 10 * size) < 2.2 * size + 0.3) & (turn > -116) & (turn < -109))
        out = over(out, (232, 255, 255), 0.5, (np.abs(inner - 9 * size) < 1.5 * size + 0.2) & (turn > 28) & (turn < 62))
    return np.clip(out, 0, 255).astype(np.uint8)


def drops(frame, age):
    """What is left of the bubble flies apart; `age` in frames."""
    out = frame.copy()
    for k in range(34):
        a = k / 34 * math.tau + 0.31 * math.sin(k * 7.1)
        way = 1 + (0.13 + 0.05 * math.sin(k * 3.7)) * (1 - 0.72**age) * 2
        cx, cy = CENTER[0] + math.cos(a) * RADII[0] * way * 0.96, CENTER[1] + math.sin(a) * RADII[1] * way * 0.96 + 0.15 * age**2
        side = 4 if age < 3 and k % 3 == 0 else 3 if age < 6 else 2
        if age > 5 + k % 5:
            continue
        top, left = int(cy), int(cx)
        if 0 <= top < H - 4 and 0 <= left < W - 4:
            out[top : top + side, left : left + side] = (255, 214, 238, 255) if k % 4 == 0 else (208, 248, 252, 255)
    return out


# -------------------------------------------------------------- animations
# every animation is a list of what draw() needs, so that the frames can be drawn side by side
ASLEEP = dict(lid=1.0, brow=(22.0, 12.0), cap=(-14.0, 34.0, -7.0))
BREATH = 48


def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def sleeping(i):
    """Two breaths make the loop; the bubble grows and shrinks with them."""
    breath = 0.5 - 0.5 * math.cos(i / BREATH * math.tau)  # 1: breathed in
    out = max(0.0, wave(i, BREATH, BREATH / 2))
    move = ASLEEP | dict(phase=round(i / BREATH * math.tau, 4), fins=0.6, y=round(1.2 * wave(i, BREATH, 8), 1), tilt=round(-3 + 1.2 * wave(i, BREATH, 12), 2), squash=round(-0.02 * breath, 3), mouth=round(26 * out, 1), side=round(16 + 4 * wave(i, BREATH), 1))
    return move, dict(size=round(0.955 + 0.045 * breath, 3), phase=round(i / 96 * math.tau, 4), wobble=0.014)


def idle():
    """Sleeps; once the fin twitches in a dream."""
    frames = []
    for i in range(96):
        move, film = sleeping(i)
        twitch = glide(i, (0, 0), (58, 0), (61, 1), (64, 0.3), (67, 1), (74, 0), (96, 0))
        move["side"] = round(move["side"] - 22 * twitch, 1)
        frames.append((move, film, None))
    return frames


def react():
    """Somebody touches the bubble: it wobbles, he only frowns in his sleep."""
    frames = []
    for i in range(36):
        move, film = sleeping(i)
        fade = (1 - i / 36) ** 1.6
        frown = glide(i, (0, 0), (6, 1), (20, 1), (32, 0), (36, 0))
        move["brow"] = (22 - 22 * frown, 12 - 12 * frown)
        move["x"] = round(1.4 * fade * wave(i, 9), 1)
        film |= dict(wobble=round(0.014 + 0.055 * fade * min(1, i / 3), 4), phase=round(i / 96 * math.tau + 5.0 * math.tau * (i / 36), 4))
        frames.append((move, film, None))
    return frames


def burst():
    """The bubble bursts. He starts up, looks around sternly, nods off again and blows a new one."""
    frames = []
    for i in range(108):
        asleep, film = sleeping(0)
        start = glide(i, (0, 0), (2, 0), (4, 1), (13, 1), (20, 0), (108, 0))
        awake = glide(i, (0, 0), (2, 0), (4, 1), (44, 1), (60, 0), (108, 0))
        look = glide(i, (0, 0), (17, 0), (21, -1), (29, -1), (33, 1), (41, 1), (45, 0), (108, 0))
        blow = glide(i, (0, 0), (62, 0), (68, 1), (90, 1), (98, 0), (108, 0))
        calm = 1 - awake
        lid = 1 - awake * (1 - 0.18 * (1 - start))
        hop = 60 * math.sin(math.pi * min(1, max(0, (i - 2) / 9)))
        move = asleep | dict(
            phase=round(i / 108 * 3 * math.tau, 4), fins=round(0.6 + 0.8 * start, 2), y=round(asleep["y"] * calm - 2 * start + 1.2 * blow, 1), tilt=round(-3 * calm + 5 * start - 2 * blow, 2),
            squash=round(-0.03 * start - 0.03 * blow, 3), side=round(16 * calm - 34 * start, 1), lid=round(lid, 2), look=look,
            brow=(round(22 * calm + 34 * start, 1), round(12 * calm + 6 * start, 1)), cap=(-14 * calm, round(34 * calm - hop, 1), round(-7 * calm + 6 * start, 1)),
            mouth=round(46 * start + 30 * blow, 1),
        )  # fmt: skip
        if i < 2:
            frames.append((move, film | dict(size=0.99 + 0.03 * i, wobble=0.03), None))
        elif i < 66:
            frames.append((move, None, i - 2 if i < 14 else None))
        else:  # out of the mouth and around the whole fish
            grown = glide(i, (66, 0), (72, 0.10), (78, 0.17), (96, 1), (108, 1))
            size = 0.04 + (film["size"] - 0.04) * grown
            way = smooth((grown - 0.1) / 0.75)
            start_at = LIPS_AT[0] - RADII[0] * size * 0.9, LIPS_AT[1]
            at = tuple(round(float(a + (b - a) * way), 1) for a, b in zip(start_at, CENTER))
            shake = 0.014 + 0.03 * max(0.0, 1 - abs(i - 97) / 9)
            frames.append((move, dict(size=round(size, 3), phase=round((i - 108) / 12 * math.tau, 3), wobble=round(shake, 3), at=at), None))
    return frames


def upright(i, period):
    """Awake and on duty: he hangs straight and tries to look stern."""
    return dict(phase=round(i / period * math.tau * (period // 32 or 1), 4), fins=0.9, y=round(1.3 * wave(i, period), 1), tilt=round(0.8 * wave(i, period, period / 4), 2), lid=0.18, brow=(-3.0, 4.0))


def wake():
    """The rhyme reaches him while he nods off again: he jumps so that the cap flies up, shakes himself and is awake."""
    frames = []
    for i in range(36):
        drowsy = glide(i, (0, 0.5), (2, 0.5), (4, 0), (36, 0))
        start = glide(i, (0, 0), (2, 0), (4, 1), (14, 1), (22, 0), (36, 0))
        done = glide(i, (0, 0), (22, 0), (32, 1), (36, 1))
        hop = 96 * math.sin(math.pi * min(1, max(0, (i - 2) / 12)))
        shake = max(0.0, 1 - abs(i - 18) / 8) * wave(i, 4)
        frames.append((dict(
            phase=round(i / 36 * 3 * math.tau, 4), fins=round(0.9 + 0.7 * start, 2), y=round(-5 * start, 1), tilt=round(-3 * drowsy + 7 * start + 5 * shake, 2),
            squash=round(-0.04 * start, 3), side=round(16 * drowsy - 40 * start, 1), lid=round(0.18 * (1 - start) + 0.82 * drowsy, 2), look=round(-0.6 * start * (i < 20), 2),
            brow=(round(22 * drowsy + 36 * start - 3 * done, 1), round(12 * drowsy + 6 * start + 4 * done, 1)), cap=(round(-14 * drowsy + 10 * shake, 1), round(34 * drowsy - hop, 1), round(-7 * drowsy + 9 * start, 1)),
            mouth=round(56 * start, 1),
        ), None, None))  # fmt: skip
    return frames


def awake():
    """Looks for order to the left and to the right, and blinks."""
    frames = []
    for i in range(96):
        look = glide(i, (0, 0), (22, 0), (27, -1), (44, -1), (50, 0.9), (68, 0.9), (74, 0), (96, 0))
        blink = max(glide(i, (0, 0), (at, 0), (at + 1, 1), (at + 2, 1), (at + 4, 0), (96, 0)) for at in (12, 47, 82))
        move = upright(i, 96) | dict(look=round(look, 2))
        move["lid"] = round(0.18 + 0.82 * blink, 2)
        frames.append((move, None, None))
    return frames


def awake_talk():
    """Speaks: the jaw opens four times in a loop, the brow and the side fin stress the words."""
    frames = []
    for i in range(24):
        gap = (0, 26, 50, 34, 10, 0, 30, 46, 22, 0, 0, 38, 52, 28, 6, 0, 24, 40, 48, 20, 0, 14, 30, 8)[i]
        move = upright(i, 24) | dict(mouth=float(gap), side=round(-12 * max(0.0, wave(i, 24)), 1), brow=(round(-3 + 0.24 * gap, 1), 4.0))
        frames.append((move, None, None))
    return frames


ANIMATIONS = {
    "idle": (idle, True), "react": (react, False), "burst": (burst, False),
    "wake": (wake, False), "awake": (awake, True), "awake_talk": (awake_talk, True),
}  # fmt: skip


def draw(what):
    move, film, age = what
    frame = fish(**move)
    if film:
        frame = bubble(frame, **film)
    return frame if age is None else drops(frame, age)


if __name__ == "__main__":
    names = sys.argv[1:] or list(ANIMATIONS)
    with ProcessPoolExecutor(18) as pool:
        drawn = {name: pool.map(draw, ANIMATIONS[name][0](), chunksize=4) for name in names}
        for name in names:
            frames = list(drawn[name])
            save_animations(f"{FOLDER}/{name}", name, {name: (frames, FPS, ANIMATIONS[name][1])}, SCALE)
            save_gif(ASSETS / FOLDER / name / f"{name}.gif", frames)
    join_animations(FOLDER, list(ANIMATIONS))
