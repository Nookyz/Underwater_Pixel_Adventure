"""Pixel canvas with simple lit 3D primitives, shared by all location builders.

Shapes are shaded per pixel at native resolution and snapped to color ramps
(dark to light), so everything keeps one pixel density. Builders work in units
of K pixels: a 640x360 unit scene is drawn as 1920x1080 pixels.
"""

import numpy as np
from PIL import Image, ImageDraw

BAYER = (
    np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5
) / 16 - 0.5


K = 3  # pixels per unit


def dense(r):
    """More in-between shades."""
    if len(r) < 3:
        return r
    t = np.linspace(0, len(r) - 1, len(r) * 2 - 1)
    i = np.minimum(t.astype(int), len(r) - 2)
    f = (t - i)[:, None]
    return r[i] * (1 - f) + r[i + 1] * f


def rgb(h):
    return np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)], float)


def ramp(*colors):
    return np.array([rgb(c) for c in colors])


def haze(r, color, amount):
    """Pull a ramp toward the water color: the farther away, the more."""
    return r * (1 - amount) + rgb(color) * amount


def noise(shape, cell, seed, cell_y=None):
    """Smooth value noise in 0..1."""
    h, w = shape
    cy = (cell_y or cell) * K
    cell = cell * K
    g = np.random.default_rng(seed).random((int(h / cy) + 3, int(w / cell) + 3))
    y, x = np.arange(h) / cy, np.arange(w) / cell
    iy, ix = y.astype(int), x.astype(int)
    s = lambda t: t * t * (3 - 2 * t)
    fy, fx = s(y - iy)[:, None], s(x - ix)[None]
    top = g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx
    bot = g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx
    return top * (1 - fy) + bot * fy


def fbm(shape, cell, seed):
    return (
        noise(shape, cell, seed) * 0.50
        + noise(shape, cell / 2, seed + 1) * 0.3
        + noise(shape, max(cell / 4, 1.5), seed + 2) * 0.13
        + noise(shape, max(cell / 9, 0.8), seed + 3) * 0.07
    )


def cells(shape, cell, seed):
    """Voronoi pattern: distance to the nearest border and a random value per cell."""
    h, w = shape
    cell = cell * K
    rng = np.random.default_rng(seed)
    ny, nx = int(h / cell) + 3, int(w / cell) + 3
    jy, jx, val = rng.random((ny, nx)), rng.random((ny, nx)), rng.random((ny, nx))
    y, x = np.mgrid[:h, :w] / cell
    iy, ix = y.astype(int), x.astype(int)
    d1, d2, v = np.full(shape, 9.0), np.full(shape, 9.0), np.zeros(shape)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cy, cx = np.clip(iy + oy, 0, ny - 1), np.clip(ix + ox, 0, nx - 1)
            d = np.hypot(iy + oy + jy[cy, cx] - y, ix + ox + jx[cy, cx] - x)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            v = np.where(near, val[cy, cx], v)
            d1 = np.where(near, d, d1)
    return d2 - d1, v


class Canvas:
    def __init__(self, w, h):
        w, h = w * K, h * K
        self.w, self.h = w, h
        self.grain = noise((h, w), 1.1, 991) * 0.6 + noise((h, w), 2.6, 992) * 0.4 - 0.5
        self.rgb = np.zeros((h, w, 3))
        self.dark = np.zeros((h, w, 3))  # outline color of whatever is drawn there
        self.id = np.zeros((h, w), int)
        self.z = np.full((h, w), -1e9)
        self.X, self.Y = np.meshgrid((np.arange(w) + 0.5) / K, (np.arange(h) + 0.5) / K)
        self.dither = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
        self.next_id = 0

    def new(self):
        """Start a new object; outlines appear between objects."""
        self.next_id += 1
        return self.next_id

    def box(self, x0, y0, x1, y1):
        x0, x1 = np.clip([int(x0 * K) - 1, int(x1 * K) + 2], 0, self.w)
        y0, y1 = np.clip([int(y0 * K) - 1, int(y1 * K) + 2], 0, self.h)
        return slice(y0, y1), slice(x0, x1)

    def put(self, s, mask, z, lum, colors, dither=0.0, dark=None):
        """lum 0..1 picks a ramp step."""
        colors = dense(colors)
        n = len(colors)
        lum = lum + self.grain[s] * 0.09
        k = np.clip(np.floor(lum * n + self.dither[s] * dither), 0, n - 1).astype(int)
        m = mask & (z > self.z[s])
        self.rgb[s][m] = colors[k][m]
        self.dark[s][m] = colors[0] * 0.62 if dark is None else dark
        self.id[s][m] = self.next_id
        self.z[s][m] = z[m] if np.ndim(z) else z

    def ball(self, x, y, z, rx, ry, colors, tex=None, rough=0.0, seed=0, floor=None, **kw):
        """Ellipsoid lit from above. tex(u, v) returns a brightness offset.

        floor cuts the shape with a slightly curved base line."""
        pad = 1 + rough
        s = self.box(x - rx * pad, y - ry * pad, x + rx * pad, y + ry * pad)
        u, v = (self.X[s] - x) / rx, (self.Y[s] - y) / ry
        if u.size == 0:
            return
        bump, relief = 0, 0
        if rough:
            cell = max(min(rx, ry) * 0.55, 3)
            f = noise(u.shape, cell, seed) * 0.65 + noise(u.shape, cell / 2, seed + 1) * 0.35 - 0.5
            k = 1 + f * 2 * rough
            relief = f * min(rx, ry) * 1.1  # lumps meet along a ragged line
            u, v = u / k, v / k
            gy, gx = np.gradient(f)
            bump = gy * K * 1.5 * min(rx, ry) ** 0.5
        r2 = u * u + v * v
        inside = r2 < 1
        if floor is not None:
            inside &= self.Y[s] < floor + ry * 0.14 * (1 - u * u)
        nz = np.sqrt(np.clip(1 - r2, 0, 1))
        lum = 0.40 - 0.46 * v + 0.20 * nz - 0.08 * u + bump
        if tex is not None:
            lum = lum + tex(u, v)
        self.put(s, inside, z + nz * min(rx, ry) + relief, lum, colors, **kw)

    def limb(self, a, b, ra, rb, z, colors, tex=None, **kw):
        """Tapered round branch from a to b."""
        (ax, ay), (bx, by), r = a, b, max(ra, rb)
        s = self.box(
            min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r
        )
        X, Y = self.X[s], self.Y[s]
        if X.size == 0:
            return
        dx, dy = bx - ax, by - ay
        t = np.clip(
            ((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1
        )
        rr = ra + (rb - ra) * t
        ox, oy = X - ax - dx * t, Y - ay - dy * t
        d = np.hypot(ox, oy) / rr
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        lum = 0.42 - 0.32 * oy / rr - 0.20 * ox / rr + 0.14 * nz
        if tex is not None:
            lum = lum + tex(t)
        if r > 1.5:
            q = np.hypot((X * 0.9 + Y * 0.35) % 2.6 - 1.3, (Y * 0.95 - X * 0.3) % 2.4 - 1.2)
            lum = lum + np.where(q < 0.62, 0.15, 0) - np.where((q > 0.62) & (q < 1.0), 0.05, 0)
        self.put(s, d < 1, z + nz * rr, lum, colors, **kw)

    def poly(self, points, z, color, dark=None):
        im = Image.new("1", (self.w, self.h))
        ImageDraw.Draw(im).polygon([(p[0] * K, p[1] * K) for p in points], fill=1)
        m = np.array(im) & (z > self.z)
        self.rgb[m], self.id[m], self.z[m] = color, self.next_id, z
        self.dark[m] = color * 0.62 if dark is None else dark

    def dot(self, x, y, r, color, z=900, ry=None):
        """Flat spot on top of everything, for eyes and small marks."""
        self.ball(x, y, z, r, ry or r, ramp(color))

    def seat(self, x, y, half):
        """Lower y until solid matter lies under the whole base, then sink in."""
        x0, x1 = int((x - half) * K), int((x + half) * K) + 1
        x0, x1 = max(x0, 0), min(x1, self.w)
        solid = (self.id[:, x0:x1] > 0).all(1)
        row = int(y * K)
        while row < self.h and not solid[row : row + 3 * K].all():
            row += 1
        assert row < self.h - 1, f"nothing to stand on at x={x}, y={y}"
        return row / K

    def contact_shadow(self, x, y, half):
        """Darken the support around a base. Call before drawing the object."""
        q = ((self.X - x) / (half * 1.55)) ** 2 + ((self.Y - y - 1) / (half * 0.42 + 1.5)) ** 2
        m = self.id > 0
        self.rgb[m & (q < 1)] *= 0.78
        self.rgb[m & (q < 0.45)] *= 0.80

    def outline(self, inner=True, outer=True):
        """Dark line where an object ends or passes in front of another one."""
        def P(a, dy, dx):  # neighbor lookup; the border repeats instead of wrapping
            pad = np.pad(a, [(1, 1), (1, 1)] + [(0, 0)] * (a.ndim - 2), "edge")
            return pad[1 - dy : 1 - dy + self.h, 1 - dx : 1 - dx + self.w]

        edge = np.zeros_like(self.id, bool)
        rim, col = np.zeros_like(edge), self.dark.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ni, nz, nd = P(self.id, dy, dx), P(self.z, dy, dx), P(self.dark, dy, dx)
            edge |= (self.id > 0) & (ni > 0) & (ni != self.id) & (nz > self.z + 1)
            new = (self.id == 0) & (ni > 0) & ~rim
            col[new] = nd[new]
            rim |= new
        if inner:
            self.rgb[edge] = self.dark[edge]
        if outer:
            self.rgb[rim], self.id[rim] = col[rim], 9999

    def image(self):
        a = np.zeros((self.h, self.w, 4), np.uint8)
        m = self.id > 0
        a[m, :3] = np.clip(self.rgb[m], 0, 255)
        a[m, 3] = 255
        return Image.fromarray(a)
