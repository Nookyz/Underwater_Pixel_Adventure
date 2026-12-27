"""Cuts the cleft in the rocks and its live objects out of the user's picture.

python tools/locations/rock_cleft_reference.py [part ...]

`reference/rock_cleft.png` is that picture reduced to its own pixels, 480x270. The game shows
640x360 art pixels, so it is enlarged like the main menu, see `menu_reference.enlarge()`.
Coordinates are pixels of the small picture; one of them is 4 screen pixels.
Rebuilding overwrites edits made by hand.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from canvas import save_parts
from menu_reference import enlarge
from reef_reference import grow

PICTURE = np.array(Image.open(Path(__file__).parent / "reference/rock_cleft.png").convert("RGB"))
H, W = PICTURE.shape[:2]
Y, X = np.mgrid[:H, :W]
LUMA = PICTURE @ np.array([3, 6, 1]) / 10
MARGIN_X, MARGIN_Y = 16, 8  # art pixels around the view that are never seen

CLAM = 183, 168, 33, 33  # left, top, width, height; leaves room for the raised shell
LANTERN = 273, 174, 21, 30
# the edges of the near walls: x at y, snapped to the picture below
LEFT_WALL = (0, 238), (22, 236), (50, 229), (61, 217), (84, 216), (97, 212), (119, 214), (138, 230), (158, 233)
RIGHT_WALL = (0, 332), (36, 338), (47, 347), (61, 348), (88, 352), (119, 345), (138, 352), (155, 343), (158, 339)


def polygon(*points):
    image = Image.new("1", (W, H))
    ImageDraw.Draw(image).polygon(points, fill=1)
    return np.array(image)


def cut(mask, picture=PICTURE):
    return np.dstack([picture, mask * np.uint8(255)])


def crop(image, box):
    """The part of a picture in the box, in the art pixels of the game."""
    x, y, w, h = box
    return Image.fromarray(enlarge(image[y : y + h, x : x + w]))


def layer(image):
    """A whole layer with its margin."""
    return Image.fromarray(np.pad(enlarge(image), ((MARGIN_Y,) * 2, (MARGIN_X,) * 2, (0, 0)), "edge"))


def clam_mask():
    return polygon(
        (187, 191), (189, 190), (190, 187), (193, 184), (195, 183), (201, 183), (205, 184), (209, 187), (211, 189),
        (211, 192), (210, 195), (207, 197), (203, 198), (193, 198), (190, 196), (187, 193),
    )  # fmt: skip


def lower_shell():
    """What lies below the dark line between the shells."""
    seam = np.interp(X[0], (187, 191, 196, 200, 205, 211), (193, 195, 195.5, 195, 194, 191.5))
    return clam_mask() & (Y >= seam)


def background():
    """The picture without the clam: each side of the gap is filled with a mirror image of what is next to it."""
    out = PICTURE.copy()
    mask = grow(clam_mask())
    for y in np.flatnonzero(mask.any(axis=1)):
        columns = np.flatnonzero(mask[y])
        first, last = columns[0], columns[-1]
        for x in columns:
            out[y, x] = PICTURE[y, 2 * first - 1 - x if x < (first + last) / 2 else 2 * last + 1 - x]
    return layer(out)


def wall_edge(points, side):
    """In every row the sharpest step from rock to brighter water near the given line."""
    edge = np.interp(np.arange(points[-1][0] + 1), *zip(*points)).round().astype(int)
    for y, x in enumerate(edge):
        steps = [(LUMA[y, x + d : x + d + 2].mean() - LUMA[y, x + d - 2 : x + d].mean()) * side for d in range(-5, 6)]
        edge[y] = x - 5 + int(np.argmax(steps))
    return np.array([np.median(edge[max(0, y - 2) : y + 3]) for y in range(len(edge))])


def front():
    """The near walls: animals swim behind them."""
    left, right = wall_edge(LEFT_WALL, 1), wall_edge(RIGHT_WALL, -1)
    rows = len(left)
    mask = np.zeros((H, W), bool)
    mask[:rows] = (X[:rows] < left[:, None]) | (X[:rows] >= right[:, None])
    return layer(cut(mask))


def clam_closed():
    return crop(cut(clam_mask()), CLAM)


def clam_open():
    """The upper shell stands up and shows its inside; the lower one is the picture itself."""
    rim = np.array([[46, 40, 38], [122, 98, 80], [196, 178, 148], [232, 226, 204]])
    inside = np.array([[112, 84, 88], [156, 122, 116], [198, 166, 150], [226, 202, 182]])
    dx, dy = (X - 199) / 12, (194 - Y) / 17
    angle = np.arctan2(dy, dx)
    ribs = np.cos(angle * 14)
    reach = np.hypot(dx, dy) - 0.035 * ribs
    shell = (reach < 1) & (Y <= 195)
    out = PICTURE.copy()
    out[shell] = rim[0]
    out[shell & (reach < 0.93)] = rim[2]
    out[shell & (reach < 0.93) & (ribs > 0)] = rim[3]
    hollow = shell & (reach < 0.82)
    shade = np.clip(reach * 3.4 + 0.9 * (ribs > 0) - 0.4 * dx + 0.1, 0, 3).astype(int)
    out[hollow] = inside[shade][hollow]
    out[shell & (reach >= 0.75) & (reach < 0.82)] = rim[1]
    lower = lower_shell()
    out[lower] = PICTURE[lower]
    return crop(cut(shell | lower, out), CLAM)


def lantern_mask():
    return polygon(
        (286, 177), (288, 178), (289, 182), (289, 187), (291, 190), (291, 193), (290, 195), (288, 197), (285, 199),
        (282, 200), (281, 199), (281, 195), (279, 192), (277, 189), (276, 184), (280, 183), (281, 181), (284, 178),
    )  # fmt: skip


def lantern_unlit():
    """Lies exactly over the same shell of the background."""
    return crop(cut(lantern_mask()), LANTERN)


def lantern_lit():
    """Light fills the mouth of the shell and shines through its wall."""
    mask = lantern_mask()
    out = PICTURE.astype(float)
    out[mask] = np.clip(out[mask] * (1.22, 1.08, 0.86) + (34, 18, 0), 0, 255)
    mouth = polygon((285, 189), (288, 187), (289, 188), (290, 191), (288, 194), (285, 196), (283, 197), (283, 191))
    light = np.array([[255, 246, 190], [255, 214, 112], [246, 160, 62]])
    far = np.hypot(X - 286.5, (Y - 191.5) * 0.8)
    out[mouth] = light[np.clip(far / 1.8, 0, 2).astype(int)][mouth]
    return crop(cut(mask, out.astype(np.uint8)), LANTERN)


FOLDERS = {
    "locations/rock_cleft/background": {"cleft": background, "front": front},
    "locations/rock_cleft/clam": {"clam_closed": clam_closed, "clam_open": clam_open},
    "locations/rock_cleft/lantern": {"lantern_unlit": lantern_unlit, "lantern_lit": lantern_lit},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
