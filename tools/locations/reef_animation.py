"""Draws what moves on the coral reef, in the detail of the picture.

python tools/locations/reef_animation.py [part ...]

Lids, shells and soft corals are cut out of the user's picture, see `reef_reference.py`; the animals are drawn.
Coordinates are pixels of the picture; the view starts at 16, 8. Rebuilding overwrites edits made by hand.
"""

import math
import sys
from functools import lru_cache

import numpy as np
from PIL import Image

from animation import INK, Paint, curl, ease, ellipse, eye, limb, melt, save_animations, sway_arms
from canvas import ramp, save_parts
from reef_reference import CHEST, CLAM, CORALS, FULL, LUMA, PICTURE, REEF, H, W, amphora_mask, chest_masks, clam_masks, flood

FPS = 12

RED = ramp("#5c1430", "#9c2434", "#d8432f", "#f56e3c", "#ffa35c", "#ffd796")
MORAY = ramp("#0e2a30", "#1b4a44", "#2f7652", "#5aa85a", "#a6d470", "#e8f4a8")
BELLY = ramp("#4a5a3c", "#8a9a58", "#c4cc84", "#eef0b8")
ORANGE = ramp("#6a2030", "#b04428", "#ee8426", "#ffb436", "#ffdc6c", "#fff4b8")
VIOLET = ramp("#2c1c60", "#4c34a0", "#7454d0", "#a488f0", "#d4c4ff")
TEAL_IRIS = (22, 92, 112), (72, 200, 206)
GOLD_IRIS = (130, 70, 20), (255, 206, 70)


# ---------------------------------------------------------------- starfish
STAR_BOX = 316, 331, 48, 48  # its middle is at 340, 355


@lru_cache
def starfish(breath=0.0, closed=1.0, look=0.0, look_up=0.0, waves=(0.0, 0.0), tilt=0.0, hop=0.0, smile=0.0, curls=0.0, happy=False):
    """`waves` lifts the right and the left arm; `curls` moves the tips of the others."""
    paint = Paint(STAR_BOX)
    X, Y = paint.X, paint.Y
    x, y = 340, 357 - hop
    paint.fill(ellipse(X, Y, x + 1, 366.5, 12.5 - hop * 0.5, 2.6) < 0, (44, 78, 96))
    body = ellipse(X, Y, x, y, 6.4 + breath * 0.3, 5.9 + breath * 0.3)
    lengths = []
    for i, angle in enumerate((90, 18, -54, -126, 162)):
        lift = waves[0] if i == 1 else waves[1] if i == 4 else 0.0
        side = 1 if i == 1 else -1
        a = angle + tilt + side * 42 * lift
        flat = 0.86 if i in (2, 3) else 0.94
        bend = 10 * curls * math.sin(i * 2.1 + curls * 3) + side * 34 * lift * (i in (1, 4))
        points, radii = curl(x, y, a, (13.2 + breath * 0.4) * (1 + 0.16 * abs(lift)), (0, 0, bend, bend * 3), 4.9, 1.7, steps=10)
        points = [(px, y + (py - y) * flat) for px, py in points]
        body = melt(body, limb(X, Y, points, radii), 2.2)
        lengths.append(points)
    bumps = np.zeros(X.shape)
    for points in lengths:  # a row of knobs along every arm and small ones beside it
        for k in range(3, 10):
            (ax, ay), (bx, by) = points[k - 1], points[k]
            bumps += 0.26 * (np.hypot(X - bx, Y - by) < 0.72)
            nx, ny = -(by - ay), bx - ax
            if k % 2 and k < 9:
                for side in (-1, 1):
                    bumps -= 0.12 * (np.hypot(X - bx - nx * 1.5 * side, Y - by - ny * 1.5 * side) < 0.55)
    paint.solid(body, RED, 4.2, bumps - 0.02, dark=(58, 16, 36))
    inside = body < -0.4
    for side in (-1, 1):  # cheeks
        paint.fill((ellipse(X, Y, x + side * 5.6 + look * 0.4, y + 1.6, 1.4, 0.9) < 0) & inside, RED[4] if smile < 0.5 else (255, 150, 150))
    for side in (-1, 1):
        ex, ey = x + side * 2.75 + look * 0.3, y - 1.5
        if closed > 0.85 and not happy:  # asleep
            lid = np.abs(np.hypot(X - ex, (Y - ey + 0.8) * 1.2) - 1.9) < 0.42
            paint.fill(lid & (Y > ey + 0.2) & inside, INK)
        else:
            eye(paint, ex, ey, 2.0, 2.5, look, look_up, 1.0 if happy else closed, TEAL_IRIS, RED[3], inside)
    if smile > 0.5:
        mouth = ellipse(X, Y, x + look * 0.4, y + 2.6, 2.2, 1.9)
        paint.fill((mouth < 0) & (Y > y + 2.3), (96, 20, 48))
        paint.fill((ellipse(X, Y, x + look * 0.4, y + 4.3, 1.3, 0.8) < 0) & (mouth < 0), (255, 140, 120))
    else:
        paint.fill((np.abs(np.hypot(X - x - look * 0.4, Y - y - 1.6) - 1.7) < 0.4) & (Y > y + 2.3), INK)
    return paint.frame()


def starfish_react():
    out = [starfish(closed=c, breath=b) for c, b in ((0.7, 0.5), (0.4, 0.8), (0.1, 0.4), (0, 0))]
    out += [starfish(closed=0, look=-0.8)] * 4 + [starfish(closed=0)] + [starfish(closed=0, look=0.8, look_up=-0.5)] * 3
    out += [starfish(closed=0, hop=h, smile=1, look_up=-0.4) for h in (-0.5, 2, 3.5, 3, 1, 0)]
    out += [starfish(closed=0, waves=(ease(t), 0), smile=1, look=0.4, look_up=-0.4) for t in (0.25, 0.5, 0.72)]
    for i in range(18):
        swing = math.sin(i * math.tau / 6)
        out.append(starfish(closed=0, waves=(0.72 + 0.34 * swing, 0), tilt=2.5 * swing, smile=1, look=0.4, look_up=-0.4))
    out += [starfish(closed=0, waves=(0.7 - t, t), smile=1) for t in (0.2, 0.4, 0.45)]
    for i in range(16):  # it dances: both arms up, from side to side
        swing = math.sin(i * math.tau / 8)
        out.append(starfish(waves=(0.45 + 0.35 * swing, 0.45 - 0.35 * swing), tilt=9 * swing, hop=round(2.5 * abs(swing), 2), smile=1, happy=True))
    out += [starfish(closed=0, waves=(t, t), smile=1) for t in (0.6, 0.25, 0)]
    out += [starfish(closed=0)] * 4 + [starfish(closed=c) for c in (0.3, 0.6, 0.3, 0.55, 0.8)]
    return out + [starfish()]


def starfish_idle():
    """Asleep: it breathes, the tips curl, and now and then it opens one eye a little."""
    out = []
    for i in range(72):
        t = i / 72 * math.tau
        peek = {44: 0.7, 45: 0.45, 46: 0.45, 47: 0.45, 48: 0.45, 49: 0.45, 50: 0.7}.get(i, 1.0)
        out.append(starfish(breath=round(0.5 - 0.5 * math.cos(t * 2), 1), curls=round(math.sin(t), 1), closed=peek, look=0.8 if peek < 1 else 0))
    return out


# --------------------------------------------------------------------- eel
EEL_BOX = 226, 312, 64, 60  # its middle is at 258, 342
RIM = 268.5, 350.5  # the mouth of the amphora


@lru_cache
def eel(out=0.0, bend=0.0, jaw=0.0, look=0.0, closed=0.0, glint=0.0, sway=0.0):
    """`out` pixels of it are outside; `glint` only shows the eyes in the dark."""
    paint = Paint(EEL_BOX)
    X, Y = paint.X, paint.Y
    if glint > 0:
        inside = ellipse(X, Y, 268.3, 350.2, 3.0, 3.6) < 0
        for ex in (266.9, 269.8):
            half = 1.0 * glint
            paint.fill((ellipse(X, Y, ex + look * 0.5, 350.0, 0.95, half) < 0) & inside, (255, 226, 110))
            paint.fill((ellipse(X, Y, ex + look * 0.9, 350.0, 0.4, half * 0.8) < 0) & inside, INK)
    if out <= 0:
        return paint.frame()
    hidden = (X - RIM[0]) + (Y - RIM[1]) > 1.2
    ax, ay, aw, ah = EEL_BOX
    jar = amphora_mask()[ay : ay + ah, ax : ax + aw].repeat(4, axis=0).repeat(4, axis=1)
    mouth = ellipse(X, Y, 268.3, 350.2, 3.2, 3.8) < 0
    seen = ~hidden & (~jar | mouth)
    length = out + 7
    rise = min(1.0, out / 22)
    points, radii = curl(RIM[0] + 4.6, RIM[1] + 4.6, 134, length, (0, -58 * rise + sway * 26, 10 * rise + bend * 40 - sway * 30, 330 * rise + bend * 60), 3.6, 3.3, steps=22)
    line = points[:-2]
    far, along_it = np.full(X.shape, 1e9), np.zeros(X.shape)
    across = np.zeros(X.shape)
    for k, ((px, py), (qx, qy)) in enumerate(zip(points, points[1:])):
        dx, dy = qx - px, qy - py
        size = max(math.hypot(dx, dy), 1e-6)
        t = np.clip(((X - px) * dx + (Y - py) * dy) / size**2, 0, 1)
        d = np.hypot(X - px - dx * t, Y - py - dy * t)
        near = d < far
        far[near], along_it[near] = d[near], ((k + t) * size)[near]
        across[near] = (((Y - py) * dx - (X - px) * dy) / size)[near]
    body = limb(X, Y, line, radii[: len(line)])
    from_head = length - along_it
    # the fin along its back ripples
    fin = (far < 5.0 + 0.5 * np.sin(from_head * 1.7 + sway * 5)) & (across > 0) & (from_head > 5) & (body > -0.5)
    paint.fill(fin & seen, MORAY[0])
    fin = (far < 4.2 + 0.5 * np.sin(from_head * 1.7 + sway * 5)) & (across > 0) & (from_head > 5.6) & (body > -0.5)
    paint.fill(fin & seen, np.where((np.sin(from_head * 3.4) > 0)[..., None], MORAY[3], MORAY[2]))
    spots = 0.24 * (np.sin(from_head * 1.25 + 0.6) * np.cos(across * 1.5 - 0.6) > 0.45) - 0.10 * (np.sin(from_head * 1.25 + 2.4) * np.cos(across * 1.3 + 0.7) > 0.6)
    # the head goes on where the neck ends
    (px, py), (hx, hy) = points[-4], points[-2]
    size = math.hypot(hx - px, hy - py)
    fx, fy = (hx - px) / size, (hy - py) / size  # forward
    ux, uy = -fy, fx  # up
    u, v = (X - hx) * fx + (Y - hy) * fy, (X - hx) * ux + (Y - hy) * uy
    head_seen = seen & (u > -4)
    drop = 0.62 * jaw
    lower_v = v + np.clip(u + 0.5, 0, 9) * drop + 1.4
    lower = np.minimum(ellipse(u, lower_v, 2.6, -0.4, 5.0, 1.9), 9)
    if jaw > 0.05:
        throat = (u > -1) & (u < 6.4) & (v < 0.6) & (lower_v > 0)
        paint.fill(throat & head_seen, (110, 24, 52))
        paint.fill((ellipse(u, lower_v, 2.8, 1.3, 2.8, 0.9) < 0) & throat & head_seen, (232, 110, 120))
    paint.solid(lower, MORAY[1:], 2.4, 0.04, only=head_seen, dark=(10, 26, 34))
    paint.fill((lower < -0.7) & (lower_v < -0.9) & head_seen, BELLY[2])
    upper = melt(ellipse(u, v, 0.4, 0.9, 5.0, 4.0), ellipse(u, v, 5.0, 0.7, 3.6, 2.2), 2.2)
    keep = head_seen & (v > -1.0 - 0.10 * u + 0.5 * jaw)
    neck_belly = seen & (body < -0.5) & (across < -1.7) & (upper > -0.5)
    dots = 0.2 * ((np.hypot(u + 2.4, v - 2.4) < 0.8) | (np.hypot(u - 0.2, v - 4) < 0.6) | (np.hypot(u + 3.4, v - 0.4) < 0.7))
    whole = melt(body, np.where(u > -9, upper, 99), 1.5)  # the neck and the head are one
    paint.solid(whole, MORAY, 3.6, np.where(upper < 0, dots + 0.04, spots), only=seen & (keep | (u < -1.5)), dark=(10, 26, 34))
    paint.fill(neck_belly & (u < -1.5), BELLY[2])
    paint.fill(neck_belly & (u < -1.5) & (np.sin(from_head * 3) > 0.7), BELLY[1])
    if jaw > 0.25:  # a few small teeth
        for k in (2.2, 4.0, 5.8):
            paint.fill((np.abs(u - k) < 0.55 * np.clip((v + 2.6) / 1.6, 0, 1)) & (v < -0.7) & (v > -2.6) & head_seen, (250, 250, 226))
    else:
        paint.fill((np.abs(v + 1.0 + 0.10 * u) < 0.42) & (u > 0.5) & (upper < 0) & head_seen, INK)
    paint.fill((np.hypot(u - 7.0, v - 1.3) < 0.5) & head_seen, INK)
    ex, ey = hx + fx * 1.7 + ux * 2.2, hy + fy * 1.7 + uy * 2.2
    eye(paint, ex, ey, 2.4, 2.5, look, 0, min(closed, 0.85), GOLD_IRIS, MORAY[3], head_seen)
    return paint.frame()


def eel_react():
    """Returns the frames and the number of the one that startles the hero."""
    out = [eel(glint=g) for g in (0.3, 0.7, 1, 1, 1, 1, 0.1, 1, 1)] + [eel(glint=1, look=-1)] * 3 + [eel(glint=0.4)]
    out += [eel(out=o) for o in (2, 4, 5.5, 6, 6, 6, 5, 3.5)]
    out += [eel(out=o, jaw=j) for o, j in ((9, 0.4), (17, 0.9))]
    startling = len(out)
    out += [eel(out=o, jaw=1, bend=b) for o, b in ((25, 0.1), (28, 0.2), (27, 0.15), (27, 0.1), (27, 0.1))]
    out += [eel(out=26, jaw=j) for j in (0.8, 0.5, 0.2)]
    for i in range(34):
        t = i / 12
        look = -0.8 if i < 12 else 0.8 if i < 24 else 0
        out.append(eel(out=26, sway=round(math.sin(t * 3.2), 2), bend=round(0.16 * math.sin(t * 2), 2), look=look, closed=0.8 if i in (12, 13, 26) else 0))
    out += [eel(out=26, jaw=j, look=-0.3) for j in (0.4, 0.8, 0.8, 0.3, 0)]
    out += [eel(out=o, closed=0.4) for o in (27.5, 24, 18, 11, 5, 1.5)]
    return out + [eel(glint=1)] * 3 + [eel(glint=0.3), eel()], startling


def eel_idle():
    out = [eel()] * 50 + [eel(glint=g) for g in (0.3, 0.8)] + [eel(glint=1)] * 8 + [eel(glint=0.1)] + [eel(glint=1, look=-1)] * 8
    return out + [eel(glint=1)] * 3 + [eel(glint=g) for g in (0.6, 0.2)] + [eel()] * 22


# ---------------------------------------------------------------- shy fish
FISH_BOX = 0, 0, 34, 24


@lru_cache
def shy_fish(tail=0.0, fin=0.0, look=0.0, closed=0.0, happy=False, breath=0.0):
    paint = Paint(FISH_BOX)
    X, Y = paint.X, paint.Y
    x, y = 18.5, 12.5
    squeeze = 1 - 0.22 * abs(tail)
    root = x - 8
    for side in (-1, 1):  # the tail beats toward and away from the viewer
        points = [(root + 1, y + tail * 0.4), (root - 3.2 * squeeze, y + side * 3.2 + tail), (root - 6.4 * squeeze, y + side * 5.6 + tail * 1.8)]
        paint.solid(limb(X, Y, points, [2.4, 2.6, 1.5]), VIOLET, 2.2, 0.10 * np.sin((X * 0.6 + Y * side) * 2.6))
    crest = [(x - 5.5, y - 6), (x - 2.5, y - 8.8 - 0.4 * fin), (x + 2, y - 8.2), (x + 4.5, y - 6)]
    paint.solid(limb(X, Y, crest, [1.4, 1.7, 1.5, 0.8]), VIOLET, 1.8, 0.12 * np.sin(X * 3.2))
    paint.solid(limb(X, Y, [(x - 2, y + 6), (x - 4, y + 8.8), (x - 6, y + 9.4)], [1.8, 1.4, 0.8]), VIOLET, 1.8, 0.1 * np.sin(X * 3.2))
    body = melt(ellipse(X, Y, x, y, 9.4, 7.2 + 0.2 * breath), ellipse(X, Y, x + 6.5, y + 0.8, 4.4, 4.0), 2.5)
    scales = 0.05 * np.sign(np.sin(X * 2.1 + np.floor(Y / 1.6) * 1.6)) * (X < x + 1)
    inside = paint.solid(body, ORANGE, 7, scales, dark=(66, 22, 44))
    paint.fill(inside & (ellipse(X, Y, x + 3, y + 6.2, 8, 3.4) < 0), ORANGE[4])
    for at, wide in ((x - 5.6, 1.5), (x + 0.4, 1.2)):  # two bands with a light edge
        curve = at + 0.05 * (Y - y) ** 2 * -0.4
        paint.fill(inside & (np.abs(X - curve) < wide + 0.55), ORANGE[5])
        paint.fill(inside & (np.abs(X - curve) < wide), VIOLET[1] + (VIOLET[2] - VIOLET[1]) * np.clip((y + 3 - Y) / 6, 0, 1)[..., None])
    flap = [(x - 0.6, y + 2.2), (x - 3.4, y + 3.6 + fin * 1.5), (x - 5.6, y + 4.4 + fin * 2.8)]
    paint.solid(limb(X, Y, flap, [1.5, 2.0, 1.3]), ORANGE[1:], 1.8, 0.10 * np.sin((X + Y) * 2.6), dark=(120, 44, 36))
    paint.fill((ellipse(X, Y, x + 6.2, y + 3.2, 1.6, 0.9) < 0) & inside, (255, 150, 120))
    eye(paint, x + 4.9, y - 1.6, 3.3, 3.6, look, 0, 1.0 if happy else closed, TEAL_IRIS, ORANGE[3], inside)
    smile = np.abs(np.hypot(X - x - 8.8, Y - y - 1.6) - 1.7) < 0.4
    paint.fill(smile & (Y > y + 2.2) & (X < x + 10) & inside, INK)
    return paint.frame()


def shy_fish_look():
    out = []
    for i in range(36):
        t = i / 36 * math.tau
        look = 1 if i < 14 else -0.9 if i < 26 else 0.4
        closed = {13: 0.5, 14: 0.8, 15: 0.4, 30: 0.8}.get(i, 0.0)
        out.append(shy_fish(tail=round(math.sin(t * 4), 2), fin=round(math.sin(t * 6), 2), look=look, closed=closed, breath=round(math.sin(t * 2), 1)))
    return out


def shy_fish_happy():
    return [shy_fish(tail=round(math.sin(i / 6 * math.tau), 2), fin=round(math.sin(i / 4 * math.tau), 2), happy=True) for i in range(12)]


# -------------------------------------------------------------------- clam
PEARLY = ramp("#3c1c3e", "#70385f", "#a85e80", "#d8909e", "#f4c4bc", "#ffe8dc")
CLAM_ANGLES = (0, 5, 13, 24, 37, 49, 58, 64, 61, 58)


@lru_cache
def clam_lines():
    """For every fine column: the ridge of the upper shell, its lip, the lip of the lower shell and how bright its rib is."""
    upper, lower = clam_masks()
    columns = np.flatnonzero(upper.any(axis=0) & lower.any(axis=0))
    top = np.array([np.argmax(upper[:, c]) for c in columns], float)
    lip = np.array([H - np.argmax(upper[::-1, c]) for c in columns], float)
    under = np.array([np.argmax(lower[:, c]) for c in columns], float)
    ribs = np.array([LUMA[int(a) : int(b), c].mean() for a, b, c in zip(top, lip, columns)])
    ribs = (ribs - ribs.min()) / np.ptp(ribs)
    x, y, w, h = CLAM
    fine = x + (np.arange(w * 4) + 0.5) / 4
    inside = (fine > columns[0]) & (fine < columns[-1] + 1)
    return inside, *(np.interp(fine, columns + 0.5, line) for line in (top, lip, under, ribs))


def clam(angle):
    """The front lip of the upper shell rises around the hinge at the back until its inside shows."""
    upper, lower = clam_masks()
    x, y, w, h = CLAM
    if angle == 0:
        whole = (upper | lower)[y : y + h, x : x + w]
        return Image.fromarray(np.dstack([PICTURE[y : y + h, x : x + w], whole * np.uint8(255)]))
    paint = Paint(CLAM)
    X, Y = paint.X, paint.Y
    inside, top, lip, under, ribs = clam_lines()
    a, eye_level = math.radians(angle), math.radians(22)
    deep = 31 * np.sqrt(np.clip(1 - ((X[0] - 407.5) / 23.5) ** 2, 0, 1))
    moved = deep * ((math.cos(a) - 1) * math.sin(eye_level) - math.sin(a) * math.cos(eye_level))
    raised = lip + moved
    # the hollow between the shells: dark at the back, a soft mantle along the lower lip
    hollow = inside & (Y > np.maximum(np.minimum(top + 1, raised + 1), raised - 1)) & (Y < under + 1.5)
    from_lip = under - Y
    folds = 0.5 + 0.5 * np.sin(X * 1.15 + 1.2 * np.sin(Y * 0.9))
    level = np.clip(0.75 - from_lip / 17 + 0.14 * folds + 0.12 * ribs, 0.02, 0.95)
    paint.fill(hollow, PEARLY[(level * len(PEARLY)).astype(int)])
    paint.fill(hollow & (from_lip < 3.4 + 0.9 * folds) & (from_lip > 2.6 + 0.9 * folds), PEARLY[1])
    paint.fill(hollow & (from_lip < 2.6 + 0.9 * folds), PEARLY[3 if angle < 20 else 4])
    # the upper shell from the hinge to the lip; what is turned to the viewer shows its inside
    steps = 200
    for k in range(steps):
        v = (k + 0.5) / steps
        row = top + (lip - top) * v
        now, slope = row + moved * v, (lip - top) + moved
        here = inside & (np.abs(Y - now) < np.abs(slope) / steps + 0.16)
        outside = slope > 0
        rows = np.clip((row * 4).astype(int), 0, H * 4 - 1)
        columns = np.clip((X[0] * 4).astype(int), 0, W * 4 - 1)
        paint.fill(here & outside, np.broadcast_to(FULL[rows, columns], (*X.shape, 3)))
        glow = np.clip(0.16 + 0.52 * v + 0.30 * ribs - 0.10 * (v < 0.25), 0, 0.97)
        paint.fill(here & ~outside, np.broadcast_to(PEARLY[(np.floor(glow * 12) / 12 * len(PEARLY)).astype(int)], (*X.shape, 3)))
    # the thick edge of the lip
    turned = inside & (raised < top + 2)
    paint.fill(turned & (Y > raised - 1.0) & (Y < raised + 1.2), (150, 232, 228))
    paint.fill(turned & (Y > raised + 0.2) & (Y < raised + 1.2), (84, 172, 192))
    paint.fill(turned & (Y > raised - 2.0) & (Y <= raised - 1.0), (22, 58, 84))
    paint.fill(inside & ~(raised < top + 2) & (np.abs(Y - raised) < 0.6), (28, 58, 84))
    image = paint.frame()
    front = lower[y : y + h, x : x + w]
    image[front] = np.dstack([PICTURE[y : y + h, x : x + w], np.full((h, w), 255, np.uint8)])[front]
    return Image.fromarray(image)


# ------------------------------------------------------------------- chest
CHEST_ANGLES = (0, 9, 21, 35, 50, 66, 82, 97, 109, 104)
OAK = ramp("#17121c", "#2c2026", "#48322e", "#6a4a3a", "#8e684c", "#b48c66")
IRON = ramp("#141a2c", "#2a3850", "#4a6074", "#7c949e", "#b8cccc")
CHEST_LEFT, CHEST_RIGHT = np.array([455.0, 321.0]), np.array([489.0, 329.0])  # the far edge of the box
CHEST_FORWARD, CHEST_UP = np.array([-19.0, 6.0]), np.array([0.0, -23.0])


def across_quad(X, Y, corner, along, away):
    """Where a sample lies on the parallelogram: 0 to 1 along both sides."""
    size = along[0] * away[1] - along[1] * away[0]
    dx, dy = X - corner[0], Y - corner[1]
    return (dx * away[1] - dy * away[0]) / size, (dy * along[0] - dx * along[1]) / size


def boards(u, k, count):
    """Oak planks that run along `u`: shade from 0 to 1."""
    number = np.floor(k * count)
    tone = 0.42 + 0.10 * np.sin(number * 2.7 + 1)
    tone = tone + 0.05 * np.sign(np.sin(u * 23 + number * 2) * np.sin(k * count * 14))
    return np.where(np.abs(k * count - np.round(k * count)) < 0.10, 0.12, tone)


def paint_oak(paint, mask, shade):
    paint.fill(mask, OAK[(np.clip(shade, 0, 0.99) * len(OAK)).astype(int)])


def chest(angle):
    """The lid turned back by `angle` degrees around the far edge; 0 is the picture itself."""
    lid, box = chest_masks()
    x, y, w, h = CHEST
    if angle == 0:
        return Image.fromarray(np.dstack([PICTURE, (lid | box) * np.uint8(255)])[y : y + h, x : x + w])
    paint = Paint(CHEST)
    X, Y = paint.X, paint.Y
    along = CHEST_RIGHT - CHEST_LEFT
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    reach = CHEST_FORWARD * c + CHEST_UP * s
    bulge = CHEST_UP * 0.42 * c - CHEST_FORWARD * 0.42 * s
    flat_bulge = CHEST_UP * 0.42
    # the hollow of the box: the far wall and, lower down, darkness
    u, k = across_quad(X, Y, CHEST_LEFT, along, CHEST_FORWARD)
    opening = (u > 0) & (u < 1) & (k > 0) & (k < 1)
    paint.fill((u > -0.05) & (u < 1.04) & (k > -0.12) & (k < 1.05), IRON[0])
    paint_oak(paint, opening, 0.52 * boards(u, k * 0.8, 3) + 0.22 * (1 - k * 1.5))
    paint.fill(opening & ((k < 0.07) | (u > 0.965)), IRON[2])
    # the round outside of the lid with the colors it has in the picture
    facing_away = along[0] * reach[1] - along[1] * reach[0] < 0
    for ku in np.linspace(0.005, 0.995, 100):
        lift = math.sin(math.pi * ku)
        start, before = CHEST_LEFT + reach * ku + bulge * lift, CHEST_LEFT + CHEST_FORWARD * max(ku, 0.2) + flat_bulge * math.sin(math.pi * max(ku, 0.2))
        t = np.clip(((X - start[0]) * along[0] + (Y - start[1]) * along[1]) / (along @ along), 0, 1)
        near = np.hypot(X - start[0] - along[0] * t, Y - start[1] - along[1] * t) < 0.42
        at = np.clip(before[0] + along[0] * t, 0, W - 1), np.clip(before[1] + along[1] * t, 0, H - 1)
        paint.picture(near, FULL, at, 1.0 if not facing_away else 0.7)
    for end in (CHEST_LEFT, CHEST_RIGHT):  # the round ends
        eu, ek = across_quad(X, Y, end, reach, bulge)
        cap = (eu > 0) & (eu < 1) & (ek > -0.02) & (ek < np.sin(np.pi * np.clip(eu, 0, 1)))
        edge = cap & ((ek > np.sin(np.pi * np.clip(eu, 0, 1)) - 0.24) | (ek < 0.12))
        if end is CHEST_RIGHT or facing_away:
            paint_oak(paint, cap, 0.30 + 0.05 * np.sin(eu * 26))
            paint.fill(edge, IRON[2])
    if facing_away:  # the hollow inside of the lid
        u, k = across_quad(X, Y, CHEST_LEFT, along, reach)
        whole = (u > -0.012) & (u < 1.012) & (k > 0) & (k < 1.0)
        paint.fill((u > -0.03) & (u < 1.03) & (k > -0.02) & (k < 1.045), IRON[0])
        paint.fill(whole, IRON[2])
        paint.fill(whole & ((k > 0.95) | (u < 0.02)), IRON[4])
        for r_u in np.linspace(0.06, 0.94, 7):  # rivets
            for r_k in (0.045, 0.93):
                spot = CHEST_LEFT + along * r_u + reach * r_k
                paint.fill(np.hypot(X - spot[0], Y - spot[1]) < 0.5, IRON[4] if r_k < 0.5 else IRON[1])
        inner = (u > 0.05) & (u < 0.95) & (k > 0.09) & (k < 0.89)
        hollow = np.sin(np.pi * np.clip((k - 0.09) / 0.8, 0, 1))
        light = 0.62 - 0.30 * hollow + 0.26 * np.clip(0.5 - k, 0, 1)
        paint_oak(paint, inner, boards(u, k, 7) * 0.9 + light - 0.36)
        paint.fill(inner & ((u < 0.075) | (k > 0.865)), OAK[0])  # shadow of the rim
        for band in (0.32, 0.70):
            strap = inner & (np.abs(u - band - 0.03 * hollow) < 0.035)
            paint.fill(strap, IRON[2])
            paint.fill(strap & (u - band - 0.03 * hollow < -0.012), IRON[3])
    image = paint.frame()
    front = box & (np.mgrid[:H, :W][0] >= np.where(np.arange(W) < 471, 329 + (np.arange(W) - 436) * 0.2, 335 - (np.arange(W) - 471) * 0.25))
    front = front[y : y + h, x : x + w]
    image[front] = np.dstack([PICTURE[y : y + h, x : x + w], np.full((h, w), 255, np.uint8)])[front]
    for column in np.flatnonzero(front.any(axis=0)):  # the iron edge of the box
        image[np.argmax(front[:, column]), column] = (*IRON[3 if x + column < 471 else 2].astype(int), 255)
    return Image.fromarray(image)


def soft_coral(name):
    """Its arms sway; pixels that would come off their tips are left out."""
    own = CORALS[name]
    crown = np.zeros((own.box[3], own.box[2]), bool)
    crown[int(own.crown[1] - own.box[1]), int(own.crown[0] - own.box[0])] = True
    frames = sway_arms(own, FULL, 0.75)
    for frame in frames:
        frame[~flood(crown, frame[..., 3] > 0)] = 0
    return frames


PARTS = {
    f"{REEF}/clam": {f"clam_{i}": lambda a=a: clam(a) for i, a in enumerate(CLAM_ANGLES)},
    f"{REEF}/chest": {f"chest_{i}": lambda a=a: chest(a) for i, a in enumerate(CHEST_ANGLES)},
}
ANIMATIONS = {
    "starfish": lambda: {"react": (starfish_react(), FPS, False), "idle": (starfish_idle(), FPS, True)},
    "amphora": lambda: {"react": (eel_react()[0], FPS, False), "idle": (eel_idle(), FPS, True)},
    "shy_fish": lambda: {"look": (shy_fish_look(), FPS, True), "happy": (shy_fish_happy(), FPS, True)},
}
ANIMATIONS |= {name: lambda name=name: {"idle": (soft_coral(name), FPS, True)} for name in CORALS}


if __name__ == "__main__":
    wanted = sys.argv[1:]
    pictures = [name for name in wanted if name not in ANIMATIONS]
    if not wanted or pictures:
        save_parts(PARTS, pictures)
    for name, animate in ANIMATIONS.items():
        if not wanted or name in wanted:
            sheet = {"amphora": "eel"}.get(name, name)
            save_animations(f"{REEF}/{'soft_corals' if name in CORALS else name}", sheet, animate())
    if not wanted or "amphora" in wanted:
        print("the eel startles the hero in frame", eel_react()[1])
