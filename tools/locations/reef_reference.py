"""Cuts the reef background and its live objects out of the user's picture.

python tools/locations/reef_reference.py [part ...]

`reference/coral_reef.png` is that picture reduced to one pixel per art pixel.
Coordinates are pixels of the picture; the view starts at 16, 8.
The results are meant to be touched up by hand: rebuilding overwrites such edits.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from canvas import save_parts

PICTURE = np.array(Image.open(Path(__file__).parent / "reference/coral_reef.png").convert("RGB"))
H, W = PICTURE.shape[:2]
R, G, B = (PICTURE[..., i].astype(int) for i in range(3))
LUMA = (R * 3 + G * 6 + B) / 10
Y, X = np.mgrid[:H, :W]

CLAM = 377, 303, 60, 66  # left, top, width, height; leaves room for the raised shell
CORAL = 150, 327, 54, 34



def polygon(*points):
    image = Image.new("1", (W, H))
    ImageDraw.Draw(image).polygon(points, fill=1)
    return np.array(image)


def grow(mask):
    out = mask.copy()
    out[1:] |= mask[:-1]
    out[:-1] |= mask[1:]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def flood(start, allowed):
    """The part of `allowed` connected to `start`."""
    reached = start & allowed
    while True:
        bigger = grow(reached) & allowed
        if (bigger == reached).all():
            return reached
        reached = bigger


def solid(mask):
    """Fills the holes."""
    border = np.zeros_like(mask)
    border[[0, -1]] = border[:, [0, -1]] = True
    return ~flood(border, ~mask)


def with_outline(mask, limit):
    """Adds the dark line around a shape."""
    return mask | (grow(mask) & (LUMA < limit))


def cut(mask, picture=PICTURE):
    return np.dstack([picture, mask * np.uint8(255)])


def heal(picture, mask):
    """Replaces a spot with a smooth continuation of what surrounds it."""
    out = picture.astype(float)
    out[mask] = picture[grow(mask) & ~mask].mean(axis=0)
    for _ in range(300):
        around = (np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 4
        out[mask] = around[mask]
    return out.astype(np.uint8)


def clam_masks():
    """The blue upper shell and the pink lower one."""
    whole = polygon(
        (385, 350), (388, 344), (393, 340), (397, 339), (401, 336), (406, 335), (411, 338), (414, 337), (419, 339),
        (424, 342), (427, 346), (430, 350), (429, 354), (421, 360), (416, 363), (407, 365), (397, 363), (390, 358),
        (385, 354),
    )  # fmt: skip
    top = whole & (Y < 345)
    upper = flood(top, top | (whole & (B > R + 14)))
    return upper, whole & ~upper


def background():
    """The whole picture without the clam and the painted bubbles, which are live here."""
    upper, lower = clam_masks()
    bubbles = np.zeros((H, W), bool)
    for x, y, r in ((413, 323, 5), (419.5, 318.5, 3), (420, 334, 2.5), (423, 337, 3.5), (425.5, 330.5, 2), (428, 341, 2)):
        bubbles |= np.hypot(X - x, Y - y) < r
    healed = heal(heal(PICTURE, bubbles), grow(upper | lower))
    return Image.fromarray(healed)


def front():
    """Everything nearer than the open water: animals swim behind it."""
    limit = polygon((330, 0), (640, 0), (640, 200), (600, 200), (560, 215), (545, 262), (300, 262), (255, 240), (262, 170), (280, 120), (270, 60), (320, 50))  # fmt: skip
    start = np.zeros((H, W), bool)
    start[[60, 110, 140], [440, 340, 560]] = True
    water = flood(start, limit & (B > R + 45) & (LUMA > 62) & (B > G - 6))
    # the misty wall on the left counts as open water, up to the dark cliff
    light = np.array(Image.fromarray(LUMA.astype(np.uint8)).resize((W // 8, H // 8), Image.BOX).resize((W, H), Image.BILINEAR))
    water |= polygon((185, 40), (335, 40), (300, 200), (258, 200), (256, 238), (215, 212), (185, 165)) & (light > 62)
    # loose specks are not worth hiding behind
    anchors = np.zeros((H, W), bool)
    anchors[:, [0, -1]] = anchors[-1] = anchors[240, 440] = True
    return Image.fromarray(cut(flood(anchors, ~water) & (Y < 300)))


def crop(image, box):
    x, y, w, h = box
    return image.crop((x, y, x + w, y + h))


def brain_coral():
    """Lies exactly over the same coral of the background and hides the fish."""
    dome = (((X - 176.5) / 24) ** 2 + ((Y - 358) / 28) ** 2 < 1) & (Y < 357)
    body = solid(dome & (R > G + 8))
    return crop(Image.fromarray(cut(body | (grow(body) & (LUMA < 60)))), CORAL)


def clam_closed():
    upper, lower = clam_masks()
    return crop(Image.fromarray(cut(upper | lower)), CLAM)


def clam_open():
    """The upper shell tilts back: it looks taller and shows its pink inside."""
    upper, lower = clam_masks()
    pink = np.array([[66, 30, 66], [112, 56, 96], [160, 90, 122], [204, 134, 150], [238, 186, 184]])
    blue = np.array([[28, 78, 104], [62, 142, 172], [108, 206, 214], [178, 244, 236]])
    hinge, stretch = 356, 1.7
    shell = np.zeros((H, W), bool)
    ribs = np.zeros((H, W))
    for x in np.flatnonzero((upper | lower).any(axis=0)):
        top = np.argmax((upper | lower)[:, x])
        lip = np.argmax(lower[:, x]) if lower[:, x].any() else hinge
        raised = int(round(hinge - (hinge - top) * stretch))
        shell[raised : lip + 1, x] = True
        ribs[:, x] = LUMA[top + 2 : hinge - 3, x].mean() if top + 2 < hinge - 3 else 100
    ribs = (ribs - ribs[shell].min()) / np.ptp(ribs[shell])
    whole = shell | lower
    rims = [whole]
    for _ in range(4):
        rims.append(rims[-1] & ~grow(~rims[-1]))
    out = np.zeros((H, W, 3), np.uint8)
    out[shell] = blue[np.clip(1 + ribs * 2.4, 0, 3).astype(int)][shell]
    inside = shell & rims[4]
    shade = 0.8 + ribs * 2.2 + np.clip((348 - Y) / 14, -1.2, 1)
    out[inside] = pink[np.clip(shade, 0, 4).astype(int)][inside]
    out[shell & rims[3] & ~rims[4]] = pink[0]
    out[shell & ~rims[1]] = blue[0]
    out[lower] = PICTURE[lower]
    return crop(Image.fromarray(cut(whole, out)), CLAM)


REEF = "locations/coral_reef"
FOLDERS = {
    f"{REEF}/background": {"reef": background, "front": front},
    f"{REEF}/clam": {"clam_closed": clam_closed, "clam_open": clam_open},
    f"{REEF}/shy_fish": {"brain_coral": brain_coral},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
