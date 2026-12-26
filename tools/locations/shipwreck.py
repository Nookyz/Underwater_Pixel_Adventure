"""Builds the inside of the sunken ship.   python tools/locations/shipwreck.py [part ...]

The hold is a tunnel seen from inside. Every pixel looks at one point of the
hull: `s` is the size of the cross-section there (1 is near, 0 is infinitely
far) and `angle` tells where around the hull it is. Coordinates are art pixels.
"""

import math
import sys

import numpy as np
from PIL import Image

import reef_parts as P
from canvas import Canvas, facets, fbm, haze, joined_to_edge, noise, normals, ramp, save_parts, shift, unit
from coral_reef import H, MX, MY, W, WATER, view


WOOD = ramp("#0e0c28", "#1f1838", "#3a2747", "#63404f", "#95644f", "#cf9a68", "#f4d59c")
IRON = ramp("#0d1230", "#1b2547", "#2f4163", "#4f6a88", "#86a6b6", "#cfe6e0")
ROPE = ramp("#2a1a38", "#543548", "#8c6450", "#c49a66", "#f0d598")
SAND = ramp("#10153a", "#1d2752", "#31406f", "#54638c", "#8c8f9e", "#d0c4a4", "#f6ecc4")
CRAB = ramp("#2e0c34", "#5e1540", "#a32445", "#e24a42", "#ff8450", "#ffc27a", "#ffe9b4")
DEEP = "#1a5f92"  # what far things dissolve into

CX, CY = 330, 182  # the point where the hull converges, in the view
RX, RY = 306, 236  # half size of the cross-section at s = 1
FLOOR = 150  # height of that point above the sand at s = 1
END = 0.23  # the hull is broken off here
DEPTH = 200  # canvas depth of s = 1
RIBS = (1.16, 0.86, 0.64, 0.475, 0.355, 0.27)
PLANKS = 58


def grain(u, v, seed):
    """Smooth noise at any coordinates, not only on the pixel grid."""
    g = np.random.default_rng(seed).random((64, 64))
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    at = lambda a, b: g[a % 64, b % 64]
    top = at(iv, iu) * (1 - fu) + at(iv, iu + 1) * fu
    return top * (1 - fv) + (at(iv + 1, iu) * (1 - fu) + at(iv + 1, iu + 1) * fu) * fv


class Hold:
    """Geometry of the hull for every pixel of a canvas."""

    def __init__(self, c):
        self.x, self.y = c.X - MX - CX, c.Y - MY - CY
        p = 2.5
        self.s = (np.abs(self.x / RX) ** p + np.abs(self.y / RY) ** p) ** (1 / p) + 1e-6
        self.angle = np.arctan2(self.y / RY, self.x / RX)  # 0 right, -pi/2 up
        self.floor = self.y / FLOOR
        self.far = np.log(1 / self.s)
        self.out = unit(np.stack([self.x / RX**2, self.y / RY**2, np.zeros(self.x.shape)], -1))


def torn(h, holes, seed):
    """Missing boards. Each board breaks off at its own place."""
    turn = (h.angle / math.tau * PLANKS) % PLANKS
    board = np.floor(turn).astype(int)
    rng = np.random.default_rng(seed)
    jag, jag2 = rng.uniform(-1, 1, PLANKS), rng.uniform(-1, 1, (PLANKS, 24))
    middle = (board + 0.5) / PLANKS * math.tau
    splinter = 0.05 * np.abs(turn % 1 - 0.5 - 0.3 * jag[board])
    gone = np.zeros(h.s.shape, bool)
    for angle, half, far, reach in holes:
        a = np.abs((middle - angle + math.pi) % math.tau - math.pi) / half
        d = (h.far - far + 0.09 * jag[board] + splinter) / reach
        gone |= a**2 + d**2 < 1
    # the deck above is open, wider here and narrower there
    piece = np.clip(((h.far + 0.6) * 7 + jag[board] * 2).astype(int), 0, 23)
    up = np.abs((middle + math.pi / 2 + math.pi) % math.tau - math.pi)
    gone |= up < 0.50 + 0.20 * jag2[board, piece]
    return gone, turn, board


HOLES = (  # angle, half width, distance, half length
    (math.pi, 0.34, 0.17, 0.27),  # the way back to the reef
    (0.10, 0.17, 0.02, 0.13), (-0.42, 0.13, 0.36, 0.12), (0.22, 0.13, 0.62, 0.13),
    (math.pi + 0.42, 0.12, 0.62, 0.14), (math.pi - 0.18, 0.13, 0.86, 0.12), (-0.05, 0.12, 0.95, 0.12),
)  # fmt: skip


def by_distance(c, mask, z, n, colors, tex, h, s, far_color=DEEP):
    """Draw in bands, each farther one closer to the color of the water."""
    everything = (slice(None), slice(None))
    band = np.clip(np.floor(np.log(1.05 / np.maximum(s, 1e-3)) / 0.21), 0, 7).astype(int)
    done = np.zeros(mask.shape, bool)
    for k in range(8):
        done |= c.put(everything, mask & (band == k), z, n, haze(colors, far_color, k * 0.088), tex)
    return done


def hull(c, h):
    gone, turn, board = torn(h, HOLES, 5)
    rng = np.random.default_rng(9)
    tone = rng.uniform(-0.5, 0.5, (PLANKS, 16))
    piece = np.clip(((h.far + 0.6) * 4 + rng.random(PLANKS)[board] * 3).astype(int), 0, 15)
    across = turn % 1
    streaks = grain(turn * 6, h.far * 7 + board * 3.7, 3) - 0.5
    wide = h.s * 30  # width of a board on the screen
    seam = np.minimum(across, 1 - across) * wide < 0.75
    edge = shift(gone, 1, 0, False) | shift(gone, -1, 0, False) | shift(gone, 0, 1, False)
    n = unit(-h.out + np.array([0, 0, 0.55]))
    side = np.stack([-h.out[..., 1], h.out[..., 0], np.zeros(turn.shape)], -1)
    n = unit(n + side * ((across - 0.5) * 0.55 + streaks * 0.5)[..., None])
    z = h.s * DEPTH + streaks * 1.5
    tex = tone[board, piece] * 0.13 + streaks * 0.26 - seam * 0.30 + edge * 0.16
    c.new()
    boards = joined_to_edge((h.s > END) & ~gone)  # nothing hangs in the water by itself
    by_distance(c, boards, z, n, WOOD, tex, h, h.s)


def ribs(c, h):
    """Curved frames of the hull, broken off at the top."""
    rng = np.random.default_rng(14)
    for i, size in enumerate(RIBS):
        c.new()
        q = (h.s / size - 0.955) / 0.045
        inside = np.abs(q) < 1
        away = np.abs((h.angle + math.pi / 2 + math.pi) % math.tau - math.pi)
        right = np.cos(h.angle) > 0
        stop = np.where(right, rng.uniform(0.40, 0.78), rng.uniform(0.40, 0.78))
        inside &= away > stop + 0.06 * np.sin(q * 5 + i)
        if i == 1:  # crushed where the hole to the reef is
            inside &= ~((np.abs(np.abs(h.angle) - math.pi) < 0.30) & ~right)
        round_ = np.sqrt(np.clip(1 - q * q, 0, 1))
        n = unit(h.out * q[..., None] + np.array([0, 0, 1]) * (round_ + 0.25)[..., None])
        streaks = grain(q * 2.2 + i * 9, h.angle * 22, 31) - 0.5
        z = size * DEPTH + 6 + round_ * 7 * size
        s = np.full(h.s.shape, size)
        by_distance(c, inside, z, n, WOOD, streaks * 0.30 + 0.05, h, s)
        # iron bolts
        for a in np.arange(-0.55, 3.8, 0.42):
            r = size * 0.955
            k = (abs(math.cos(a)) ** 2.5 + abs(math.sin(a)) ** 2.5) ** (-1 / 2.5)
            x, y = CX + RX * r * k * math.cos(a), CY + RY * r * k * math.sin(a)
            px, py = int(x + MX), int(y + MY)
            if 0 <= px < W and 0 <= py < H and inside[py, px] and size > 0.4:
                c.ball(px, py, size * DEPTH + 14, 1.8 * size + 0.4, 1.8 * size + 0.4, IRON)


def beam(c, a, b, r, s, seed):
    """Loose timber with splintered ends."""
    rng = np.random.default_rng(seed)
    c.new()
    tone = haze(WOOD, DEEP, max(0, math.log(1.05 / s) / 0.21) * 0.088)
    a, b = view(*a), view(*b)
    z = s * DEPTH + 16
    streak = lambda t: 0.10 * np.sin(t * 9 + seed) + 0.04
    c.limb(a, b, r, r * 0.92, z, tone, tex=streak)
    for _ in range(4):  # splinters
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + rng.uniform(-0.25, 0.25)
        o = rng.uniform(-0.6, 0.6) * r
        p = b[0] - math.sin(ang) * o, b[1] + math.cos(ang) * o
        ln = r * rng.uniform(1.2, 3.2)
        c.limb(p, (p[0] + math.cos(ang) * ln, p[1] + math.sin(ang) * ln), r * 0.42, 0.3, z + 1, tone, tex=lambda t: 0.12)


def beams(c):
    """Remains of the deck on both sides of the opening."""
    rng = np.random.default_rng(4)
    for i, size in enumerate(RIBS[1:5]):
        y = CY - RY * size * 0.80
        for sign in (-1, 1):
            wall = CX + sign * RX * size * 0.72
            tip = CX + sign * RX * size * rng.uniform(0.20, 0.42)
            beam(c, (wall, y), (tip, y + rng.uniform(-9, 14) * size), 6.0 * size + 0.6, size, i * 2 + sign + 7)


def sand(c, h):
    near = np.clip(h.floor, 1e-3, None)
    across = h.x / near / 60  # position on the real floor
    along = 1 / near
    lumps = fbm(h.x.shape, 40, 12) - 0.5
    warp = grain(across * 1.4, along * 3, 8) * 2.4
    ripple = np.sin(along * 26 + across * 1.2 + warp * 3) * 1.1 * np.clip(near * 1.3 - 0.2, 0, 1)
    ripple *= 0.35 + grain(across * 1.1 + 9, along * 2.5, 17)
    piled = near + np.clip(np.abs(h.x) / RX - 0.42 * near, 0, 1) * 0.34  # heaped along the walls
    s = np.maximum(piled, 1e-3)
    m = (h.y > 0) & (s > END) & (s > h.s * 0.93)
    direction = normals(np.clip(h.y, 0, None) * 0.38 + ripple + lumps * 22)
    # daylight falls through the open deck onto the middle
    pool = 0.24 * np.exp(-((h.x / 150) ** 2) - ((h.y - 92) / 62) ** 2)
    c.new()
    done = by_distance(c, m, s * DEPTH + lumps * 9, direction, SAND, 0.05 + pool, h, s, "#1f78a4")
    c.floor |= done


def barrel_up(c, x, y, r, tall, z, tone=WOOD, lid=True, seed=0):
    """Barrel standing on (x, y)."""
    c.new()
    s = c.box(x - r * 1.3, y - tall - r, x + r * 1.3, y + r * 0.5)
    X, Y = c.X[s] - x, c.Y[s]
    sag = lambda u: r * 0.30 * np.sqrt(np.clip(1 - u * u, 0, 1))
    u0 = np.clip(X / r, -1, 1)
    t = (y - Y + sag(u0)) / tall  # 0 at the foot, 1 at the rim
    wide = r * (1 + 0.17 * (1 - (2 * np.clip(t, 0, 1) - 1) ** 2))
    u = X / wide
    inside = (np.abs(u) < 1) & (t > 0) & (t < 1)
    turn = np.arcsin(np.clip(u, -1, 1)) / math.pi * 9 + 20.3
    stave = np.floor(turn).astype(int)
    tone_of = np.random.default_rng(seed).uniform(-0.5, 0.5, 64)
    seam = np.abs(turn % 1 - 0.5) > 0.43
    streaks = grain(turn * 5, Y / 14 + stave * 5, seed + 2) - 0.5
    n = unit(np.stack([u, (2 * np.clip(t, 0, 1) - 1) * -0.18, np.sqrt(np.clip(1 - u * u, 0.02, 1))], -1))
    zz = z + r * n[..., 2]
    c.put(s, inside, zz, n, tone, tone_of[stave % 64] * 0.14 + streaks * 0.28 - seam * 0.24)
    for a, b in ((0.07, 0.16), (0.30, 0.37), (0.64, 0.71), (0.86, 0.95)):
        c.put(s, inside & (t > a) & (t < b), zz + 1.5, n, IRON, 0.02)
    if lid:
        c.new()
        top = y - tall
        planks = lambda uu, vv: np.where(np.abs((uu * 3.5) % 1 - 0.5) > 0.42, -0.25, 0.06)
        c.ball(x, top, z + 2, r, r * 0.30, IRON, rz=1)
        c.ball(x, top + 0.3, z + 4, r * 0.86, r * 0.23, tone, tex=planks, rz=1)


def barrel_down(c, x, y, r, dx, dy, z, opened=None, tone=WOOD, seed=0):
    """Barrel lying with its lid toward the viewer; (dx, dy) leads to its back."""
    c.new()
    a, b = (x + dx, y + dy), (x, y)
    p = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    fat = lambda t: r * (0.90 + 0.16 * (1 - (2 * t - 1) ** 2))
    steps = 10
    for i in range(steps):
        t0, t1 = i / steps, (i + 1) / steps
        iron = i in (1, 4, 8)
        k = 1.03 if iron else 1.0
        c.limb(p(t0), p(t1), fat(t0) * k, fat(t1) * k, z + i * 3, IRON if iron else tone,
               tex=lambda t: 0.05 * math.sin(i * 2.1 + seed))
    s = c.box(x - r, y - r, x + r, y + r)
    X, Y = c.X[s] - x, c.Y[s] - y
    d = np.hypot(X, Y) / (r * 0.95)
    flat = lambda nx, ny, nz: np.broadcast_to(unit(np.array([nx, ny, nz], float)), (*X.shape, 3))
    front = z + steps * 3 + r + 2
    c.new()
    rim = unit(np.stack([X / r * 0.9, Y / r * 0.9, np.full(X.shape, 0.8)], -1))
    c.put(s, d < 1, np.full(X.shape, front), rim, IRON, 0.05)
    lid = d < 0.84
    if opened:  # dark inside, lit a little at the bottom
        hollow = unit(np.stack([-X / r, -Y / r, np.full(X.shape, 0.35)], -1))
        c.new()
        c.put(s, lid, np.full(X.shape, front + 1.0), hollow, tone[:4], -0.12 + 0.25 * (Y > r * 0.35))
        return
    plank = np.floor((X + 200) / (r * 0.36)).astype(int)
    seam = ((X + 200) % (r * 0.36)) < 1
    tones = np.random.default_rng(seed + 5).uniform(-0.5, 0.5, 2000)
    streaks = grain(X / 1.8 + plank * 7, Y / 9, seed + 6) - 0.5
    c.new()
    c.put(s, lid, np.full(X.shape, front + 1.0), flat(0, -0.45, 0.8), tone,
          tones[plank] * 0.16 + streaks * 0.30 - seam * 0.28 + 0.04)
    c.new()  # crossbar with a handle
    c.limb((x - r * 0.62, y + 1), (x + r * 0.62, y + 1), r * 0.12, r * 0.12, front + 2, tone, tex=lambda t: 0.10)
    c.ball(x, y + 1, front + 6, r * 0.13, r * 0.13, IRON)


def rope(c, points, r, z):
    """Twisted rope along the points."""
    c.new()
    for i, (a, b) in enumerate(zip(points, points[1:])):
        za, zb = (z(a), z(b)) if callable(z) else (z, z)
        c.limb(a, b, r, r, za, ROPE, z2=zb, tex=lambda t: 0.16 if i % 2 else -0.10)


def coil(c, x, y, r, z):
    for k in range(4):
        rr = r * (1 - 0.13 * k)
        pts = [(x + math.cos(a) * rr, y - k * 1.7 + math.sin(a) * rr * 0.36) for a in np.linspace(0, math.tau, int(rr * 2.2))]
        rope(c, pts, 1.7, lambda p, k=k: z + (p[1] - y) * 1.4 + k * 3)


def chain(c, points, z):
    for i, (a, b) in enumerate(zip(points, points[1:])):
        c.new()
        if i % 2:  # links seen from the side
            c.limb(a, b, 0.8, 0.8, z, IRON, tex=lambda t: -0.05)
        else:  # and from above, open in the middle
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            c.ball(x, y, z + 1, 3.3, 2.3, IRON, tex=lambda u, v: 0.22, rz=1)
            c.ball(x, y, z + 3, 1.3, 0.8, IRON[:1], rz=0.5)


def on_wood(c, x, y, r):
    """Depth of the wall if solid wood lies under the whole spot."""
    s = c.box(x - r, y - r, x + r, y + r)
    if s[0].stop <= s[0].start or s[1].stop <= s[1].start or (c.id[s] == 0).any() or c.floor[s].any():
        return None
    return float(c.z[s].max())


def barnacles(c, x, y, r, n, seed):
    """Colony of small shells grown onto the wood, dense in the middle."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        a, d = rng.uniform(0, math.tau), r * (i / n) ** 0.6
        px, py = x + math.cos(a) * d * 1.2, y + math.sin(a) * d
        size = rng.uniform(1.6, 3.4) * (1.15 - 0.45 * i / n) * (0.7 + r / 26)
        z = on_wood(c, px, py, size)
        if z is None:
            continue
        c.new()
        ribbed = lambda u, v: 0.10 * np.sin(np.arctan2(v, u) * 7) - 0.04
        c.ball(px, py, z - size * 0.3, size * 1.15, size, P.CREAM, tex=ribbed)
        c.ball(px + 0.2, py - size * 0.15, z + size, size * 0.46, size * 0.38, IRON[:2], rz=0.5)


def fan_shell(c, x, y, r, turn, z, colors):
    """Scallop: ribs spreading from the hinge."""
    c.new()
    for k, a in enumerate(np.linspace(-1.05, 1.05, 7)):
        far = r * (1.0 - 0.13 * abs(a) ** 2)
        tip = x + math.sin(a + turn) * far, y - math.cos(a + turn) * far
        c.limb((x, y), tip, r * 0.10, r * 0.21, z + 2 - abs(a), colors, tex=lambda t, k=k: 0.10 * np.sin(t * 14) - 0.03 * (k % 2))
    c.limb((x - math.cos(turn) * r * 0.24, y - math.sin(turn) * r * 0.24), (x + math.cos(turn) * r * 0.24, y + math.sin(turn) * r * 0.24), r * 0.13, r * 0.13, z + 3, colors)


def wall_shell(c, x, y, r, turn, colors):
    z = on_wood(c, x, y - r * 0.5, r * 0.8)
    if z is None:
        print("no wood for a shell at", x - MX, y - MY)
        return
    for sign in (-1, 1):  # crust that holds the hinge
        c.new()
        c.ball(x + sign * r * 0.35, y + 0.8, z - 0.5, r * 0.36, r * 0.24, P.CREAM[:3], rough=0.2, seed=int(x))
    fan_shell(c, x, y, r, turn, z, colors)


def wheel(c, x, y, r, lean, z, sand_line):
    """Steering wheel leaning in the sand, buried below sand_line."""
    keep = {n: getattr(c, n).copy() for n in ("id", "z", "n", "tex", "mat", "dark", "floor")}

    def at(a, k):
        px, py = math.cos(a) * r * k * 0.66, math.sin(a) * r * k
        return x + px * math.cos(lean) - py * math.sin(lean), y + px * math.sin(lean) + py * math.cos(lean)

    for i in range(8):
        a = 0.25 + i * math.tau / 8
        c.new()
        c.limb(at(a, 0.1), at(a, 1.0), 1.7, 1.9, z, WOOD, tex=lambda t: 0.10)
        c.limb(at(a, 1.05), at(a, 1.2), 1.6, 2.5, z + 2, WOOD, tex=lambda t: 0.12)
        c.limb(at(a, 1.2), at(a, 1.40), 2.5, 1.7, z + 2, WOOD, tex=lambda t: 0.14)
    c.new()
    for i in range(44):
        a = i / 44 * math.tau
        c.limb(at(a, 1), at(a + math.tau / 44, 1), 3.6, 3.6, z + 5, WOOD, tex=lambda t: 0.08)
    for i in range(8):  # plates where the spokes meet the rim
        c.ball(*at(0.25 + i * math.tau / 8, 1), z + 10, 1.5, 1.5, IRON)
    c.new()
    c.ball(x, y, z + 4, 6.6, 7.5, WOOD, rz=5)
    c.ball(x, y, z + 10, 3.0, 3.4, IRON)
    # everything below the sand comes back as it was
    line = sand_line + 2.4 * np.sin(c.X[0] / 9) + 1.2 * np.sin(c.X[0] / 3.7)
    under = (c.Y > line[None]) & (np.abs(c.X - x) < r * 1.6)
    for name, old in keep.items():
        getattr(c, name)[under] = old[under]
    c.tex[under & (c.Y < line[None] + 2)] += 0.12  # sand heaped against the rim


def anchor(c, x, y, size, z, tone):
    c.new()
    top = x - size * 0.55, y - size * 0.85
    c.limb((x, y), top, size * 0.075, size * 0.06, z, tone)
    c.limb((top[0] - size * 0.24, top[1] + size * 0.30), (top[0] + size * 0.34, top[1] - size * 0.02), size * 0.05, size * 0.05, z + 1, tone)
    for sign in (-1, 1):
        q = (x, y)
        for k in range(1, 6):
            a = 0.55 + sign * k * 0.27 + math.pi / 2 * 0
            t = x + math.sin(a - 0.55) * size * 0.62 + (1 - math.cos(a - 0.55)) * -size * 0.25, y - (1 - math.cos(a - 0.55)) * size * 0.62 - math.sin(a - 0.55) * size * 0.25
            c.limb(q, t, size * 0.07, size * 0.06, z + 1, tone)
            q = t


# --------------------------------------------------------------------- layers
def outside():
    """Open water seen through the holes."""
    X, Y = np.meshgrid(np.arange(W) - MX, np.arange(H) - MY)
    d = np.hypot((X - CX) / 300, (Y + 30) / 250) + (fbm(X.shape, 60, 3) - 0.5) * 0.34
    d = np.minimum(d, np.hypot((X - CX) / 90, (Y - 170) / 84) * 0.42 + 0.34 + (fbm(X.shape, 26, 7) - 0.5) * 0.5)  # glow behind the broken end
    v = np.clip(d + facets(X.shape, 30, 8) * 0.06, 0, 0.999)
    a = np.full((H, W, 4), 255, np.uint8)
    a[..., :3] = WATER[(v * len(WATER)).astype(int)]
    back = Image.fromarray(a)
    c = Canvas(W, H)
    c.key, c.ambient, c.shadow = (*view(CX, 20), 240, 0.8), 0.22, 0
    stone, moss = haze(P.ROCK, "#256ca0", 0.50), haze(P.MOSS, "#2a8cac", 0.45)
    for x, y, w, h, seed in ((70, 300, 170, 150, 3), (600, 300, 190, 170, 4)):
        P.rock(c, *view(x, y), w, h, 0, seed, stone, moss)
    # rocks beyond the broken end, with a passage between them
    for x, y, w, h, seed in ((276, 226, 52, 78, 5), (390, 226, 56, 70, 6), (330, 226, 60, 14, 7)):
        P.rock(c, *view(x, y), w, h, 10, seed, haze(P.ROCK, "#256ca0", 0.42), moss)
    for i, (x, y, size, colors) in enumerate(((104, 226, 34, P.PURPLE), (66, 206, 30, P.PINK), (590, 190, 36, P.PURPLE))):
        P.plant(c, P.branch_coral, *view(x, y), size, haze(colors, "#2c62a4", 0.40), seed=i)
    back.alpha_composite(c.image())
    return back


def rooted(c, x, y, half):
    """Lower the spot until sand lies under the whole base: nothing grows on wood."""
    x0, x1 = max(int(x - half) - 1, 0), min(int(x + half) + 2, c.w)
    for row in range(int(y), c.h - 3):
        if c.floor[row : row + 3, x0:x1].all():
            return x, row
    raise AssertionError(f"no sand at x={x - MX}, y={y - MY}")


def inside_canvas():
    c = Canvas(W, H)
    h = Hold(c)
    c.key, c.ambient = (*view(CX, 6), 215, 1.12), 0.15
    c.shadow = 0.16
    c.lights = [
        (*view(70, 188), 50, 0.8, "#38d8dc"), (*view(CX, 196), 60, 0.5, "#38d8dc"),
        (*view(584, 300), 34, 0.8, "#ff3c9c"), (*view(60, 312), 34, 0.7, "#a070ff"),
    ]  # fmt: skip
    hull(c, h)
    ribs(c, h)
    beams(c)
    sand(c, h)
    floor = lambda y: (y - CY) / FLOOR * DEPTH
    for x, y, r, n, seed in (
        (52, 62, 11, 13, 1), (140, 92, 9, 11, 2), (186, 126, 6, 8, 3), (100, 268, 8, 9, 4), (206, 222, 5, 7, 5),
        (498, 116, 8, 10, 6), (612, 60, 12, 14, 7), (560, 236, 9, 10, 8), (586, 130, 11, 13, 9), (462, 172, 6, 8, 10),
        (524, 60, 8, 9, 11), (24, 190, 8, 9, 12), (90, 128, 7, 8, 13), (150, 214, 6, 7, 14),
    ):  # fmt: skip
        barnacles(c, *view(x, y), r, n, seed)
    for x, y, r, turn, colors, seed in (
        (70, 82, 8, 0.3, P.PINK, 1), (160, 74, 6, -0.4, P.CREAM, 2), (620, 92, 8, -0.5, P.YELLOW, 3),
        (512, 152, 6, 0.4, P.PURPLE, 4), (574, 252, 7, 0.2, P.PINK, 5), (478, 100, 5, -0.2, P.CREAM, 6),
    ):  # fmt: skip
        wall_shell(c, *view(x, y), r, turn, colors)
    # far end
    far = haze(IRON, DEEP, 0.35)
    anchor(c, *view(262, 262), 34, floor(262) + 8, far)
    beam(c, (404, 236), (356, 250), 2.6, 0.45, 41)
    # timbers fallen from the deck
    beam(c, (214, 262), (268, 287), 4.2, 0.72, 44)
    barrel_down(c, *view(494, 292), 17, 13, -9, floor(300), tone=haze(WOOD, DEEP, 0.06), seed=5)
    coil(c, *view(412, 334), 27, floor(340))
    tail = [view(x, y) for x, y in zip(np.linspace(436, 474, 16), 336 - 9 * np.sin(np.linspace(0, 2.6, 16)) + np.linspace(0, 4, 16))]
    rope(c, tail, 1.7, floor(344))
    links = [view(x, y) for x, y in zip(np.linspace(200, 268, 18), 324 + 6 * np.sin(np.linspace(0, 6.5, 18)))]
    chain(c, links, floor(330) + 2)
    # growth
    wheel(c, *view(532, 313), 34, 0.62, floor(334) + 10, view(0, 326)[1])
    items = (
        (P.branch_coral, 122, 316, 30, P.PINK), (P.grass, 214, 268, 26, P.TEAL), (P.fan_coral, 234, 264, 22, P.PURPLE),
        (P.grass, 424, 262, 26, P.TEAL), (P.branch_coral, 590, 326, 36, P.PINK), (P.grass, 572, 342, 34, P.GREEN),
        (P.brain_coral, 612, 346, 17, P.PURPLE), (P.anemone, 62, 330, 24, P.PURPLE), (P.grass, 96, 340, 40, P.GREEN),
        (P.tube_sponge, 112, 350, 22, P.YELLOW), (P.brain_coral, 48, 350, 13, P.PINK),
    )  # fmt: skip
    for i, (fn, x, y, size, colors) in enumerate(items):
        x, y = rooted(c, *view(x, y), size * P.BASE[fn])
        P.plant(c, fn, x, y, size, colors, seed=i + 3)
    rng = np.random.default_rng(6)
    for _ in range(16):
        x, y = view(rng.uniform(190, 560), rng.uniform(290, 352))
        c.new()
        r = rng.uniform(1.5, 4)
        c.ball(x, y, c.seat(x, y, 1)[1] - r * 0.2, r * 1.3, r * 0.85, P.ROCK, rough=0.12, seed=int(x))
    # shade under the separate sprites: crab, barrel and wheel
    for x, y, rx, ry in ((330, 271, 56, 9), (162, 344, 38, 8), (452, 294, 26, 6), (346, 347, 15, 4)):
        d = ((c.X - x - MX) / rx) ** 2 + ((c.Y - y - MY) / ry) ** 2
        c.tex[c.floor] -= (0.12 * (d < 1) + 0.12 * (d < 0.6))[c.floor]
    c.outline(outer=False)
    return c


def inside():
    return inside_canvas().image()


def foreground():
    """Nearest frame of the hull, almost black."""
    c = Canvas(W, H)
    h = Hold(c)
    c.key, c.ambient, c.shadow = (*view(CX, 90), 170, 0.62), 0.04, 0
    dark = ramp("#05061a", "#080a24", "#0d1034", "#171a50", "#33308a", "#6a55c8")
    f = h.s + (noise(h.s.shape, 26, 4) - 0.5) * 0.05 + facets(h.s.shape, 16, 6) * 0.018
    f = np.maximum(f, h.floor * 0.86 + np.abs(h.x) / RX * 0.13 + (noise(h.s.shape, 30, 5) - 0.5) * 0.10)
    c.new()
    c.surface((slice(None), slice(None)), f > 1.17, 60 + np.clip(f - 1.17, 0, 0.3) * 160, dark)
    return c.image()


# ------------------------------------------------------------------- objects
def lamp(c, w, power=0.80, ambient=0.20):
    """Light for separate sprites: like in the hold, but a bit clearer."""
    c.key, c.ambient, c.shadow = (w * 0.45, -70, 210, power), ambient, 0.10


def barrel(opened):
    c = Canvas(72, 62)
    lamp(c, 72)
    barrel_down(c, 29, 34, 24, 17, -9, 0, opened=opened, seed=3)
    c.outline()
    return c.image()


BRASS = ramp("#2a1836", "#5a3440", "#96603e", "#d09a48", "#f6d070", "#fff4b8")


def bell(swing):
    """Ship's bell hanging from the top middle of its picture."""
    c = Canvas(48, 46)
    lamp(c, 48, 1.0, 0.26)
    a = swing * 0.42
    at = lambda side, down: (24 + math.sin(a) * down + math.cos(a) * side, 1 + math.cos(a) * down - math.sin(a) * side)
    c.new()
    c.limb(at(0, 0), at(0, 12), 1.1, 1.1, 0, ROPE)
    c.new()
    beat = -swing * 5
    c.ball(*at(beat, 36), -2, 2.8, 2.8, IRON)
    c.new()
    c.ball(*at(0, 13), 1, 2.6, 2.6, BRASS)
    for d0, d1, r0, r1 in ((15, 19, 5, 8), (19, 27, 8, 9), (27, 32, 9, 12), (32, 33.5, 12.5, 12.5)):
        steps = 6
        for k in range(steps):
            f0, f1 = k / steps, (k + 1) / steps
            down, rr = d0 + (d1 - d0) * f0, r0 + (r1 - r0) * f0
            p, q = at(-rr + 2, down), at(rr - 2, down)
            c.limb(p, q, 2, 2, 4, BRASS, tex=lambda t, d=down: 0.42 - 1.15 * np.abs(t - 0.34) + (0.1 if d > 32 else 0))
    c.outline()
    return c.image()


OCTOPUS = ramp("#260e46", "#4c1c74", "#8a2f9e", "#c652b4", "#f088c4", "#ffcfe0")


def octopus_barrel(up, look=0, wave=None):
    """Standing barrel; the lid rises on the head of whoever lives inside."""
    c = Canvas(76, 92)
    lamp(c, 76, 1.0, 0.24)
    x, foot, r, tall = 38, 86, 19, 42
    top = foot - tall
    barrel_up(c, x, foot, r, tall, 0, seed=2, lid=up == 0)
    if up:
        c.new()
        c.ball(x, top, 2, r, r * 0.30, IRON, rz=1)
        c.ball(x, top + 0.3, 4, r * 0.86, r * 0.23, IRON[:1], rz=1)
        head = top - up * 17
        c.new()
        spots = lambda u, v: np.where(np.hypot((u * 3.3) % 2 - 1, (v * 3) % 2 - 1) < 0.35, 0.12, 0.0)
        c.ball(x, head, 6, 15.5, 14.5, OCTOPUS, tex=spots)
        c.limb((x, head + 6), (x, top + 4), 10, 12, 3, OCTOPUS)
        # the near edge of the barrel hides the rest of the body
        front = (c.Y > top + r * 0.23 * np.sqrt(np.clip(1 - ((c.X - x) / (r * 0.86)) ** 2, 0, 1))) & (np.abs(c.X - x) < r * 1.2)
        body = Canvas(76, 92)
        barrel_up(body, x, foot, r, tall, 0, seed=2, lid=False)
        cover = front & (body.id > 0)
        base = len(c.ramps)
        c.ramps += body.ramps
        for name in ("z", "n", "tex", "dark"):
            getattr(c, name)[cover] = getattr(body, name)[cover]
        c.mat[cover] = body.mat[cover] + base
        c.id[cover] = 500
        c.new()
        for sign in (-1, 1):
            ex = x + sign * 5.6
            c.ball(ex, head + 2, 20, 4.8, 5.4, P.CREAM[3:])
            c.dot(ex + look * 1.8, head + 2.6, 2.9, "#1c0a26", z=300)
            c.dot(ex + look * 1.8 - 1, head + 1.2, 1.0, "#ffffff", z=310)
        c.new()  # lid worn like a hat
        planks = lambda uu, vv: np.where(np.abs((uu * 3.5) % 1 - 0.5) > 0.42, -0.25, 0.06)
        c.ball(x + look * 2, head - 13, 30, r, r * 0.28, IRON, rz=1)
        c.ball(x + look * 2, head - 13.6, 33, r * 0.88, r * 0.22, WOOD, tex=planks, rz=1)
    if wave is not None:
        for sign, reach in ((1, 1.0), (-1, 0.55)):
            c.new()
            q, a, w = (x + sign * 13, top + 5), math.pi / 2 - sign * 0.5, 3.4
            for k in range(9):
                a += sign * (0.34 if k > 4 else -0.16) * (1 + wave * 0.5) - sign * 0.05
                t = q[0] + math.cos(a) * 4.4 * reach, q[1] - math.sin(a) * 4.4 * reach
                c.limb(q, t, w, w * 0.88, 40, OCTOPUS, tex=lambda t: 0.06)
                q, w = t, w * 0.88
    c.outline()
    return c.image()


def hermit(out):
    """Hermit crab: out from 0 (only the shell) to 1 (looking around)."""
    c = Canvas(54, 34)
    lamp(c, 54, 1.0, 0.28)
    foot = 30
    x = 32
    if out > 0:
        for i in range(3):
            c.new()
            hip = x - 6 - 4 * i * out, foot - 6
            knee = hip[0] - 5 * out, foot - 7
            c.limb(hip, knee, 1.6, 1.4, 20 - i, CRAB)
            c.limb(knee, (knee[0] - 2.5 * out, foot + 0.5), 1.4, 0.8, 20 - i, CRAB)
        c.new()
        c.ball(x - 5 - 7 * out, foot - 9, 6, 7.0, 5.2, CRAB)
        c.new()
        c.ball(x - 9 - 11 * out, foot - 5.5, 30, 4.4, 3.4, CRAB)
        for k, dx in enumerate((-2.6, 1.8)):
            ex, ey = x - 7 - 8 * out + dx, foot - 13 - 6 * out
            c.new()
            c.limb((x - 6 - 7 * out + dx * 0.6, foot - 11), (ex, ey), 1.0, 1.0, 8, CRAB)
            c.ball(ex, ey, 14, 2.5, 2.6, P.CREAM[3:])
            c.dot(ex - 0.8, ey + 0.2, 1.4, "#1c0a26", z=300)
    c.new()  # spiral shell
    for i in range(6):
        t = i / 5
        r = 9.6 - 7.6 * t
        c.ball(x + 1 + 9 * t - 1.0, foot - 9.6 - 9.0 * t, 14 - i * 1.5, r, r * 0.95, P.CREAM, tex=lambda u, v: 0.14 * np.sin(u * 5 + v * 4) - 0.02)
    c.new()
    c.ball(x - 5.2, foot - 6.6, 24, 3.4, 5.4, P.PINK[1:4] if out == 0 else IRON[:1], rz=1)
    c.outline()
    return c.image()


def scallop(opened):
    """Large shell on the wall; opened runs from 0 to 1."""
    c = Canvas(48, 46)
    lamp(c, 48, 0.95, 0.24)
    x, y, r = 24, 36, 21
    for i, (dx, rr) in enumerate(((-9, 4), (-3, 5), (4, 5), (10, 4))):  # crust holding it
        c.new()
        c.ball(x + dx, y + 1.5, -2, rr, rr * 0.7, P.CREAM[:4], rough=0.2, seed=i)
    if opened:
        fan_shell(c, x, y - 1, r, 0, 0, P.PURPLE)
        c.new()
        c.ball(x, y - 11, 9, 13, 8.5, P.PINK[1:5], tex=lambda u, v: -v * 0.3)
        c.dot(x - 5, y - 13, 1.3, "#ffffff", z=300)
        c.dot(x + 4, y - 9, 1.0, "#ffffff", z=300)
        c.new()
        n = 9
        h = r * (1 - 0.72 * opened)
        for k, a in enumerate(np.linspace(-1.05, 1.05, n)):  # upper half tipping toward the viewer
            c.limb((x, y), (x + math.sin(a) * r, y - math.cos(a) * h + 2 * opened), 2, 3.4, 20 - abs(a), P.PURPLE, tex=lambda t, k=k: 0.08 * np.sin(t * 14) - 0.04 * (k % 2))
    else:
        fan_shell(c, x, y, r, 0, 4, P.PURPLE)
    c.outline()
    return c.image()


CRAB_W, CRAB_H = 132, 98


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


SHIP = "locations/shipwreck"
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


FOLDERS = {
    f"{SHIP}/background": {"outside": outside, "inside": inside, "foreground": foreground},
    f"{SHIP}/barrel": {"barrel_closed": lambda: barrel(False), "barrel_open": lambda: barrel(True)},
    f"{SHIP}/key": {"key": rope_key},
    f"{SHIP}/bell": {f"bell_{i}": lambda i=i: bell((0, 0.5, 1, -0.5, -1)[i]) for i in range(5)},
    f"{SHIP}/octopus": {
        "octopus_0": lambda: octopus_barrel(0),
        "octopus_1": lambda: octopus_barrel(0.45),
        "octopus_2": lambda: octopus_barrel(1, -1),
        "octopus_3": lambda: octopus_barrel(1, 1, 0.0),
        "octopus_4": lambda: octopus_barrel(1, 1, 0.7),
    },
    f"{SHIP}/hermit": {f"hermit_{i}": lambda i=i: hermit((1, 0.4, 0)[i]) for i in range(3)},
    f"{SHIP}/scallop": {f"scallop_{i}": lambda i=i: scallop((0, 0.5, 1)[i]) for i in range(3)},
    f"{SHIP}/crab": {f"crab_{name}": lambda pose=pose: crab(**pose) for name, pose in CRAB_FRAMES.items()},
}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
