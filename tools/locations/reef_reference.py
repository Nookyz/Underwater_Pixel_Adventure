"""Cuts the reef background and its live objects out of the user's picture.

python tools/locations/reef_reference.py [part ...]

`reference/coral_reef.png` is that picture reduced to one pixel per art pixel;
`coral_reef_animals.png` is its twin with animals, which are what differs.
Coordinates are pixels of the picture; the view starts at 16, 8.
The results are meant to be touched up by hand: rebuilding overwrites such edits.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from canvas import Canvas, ramp, save_parts

REFERENCE = Path(__file__).parent / "reference"
PICTURE = np.array(Image.open(REFERENCE / "coral_reef.png").convert("RGB"))
WITH_ANIMALS = np.array(Image.open(REFERENCE / "coral_reef_animals.png").convert("RGB"))
H, W = PICTURE.shape[:2]
R, G, B = (PICTURE[..., i].astype(int) for i in range(3))
LUMA = (R * 3 + G * 6 + B) / 10
Y, X = np.mgrid[:H, :W]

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
    healed = heal(healed, grow(chest_masks()[0]) & ~chest_masks()[1])
    for points in SHELLS.values():
        healed = heal(healed, polygon(*points))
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


def chest_masks():
    """The lid and the box under it."""
    whole = polygon(
        (436, 326), (438, 320), (441, 316), (446, 312), (452, 312), (456, 313), (462, 315), (469, 317), (477, 319),
        (482, 319), (486, 321), (489, 325), (490, 330), (490, 343), (486, 347), (482, 349), (475, 352), (470, 353),
        (463, 353), (456, 352), (449, 349), (441, 348), (435, 346), (435, 341), (437, 338),
    )  # fmt: skip
    seam = np.where(X < 471, 328 + (X - 436) * 0.2, 335 - (X - 471) * 0.25)
    return whole & (Y < seam), whole & (Y >= seam)


def chest(angle):
    """The lid turned back by `angle` degrees around the far edge of the box; 0 is the picture itself."""
    lid, box = chest_masks()
    if angle == 0:
        return crop(Image.fromarray(cut(lid | box)), CHEST)
    left, right = np.array([455.0, 321.0]), np.array([489.0, 329.0])  # the far edge
    forward, up = np.array([-19.0, 6.0]), np.array([0.0, -23.0])
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    reach, bulge = forward * cos + up * sin, up * 0.42 * cos - forward * 0.42 * sin
    image = Image.fromarray(cut(box))
    draw = ImageDraw.Draw(image)
    ink, iron, light, wood = (24, 26, 42), (62, 80, 98), (128, 150, 158), ((44, 32, 38), (62, 44, 46), (84, 58, 52))

    def quad(points, fill, outline=None):
        draw.polygon([(round(x), round(y)) for x, y in points], fill=(*fill, 255), outline=(*(outline or fill), 255))

    def arc(end):
        return [end + reach * k + bulge * math.sin(math.pi * k) for k in np.linspace(0, 1, 9)]

    # the hollow of the box, then the outside of the lid and its inside in front of it
    quad([left, right, right + forward, left + forward], (22, 20, 34), ink)
    for a, b in zip(np.linspace(0, 1, 13), np.linspace(0, 1, 13)[1:]):
        near, far = left + (right - left) * a, left + (right - left) * b
        quad(arc(near) + arc(far)[::-1], wood[2])
    quad(arc(right), iron, ink)
    quad(arc(left), iron, ink)
    quad([left, right, right + reach, left + reach], iron, ink)
    along, inner = (right - left) / np.hypot(*(right - left)), reach / np.hypot(*reach)
    a, b, c, d = left + along * 3 + inner, right - along * 3 + inner, right + reach - along * 3 - inner * 3, left + reach + along * 3 - inner * 3
    planks = 4
    for i in range(planks):
        k, n = i / planks, (i + 1) / planks
        quad([a + (d - a) * k, b + (c - b) * k, b + (c - b) * n, a + (d - a) * n], wood[(i % 2) + (i == planks - 1)])
    draw.line([tuple(np.round(p)) for p in (left + reach + (1, 1), right + reach + (-1, 1))], fill=(*light, 255))
    # the box stays in front
    out = np.array(image)
    front_edge = box & (Y >= np.where(X < 471, 329 + (X - 436) * 0.2, 335 - (X - 471) * 0.25))
    out[front_edge] = cut(box)[front_edge]
    return crop(Image.fromarray(out), CHEST)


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


EEL = ramp("#0f2430", "#1b4644", "#2e7154", "#5aa35c", "#a3cf72", "#e4efa4")


def eel(out, blink=False):
    """Its head `out` pixels from the mouth of the amphora; what is inside is left out."""
    c = Canvas(AMPHORA[2], AMPHORA[3])

    def path(s):  # leaves along the neck, then bends toward the viewer's left
        bend = max(0.0, s - 4)
        return 28.5 - 0.70 * s - 0.035 * bend**2, 20.5 - 0.70 * s + 0.045 * bend**2

    c.new()
    points = [path(s) for s in np.arange(-8, out - 2, 1.0)]
    for i, (a, b) in enumerate(zip(points, points[1:])):
        c.limb(a, b, 2.9, 2.9, 0, EEL, tex=lambda _, i=i: -0.10 if i % 4 < 2 else 0.04)
    x, y = path(out - 2)
    tip = path(out + 3)
    c.limb((x, y), tip, 3.8, 2.5, 2, EEL)
    ink = "#101a28"
    if blink:
        c.limb((x - 2.2, y - 1.4), (x + 0.6, y - 1.4), 0.4, 0.4, 900, ramp(ink))
    else:
        c.dot(x - 0.6, y - 1.4, 1.7, "#fff6c8")
        c.dot(x - 1.1, y - 1.3, 0.9, ink, z=905)
    c.limb((tip[0] - 1.6, tip[1] + 1.0), (x + 0.6, y + 2.0), 0.4, 0.4, 900, ramp(ink))
    c.outline()
    image = np.array(c.image())
    ax, ay, w, h = AMPHORA
    image[amphora_mask()[ay : ay + h, ax : ax + w]] = 0
    # nothing may stick out behind the rim
    yy, xx = np.mgrid[:h, :w]
    image[(xx - 28.5) + (yy - 20.5) > 1] = 0
    return Image.fromarray(image)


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
    f"{REEF}/chest": {f"chest_{i}": lambda a=a: chest(a) for i, a in enumerate((0, 32, 68, 104))},
    f"{REEF}/amphora": {
        "amphora": amphora,
        "amphora_right": amphora_right,
        **{f"eel_{i}": lambda s=s: eel(s) for i, s in enumerate((-8, 0, 2, 4, 6, 8, 10))},
        "eel_blink": lambda: eel(10, True),
    },
    f"{REEF}/shells": {name: lambda name=name: shell(name) for name in SHELLS},
    f"{REEF}/urchin": {"urchin_near": lambda: urchin(31, True), "urchin_far": lambda: urchin(23, True)},
    "items": {"sea_urchin": lambda: urchin(19), "sea_urchin_small": lambda: urchin(13)},
    f"{REEF}/shy_fish": {"brain_coral": brain_coral},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
