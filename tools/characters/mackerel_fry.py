"""Cuts the fry of the school out of the user's picture, gives each of the six its own color and moves them.

python tools/characters/mackerel_fry.py [animation ...]

`reference/mackerel_fry.png` is that picture on its own grid of 128×72 pixels. Body and fins are the picture,
cut apart; eyes, mouth, spots and the line of the gill are drawn anew after it, too small to be just reduced.
Every color has its folder in `assets/characters/mackerel_fry/` with a folder for each animation and
`<color>_frames.tres` for the scene; the GIF to look at is made of the blue one only.
Coordinates are pixels of the fish in the picture, from the corner of its box.
"""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1] / "locations"))
from animation import Paint, ellipse, limb, save_animations  # noqa: E402
from canvas import ASSETS  # noqa: E402
from cutout import spread  # noqa: E402
from ship_crab import glide, join_animations, outlined, save_gif, turned  # noqa: E402

LEFT, TOP, LONG, TALL = 18, 14, 93, 44  # the box of the fish in the picture
UNIT = 2.0  # pixels of the picture in one art pixel
W, H = 62, 62  # art pixels of a frame; the fish itself is 47 x 22
MIDDLE = (46, 22)
FOLDER = "characters/mackerel_fry"
FPS = 12

INK = (24, 30, 56)
WHITE, SHADE = (255, 255, 255), (196, 208, 226)
IRIS_DARK, IRIS, IRIS_LIGHT, PUPIL = (92, 42, 28), (124, 58, 32), (190, 104, 48), (22, 20, 32)
MOUTH, TONGUE, BLUSH, SPOT, GILL = (112, 28, 40), (216, 100, 100), (255, 186, 184), (246, 190, 70), (150, 160, 186)

# from the dark lines to the light on the back; blue is the picture itself
RAMPS = {
    "blue": None,
    "turquoise": ((18, 78, 80), (28, 142, 134), (52, 190, 176), (112, 224, 206), (200, 248, 236)),
    "coral": ((122, 34, 48), (212, 82, 64), (240, 124, 94), (255, 170, 140), (255, 226, 206)),
    "pink": ((116, 32, 78), (206, 76, 138), (238, 122, 174), (255, 168, 206), (255, 222, 238)),
    "lilac": ((58, 36, 112), (124, 88, 194), (162, 128, 226), (198, 170, 246), (234, 222, 255)),
    "mint": ((30, 90, 52), (80, 170, 94), (126, 208, 128), (174, 234, 164), (226, 250, 210)),
}
LIGHTNESS = (65, 140, 172, 205, 240)  # of the picture's blues, for the steps of a ramp

CUTS = {
    "tail": ((76, 0), (93, 0), (93, 44), (74, 44), (74.5, 27), (78.5, 25), (78.5, 18), (75, 17)),
    "dorsal": ((34, -1), (49, -1), (49, 8.5), (44, 9), (37, 8.6), (34, 8.6)),
    "belly_fin": ((49, 38), (54, 36), (58, 33), (61, 33), (61, 44), (49, 44)),
    "near_fin": ((36.8, 26.5), (43, 23.8), (49, 23.8), (49.2, 28), (43.5, 33.2), (37, 33.2)),
}
NEAR_EYE, FAR_EYE = (22.0, 20.0, 6.2, 6.6), (4.0, 20.0, 3.4, 5.2)
SPOTS = (43, 15), (53, 17), (39, 21), (47, 21), (59, 21), (55, 27), (67, 23)
GILL_LINE = (32, 16.5), (34.6, 21), (35.4, 27), (33.6, 33), (29.4, 37.6)


@lru_cache
def cut_parts(color):
    picture = np.array(Image.open(Path(__file__).parent / "reference/mackerel_fry.png").convert("RGB")).astype(float)
    r, g, b = (picture[..., i] for i in range(3))
    fish = ~((g > r + 60) & (g > b + 60))
    y, x = np.mgrid[: picture.shape[0], : picture.shape[1]] + 0.5
    x, y = x - LEFT, y - TOP
    light = picture @ (0.3, 0.59, 0.11)

    def outline(points):
        mask = np.zeros(fish.shape, bool)
        inside = np.zeros(fish.shape, bool)
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            crosses = (ay > y) != (by > y)
            inside ^= crosses & (x < (bx - ax) * (y - ay) / ((by - ay) or 1e-9) + ax)
        return (mask | inside) & fish

    masks = {name: outline(points) for name, points in CUTS.items()}
    body = fish & ~(masks["tail"] | masks["dorsal"] | masks["belly_fin"])
    drawn = [ellipse(x, y, ex, ey, rx, ry) < 2 for ex, ey, rx, ry in (NEAR_EYE, FAR_EYE)]
    yellow = (r > b + 50) & (x > 38) & (y < 28)
    around_gill = (limb(x, y, GILL_LINE, [2.4] * len(GILL_LINE)) < 0) | ((x > 25) & (x < 35) & (y > 25) & (r < b + 8) & (light < 190))
    mouth = (x > 2.5) & (x < 19) & (y > 27) & (y < 36) & ((g < r - 25) | (light < 120))
    pink = (r > g + 40) & (y > 26) & (y < 33) & (x < 31)
    holes = body & (light > 58) & (yellow | around_gill | mouth | pink | masks["near_fin"]) | body & (drawn[0] | drawn[1] | mouth)
    known = body & ~holes & (light > 95)
    colors = spread(picture, holes, known)
    # one step of color each, as in the picture
    steps = np.unique(picture[known].round(-1), axis=0)
    colors[holes] = steps[np.abs(colors[holes][:, None] - steps[None]).sum(axis=2).argmin(axis=1)]
    if RAMPS[color]:
        colors, picture = recolored(colors, color), recolored(picture, color)
    return {name: (picture, mask) for name, mask in masks.items()} | {"body": (colors, body)}


def recolored(picture, name):
    light, blue = picture @ (0.3, 0.59, 0.11), picture[..., 2] - picture[..., 0]
    strong = np.clip((blue - 30) / 40, 0, 1)[..., None] * (light > 58)[..., None]
    ramp = np.array(RAMPS[name], float)
    fresh = np.dstack([np.interp(light, LIGHTNESS, ramp[:, i]) for i in range(3)])
    return picture * (1 - strong) + fresh * strong


def put(paint, part, X, Y, light=1.0):
    colors, mask = part
    rows, columns = np.floor(Y + TOP).astype(int), np.floor(X + LEFT).astype(int)
    known = (rows >= 0) & (rows < mask.shape[0]) & (columns >= 0) & (columns < mask.shape[1])
    rows, columns = np.clip(rows, 0, mask.shape[0] - 1), np.clip(columns, 0, mask.shape[1] - 1)
    paint.fill(known & mask[rows, columns], colors[rows, columns] * light)


# -------------------------------------------------------------------- face
def draw_eye(paint, X, Y, place, only, lid, laughing, skin):
    """`lid`: 0 open, 1 closed, below 0 wide open with a small iris."""
    x, y, rx, ry = place
    near = rx > 5
    if laughing or lid > 0.9:
        # an arc of laughter or a closed lid
        middle = y + (3.4 if laughing else -3)
        arc = np.abs(np.hypot((X - x) / (rx * 0.95), (Y - middle) / 6) - 1) * 6 < 1.1
        paint.fill(only & arc & ((Y < middle - 1) if laughing else (Y > middle + 1)), INK)
        return
    ball = np.hypot((X - x) / rx, (Y - y) / ry)
    inside = (ball < 1) & only
    paint.fill((np.hypot((X - x) / (rx + UNIT), (Y - y) / (ry + UNIT)) < 1) & only, INK)
    paint.fill(inside, WHITE)
    px, py, size, tall = (x - 0.6, y + 0.2, 5.0, 5.6) if near else (x - 0.4, y + 0.6, 2.4, 4.4)
    if lid < 0:
        size, tall = size * 0.78, tall * 0.76
    iris = inside & (np.hypot((X - px) / size, (Y - py) / tall) < 1)
    paint.fill(iris, IRIS_DARK)
    paint.fill(iris & (Y > py + 2), IRIS_LIGHT)
    paint.fill(inside & (np.hypot((X - px) / (size * 0.72), (Y - py + 0.4) / (tall * 0.72)) < 1), PUPIL)
    shine = (px - 2, py - 2.4, 1.6) if near else (px - 0.6, py - 2.4, 1.0)
    paint.fill(inside & (np.maximum(np.abs(X - shine[0]), np.abs(Y - shine[1])) < shine[2]), WHITE)
    if lid > 0:
        edge = y - ry + 2 * ry * lid
        paint.fill(inside & (Y < edge), skin)
        paint.fill(inside & (np.abs(Y - edge) < 1), INK)


# half the width of the mouth and how far it is open; 0 is a closed smile
LAUGH, SMILE, ROUND, SHOUT = (6.0, 7.0), (6.0, 0.0), (2.8, 5.0), (6.6, 9.0)


def draw_mouth(paint, X, Y, only, mouth):
    """The two teeth hang from its upper line."""
    wide, deep = mouth
    x, y = 11.0, 29.0
    if deep == 0:
        line = y + 2 - 3.0 * ((X - x) / wide) ** 2
        paint.fill(only & (np.abs(X - x) < wide + 1) & (np.abs(Y - line) < 1.0), INK)
        return
    if wide < 4:
        shape = np.hypot((X - x) / wide, (Y - y - 2.4) / deep)
        paint.fill(only & (np.hypot((X - x) / (wide + 1.6), (Y - y - 2.4) / (deep + 1.2)) < 1), INK)
        paint.fill(only & (shape < 1), MOUTH)
        return
    inside = only & (np.abs(X - x) < wide) & (Y > y - 1) & (Y < y + deep * np.sqrt(np.clip(1 - ((X - x) / wide) ** 2, 0, 1)))
    paint.fill(only & (np.abs(X - x) < wide + 1.6) & (Y > y - 1) & (Y < y + 1), INK)
    paint.fill(inside & (Y > y + 1), MOUTH)
    paint.fill(inside & (np.hypot((X - x - 1) / 3.6, (Y - y - deep * 0.8) / 2.6) < 1), TONGUE)
    paint.fill(only & (Y > y + 1) & (Y < y + 3) & ((np.abs(X - x + 2) < 1) | (np.abs(X - x - 2) < 1)), WHITE)


# -------------------------------------------------------------------- pose
def pose(
    color="blue", x=0, y=0, tilt=0.0, squash=0.0,  # all of it: moved by art pixels, turned, pressed
    bend=0.0, turn=0.0, near=0.0, crest=0.0,  # the tail: up or down, turned away; the side fin turned, the others longer
    lid=0.0, laughing=False, mouth=LAUGH,
):  # fmt: skip
    paint = Paint((0, 0, W, H))
    X, Y = (paint.X - W / 2) * UNIT + MIDDLE[0], (paint.Y - H / 2) * UNIT + MIDDLE[1]
    X, Y = turned(X, Y, MIDDLE, tilt, (x * UNIT, y * UNIT))
    X, Y = MIDDLE[0] + (X - MIDDLE[0]) * (1 + squash * 0.6), MIDDLE[1] + (Y - MIDDLE[1]) / (1 - squash)
    Y = Y - bend * np.clip((X - 38) / 40, 0, 1.4) ** 2  # the head stays calm, the tail swings
    parts = cut_parts(color)
    # seen from the side, the tail gets shorter when it swings to us or away
    put(paint, parts["tail"], 76 + (X - 76) / (1 - 0.45 * abs(turn)), Y, 1 - 0.16 * max(0.0, turn))
    put(paint, parts["dorsal"], X, 9 + (Y - 9) / (1 + crest))
    put(paint, parts["belly_fin"], X, 35 + (Y - 35) / (1 + crest))
    put(paint, parts["body"], X, Y)
    solid = paint.alpha.copy()
    for sx, sy in SPOTS:
        paint.fill(solid & (np.hypot(X - sx, Y - sy) < 2.2), SPOT)
    paint.fill(solid & (np.abs(limb(X, Y, GILL_LINE, [0] * len(GILL_LINE))) < 1.0), GILL)
    paint.fill(solid & (ellipse(X, Y, 27.5, 30.5, 3.4, 2.2) < 0), BLUSH)
    skin = RAMPS[color][2] if RAMPS[color] else (98, 172, 216)
    draw_eye(paint, X, Y, FAR_EYE, solid & (X < 7), lid, laughing, skin)
    draw_eye(paint, X, Y, NEAR_EYE, solid, lid, laughing, skin)
    draw_mouth(paint, X, Y, solid, mouth)
    put(paint, parts["near_fin"], *turned(X, Y, (37.5, 28), near))
    return navy_edge(outlined(paint.frame()))


def navy_edge(frame):
    """The outline has one color all around, as in the picture."""
    solid = np.pad(frame[..., 3] > 0, 1)
    inner = solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
    frame[(frame[..., 3] > 0) & ~inner, :3] = INK
    return frame


# -------------------------------------------------------------- animations
def wave(i, period, late=0.0):
    return math.sin((i - late) / period * math.tau)


def swinging(i, period, strength=1.0):
    return dict(bend=round(3.0 * strength * wave(i, period), 2), turn=round(strength * wave(i, period, period / 4), 2))


def idle():
    """Cannot keep still: small strokes, a blink, a grin."""
    out = []
    for i in range(48):
        lid = {20: 0.5, 21: 1.0, 22: 0.5}.get(i, 0.0)
        out.append(dict(**swinging(i, 12, 0.7), y=round(0.9 * wave(i, 24)), near=round(14 * wave(i, 8), 1), lid=lid, mouth=SMILE if 26 <= i < 40 else LAUGH))
    return out


def swim():
    """Quick strokes of the tail, the fins laid back."""
    return [dict(**swinging(i, 6), near=round(24 + 6 * wave(i, 6), 1), crest=-0.2) for i in range(24)]


def giggle():
    """In its hiding place: it holds its laughter back and shakes with it."""
    out = []
    for i in range(24):
        bursts = i < 14
        out.append(dict(**swinging(i, 12, 0.4), y=-(i % 2) if bursts else 0, squash=0.04 * (i % 2) if bursts else 0.0, near=122 if i < 20 else 60, laughing=True, mouth=SMILE))
    return out


def found():
    """Startled, then a somersault of joy. Not a loop."""
    out = [dict(squash=0.10, lid=-1.0, mouth=ROUND, near=10)]
    for i in range(1, 7):
        out.append(dict(y=(-3, -5, -6, -6, -5, -4)[i - 1], tilt=(8, 10, 10, 8, 6, 4)[i - 1], squash=-0.05, bend=-3, near=-40 + 14 * (i % 2), crest=0.3, lid=-1.0, mouth=ROUND))
    for i in range(12):
        t = glide(i, (0, 0), (11, 1))
        out.append(dict(**swinging(i, 6), y=round(-4 - 2 * math.sin(math.pi * t)), tilt=round(4 + 356 * t, 1), near=-30, laughing=True, mouth=LAUGH))
    for i in range(5):
        out.append(dict(**swinging(i, 6), y=(-3, -1, 0, 1, 0)[i], near=round(10 * wave(i, 6), 1), laughing=i < 3))
    return out


def shout():
    """With all its might: the head goes back, the mouth is wider than the face."""
    out = []
    for i in range(24):
        loud = i % 8 < 6
        out.append(dict(**swinging(i, 8, 0.6), y=-1 if loud else 0, tilt=8 if loud else 2, squash=-0.03 if loud else 0.04, near=-52 if loud else -20, crest=0.3 if loud else 0.0, laughing=True, mouth=SHOUT if loud else SMILE))
    return out


ANIMATIONS = {"idle": idle, "swim": swim, "giggle": giggle, "found": found, "shout": shout}
ONCE = "found"


def draw(frame):
    return pose(**frame)


if __name__ == "__main__":
    names = sys.argv[1:] or list(ANIMATIONS)
    with ProcessPoolExecutor(18) as pool:
        drawn = {(c, n): pool.map(draw, [dict(color=c, **f) for f in ANIMATIONS[n]()], chunksize=6) for c in RAMPS for n in names}
        for (color, name), frames in drawn.items():
            frames = list(frames)
            save_animations(f"{FOLDER}/{color}/{name}", name, {name: (frames, FPS, name != ONCE)})
            if color == "blue":
                save_gif(ASSETS / FOLDER / color / name / f"{name}.gif", frames)
    for color in RAMPS:
        join_animations(f"{FOLDER}/{color}", ANIMATIONS)
