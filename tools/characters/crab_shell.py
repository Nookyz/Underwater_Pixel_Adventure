"""The new home of the hermit crab: a turban shell, built as a real spiral.

A tube winds around an axis and grows by the same share with every turn. It is made of balls that are drawn with
their depth, so every place knows its slope for the light and its place on the tube for the pattern.
`shell(size)` returns the colors, the mask and what lies in front of the crab when it sits inside.
"""

import math
from functools import lru_cache

import numpy as np

TURNS, STEPS, GROWTH = 4.6, 150, 1.62  # whorls, balls in a whorl, how much larger every whorl is
START = math.pi  # where the tube ends: at the lower right
MOUTH = (0.97, 0.52)  # the middle of the opening, in shares of the size
LIGHT = np.array((-0.45, -0.72, 0.53))
# from shade to light
MINT = np.array(((14, 58, 92), (18, 98, 124), (34, 146, 156), (82, 196, 186), (160, 236, 212), (232, 255, 240)), float)
IVORY = np.array(((112, 74, 112), (172, 120, 140), (226, 178, 170), (250, 220, 190), (255, 242, 218), (255, 255, 248)), float)
GOLD = np.array(((104, 52, 30), (166, 92, 32), (218, 146, 42), (246, 190, 74), (255, 228, 134), (255, 250, 214)), float)
INSIDE = np.array(((58, 22, 70), (96, 40, 100), (150, 74, 132), (206, 122, 158), (244, 172, 184), (255, 214, 208)), float)
INK = np.array((20, 26, 58), float)


def unit(v):
    return np.array(v, float) / np.linalg.norm(v)


AXIS = unit((-0.80, -0.50, 0.34))  # toward the tip
SIDE = unit(np.cross(AXIS, (0, 0, 1)))
FRONT = np.cross(SIDE, AXIS)


@lru_cache(maxsize=None)
def shell(size):
    """`size`: about the pixels of the shell from side to side."""
    w, h = round(size * 1.36), round(size * 1.30)
    tip = np.array((size * 0.10, size * 0.13, 0.0))
    depth = np.full((h, w), -1e9)
    normal, theta, around = np.zeros((h, w, 3)), np.zeros((h, w)), np.zeros((h, w))
    knob = np.zeros((h, w), bool)

    def ball(center, r, turn, is_knob):
        x0, x1 = max(int(center[0] - r), 0), min(int(center[0] + r) + 2, w)
        y0, y1 = max(int(center[1] - r), 0), min(int(center[1] + r) + 2, h)
        if x0 >= x1 or y0 >= y1:
            return
        Y, X = np.mgrid[y0:y1, x0:x1]
        dx, dy = X - center[0], Y - center[1]
        high = r * r - dx * dx - dy * dy
        z = center[2] + np.sqrt(np.maximum(high, 0))
        seen = (high > 0) & (z > depth[y0:y1, x0:x1])
        n = np.dstack([dx, dy, z - center[2]])[seen] / r
        depth[y0:y1, x0:x1][seen] = z[seen]
        normal[y0:y1, x0:x1][seen] = n
        theta[y0:y1, x0:x1][seen] = turn
        around[y0:y1, x0:x1][seen] = n @ AXIS
        knob[y0:y1, x0:x1][seen] = is_knob

    for i in range(round(-TURNS * STEPS), 1):
        turn = i / STEPS
        s = GROWTH**turn * size
        angle = turn * math.tau + START
        out = math.cos(angle) * SIDE + math.sin(angle) * FRONT
        center = tip - AXIS * s * 0.80 + out * s * 0.24
        rib = 1 + 0.028 * math.cos(turn * math.tau * 9)
        ball(center, s * 0.325 * rib, turn, False)
        if i % (STEPS // 9) == 0 and turn < -0.12:
            ball(center + (out * 0.80 + AXIS * 0.62) * s * 0.315, s * 0.062, turn, True)

    mask = depth > -1e8
    lit = normal @ LIGHT
    shine = np.clip(normal @ unit(LIGHT + (0, 0, 1)), 0, 1) ** 26
    value = np.clip(0.36 + 0.50 * lit + 0.55 * shine, 0, 0.999)
    # the seam between two whorls lies in the shade
    level = np.clip((np.floor(value * 12) + 0.5) / 12 * 5, 0, 4.99)
    low = level.astype(int)

    def shade(ramp):
        return ramp[low] + (ramp[np.minimum(low + 1, 5)] - ramp[low]) * (level - low)[..., None]

    colors = shade(MINT)
    wavy = around + 0.05 * np.sin(theta * math.tau * 9)
    band = (wavy > 0.16) & (wavy < 0.52)
    colors = np.where(band[..., None], shade(IVORY), colors)
    line = (np.abs(wavy - 0.16) < 0.045) | (np.abs(wavy - 0.52) < 0.045) | (np.abs(wavy + 0.42) < 0.05)
    colors = np.where((line | knob)[..., None], shade(GOLD), colors)

    # dark lines where one whorl lies over another
    step = np.zeros((h, w), bool)
    for shift, axis in ((2, 0), (-2, 0), (2, 1), (-2, 1)):
        step |= np.roll(depth, shift, axis) - depth > size * 0.035
    colors[step & mask & ~knob] = INK

    # the opening with its golden lip, tilted like the whorls
    Y, X = np.mgrid[:h, :w]
    a = math.radians(24)
    dx, dy = (X - MOUTH[0] * size) / size, (Y - MOUTH[1] * size) / size
    u, v = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
    lip = np.hypot(u / 0.19, v / 0.36)
    mask |= lip < 1.10
    colors[lip < 1.10] = INK
    ring = lip < 1.03
    tone = np.clip(2.9 - 1.5 * v / 0.36 - 0.9 * u / 0.19, 0, 4.99)
    colors = np.where(ring[..., None], GOLD[tone.astype(int)], colors)
    colors[(np.abs(lip - 0.86) < 0.035)] = INK * 1
    deep = np.clip(1.2 + 3.2 * lip + 1.2 * u / 0.19, 0, 5).astype(int)
    colors = np.where((lip < 0.84)[..., None], INSIDE[deep], colors)
    return colors, mask, mask & (lip > 0.84) & (u < 0.05)

