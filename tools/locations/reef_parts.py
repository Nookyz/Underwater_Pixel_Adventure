"""Rocks, corals and plants. Every part stands on (x, y): the base center."""

import math

import numpy as np

from PIL import Image, ImageFilter

from canvas import K, facets, fbm, joined_to_edge, noise, normals, one_piece, ramp, shift, tilt

ROCK = ramp("#0a0d2b", "#121743", "#1d2560", "#2d3a86", "#475bae", "#7f96dc")
MOSS = ramp("#0c2140", "#113f5a", "#1a6a74", "#34a08c", "#83dba0", "#dcf8ac")
SAND = ramp("#10163d", "#1a2558", "#283a78", "#3d589b", "#6288c2", "#a4d3e2")
PINK = ramp("#320d48", "#64136c", "#a81c84", "#e93b94", "#ff7ca8", "#ffc6c8")
RED = ramp("#360e3e", "#74184a", "#c02c4e", "#f55a48", "#ff9750", "#ffdc90")
WOOD = ramp("#141a40", "#222a58", "#3a3f70", "#5c5a86", "#8a80a0", "#c4b4b8")
PURPLE = ramp("#180f48", "#2f1c80", "#5432b6", "#8552e2", "#ba88ff", "#ecd0ff")
YELLOW = ramp("#521a3a", "#963434", "#dc6428", "#ff9c2c", "#ffd054", "#fff4ae")
TEAL = ramp("#0a1f4a", "#0e406c", "#13748e", "#2aaeac", "#78e6c2", "#d6ffe2")
GREEN = ramp("#0a1e40", "#0f4056", "#1a6c66", "#3ca474", "#92dc80", "#e6faa4")
CREAM = ramp("#7b5a72", "#ae8590", "#d9b5a8", "#f3dcc2", "#fff6e2")


def rock(c, x, y, w, h, z=0, seed=0, colors=ROCK, moss=MOSS, depth=None):
    """Boulder of chiseled faces; (x, y) is the middle of its foot."""
    c.new()
    rng = np.random.default_rng(seed)
    depth = depth or min(w, h) * 0.55
    s = c.box(x - w * 0.95, y - h * 1.15, x + w * 0.95, y + h * 0.35)
    X, Y = c.X[s], c.Y[s]
    n = 4 + int(w / 30)
    mass = np.full(X.shape, -9.0)
    flare = 0.72 + 0.42 * np.clip((Y - y + h) / h, 0, 1.2)  # wider toward the foot
    for i in range(n):  # lumps merged into one body
        t = (i + 0.5) / n * 2 - 1
        bw = w * rng.uniform(0.20, 0.30)
        bh = h * (1 - 0.5 * t * t) * rng.uniform(0.80, 1.05)
        u, v = ((X - x) / flare - t * w * 0.36) / bw, (Y - y) / bh
        e = 1 - np.abs(u) ** 2.4 - np.abs(v) ** 2.4
        k = 0.22
        q = np.clip(0.5 + 0.5 * (e - mass) / k, 0, 1)
        mass = mass + (e - mass) * q + k * q * (1 - q)
    big, small = facets(X.shape, 21, seed * 7 + 1), facets(X.shape, 8, seed * 7 + 2)
    chunky = min(1, h / 60)  # small stones stay compact
    mass = mass + (0.22 * big + 0.07 * small) * chunky
    ledge = facets(X.shape, 40, seed * 7 + 4)  # large masses, readable from afar
    height = depth * np.sqrt(np.clip(mass, 0, 1.4)) + (big * 11 + ledge * 9) * chunky + small * 2.0
    height += (fbm(X.shape, 5, seed + 5) - 0.5) * 1.6
    body = one_piece(mass > 0, x * K - s[1].start, (y - h * 0.35) * K - s[0].start)
    m = c.surface(s, body, z + height, colors)
    if moss is None:
        return
    # soft growth on everything that faces up, in lumpy cushions
    broad = normals(depth * np.sqrt(np.clip(mass, 0, 1.4)) + (big * 5 + ledge * 9) * chunky)
    f = fbm(X.shape, 11, seed + 3)
    grow = m & (-broad[..., 1] + (f - 0.5) * 1.5 > 0.52)
    patches = Image.fromarray((grow * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))
    grow = m & (np.array(patches) > 0)  # no thin slivers of moss
    clumps = noise(X.shape, 4.2, seed + 8) * 2.6 + noise(X.shape, 2.0, seed + 9) * 0.9
    c.mat[s][grow] = c.material(moss)
    c.n[s][grow] = tilt(broad, clumps)[grow]
    c.z[s][grow] += 1.5 + clumps[grow]
    c.tex[s][grow] = 0.0


def grotto(c, cx, cy, rx, ry, z, seed, colors, moss=None, rough=0.34, depth=70):
    """Cave wall around an opening. Its faces turn toward the light inside."""
    c.new()
    shape = c.X.shape
    u, v = (c.X - cx) / rx, (c.Y - cy) / ry
    f = np.abs(u) ** 2.2 + np.abs(v) ** 2.2 - 1
    f += (fbm(shape, 62, seed) - 0.5) * rough * 5 + facets(shape, 26, seed + 4) * rough * 0.5
    f += facets(shape, 9, seed + 5) * rough * 0.16
    big, small = facets(shape, 30, seed + 1), facets(shape, 9, seed + 2)
    broad = z + depth * np.sqrt(np.clip(f, 0, 1.6)) + big * 13
    everything = (slice(None), slice(None))
    m = c.surface(everything, joined_to_edge(f > 0), broad + small * 3.0 + noise(shape, 2.5, seed + 3) * 1.4, colors)
    if moss is not None:
        up = -normals(broad)[..., 1] + (fbm(shape, 13, seed + 6) - 0.5) * 2.0
        grow = m & (up > 0.72)
        c.mat[grow] = c.material(moss)
        c.n[grow] = tilt(normals(broad), noise(shape, 2.2, seed + 7) * 3)[grow]
    return m


def vines(c, n, seed, colors, longest=46):
    """Strands hanging from overhangs, brighter toward the tip."""
    rng = np.random.default_rng(seed)
    solid = c.id > 0
    under = solid & ~shift(solid, 0, -1, True)
    ys, xs = np.nonzero(under)
    if not len(xs):
        return
    c.new()
    mat = c.material(colors)
    for i in rng.integers(0, len(xs), n):
        x, y, length = xs[i], ys[i], int(longest * rng.uniform(0.15, 1) ** 2) + 3
        for k in range(length):
            if y + k >= c.h or (k > 2 and solid[y + k, x]):
                break
            t = k / length
            if t > 0.6 and k % 3 == 2:  # breaks up into beads
                continue
            _speck(c, x, y + k, mat, -0.1 + 0.75 * t**2)


def _speck(c, x, y, mat, bright):
    """One art pixel with its own brightness."""
    if 0 <= x < c.w and 0 <= y < c.h:
        c.id[y, x], c.mat[y, x], c.tex[y, x] = c.next_id, mat, bright
        c.z[y, x] = max(c.z[y, x], -200) + 0.5
        c.n[y, x] = (0, 0, 1)


def polyps(c, spots, seed, palette):
    """Colonies of tiny glowing animals on solid ground: (x, y, radius) each."""
    rng = np.random.default_rng(seed)
    for i, (x, y, r) in enumerate(spots):
        colors = palette[i % len(palette)]
        mat = c.material(colors)
        for _ in range(int(r * r * 0.55)):
            a, d = rng.uniform(0, math.tau), r * rng.random() ** 0.8
            px, py = int(x + math.cos(a) * d * 1.3), int(y + math.sin(a) * d * 0.8)
            for qx in (px, px + 1) if rng.random() < 0.45 else (px,):
                if 0 <= qx < c.w and 0 <= py < c.h and c.id[py, qx] > 0:
                    c.mat[py, qx] = mat
                    c.tex[py, qx] = rng.uniform(0.15, 0.75)


def branch_coral(c, x, y, size, colors, z=0, seed=0, spread=1.0, thick=0.075):
    """Staghorn: forking rounded branches growing in all directions."""
    c.new()
    rng = np.random.default_rng(seed)

    def grow(px, py, zz, a, ln, r, d):
        q = px + math.cos(a) * ln, py - math.sin(a) * ln
        qz = zz + ln * rng.uniform(-0.55, 0.65)
        r2 = max(r * 0.80, 1.3)
        last = d == 0
        tex = lambda t: -0.05 + 0.03 * (4 - d) + (0.20 * t**2 if last else 0)
        c.limb((px, py), q, r, r2, zz, colors, tex=tex, z2=qz)
        if last:
            return
        for sgn in (-1, 1) if rng.random() < 0.8 else (-1, 0, 1):
            na = a + sgn * rng.uniform(0.28, 0.55) * spread
            na = np.clip(na, 0.25, math.pi - 0.25)
            grow(*q, qz, na, ln * rng.uniform(0.62, 0.84), r2, d - 1)

    for a in (2.15, 1.75, 1.35, 0.95):
        a = math.pi / 2 + (a - math.pi / 2 + rng.uniform(-0.1, 0.1)) * spread
        foot = x + math.cos(a) * size * 0.10
        grow(foot, y, z + rng.uniform(-3, 5), a, size * 0.30, size * thick, 4)


def brain_coral(c, x, y, r, colors, z=0, seed=0):
    """Dome with deep winding grooves."""
    c.new()

    def bump(u, v):
        f = noise(u.shape, max(r * 0.30, 5), seed) - 0.5
        g = np.sin(u * r * 0.75 + f * 9 + np.sin(v * r * 0.30 + f * 6) * 1.6)
        return np.clip(g * 1.4, -1, 0.7) * 1.1

    tex = lambda u, v: np.where(bump(u, v) < -0.55, -0.16, 0.0)
    c.ball(x, y - r * 0.18, z - r * 0.3, r, r * 0.88, colors, tex=tex, bump=bump, floor=y, rz=r * 0.9)


def fan_coral(c, x, y, size, colors, z=0, seed=0, lean=0.0):
    """Flat lace: many thin forks filling a fan."""
    c.new()
    rng = np.random.default_rng(seed)
    top = {}

    def grow(px, py, a, ln, d):
        q = px + math.cos(a) * ln, py - math.sin(a) * ln
        r = 0.36 + d * 0.24
        c.limb((px, py), q, r + 0.2, r, z, colors, tex=lambda t: 0.10 - d * 0.045, z2=z + (seed % 3 - 1) * 2)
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
        c.limb((bx, y), (tx, ty), r * 0.72, r, zz, colors, tex=lambda t: 0.08 * t - 0.03)
        c.ball(tx, ty, zz + r, r * 1.12, r * 0.55, colors[-2:], dark=colors[0])
        c.ball(tx, ty + 0.5, zz + r + 9, r * 0.70, r * 0.32, colors[:1], dark=colors[0])


def table_coral(c, x, y, w, h, colors, z=0, seed=0):
    """Stacked flat plates on a stem."""
    c.new()
    c.limb((x, y), (x + 1, y - h), w * 0.09, w * 0.13, z - 6, colors[:4])
    for dx, k, dy in ((-0.16, 0.62, 0.52), (0.0, 1.0, 1.0)):
        c.new()
        px, py, rx = x + dx * w, y - h * dy, w * 0.5 * k
        tex = lambda u, v: np.where(v > 0.15, -0.16, 0.05) + 0.05 * np.sin(u * rx * 0.9)
        c.ball(px, py, z - 4 + 4 * k, rx, max(rx * 0.21, 3), colors, tex=tex, rz=rx * 0.6)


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
            c.limb(p, q, 1.7, 1.6, zz, colors, tex=lambda t: -0.08 + 0.06 * k)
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
            c.limb((px, py), q, r, r * 0.94, zz, colors, tex=lambda _: -0.12 + 0.22 * t)
            px, py = q


def starfish(c, x, y, r, colors, z=0):
    c.new()
    for i in range(5):
        a = math.pi / 2 + i * math.tau / 5 + 0.2
        c.limb((x, y), (x + math.cos(a) * r, y - math.sin(a) * r * 0.62), r * 0.32, r * 0.13, z, colors)


def plant(c, fn, x, y, size, *args, front=True, half=None, **kw):
    """Draws a part so that it always grows out of what is already there.

    The base is lowered onto solid matter, takes its depth and gets a crust.
    With front off the part stands behind its support, which hides the base."""
    half = half or size * BASE[fn]
    y, depth = c.seat(x, y, half)
    colors = next(a for a in args if isinstance(a, np.ndarray))
    # in front of everything its lower part grows past
    box = c.box(x - half * 1.5, y - size * 0.45, x + half * 1.5, y)
    behind = c.z[box][c.id[box] > 0]
    top = np.percentile(behind, 97) if behind.size else depth
    z = max(depth, min(top, depth + 30)) + size * 0.12 + 2 if front else -30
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
            c.ball(fx, fy, z + 1, half * 0.26 * r + 0.9, 1.7 * r + 0.5, colors[1:5])
    return first, c.next_id


def scatter(c, spots, colors, seed=0):
    """Small growth filling bare places: (x, y, size) each."""
    kinds = (branch_coral, brain_coral, tube_sponge, fan_coral, anemone)
    rng = np.random.default_rng(seed)
    for i, (x, y, size) in enumerate(spots):
        fn = kinds[int(rng.integers(len(kinds)))]
        k = 0.45 if fn is brain_coral else 1
        plant(c, fn, x, y, size * k, colors[i % len(colors)], seed=seed + i)


def pebbles(c, x0, x1, y0, y1, n, seed, colors=ROCK):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        c.new()
        r = rng.uniform(1.8, 5)
        px, py = rng.uniform(x0, x1), rng.uniform(y0, y1)
        _, depth = c.seat(px, py, 1)
        c.ball(px, py, depth - r * 0.2, r * 1.3, r * 0.85, colors, rough=0.12, seed=int(px))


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
