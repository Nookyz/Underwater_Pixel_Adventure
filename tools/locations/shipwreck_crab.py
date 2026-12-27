"""Draws the crab that guards the sunken ship and the key in the rope.

python tools/locations/shipwreck_crab.py [part ...]

The ship itself comes from the user's picture, see `shipwreck_reference.py`.
"""

import math
import sys

import numpy as np

import reef_parts as P
from canvas import Canvas, ramp, save_parts

IRON = ramp("#0d1230", "#1b2547", "#2f4163", "#4f6a88", "#86a6b6", "#cfe6e0")
CRAB = ramp("#2e0c34", "#5e1540", "#a32445", "#e24a42", "#ff8450", "#ffc27a", "#ffe9b4")
CRAB_W, CRAB_H = 132, 98


def lamp(c, w, power=0.80, ambient=0.20):
    """Light for separate sprites: like in the hold, but a bit clearer."""
    c.key, c.ambient, c.shadow = (w * 0.45, -70, 210, power), ambient, 0.10


def crab(bob=0.0, claws=0.0, snap=0.35, eyes="stern", step=None):
    """Guard. claws lifts them, snap opens the pincers, step walks sideways."""
    c = Canvas(CRAB_W, CRAB_H)
    lamp(c, CRAB_W, 1.05, 0.34)
    x, foot = CRAB_W / 2, 90
    y = foot - 25 + bob
    for sign in (-1, 1):
        for i in range(3):  # legs
            lift, slide = 0.0, 0.0
            if step is not None:
                a = math.tau * (step / 4 + i * 0.34 + (sign > 0) * 0.5)
                lift, slide = max(0, math.sin(a)) * 6, math.cos(a) * 4
            hip = x + sign * (17 + i * 2), y + 7 - i * 2
            knee = x + sign * (31 + i * 6) + slide * 0.5, y + 1 - i * 5 - lift * 0.6
            toe = x + sign * (34 + i * 9) + slide, foot - i * 2.5 - lift
            c.new()
            c.limb(hip, knee, 3.4, 3.0, -8 - i * 3, CRAB, tex=lambda t: -0.05)
            c.limb(knee, toe, 2.9, 1.0, -7 - i * 3, CRAB, tex=lambda t: 0.04)
    c.new()  # shell
    bumps = lambda u, v: 1.2 * np.sin(u * 7) * np.sin(v * 6 + 1) * (v < 0.1)
    c.ball(x, y, 0, 27, 17.5, CRAB, bump=bumps, tex=lambda u, v: np.where(v > 0.42, 0.20, 0.0), rz=16)
    belly = lambda u, v: 0.10 - 0.16 * (np.abs((v * 4) % 1 - 0.5) > 0.40)
    c.new()
    c.ball(x, y + 9, 9, 19, 8, P.CREAM, tex=belly, rz=8)
    for u, v, r in ((-17, -7, 2.6), (-12, -11, 1.8), (15, -9, 2.4), (20, -4, 1.7)):  # barnacles
        c.new()
        c.ball(x + u, y + v, 14, r, r * 0.85, P.CREAM)
        c.ball(x + u, y + v - 0.2, 18, r * 0.42, r * 0.34, IRON[:1])
    for sign in (-1, 1):  # arms
        big = 1.18 if sign < 0 else 0.92
        elbow = x + sign * 38, y - 2 - claws * 10
        wrist = x + sign * (37 + claws * 4), y - 13 - claws * 17
        c.new()
        c.limb((x + sign * 22, y + 2), elbow, 4.2, 4.6, 12, CRAB)
        c.limb(elbow, wrist, 4.6, 5.2, 14, CRAB, tex=lambda t: 0.03)
        c.new()
        px, py = wrist[0] + sign * 1.5, wrist[1] - 5 * big
        c.ball(px, py, 18, 9.0 * big, 7.6 * big, CRAB, rz=7)
        for side, open_ in ((-1, 0.30 + snap * 0.9), (1, 0.22 + snap * 0.35)):
            q, a, w = (px + side * 3.6 * big, py - 3 * big), math.pi / 2 - side * open_, 4.1 * big
            for k in range(3):  # curved pincer
                t = q[0] + math.cos(a) * 5.0 * big, q[1] - math.sin(a) * 5.0 * big
                c.limb(q, t, w, w * 0.68, 20, CRAB, tex=lambda t, k=k: 0.04 + 0.05 * k)
                q, w, a = t, w * 0.68, a + side * 0.42
    ink = "#1c0a26"
    for sign in (-1, 1):  # eyes on stalks
        ex, ey = x + sign * 10.5, y - 25
        c.new()
        c.limb((x + sign * 8.5, y - 12), (ex, ey), 2.8, 2.6, 6, CRAB)
        c.ball(ex, ey, 14, 7.4, 7.4, P.CREAM[3:] if eyes != "happy" else CRAB[2:6])
        if eyes == "happy":
            for k in range(6):
                a, b = (math.pi * (0.12 + 0.76 * j / 6) for j in (k, k + 1))
                c.limb((ex + math.cos(a) * 4.6, ey + 2 - math.sin(a) * 4), (ex + math.cos(b) * 4.6, ey + 2 - math.sin(b) * 4), 0.8, 0.8, 300, ramp(ink))
            continue
        c.dot(ex - sign * 1.0, ey + 0.8, 4.4, "#1f9c94", z=300)
        c.dot(ex - sign * 1.0, ey + 0.9, 2.9, ink, z=310)
        c.dot(ex - sign * 1.0 - 1.4, ey - 0.8, 1.2, "#ffffff", z=320)
        lid = {"stern": 1.6, "open": -1.5, "kind": -4.6}[eyes]
        c.new()  # heavy brows
        c.limb((ex - sign * 7.0, ey - 3.2 + lid), (ex + sign * 7.2, ey - 7.4 - lid * 0.2), 2.3, 1.9, 330, CRAB[1:5], tex=lambda t: -0.05)
    mouth = [(-6, 0), (-3, -1.6), (0, -2), (3, -1.6), (6, 0)] if eyes in ("stern", "open") else [(-6, -1), (-3, 1.2), (0, 2), (3, 1.2), (6, -1)]
    for a, b in zip(mouth, mouth[1:]):
        c.limb((x + a[0], y - 1.5 + a[1]), (x + b[0], y - 1.5 + b[1]), 0.8, 0.8, 300, ramp(ink))
    c.outline()
    return c.image()


CRAB_FRAMES = {
    "idle_0": {}, "idle_1": dict(bob=1, claws=0.04, snap=0.30), "idle_2": dict(bob=1.6, claws=0.08, snap=0.22),
    "calm_0": dict(eyes="kind"), "calm_1": dict(bob=1.4, claws=0.06, snap=0.25, eyes="kind"),
    "ask_0": dict(bob=-1, claws=0.75, snap=0.75, eyes="open"), "ask_1": dict(bob=0, claws=0.6, snap=0.05, eyes="open"),
    "happy_0": dict(bob=1, claws=0.9, snap=0.5, eyes="happy"), "happy_1": dict(bob=-3, claws=1.15, snap=0.2, eyes="happy"),
    **{f"walk_{i}": dict(bob=(i % 2) * -1.0, claws=0.25, snap=0.25, eyes="kind", step=i) for i in range(4)},
}  # fmt: skip


def rope_key():
    """The key to the reef chest, half sunk into the coil of rope."""
    c = Canvas(34, 22)
    gold = P.YELLOW[1:]
    c.new()
    c.limb((11, 8.5), (28, 15.5), 1.6, 1.6, 0, gold)
    c.limb((23, 13.5), (21.6, 17.6), 1.4, 1.1, 0, gold)
    c.limb((27.4, 15.3), (26.0, 19.4), 1.4, 1.1, 0, gold)
    c.new()
    for x, y in ((4.2, 10.0), (3.6, 5.2), (7.6, 2.8)):
        c.limb((10.5, 8.2), (x, y), 1.4, 2.5, 4, gold)
    c.new()
    c.ball(10.5, 8.2, 9, 2.6, 2.6, P.TEAL[1:])
    c.outline()
    return c.image()


SHIP = "locations/shipwreck"
FOLDERS = {
    f"{SHIP}/key": {"key": rope_key},
    f"{SHIP}/crab": {f"crab_{name}": lambda pose=pose: crab(**pose) for name, pose in CRAB_FRAMES.items()},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
