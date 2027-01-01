"""What the scripts of the classmates share: a character cut out of its picture into parts that can be moved.

Outlines are measured in the picture at its full size; it is kept at half of it, which also calms small details.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


class Cutout:
    def __init__(self, name, green_by=14):
        """Loads `reference/<name>.webp` without the green; `green_by`: how much greener than red and blue that is."""
        picture = np.array(Image.open(Path(__file__).parent / "reference" / f"{name}.webp").convert("RGB")).astype(int)
        r, g, b = (picture[..., i] for i in range(3))
        green = g > np.maximum(r, b) + green_by
        size = picture.shape[1] // 2, picture.shape[0] // 2
        premultiplied = np.dstack([np.where(green[..., None], 0, picture), ~green * 255]).astype(np.float32)
        layers = [np.array(Image.fromarray(premultiplied[..., i]).resize(size, Image.BOX)) for i in range(4)]
        solid = layers[3] / 255
        self.picture, self.shape = np.dstack(layers[:3]) / np.maximum(solid, 0.02)[..., None], solid > 0.5
        self.rows, self.columns = self.shape.shape
        self.parts = {}  # name: colors, mask

    def outline(self, points):
        image = Image.new("1", (self.columns, self.rows))
        ImageDraw.Draw(image).polygon([(x / 2, y / 2) for x, y in points], fill=1)
        return np.array(image)

    def put(self, paint, name, at, only=True):
        """Shows a part; `at` tells for every sample where in the picture it comes from."""
        colors, mask = self.parts[name]
        rows, columns = np.floor(at[1] / 2).astype(int), np.floor(at[0] / 2).astype(int)
        known = (rows >= 0) & (rows < self.rows) & (columns >= 0) & (columns < self.columns)
        rows, columns = np.clip(rows, 0, self.rows - 1), np.clip(columns, 0, self.columns - 1)
        paint.fill(known & mask[rows, columns] & only, colors[rows, columns])


def spread(colors, hole, known):
    """Fills the hole with the known colors around it, without a seam."""
    colors = colors.copy()
    rows, columns = (np.flatnonzero(hole.any(axis=a)) for a in (1, 0))
    around = slice(rows[0] - 8, rows[-1] + 9), slice(columns[0] - 8, columns[-1] + 9)
    part, inside, sure = colors[around].copy(), hole[around], (known & ~hole)[around]
    part[~sure] = part[sure].mean(axis=0)
    for _ in range(1500):
        near = sum(np.roll(part, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4
        part[~sure] = near[~sure]
    colors[around][inside] = part[inside]
    return colors


def flowing(X, Y, root, phase, amount, lean):
    """A wave runs from the root of a fin to its edge; `lean` lifts it. `root`: where it is held, its way, its length."""
    (x, y), (ax, ay), length = root
    along, beside = (X - x) * ax + (Y - y) * ay, (Y - y) * ax - (X - x) * ay
    t = np.clip(along / length, 0, 1.2)
    beside = beside - amount * t**1.3 * np.sin(phase - 1.8 * t) - lean * length * t**1.4
    return x + along * ax - beside * ay, y + along * ay + beside * ax
