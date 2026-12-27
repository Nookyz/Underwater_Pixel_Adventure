"""Detailed animated objects for locations.

A `Paint` is drawn four times finer than the game and reduced at the end, so moving parts keep their
outlines and small features. Parts are cut out of the picture of the location or built as round shapes
from distance fields: a function returns for every sample how far it is from the edge, negative inside.
Coordinates are art pixels of the location, so a frame lies exactly over its place in the background.
`save_animations()` writes one sheet per object and its SpriteFrames for Godot.
"""

import math

import numpy as np
from PIL import Image, ImageDraw

from canvas import ASSETS, enlarge
from to_grid import FINE, typical

LIGHT = np.array([-0.50, -0.70, 0.52])  # from above, a little left and toward the viewer
COLUMNS = 8  # frames in a row of a sheet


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


def save_animations(folder, name, animations):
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
        regions.append(f'[sub_resource type="AtlasTexture" id="frame_{i}"]\natlas = ExtResource("sheet")\nregion = Rect2({x * 3}, {y * 3}, {w * 3}, {h * 3})\n')
    path = ASSETS / folder
    path.mkdir(parents=True, exist_ok=True)
    enlarge(Image.fromarray(sheet)).save(path / f"{name}.png", optimize=True)
    text = f'[gd_resource type="SpriteFrames" load_steps={len(cells) + 2} format=3]\n\n[ext_resource type="Texture2D" path="res://assets/{folder}/{name}.png" id="sheet"]\n\n'
    text += "\n".join(regions) + "\n[resource]\nanimations = [" + ", ".join(texts) + "]\n"
    (path / f"{name}_frames.tres").write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {len(cells)} different frames, {w * 3}x{h * 3}")
