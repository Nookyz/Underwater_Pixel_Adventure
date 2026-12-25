"""Rocks, corals and plants. Every part stands on (x, y): the base center."""

import math

import numpy as np

from canvas import K, cells, fbm, noise, ramp

ROCK = ramp("#2b2350", "#3c3569", "#524f86", "#6c74a3", "#8fa0bd", "#b9cdd3")
MOSS = ramp("#1f4a55", "#2a6b63", "#3d9170", "#6bb878", "#a9da86")
SAND = ramp("#a9805f", "#c79c70", "#e0bb83", "#f2d79c", "#fdecbd")
PINK = ramp("#6d1f56", "#a1306b", "#d44b7f", "#f27a98", "#ffb0b4", "#ffdcd0")
RED = ramp("#5e1a3f", "#952645", "#cc3d48", "#ec6650", "#ff9a6b", "#ffcf9a")
PURPLE = ramp("#33205f", "#51308a", "#7649b4", "#9d6cd6", "#c79bee", "#ecd0fb")
YELLOW = ramp("#7a4028", "#b26a2a", "#dc9a34", "#f5c64f", "#ffe883", "#fff8c4")
TEAL = ramp("#12405e", "#17647a", "#1f8f92", "#3fbca5", "#83e0b8", "#ccf7d2")
GREEN = ramp("#143f4a", "#1c5f55", "#2f8759", "#5bb05f", "#9ad46c", "#d5ee94")
CREAM = ramp("#7b5a72", "#ae8590", "#d9b5a8", "#f3dcc2", "#fff6e2")


def rock(c, x, y, w, h, z=0, seed=0, colors=ROCK, moss=MOSS):
    c.new()
    rng = np.random.default_rng(seed)
    n = 5 + int(w / 28)
    mossy = np.zeros(c.id.shape, bool)
    for i in range(n):
        t = (i + 0.5) / n * 2 - 1
        bw = w * rng.uniform(0.20, 0.30)
        bh = h * (1 - 0.55 * t * t) * rng.uniform(0.55, 0.72)
        bx, by = x + t * w * 0.34, y - bh * 0.62
        zz = z  # equal depth: the lumps melt together without straight seams
        S = seed * 31 + i * 7
        before = c.z.copy()
        c.ball(bx, by, zz, bw, bh, colors, rough=0.20, seed=S, dither=0.5)
        if moss is not None:
            # crust growing on the lit top only
            s = c.box(bx - bw * 1.2, by - bh * 1.3, bx + bw * 1.2, by + bh * 0.4)
            f = fbm(c.X[s].shape, 9, S + 3)
            v = (c.Y[s] - by) / bh
            grow = (v < -0.42 + (f - 0.5) * 1.1) & (c.z[s] != before[s])
            lum = np.clip(-v * 0.80 + (f - 0.5) * 0.5, 0, 0.99)
            k = np.clip((lum * len(moss)).astype(int), 0, len(moss) - 1)
            c.rgb[s][grow] = moss[k][grow]
            mossy[s] |= grow
            mossy[s] &= grow | (c.z[s] == before[s])
    # broken faces with thin cracks, one pattern across the whole rock
    s = c.box(x - w * 0.8, y - h * 1.3, x + w * 0.8, y + h)
    edge, face = cells(c.X[s].shape, 12, seed * 31 + 40)
    tone = np.round((face - 0.5) * 4) / 4 * 0.30 + 1.0
    tone = np.where(edge < 0.05, 0.72, np.where(edge < 0.11, tone * 1.10, tone))
    bare = (c.id[s] == c.next_id) & ~mossy[s]
    c.rgb[s][bare] *= tone[bare][:, None]


def branch_coral(c, x, y, size, colors, z=0, seed=0, spread=1.0, thick=0.075):
    """Staghorn: forking rounded branches with pale tips."""
    c.new()
    rng = np.random.default_rng(seed)

    def grow(px, py, a, ln, r, d, zz):
        q = px + math.cos(a) * ln, py - math.sin(a) * ln
        r2 = max(r * 0.80, 1.3)
        last = d == 0
        c.limb(
            (px, py), q, r, r2, zz, colors,
            tex=lambda t: -0.10 + 0.07 * (4 - d) + (0.34 * t**2 if last else 0),
        )  # fmt: skip
        if last:
            return
        for sgn in (-1, 1) if rng.random() < 0.8 else (-1, 0, 1):
            na = a + sgn * rng.uniform(0.28, 0.55) * spread
            na = np.clip(na, 0.25, math.pi - 0.25)
            grow(*q, na, ln * rng.uniform(0.62, 0.84), r2, d - 1, zz + rng.uniform(-3, 3))

    for a in (2.15, 1.75, 1.35, 0.95):
        a = math.pi / 2 + (a - math.pi / 2 + rng.uniform(-0.1, 0.1)) * spread
        grow(x + math.cos(a) * size * 0.10, y, a, size * 0.30, size * thick, 4, z + rng.uniform(-3, 3))


def brain_coral(c, x, y, r, colors, z=0, seed=0):
    """Dome covered with winding grooves."""
    c.new()

    def tex(u, v):
        f = noise(u.shape, max(r * 0.30, 5), seed) - 0.5
        g = np.sin(u * r * 0.75 + f * 9 + np.sin(v * r * 0.30 + f * 6) * 1.6)
        return np.where(g > 0.1, 0.08, np.where(g > -0.55, -0.05, -0.24))

    c.ball(x, y - r * 0.18, z, r, r * 0.88, colors, tex=tex, floor=y)


def fan_coral(c, x, y, size, colors, z=0, seed=0, lean=0.0):
    """Flat lace: many thin forks filling a fan."""
    c.new()
    rng = np.random.default_rng(seed)
    top = {}

    def grow(px, py, a, ln, d):
        q = px + math.cos(a) * ln, py - math.sin(a) * ln
        r = 0.36 + d * 0.24
        c.limb((px, py), q, r + 0.2, r, z, colors, tex=lambda t: 0.36 - d * 0.10)
        if d == 0:
            return
        for sgn in (-1, 1):
            grow(*q, a + sgn * rng.uniform(0.13, 0.33), ln * rng.uniform(0.76, 0.96), d - 1)

    for a in (0.62, 0.95, 1.3, 1.65, 2.0, 2.35):
        grow(x, y, a + lean, size * 0.205, 6)


def tube_sponge(c, x, y, h, colors, z=0, seed=0, n=5):
    """Cluster of open pipes."""
    rng = np.random.default_rng(seed)
    order = sorted(range(n), key=lambda i: abs(i - (n - 1) / 2))
    for rank, i in enumerate(order):
        t = i - (n - 1) / 2
        hh = h * (1 - 0.17 * abs(t)) * rng.uniform(0.82, 1.0)
        r = h * rng.uniform(0.095, 0.125)
        bx, tx = x + t * r * 1.1, x + t * r * 2.15
        zz = z + rank * 2.0
        c.new()
        ty = y - hh
        c.limb((bx, y), (tx, ty), r * 0.72, r, zz, colors, tex=lambda t: 0.16 * t - 0.06)
        c.ball(tx, ty, zz + r, r * 1.12, r * 0.55, colors[-2:], dark=colors[0])
        c.ball(tx, ty + 0.5, zz + r + 9, r * 0.70, r * 0.32, colors[:1], dark=colors[0])


def table_coral(c, x, y, w, h, colors, z=0, seed=0):
    """Stacked flat plates on a stem."""
    c.new()
    c.limb((x, y), (x + 1, y - h), w * 0.09, w * 0.13, z - 6, colors[:4])
    for dx, k, dy in ((-0.16, 0.62, 0.52), (0.0, 1.0, 1.0)):
        c.new()
        px, py, rx = x + dx * w, y - h * dy, w * 0.5 * k
        tex = lambda u, v: np.where(v > 0.15, -0.30, 0.16) + 0.10 * np.sin(u * rx * 0.9)
        c.ball(px, py, z + 4 * k, rx, max(rx * 0.19, 3), colors, tex=tex)


def anemone(c, x, y, size, colors, z=0, seed=0):
    rng = np.random.default_rng(seed)
    c.new()
    c.ball(x, y - size * 0.14, z - 4, size * 0.36, size * 0.24, colors[:4])
    for i in range(17):
        a = math.pi * (0.08 + 0.84 * (i + 0.5) / 17) + rng.uniform(-0.05, 0.05)
        ln = size * rng.uniform(0.50, 0.68)
        p = (x + math.cos(a) * size * 0.24, y - size * 0.2 - math.sin(a) * size * 0.08)
        zz = z + rng.uniform(0, 6)
        for k in range(4):
            a2 = a + math.sin(i * 1.7 + k) * 0.22
            q = p[0] + math.cos(a2) * ln / 4, p[1] - math.sin(a2) * ln / 4
            c.limb(p, q, 1.7, 1.6, zz, colors, tex=lambda t: -0.16 + 0.12 * k)
            p = q
        c.ball(*p, zz + 1, 2.3, 2.3, colors[-3:], dark=colors[0])


def grass(c, x, y, h, colors, z=0, seed=0, n=7, width=2.0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        c.new()
        px, py = x + (i - n / 2) * width * 1.3 + rng.uniform(-1, 1), y
        hh, bend = h * rng.uniform(0.55, 1.0), rng.uniform(-0.5, 0.5)
        steps = max(int(hh / 5), 3)
        zz = z + rng.uniform(-3, 3)
        for k in range(steps):
            t = k / steps
            a = math.pi / 2 - bend * t - 0.22 * math.sin(k * 0.9 + i)
            q = px + math.cos(a) * hh / steps, py - math.sin(a) * hh / steps
            r = width * (1 - 0.65 * t)
            c.limb((px, py), q, r, r * 0.94, zz, colors, tex=lambda _: -0.22 + 0.42 * t)
            px, py = q


def starfish(c, x, y, r, colors, z=0):
    c.new()
    for i in range(5):
        a = math.pi / 2 + i * math.tau / 5 + 0.2
        c.limb((x, y), (x + math.cos(a) * r, y - math.sin(a) * r * 0.62), r * 0.32, r * 0.13, z, colors)


def plant(c, fn, x, y, size, *args, front=True, half=None, **kw):
    """Draws a part so that it always grows out of what is already there.

    The base is lowered onto solid matter, shadowed and wrapped in a crust.
    With front off the part stands behind its support, which hides the base."""
    half = half or size * BASE[fn]
    y = c.seat(x, y, half)
    colors = next(a for a in args if isinstance(a, np.ndarray))
    c.lift = getattr(c, "lift", 300) + 60
    z = c.lift if front else 1
    if front:
        c.contact_shadow(x, y, half)
    support = c.id > 0
    first = c.next_id + 1
    fn(c, x, y + 1, size, *args, z=z, **kw)
    if front and fn not in (brain_coral, grass):
        rng = np.random.default_rng(int(x * 7 + y))
        for i in range(9):  # crust spreading over the support, thinner outward
            t = (i - 4) / 4
            r = (1.15 - abs(t)) * rng.uniform(0.75, 1.25)
            fx, fy = x + t * half * 1.05, y + 1.6 + abs(t) * rng.uniform(0, 2.2)
            px, py = np.clip([int(fx * K + np.sign(t) * 3), int(fy * K)], 0, [c.w - 1, c.h - 1])
            if not support[py, px]:  # never past the edge of the support
                continue
            c.ball(fx, fy, z + 12 - abs(t) * 9, half * 0.26 * r + 0.9, 1.7 * r + 0.5, colors[1:5])
    return first, c.next_id


def pebbles(c, x0, x1, y0, y1, n, z, seed, colors=ROCK):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        c.new()
        r = rng.uniform(1.8, 5)
        c.ball(rng.uniform(x0, x1), rng.uniform(y0, y1), z, r * 1.3, r * 0.8, colors)


GLASS = ramp("#0f4a52", "#17695f", "#2a9474", "#5cc48c", "#a8ecb4", "#ecfff0")
CORK = ramp("#6b3f2c", "#a06a40", "#d09a5e", "#efc88c")
PAPER = ramp("#a37a4c", "#d9b478", "#f7e3ad", "#fff6d8")


def bottle(c, base, shoulder, mouth, r):
    """Corked green bottle with a rolled map inside."""
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    c.new()
    c.limb(base, shoulder, r, r, 0, GLASS)
    c.limb(shoulder, mouth, r * 0.85, r * 0.42, 1, GLASS)
    c.limb(lerp(shoulder, mouth, 0.80), mouth, r * 0.52, r * 0.52, 8, GLASS[1:5])
    c.limb(lerp(base, shoulder, 0.05), lerp(base, shoulder, 0.95), r * 0.48, r * 0.48, 12, PAPER)
    k = lerp(base, shoulder, 0.5)
    c.limb((k[0] - r * 0.25, k[1] - r * 0.3), (k[0] + r * 0.3, k[1] + r * 0.25), 0.7, 0.7, 24, RED[2:4])
    c.limb(mouth, lerp(shoulder, mouth, 1.38), r * 0.36, r * 0.36, 2, CORK)
    # reflection along the lit side
    a, b = lerp(base, shoulder, 0.0), lerp(base, shoulder, 0.8)
    c.limb((a[0] - r * 0.52, a[1] - r * 0.52), (b[0] - r * 0.52, b[1] - r * 0.52), 0.6, 0.6, 30, GLASS[-1:])


# half width of the foot as a share of the size
BASE = {
    branch_coral: 0.17,
    brain_coral: 0.92,
    fan_coral: 0.09,
    tube_sponge: 0.26,
    table_coral: 0.12,
    anemone: 0.32,
    grass: 0.15,
}
