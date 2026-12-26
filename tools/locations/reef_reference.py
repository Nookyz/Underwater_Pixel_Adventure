"""Cuts the reef background and its live objects out of the user's picture.

python tools/locations/reef_reference.py [part ...]

`reference/coral_reef.png` is that picture reduced to one pixel per art pixel;
`coral_reef_animals.png` is its twin with animals, which are what differs.
Coordinates are pixels of the picture; the view starts at 16, 8.
The results are meant to be touched up by hand: rebuilding overwrites such edits.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from canvas import save_parts

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "coral_reef.png").convert("RGB"))
WITH_ANIMALS = np.array(Image.open(REFERENCE / "coral_reef_animals.png").convert("RGB"))
H, W = PICTURE.shape[:2]
R, G, B = (PICTURE[..., i].astype(int) for i in range(3))
LUMA = (R * 3 + G * 6 + B) / 10
Y, X = np.mgrid[:H, :W]

CLAM = 377, 303, 60, 66  # left, top, width, height; leaves room for the raised shell
CORAL = 150, 327, 54, 34
PLANTS = {  # outlines of the plants that sway
    "kelp_front": ((503, 330), (512, 311), (518, 304), (524, 295), (528, 296), (534, 312), (532, 328), (530, 343), (526, 353), (518, 353), (512, 338), (504, 338)),
    "kelp_cliff": ((162, 172), (170, 164), (184, 161), (185, 208), (172, 217), (162, 212)),
    "kelp_left": ((131, 218), (142, 212), (149, 201), (153, 210), (163, 216), (163, 238), (146, 254), (136, 254)),
    "kelp_far": ((267, 219), (274, 213), (287, 215), (287, 256), (276, 266), (264, 258)),
    "kelp_ship": ((531, 214), (547, 216), (553, 236), (552, 256), (541, 263), (532, 256)),
}  # fmt: skip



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
    for name in PLANTS:
        healed = heal(healed, grow(plant_mask(name)))
    return Image.fromarray(healed)


def plant_mask(name):
    return polygon(*PLANTS[name]) & (G > B - 4) & (G > R + 14) & (B < 112)


def plant(name):
    """The sprite's bottom edge is where the plant is rooted; the margin is room to sway."""
    mask = plant_mask(name)
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    box = columns[0] - 6, rows[0], np.ptp(columns) + 13, np.ptp(rows) + 1
    print(f"{name}: put its top left corner at {(box[0] - 16) * 3}, {(box[1] - 8) * 3}")
    return crop(Image.fromarray(cut(mask)), box)


def wall():
    """The misty rock on the left. Only the whale swims behind it."""
    edge = polygon((185, 60), (265, 60), (266, 90), (262, 95), (272, 102), (280, 118), (280, 130), (272, 138), (260, 143), (257, 152), (258, 160), (270, 163), (273, 170), (283, 177), (296, 188), (306, 196), (306, 200), (185, 200))  # fmt: skip
    return Image.fromarray(cut(edge))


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
    anchors |= polygon((385, 185), (425, 122), (435, 122), (500, 190), (560, 160), (560, 235), (385, 235))  # rigging
    return Image.fromarray(cut(flood(anchors, ~water) & (Y < 300), np.array(background())))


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


def animal(box, faces_left=False, threshold=26, connected=True):
    """What the twin picture has in the box and the empty one does not. Turned to face right."""
    x, y, w, h = box
    a, b = (p[y : y + h, x : x + w].astype(int) for p in (WITH_ANIMALS, PICTURE))
    changed = np.abs(a - b).max(axis=2) > threshold
    start = np.zeros_like(changed)
    start[h // 2 - 2 : h // 2 + 2, w // 2 - 2 : w // 2 + 2] = True
    if connected:
        changed = flood(start, changed)
    image = np.dstack([a.astype(np.uint8), changed * np.uint8(255)])
    return image[:, ::-1] if faces_left else image


def fish(squeeze, box, faces_left=False, threshold=26):
    """The tail swings toward or away from the viewer, so it looks shorter by `squeeze` pixels."""
    image = animal(box, faces_left, threshold)
    first = np.flatnonzero(image[..., 3].any(axis=0))[0]
    out = image.copy()
    if squeeze:
        joint = first + max(3, image.shape[1] // 4)
        out[:, first + squeeze : joint] = image[:, first : joint - squeeze]
        out[:, first : first + squeeze] = 0
    return Image.fromarray(out)


def pale_jellyfish(frame, box, bell):
    """The bell tightens while a wave runs down the tentacles. `bell` is its height."""
    image = animal(box, threshold=18, connected=False)
    h, w = image.shape[:2]
    turn = frame / 6 * 2 * np.pi
    middle = np.flatnonzero(image[:bell, :, 3].any(axis=0)).mean() + 5
    source = np.pad(image, ((0, 0), (5, 5), (0, 0)))
    out = np.zeros((h + 2, w + 10, 4), np.uint8)
    tight = 0.5 - 0.5 * np.cos(turn)
    columns = np.arange(w + 10)
    for y in range(h):
        below = max(0, y - bell) / (h - bell)
        width = 1 - 0.14 * tight * min(1, y / bell) * (1 - below)
        sway = np.round(2.2 * below * np.sin(turn - y * 0.30))
        at = np.clip(np.round((columns - middle - sway) / width + middle), 0, w + 9).astype(int)
        row = y + int(round(2 * (1 - tight))) if y < bell else y + int(round(2 * (1 - tight) * (1 - below)))
        out[row] = np.where(source[y, at, 3:] > 0, source[y, at], out[row])
    return Image.fromarray(out)


FISH = {
    "banner": ((533, 139, 17, 17), True),
    "orange": ((217, 183, 15, 10), False),
    "silver": ((232, 150, 17, 11), False),
    "violet": ((512, 159, 14, 9), True),
    "pink": ((502, 156, 11, 7), True),
    "gold": ((475, 162, 9, 7), True),
    "shadow": ((577, 133, 16, 9), True, 12),
}
JELLYFISH = {"pale_large": ((549, 87, 31, 39), 14), "pale_small": ((293, 142, 22, 31), 10)}

REEF = "locations/coral_reef"
FOLDERS = {
    f"{REEF}/plants": {name: lambda name=name: plant(name) for name in PLANTS},
    "creatures/fish": {f"{n}_{i}": lambda i=i, a=a: fish(i, *a) for n, a in FISH.items() for i in range(3)},
    "creatures/jellyfish": {
        f"{n}_{i}": lambda i=i, a=a: pale_jellyfish(i, *a) for n, a in JELLYFISH.items() for i in range(6)
    },
    f"{REEF}/background": {"reef": background, "front": front, "wall": wall},
    f"{REEF}/clam": {"clam_closed": clam_closed, "clam_open": clam_open},
    f"{REEF}/shy_fish": {"brain_coral": brain_coral},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
