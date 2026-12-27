"""Joins the corals of the reef picture to the ground: a wide foot, a few young shoots and a ledge of rock.

Used by `reef_reference.background()`. In the user's picture most corals end in the dark above the rocks.
Coordinates are pixels of the picture.
"""

from typing import NamedTuple

import numpy as np

from canvas import ramp

FINE = 4  # drawn finer and reduced, like everything that is added to the picture
ROCK = ramp("#0a1229", "#101e3a", "#16304a", "#1b4a58", "#256a68", "#359080", "#56b496")
SAND = ramp("#24485c", "#386878", "#4f8590", "#6ea3a2", "#92bdb0")


class Foot(NamedTuple):
    x: float
    y: float  # where the coral of the picture ends
    half: float  # half the width of its stem there
    ground: str = "rock"  # "rock" draws a ledge, "sand" a low mound, "none" keeps the ground of the picture
    light: float = 1.0  # less in the shade and in the distance
    dome: bool = False  # a round coral lies on the ground and needs no foot


FEET = (
    Foot(46, 209, 4.5, light=0.8),
    Foot(103, 227.5, 8),
    Foot(24, 249, 2.6, light=0.8),
    Foot(76.5, 253, 7, light=0.8, dome=True),
    Foot(124, 269, 3),
    Foot(91, 307, 8),
    Foot(56.5, 329.5, 9.5),
    Foot(28, 349, 2.6, light=0.75),
    Foot(78, 351, 3.6),
    Foot(100, 361, 2.6, light=0.75),
    Foot(134.5, 346, 4),
    Foot(206, 282, 8),
    Foot(222, 301.5, 2.8),
    Foot(250, 304, 4, "sand"),
    Foot(322, 307, 4, "sand"),
    Foot(321, 260, 2.8, "none", 0.8),
    Foot(355.5, 257.5, 4.5, "sand", 0.75),
    Foot(600.5, 240, 8),
    Foot(588, 261.5, 7, light=0.85, dome=True),
    Foot(562.5, 295, 6.5),
    Foot(601, 357, 5, light=0.8),
    Foot(576, 363, 3, light=0.75),
)


def ragged(values, seed, size):
    """Smooth random numbers from -1 to 1 along `values`, a new one every `size` pixels."""
    points = np.random.default_rng(seed).uniform(-1, 1, 64)
    return np.interp(values / size + 32, np.arange(64), points)


def coral_shades(picture, foot):
    """Four colors of the coral itself, from dark to light, taken just above its end."""
    x, y, half = int(foot.x), int(foot.y), int(foot.half)
    part = picture[y - 9 : y - 1, x - half + 1 : x + half].reshape(-1, 3).astype(float)
    spread = part.max(axis=1) - part.min(axis=1)
    part = part[spread >= np.quantile(spread, 0.4)]
    part = part[np.argsort(part @ (0.3, 0.6, 0.1))]
    return np.array([part[int(len(part) * q)] for q in (0.08, 0.35, 0.65, 0.95)]) * [[0.72], [0.95], [1.02], [1.08]]


def pick(colors, level):
    return colors[np.clip((level * len(colors)).astype(int), 0, len(colors) - 1)]


def ledge(X, Y, foot, seed):
    """A stone under the coral: the flat top it stands on and a few large planes in front."""
    random = np.random.default_rng(seed)
    wide, deep, thick = foot.half * 1.7 + 8, 7 + foot.half * 0.5, 2.4 + foot.half * 0.12
    t = (X - foot.x - random.uniform(-2, 2)) / wide
    round_top = np.sqrt(np.clip(1 - t**2, 0, 1))
    back = foot.y + 1 - thick * round_top + 1.0 * ragged(X, seed, 4.0)
    front = foot.y + 1 + thick * round_top + 1.5 * ragged(X, seed + 1, 3.2) + 1.4 * t * random.choice((-1, 1))
    centers = np.stack([random.uniform(-1, 1, 11) * wide + foot.x, random.uniform(0.1, 1.0, 11) * deep + foot.y], axis=1)
    distance = np.hypot(X[..., None] - centers[:, 0], (Y[..., None] - centers[:, 1]) * 1.3)
    order = np.sort(distance, axis=-1)
    down = np.clip((Y - front) / deep, 0, 1)
    level = 0.50 + random.uniform(-0.13, 0.13, 11)[distance.argmin(axis=-1)] - 0.42 * down
    level -= 0.14 * (order[..., 1] - order[..., 0] < 0.8)  # cracks between the planes
    lit = 0.76 + 0.10 * np.sign(ragged(X * 0.8 + Y * 2, seed + 2, 5.0)) - 0.22 * np.abs(t)
    on_top = Y < front
    level = np.where(on_top, lit, level)
    end = front + deep * round_top**1.2 * 0.8 + 1.4 * ragged(X, seed + 3, 3.0)
    mask = (np.abs(t) < 1) & (Y > back) & (Y < end)
    return mask, pick(ROCK, np.clip(level * foot.light, 0, 0.99))


def mound(X, Y, foot, seed):
    """Sand swept up around the foot."""
    wide = foot.half * 1.8 + 7
    t = (X - foot.x) / wide
    top = foot.y + 0.2 + 2.4 * np.abs(t) ** 1.8 + 0.4 * ragged(X, seed, 4.0)
    level = 0.80 - 0.45 * np.clip((Y - top) / 5, 0, 1) + 0.12 * ragged(X + Y * 2.5, seed + 1, 5.0) - 0.12 * t
    mask = (np.abs(t) < 1) & (Y > top) & (Y < foot.y + 4.4 - 1.6 * np.abs(t) + 0.6 * ragged(X, seed + 2, 5.0))
    return mask, pick(SAND, np.clip(level * foot.light, 0, 0.99))


def root(picture, corals, foot, seed):
    """Paints the ground and the foot of one coral over the picture."""
    random = np.random.default_rng(seed)
    height, width = picture.shape[:2]
    reach = int(foot.half * 2.2 + 13)
    left, right = max(0, int(foot.x) - reach), min(width, int(foot.x) + reach)
    upper, lower = max(0, int(foot.y) - 10), min(height, int(foot.y) + 18)
    rows, columns = np.mgrid[: (lower - upper) * FINE, : (right - left) * FINE]
    X, Y = left + (columns + 0.5) / FINE, upper + (rows + 0.5) / FINE
    rgb = picture[upper:lower, left:right].repeat(FINE, axis=0).repeat(FINE, axis=1).astype(float)
    r, g, b = (rgb[..., i] for i in range(3))
    vivid = rgb.max(axis=2) - rgb.min(axis=2)
    own = (vivid > 48) & ((r > g + 26) | ((b > g + 34) & (r > g + 10)))
    free = ~(own | ((vivid > 70) & (b > 135)))  # corals of the picture stay in front
    out = rgb.copy()
    off = np.abs(X - foot.x)
    behind = (off < foot.half + 1) & (Y < foot.y)  # the stem of the picture
    if foot.ground != "none":
        ground, colors = (ledge if foot.ground == "rock" else mound)(X, Y, foot, seed)
        ground &= free & ~behind
        out[ground] = colors[ground]

    wide = foot.half + (0.6 if foot.dome else 2.6 + foot.half * 0.4)
    u = np.clip(off / wide, 0, 1)
    bottom = foot.y + 0.5 + (1.3 + foot.half * 0.16) * np.sqrt(1 - u**2) + 0.35 * ragged(X, seed + 5, 2.5)
    shadow = (((X - foot.x - 0.8) / (wide + 2.4)) ** 2 + ((Y - foot.y - 1.2) / (2.8 + foot.half * 0.16)) ** 2 < 1) & free & ~behind
    out[shadow] *= (0.42, 0.50, 0.70)
    if not foot.dome:
        shades = coral_shades(corals, foot)
        flare = np.clip((off - foot.half + 0.6) / (wide - foot.half + 0.6), 0, 1)
        start = foot.y - 3.4 + 4.2 * flare**0.5
        ridges = np.sin((X - foot.x) / (1 + 0.09 * np.clip(Y - foot.y + 3, 0, 9)) * 1.7)
        level = 0.56 + 0.15 * ridges - 0.40 * np.clip((Y - foot.y + 1) / 3.5, 0, 1) - 0.14 * (X - foot.x) / wide
        hold = (off < wide) & (Y > start) & (Y < bottom) & ((free & (off > foot.half - 1)) | (Y > foot.y - 0.5))
        color = pick(shades, np.clip(level, 0, 0.99))
        fade = 0.45 * np.clip((u - 0.55) / 0.45, 0, 1)[..., None]  # it passes into the ground
        out[hold] = (color * (1 - fade) + out * fade)[hold]
        side = random.choice((-1, 1))
        shoots = ((side, 3.4, 4.6), (-side, 2.6, 3.2)) if foot.half > 3.5 else ((side, 2.2, 3.0),)
        for way, away, tall in shoots:
            x, y = foot.x + way * (wide + away), foot.y + 1.6
            for lean in (-0.75, 0.0, 0.75):
                long = tall * (1.0 if lean == 0 else 0.78)
                up = np.clip(y - Y, 0, long)
                finger = np.hypot(X - x - lean * up, y - up - Y) < 0.62
                out[finger & free] = pick(shades * 0.88, np.clip(0.10 + 0.85 * up / tall, 0, 0.99))[finger & free]

    # back to the grid: the most typical sample of every pixel where something was drawn
    changed = (np.abs(out - rgb).sum(axis=2) > 0).reshape(lower - upper, FINE, right - left, FINE).mean(axis=(1, 3)) > 0.5
    cells = out.reshape(lower - upper, FINE, right - left, FINE, 3).transpose(0, 2, 1, 3, 4)
    cells = cells.reshape(lower - upper, right - left, FINE * FINE, 3)
    middle = np.median(cells, axis=2, keepdims=True)
    nearest = np.abs(cells - middle).sum(axis=3).argmin(axis=2)[..., None, None]
    typical = np.take_along_axis(cells, nearest, axis=2)[:, :, 0]
    result = picture.copy()
    result[upper:lower, left:right][changed] = np.clip(typical, 0, 255)[changed].astype(np.uint8)
    return result


def rooted(picture, corals):
    """`corals` is the picture that still holds every coral, for its colors."""
    for seed, foot in enumerate(FEET):
        picture = root(picture, corals, foot, seed)
    return picture
