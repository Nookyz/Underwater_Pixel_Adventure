"""Cuts the reef background and its live objects out of the user's picture.

python tools/locations/reef_reference.py [part ...]

`reference/coral_reef.png` is that picture reduced to one pixel per art pixel;
`coral_reef_animals.png` is its twin with animals, which are what differs.
Coordinates are pixels of the picture; the view starts at 16, 8.
The results are meant to be touched up by hand: rebuilding overwrites such edits.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from animation import Armed, arm_masks
from canvas import Canvas, ramp, save_parts
from reef_roots import rooted

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "coral_reef.png").convert("RGB"))
WITH_ANIMALS = np.array(Image.open(REFERENCE / "coral_reef_animals.png").convert("RGB"))
H, W = PICTURE.shape[:2]
R, G, B = (PICTURE[..., i].astype(int) for i in range(3))
LUMA = (R * 3 + G * 6 + B) / 10
Y, X = np.mgrid[:H, :W]
FULL = np.array(Image.fromarray(PICTURE).resize((W * 4, H * 4), Image.BICUBIC)).astype(float)  # for `animation.py`

CLAM = 377, 303, 60, 66  # left, top, width, height; leaves room for the raised shell
CORAL = 150, 327, 54, 34
CHEST = 430, 292, 74, 64
AMPHORA = 240, 330, 64, 40
SHELLS = {
    "shell_fan": ((364, 315), (367, 312), (369, 311), (377, 311), (380, 313), (381, 315), (381, 319), (380, 322), (379, 324), (373, 324), (371, 322), (366, 320), (364, 319)),
    "shell_ribbed": ((221, 337), (226, 337), (229, 338), (232, 341), (233, 342), (233, 346), (230, 347), (223, 347), (219, 345), (218, 343), (220, 340), (220, 338)),
}  # fmt: skip
AMPHORA_RIGHT = 474, 338, 40, 30
PLANTS = {  # outlines of the plants that sway
    "kelp_front": ((503, 330), (512, 311), (518, 304), (524, 295), (528, 296), (534, 312), (532, 328), (530, 343), (526, 353), (518, 353), (512, 338), (504, 338)),
    "kelp_cliff": ((162, 172), (170, 164), (184, 161), (185, 208), (172, 217), (162, 212)),
    "kelp_left": ((131, 218), (142, 212), (149, 201), (153, 210), (163, 216), (163, 238), (146, 254), (136, 254)),
    "kelp_far": ((267, 219), (274, 213), (287, 215), (287, 256), (276, 266), (264, 258)),
    "kelp_ship": ((531, 214), (547, 216), (553, 236), (552, 256), (541, 263), (532, 256)),
}  # fmt: skip


def coral_colors(r, g, b):
    return (r > g + 8) & (r > b - 4) & (r > 62)


# fmt: off
CORALS = {
    "coral_peach": Armed(
        box=(22, 290, 68, 44),
        body=((45, 329), (46.5, 324), (47, 320), (50, 316.5), (55, 313.5), (61, 313), (65, 315.5), (67, 320), (66, 324), (69, 328.5), (66, 329.5), (50, 329.5)),
        crown=(57, 317, 4.0),
        arms=(
            ((47.5, 320.5), (35, 315.5), (27, 311.5)),
            ((49, 319), (41, 312), (35, 308.4), (31, 306)),
            ((50.5, 317), (44, 310.5), (38.3, 303.8)),
            ((52.5, 316.5), (47.5, 308), (41.8, 299.8)),
            ((54, 314.7), (51.5, 307), (48.3, 299)),
            ((55.8, 314), (54, 305.5), (52, 296.8)),
            ((57.5, 314), (56.6, 305.5), (56.2, 297.3)),
            ((59.6, 314), (60.4, 306), (60.5, 297.8)),
            ((61.6, 314), (64.2, 306), (66.5, 296.5)),
            ((63.3, 314.5), (68, 308), (71.3, 299.7)),
            ((64, 316), (70, 309.5), (75.3, 304.6)),
            ((65, 319.7), (73.3, 313.8), (83.5, 309.8)),
        ),
        colors=coral_colors,
        reach=2.3,
    ),
    "coral_salmon": Armed(
        box=(180, 250, 52, 36),
        body=((198.2, 282), (198, 276), (199, 272), (203, 269.5), (209, 269.5), (213, 272.5), (214, 277), (213.8, 282)),
        crown=(206, 272.5, 3.5),
        arms=(
            ((198, 274.7), (191.3, 271.3), (184.8, 268)),
            ((198.8, 273), (193, 267), (187, 261.7)),
            ((199.7, 271.3), (195.5, 265.5), (191, 259.7)),
            ((201, 270.5), (197.6, 263.8), (194.5, 258.6)),
            ((202, 269.7), (201, 263), (199.5, 257.3)),
            ((204.2, 269.7), (204.2, 263), (204.3, 256.2)),
            ((207.2, 269.7), (208, 263), (208.5, 256.8)),
            ((208.8, 269.7), (211.3, 263.8), (213, 257.2)),
            ((210.5, 271.3), (215.5, 264.7), (219.8, 257.6)),
            ((213, 273.8), (219.7, 268.8), (227.4, 265.3)),
        ),
        colors=coral_colors,
        reach=2.1,
    ),
}
# fmt: on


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


def armed_place(own, picture):
    """Everything an anemone or a soft coral covers in the picture, with its dark edge."""
    still, arms = arm_masks(own, picture)
    x, y, w, h = own.box
    place = np.zeros((len(picture) // 4, picture.shape[1] // 4), bool)
    place[y : y + h, x : x + w] = np.logical_or.reduce([still, *arms]).reshape(h, 4, w, 4).any(axis=(1, 3))
    return grow(place)


def calm(picture, hole, source):
    """Fills a hole evenly from its edges, with the colors of `source` that are around it."""
    near = grow(grow(grow(hole))) & ~hole & source
    rows, columns = np.nonzero(hole | near)
    part = np.s_[max(0, rows.min() - 1) : rows.max() + 2, max(0, columns.min() - 1) : columns.max() + 2]
    whole = picture.copy()
    picture, hole, near = picture[part], hole[part], near[part]  # the rest stays as it is
    out = picture.astype(float)
    out[hole] = out[near].mean(axis=0)
    weight = (hole | near).astype(float)
    for _ in range(400):
        total, count = np.zeros(out.shape), np.zeros(hole.shape)
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            total += np.roll(out * weight[..., None], shift, axis)
            count += np.roll(weight, shift, axis)
        out[hole] = (total / np.maximum(count, 1)[..., None])[hole]
    colors = picture[near].astype(float)  # no new shades
    out[hole] = colors[np.abs(out[hole][:, None] - colors[None]).sum(axis=2).argmin(axis=1)]
    whole[part] = out
    return whole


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


@lru_cache  # the front layer is cut from it too
def background():
    """The whole picture without the clam and the painted bubbles, which are live here."""
    upper, lower = clam_masks()
    bubbles = np.zeros((H, W), bool)
    for x, y, r in ((413, 323, 5), (419.5, 318.5, 3), (420, 334, 2.5), (423, 337, 3.5), (425.5, 330.5, 2), (428, 341, 2)):
        bubbles |= np.hypot(X - x, Y - y) < r
    healed = heal(heal(PICTURE, bubbles), grow(upper | lower))
    healed = heal(healed, grow(chest_masks()[0]) & ~chest_masks()[1])
    for points in SHELLS.values():
        healed = heal(healed, polygon(*points))
    for name in PLANTS:
        healed = heal(healed, grow(plant_mask(name)))
    for own in CORALS.values():
        healed = calm(healed, armed_place(own, FULL), (R < G + 8) & (LUMA < 90))
    return Image.fromarray(rooted(healed, PICTURE))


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


def chest_masks():
    """The lid and the box under it."""
    whole = polygon(
        (436, 326), (438, 320), (441, 316), (446, 312), (452, 312), (456, 313), (462, 315), (469, 317), (477, 319),
        (482, 319), (486, 321), (489, 325), (490, 330), (490, 343), (486, 347), (482, 349), (475, 352), (470, 353),
        (463, 353), (456, 352), (449, 349), (441, 348), (435, 346), (435, 341), (437, 338),
    )  # fmt: skip
    seam = np.where(X < 471, 328 + (X - 436) * 0.2, 335 - (X - 471) * 0.25)
    return whole & (Y < seam), whole & (Y >= seam)


def amphora_mask():
    return polygon(
        (268, 345), (271, 345), (273, 348), (276, 345), (280, 345), (283, 350), (289, 354), (293, 360), (297, 365),
        (290, 367), (275, 367), (271, 366), (267, 363), (264, 361), (263, 357), (263, 352),
    )  # fmt: skip


def amphora():
    """Lies exactly over the same amphora of the background."""
    return crop(Image.fromarray(cut(amphora_mask())), AMPHORA)


def amphora_right():
    """The one half hidden by the rock, also over its place in the background."""
    mask = polygon(
        (476, 363), (478, 359), (481, 354), (485, 350), (489, 346), (490, 344), (493, 341), (496, 341), (499, 344),
        (501, 344), (502, 340), (505, 340), (509, 344), (511, 347), (511, 350), (509, 351), (510, 353), (510, 356),
        (508, 357), (505, 357), (504, 359), (500, 360), (496, 361), (491, 362), (487, 364), (484, 365), (478, 364),
    )  # fmt: skip
    return crop(Image.fromarray(cut(mask)), AMPHORA_RIGHT)


def shell(name):
    mask = polygon(*SHELLS[name])
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    box = columns[0], rows[0], np.ptp(columns) + 1, np.ptp(rows) + 1
    print(f"{name}: put its top left corner at {(box[0] - 16) * 3}, {(box[1] - 8) * 3}")
    return crop(Image.fromarray(cut(mask)), box)


def urchin(width, on_ground=False):
    """Dark ball of needles in the picture's colors, redrawn on our pixel grid."""
    c = Canvas(width, width - 2)
    x, y, r = width / 2, width / 2 - 0.5, width / 2 - 1.5
    needles = ramp("#1a1236", "#37245e", "#5c3f92", "#8d68c4", "#c8a4ea")
    skin = ramp("#150e2c", "#2a1b4c", "#4a3178", "#7a56ac")
    if not on_ground:  # icons are small and lie in a dark bubble
        needles, skin = needles[2:], ramp("#4a3178", "#7a56ac", "#a582d6", "#d9b8f2")
    for ring, count in ((1.0, 17), (0.72, 11)):
        c.new()
        for i in range(count):
            a = math.tau * (i + (0.5 if ring < 1 else 0)) / count - math.pi / 2
            length = r * ring * (0.88 + 0.12 * math.cos(i * 2.4))
            end = x + math.cos(a) * length, y + math.sin(a) * length * 0.86
            c.limb((x, y), end, 0.9, 0.45, 6 - ring * 6, needles, tex=lambda k: 0.30 * k - 0.05)
    c.new()
    c.ball(x, y, 8, r * 0.42, r * 0.38, skin)
    c.dot(x - r * 0.10, y - r * 0.12, max(0.7, r * 0.07), "#d9b8f2")
    image = c.image()
    if on_ground:  # soft shade where it sits
        a = np.array(image)
        yy, xx = np.mgrid[: a.shape[0], : a.shape[1]]
        under = ((xx - x) / (r * 0.68)) ** 2 + ((yy - y - r * 0.52) / (r * 0.30)) ** 2 < 1
        a[under & (a[..., 3] == 0)] = 14, 34, 62, 90
        image = Image.fromarray(a)
    return image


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
    turn = frame / 18 * 2 * np.pi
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
        f"{n}_{i}": lambda i=i, a=a: pale_jellyfish(i, *a) for n, a in JELLYFISH.items() for i in range(18)
    },
    f"{REEF}/background": {"reef": background, "front": front, "wall": wall},
    f"{REEF}/amphora": {
        "amphora": amphora,
        "amphora_right": amphora_right,
    },
    f"{REEF}/shells": {name: lambda name=name: shell(name) for name in SHELLS},
    f"{REEF}/urchin": {"urchin_near": lambda: urchin(31, True), "urchin_far": lambda: urchin(23, True)},
    "items": {"sea_urchin": lambda: urchin(19), "sea_urchin_small": lambda: urchin(13)},
    f"{REEF}/shy_fish": {"brain_coral": brain_coral},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
