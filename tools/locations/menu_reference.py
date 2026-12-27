"""Cuts the main menu background and its fish out of the user's picture.

python tools/locations/menu_reference.py [part ...]

`reference/main_menu.png` is that picture reduced to its own pixels, 480x270. The game shows
640x360 art pixels, so it is enlarged here with clean edges and no blended colors.
Coordinates are pixels of the small picture. Rebuilding overwrites edits made by hand.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from canvas import save_parts
from reef_reference import flood, grow, heal

PICTURE = np.array(Image.open(Path(__file__).parent / "reference/main_menu.png").convert("RGB"))
H, W = PICTURE.shape[:2]
Y, X = np.mgrid[:H, :W]

# everything painted that swims or floats here by itself: center and half size
FISH = (
    (146, 39, 9, 7), (158, 51.5, 9, 7), (146, 19.5, 7, 4), (155.5, 25.5, 7, 4), (168.5, 22.5, 7, 4), (109.5, 37, 7, 4),
    (101, 42, 7, 5), (113.5, 44, 6, 4), (127.5, 47.5, 11, 4.5), (136.5, 50.5, 5, 4), (104.5, 49, 5, 4), (104, 59, 6, 5),
    (215, 67, 9, 5), (369, 19, 12, 6), (381.5, 41, 6, 4), (351, 49, 10, 5), (366, 46.5, 7, 4), (376.5, 55, 10, 5),
    (391.5, 51, 7, 5), (346.5, 61.5, 6, 5), (325, 70.5, 11, 8), (349.5, 79, 11, 8), (281, 29.5, 7, 3), (295.5, 27.5, 6, 3),
    (384.5, 170, 11, 8), (140, 70, 4, 4), (131.5, 65.5, 3, 3), (124.5, 78, 5, 5), (118, 83, 5, 4), (132, 78, 7, 5),
)  # fmt: skip
YELLOW = 313, 62, 23, 16  # left, top, width, height
STRIPED = 149, 44, 18, 12
NAVY = 357, 13, 25, 13


def painted_bubbles():
    """Small pale dots that differ from what is around them. The bright surface and sand are left alone."""
    image = Image.fromarray(PICTURE)
    around = np.array(image.filter(ImageFilter.MedianFilter(9))).astype(int)
    own = PICTURE.astype(int)
    pale = (own[..., 0] < own[..., 1] + 4) & (own.min(axis=2) > 95) & (own[..., 1] > 165) & (own[..., 2] > 170)
    spots = pale & ((own - around).sum(axis=2) > 95) & (Y > 26)
    large = np.array(Image.fromarray(spots).convert("L").filter(ImageFilter.MinFilter(5))) > 0
    return grow(spots & ~grow(grow(grow(large))))


def scene():
    fish = np.zeros((H, W), bool)
    for x, y, rx, ry in FISH:
        fish |= ((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2 < 1
    clean = heal(PICTURE, painted_bubbles())
    rough = heal(clean, fish)  # tells the fish from the water around it, which stays as painted
    swimming = fish & (np.abs(clean.astype(int) - rough).max(axis=2) > 14)
    return heal(clean, fish & grow(swimming))


def enlarge(a, width=None):
    """Larger with clean edges: doubled twice with corners rounded off, then thinned out evenly.
    Four thirds larger unless the new width is given."""
    height, old_width = a.shape[:2]
    width = width or old_width * 4 // 3
    for _ in range(2):
        p = np.pad(a.astype(int), ((1, 1), (1, 1), (0, 0)), "edge")
        same = lambda m, n: np.abs(m - n).sum(axis=2) < 30
        up, down, left, right = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
        out = a.repeat(2, axis=0).repeat(2, axis=1)
        for dy, dx, v, h, v2, h2 in ((0, 0, up, left, down, right), (0, 1, up, right, down, left), (1, 0, down, left, up, right), (1, 1, down, right, up, left)):
            corner = same(v, h) & ~same(v, h2) & ~same(h, v2)
            out[dy::2, dx::2][corner] = v[corner]
        a = out
    rows, columns = (((np.arange(n) + 0.5) * 4 * old_width / width).astype(int) for n in (round(height * width / old_width), width))
    return a[rows][:, columns]


def background():
    return Image.fromarray(enlarge(scene()))


def front():
    """The dark rocks and plants that frame the view; fish swim behind them."""
    a = scene().astype(int)
    luma = (a @ np.array([3, 6, 1])) / 10
    dark = (luma < 74) & (Y < 150) & ((X < 100) | (X > 385) | ((Y < 32) & (X < 150)))
    border = np.zeros_like(dark)
    border[:, [0, -1]] = True
    dark = flood(border, dark)
    closed = Image.fromarray(dark).convert("L").filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    dark = np.array(closed) > 0
    return Image.fromarray(enlarge(np.dstack([scene(), dark * np.uint8(255)])))


def fish(box, squeeze, faces_left):
    """Turned to face right. The tail swings away from the viewer: it gets shorter by `squeeze`."""
    x, y, w, h = box
    own, empty = PICTURE[y : y + h, x : x + w], scene()[y : y + h, x : x + w]
    changed = np.abs(own.astype(int) - empty).max(axis=2) > 26
    start = np.zeros_like(changed)
    start[h // 2 - 2 : h // 2 + 2, w // 2 - 2 : w // 2 + 2] = True
    image = enlarge(np.dstack([own, flood(start, changed) * np.uint8(255)]))
    image = image[:, ::-1] if faces_left else image
    out = image.copy()
    if squeeze:
        first = np.flatnonzero(image[..., 3].any(axis=0))[0]
        joint = first + image.shape[1] // 4
        out[:, first + squeeze : joint] = image[:, first : joint - squeeze]
        out[:, first : first + squeeze] = 0
    return Image.fromarray(out)


FOLDERS = {
    "ui/menu": {"background": background, "front": front},
    "creatures/fish": {
        f"{name}_{i}": lambda box=box, i=i, left=left: fish(box, i, left)
        for name, box, left in (("yellow", YELLOW, True), ("striped", STRIPED, False), ("navy", NAVY, False))
        for i in range(3)
    },
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
