"""Detailed animated objects for locations.

A `Paint` is drawn four times finer than the game and reduced at the end, so moving parts keep their
outlines and small features. Parts are cut out of the picture of the location or built as round shapes
from distance fields: a function returns for every sample how far it is from the edge, negative inside.
Coordinates are art pixels of the location, so a frame lies exactly over its place in the background.
`save_animations()` writes one sheet per object and its SpriteFrames for Godot.
"""

import math
from typing import Callable, NamedTuple

import numpy as np
from PIL import Image, ImageDraw

from canvas import ASSETS, SCALE, enlarge, ramp
from to_grid import FINE, typical

LIGHT = np.array([-0.50, -0.70, 0.52])  # from above, a little left and toward the viewer
COLUMNS = 8  # frames in a row of a sheet
INK = (26, 14, 34)
EYE = ramp("#8f9fc0", "#dfe6f0", "#ffffff", "#ffffff")


def ellipse(X, Y, x, y, rx, ry, turn=0.0):
    c, s = math.cos(turn), math.sin(turn)
    u, v = (X - x) * c + (Y - y) * s, (Y - y) * c - (X - x) * s
    k = np.hypot(u / rx, v / ry)
    return (k - 1) * np.minimum(rx, ry) * np.clip(k, 0.6, 1.0)


def limb(X, Y, points, radii):
    """A round, bent branch through the points."""
    best = np.full(X.shape, 1e9)
    for (ax, ay), (bx, by), ra, rb in zip(points, points[1:], radii, radii[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        best = np.minimum(best, np.hypot(X - ax - dx * t, Y - ay - dy * t) - (ra + (rb - ra) * t))
    return best


def melt(a, b, k):
    """Joins two shapes without a seam."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def curl(x, y, angle, length, bends, thick, thin, steps=14):
    """Points and radii of an arm: it leaves (x, y) at an angle (0 right, 90 up), `bends` are its turns along the way."""
    points, radii = [(x, y)], [thick]
    for i in range(steps):
        t = (i + 1) / steps
        angle += np.interp(t, np.linspace(0, 1, len(bends)), bends) / steps
        a = math.radians(angle)
        x, y = x + math.cos(a) * length / steps, y - math.sin(a) * length / steps
        points.append((x, y))
        radii.append(thick + (thin - thick) * t**0.8)
    return points, radii


class Paint:
    def __init__(self, box):
        self.x, self.y, self.w, self.h = box
        size = self.h * FINE, self.w * FINE
        rows, columns = np.mgrid[: size[0], : size[1]]
        self.X, self.Y = self.x + (columns + 0.5) / FINE, self.y + (rows + 0.5) / FINE
        self.rgb = np.zeros((*size, 3))
        self.alpha = np.zeros(size, bool)

    def polygon(self, points):
        image = Image.new("1", (self.w * FINE, self.h * FINE))
        ImageDraw.Draw(image).polygon([((x - self.x) * FINE, (y - self.y) * FINE) for x, y in points], fill=1)
        return np.array(image)

    def fill(self, mask, color):
        color = np.asarray(color, float)
        self.rgb[mask] = color[mask] if color.ndim == 3 else color
        self.alpha |= mask

    def picture(self, mask, picture, at=None, tint=1.0):
        """Shows the fine picture where the mask is; `at` gives other places to take the colors from."""
        X, Y = at if at else (self.X, self.Y)
        rows = np.clip((Y * FINE).astype(int), 0, picture.shape[0] - 1)
        columns = np.clip((X * FINE).astype(int), 0, picture.shape[1] - 1)
        self.fill(mask, picture[rows, columns] * tint)

    def solid(self, distance, colors, round_by=6.0, tone=0.0, line=1.05, dark=None, only=None, steps=9):
        """A rounded shape lit like the rest, with a dark line around it. Returns its inside."""
        only = np.ones(distance.shape, bool) if only is None else only
        dy, dx = np.gradient(distance, 1 / FINE)
        deep = np.clip(-distance / round_by, 0, 1)
        nz = np.sqrt(1 - (1 - deep) ** 2)
        lit = (dx * LIGHT[0] + dy * LIGHT[1]) * (1 - deep) + nz * LIGHT[2]
        bounce = 0.16 * np.clip(dx * 0.6 + dy * 0.6, 0, 1) * (1 - deep) ** 3  # water light from below
        value = np.clip(0.30 + 0.72 * lit + bounce + tone, 0, 0.999)
        value = (np.floor(value * steps) + 0.5) / steps
        place = value * (len(colors) - 1)
        low = np.floor(place).astype(int)
        shade = colors[low] + (colors[np.minimum(low + 1, len(colors) - 1)] - colors[low]) * (place - low)[..., None]
        inside = (distance < 0) & only
        self.fill((distance < line) & only, colors[0] * 0.42 if dark is None else dark)
        self.fill(inside, shade)
        return inside

    def frame(self):
        """The finished frame in art pixels."""
        marked = np.where(self.alpha[..., None], self.rgb, -2000)  # so that empty samples are never typical
        color = typical(np.clip(marked, -2000, 255))
        share = self.alpha.reshape(self.h, FINE, self.w, FINE).mean(axis=(1, 3))
        alpha = (share > 0.5) & (color[..., 0] >= 0)
        return np.dstack([np.where(alpha[..., None], color, 0), alpha * 255]).astype(np.uint8)


def ease(t):
    return t * t * (3 - 2 * t)


def eye(paint, x, y, rx, ry, look, look_up, closed, iris, skin, only):
    """`closed` from 0 to 0.85 lowers the lid; above that the eye is a happy arc."""
    if closed > 0.85:  # a happy arc
        arc = np.abs(np.hypot((paint.X - x) / rx, (paint.Y - y - 2) / (ry * 0.75)) - 0.8) * rx < 0.75
        paint.fill(arc & (paint.Y < y + 1) & only, INK)
        return
    ball = ellipse(paint.X, paint.Y, x, y, rx, ry)
    paint.solid(ball, EYE, 4, 0.12, only=only, dark=INK)
    white = (ball < 0) & only
    px, py = x + look * rx * 0.34, y + 0.4 + look_up * ry * 0.3
    paint.fill(white & (ellipse(paint.X, paint.Y, px, py, rx * 0.66, ry * 0.68) < 0), iris[0])
    paint.fill(white & (ellipse(paint.X, paint.Y, px, py + 0.5, rx * 0.54, ry * 0.52) < 0), iris[1])
    paint.fill(white & (ellipse(paint.X, paint.Y, px, py, rx * 0.40, ry * 0.46) < 0), INK)
    paint.fill(white & (ellipse(paint.X, paint.Y, px - rx * 0.24, py - ry * 0.26, rx * 0.21, ry * 0.19) < 0), (255, 255, 255))
    paint.fill(white & (ellipse(paint.X, paint.Y, px + rx * 0.2, py + ry * 0.24, rx * 0.12, ry * 0.1) < 0), (255, 255, 255))
    if closed > 0.02:
        edge = y - ry + 2 * ry * closed
        paint.fill(white & (paint.Y < edge), skin)
        paint.fill(white & (np.abs(paint.Y - edge) < 0.5), INK)


class Armed(NamedTuple):
    """An anemone or a soft coral painted in the picture: it stays as it is, only its arms are bent, each on its own."""

    box: tuple
    body: tuple
    crown: tuple  # center and radius of the part that stays still
    arms: tuple  # each from the root to the tip
    colors: Callable  # tells it from what is behind it
    reach: float  # half the width of an arm with its outline


def along(points, count=16):
    """The same line with evenly spaced points."""
    points = np.array(points, float)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
    steps = np.linspace(0, far[-1], count + 1)
    return np.column_stack([np.interp(steps, far, points[:, i]) for i in (0, 1)])


def beside(points, X, Y):
    """For every sample the nearest place on the line: distance, piece, how far along it, how far beside it."""
    nearest = np.full(X.shape, 1e9)
    piece, share, side = np.zeros(X.shape, int), np.zeros(X.shape), np.zeros(X.shape)
    for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        t = ((X - ax) * dx + (Y - ay) * dy) / length**2
        t = np.clip(t, 0, 1 if i < len(points) - 2 else 1 + 0.8 / length)
        off = np.hypot(X - ax - dx * t, Y - ay - dy * t)
        closer = off < nearest
        nearest[closer], piece[closer], share[closer] = off[closer], i, t[closer]
        side[closer] = (((Y - ay) * dx - (X - ax) * dy) / length)[closer]
    return nearest, piece, share, side


def bent(points, angles):
    out = [points[0]]
    for (dx, dy), angle in zip(np.diff(points, axis=0), np.radians(angles)):
        c, s = math.cos(angle), math.sin(angle)
        out.append(out[-1] + np.array((dx * c - dy * s, dx * s + dy * c)))
    return np.array(out)


def arm_masks(own, picture):
    """What of the fine picture inside the box belongs to the still part and to every arm."""
    paint = Paint(own.box)
    x, y, w, h = own.box
    fine = picture[y * FINE : (y + h) * FINE, x * FINE : (x + w) * FINE]
    colored = own.colors(*(fine[..., i] for i in range(3)))
    x, y, radius = own.crown
    still = paint.polygon(own.body) | (colored & (np.hypot(paint.X - x, paint.Y - y) < radius))
    far = np.array([beside(along(arm), paint.X, paint.Y)[0] for arm in own.arms])
    return still, [colored & (far.argmin(axis=0) == i) & (far[i] < own.reach) for i in range(len(own.arms))]


def sway_arms(own, picture, strength=1.0, count=72):
    """The frames of an endless loop: a current runs around the crown and out to the tips."""
    still, masks = arm_masks(own, picture)
    x, y, w, h = own.box
    frames = []
    for t in np.arange(count) / count * math.tau:
        paint = Paint(own.box)
        paint.picture(still, picture)
        for i, (points, mask) in enumerate(zip(own.arms, masks)):
            rest = along(points)
            s = np.linspace(0, 1, len(rest) - 1)
            # the tips follow late
            turn = 30 * np.sin(2 * t - i * 0.75 - s * 2.2) + 15 * np.sin(t + i * 2.3 - s * 1.4) + 7 * np.sin(3 * t + i * 1.3 - s * 3)
            moved = bent(rest, strength * turn * s**1.2)
            off, piece, share, side = beside(moved, paint.X, paint.Y)
            start, way = rest[piece], np.diff(rest, axis=0)[piece]
            length = np.hypot(way[..., 0], way[..., 1])
            at = (
                start[..., 0] + way[..., 0] * share - way[..., 1] / length * side,
                start[..., 1] + way[..., 1] * share + way[..., 0] / length * side,
            )
            rows, columns = (np.clip((v * FINE).astype(int), 0, n * FINE - 1) for v, n in ((at[1] - y, h), (at[0] - x, w)))
            paint.picture((off < own.reach) & mask[rows, columns], picture, at)
        frames.append(paint.frame())
    return frames


def save_animations(folder, name, animations, scale=SCALE):
    """`animations` maps a name to (frames, frames per second, loops). Equal frames are stored once."""
    cells, texts = [], []
    for title, (frames, speed, loops) in animations.items():
        numbers = []
        for frame in frames:
            same = next((i for i, cell in enumerate(cells) if np.array_equal(cell, frame)), None)
            if same is None:
                same = len(cells)
                cells.append(frame)
            numbers.append(same)
        shown = ", ".join(f'{{\n"duration": 1.0,\n"texture": SubResource("frame_{i}")\n}}' for i in numbers)
        texts.append(f'{{\n"frames": [{shown}],\n"loop": {str(loops).lower()},\n"name": &"{title}",\n"speed": {float(speed)}\n}}')
    h, w = cells[0].shape[:2]
    sheet = np.zeros((math.ceil(len(cells) / COLUMNS) * h, min(COLUMNS, len(cells)) * w, 4), np.uint8)
    regions = []
    for i, cell in enumerate(cells):
        x, y = i % COLUMNS * w, i // COLUMNS * h
        sheet[y : y + h, x : x + w] = cell
        regions.append(f'[sub_resource type="AtlasTexture" id="frame_{i}"]\natlas = ExtResource("sheet")\nregion = Rect2({x * scale}, {y * scale}, {w * scale}, {h * scale})\n')
    path = ASSETS / folder
    path.mkdir(parents=True, exist_ok=True)
    enlarge(Image.fromarray(sheet), scale).save(path / f"{name}.png", optimize=True)
    text = f'[gd_resource type="SpriteFrames" load_steps={len(cells) + 2} format=3]\n\n[ext_resource type="Texture2D" path="res://assets/{folder}/{name}.png" id="sheet"]\n\n'
    text += "\n".join(regions) + "\n[resource]\nanimations = [" + ", ".join(texts) + "]\n"
    (path / f"{name}_frames.tres").write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {len(cells)} different frames, {w * scale}x{h * scale}")
