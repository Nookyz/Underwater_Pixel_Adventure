"""Pixel canvas with simple lit 3D primitives, shared by all location builders.

Shapes are shaded per pixel at native resolution and snapped to short color
ramps (dark to light), so everything keeps one pixel density.
"""

import numpy as np
from PIL import Image, ImageDraw

BAYER = (
    np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5
) / 16 - 0.5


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
    cy = cell_y or cell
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
        noise(shape, cell, seed) * 0.55
        + noise(shape, cell / 2, seed + 1) * 0.3
        + noise(shape, max(cell / 4, 1.5), seed + 2) * 0.15
    )


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3))
        self.dark = np.zeros((h, w, 3))  # outline color of whatever is drawn there
        self.id = np.zeros((h, w), int)
        self.z = np.full((h, w), -1e9)
        self.X, self.Y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
        self.dither = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
        self.next_id = 0

    def new(self):
        """Start a new object; outlines appear between objects."""
        self.next_id += 1
        return self.next_id

    def box(self, x0, y0, x1, y1):
        x0, x1 = np.clip([int(x0) - 1, int(x1) + 2], 0, self.w)
        y0, y1 = np.clip([int(y0) - 1, int(y1) + 2], 0, self.h)
        return slice(y0, y1), slice(x0, x1)

    def put(self, s, mask, z, lum, colors, dither=0.0, dark=None):
        """lum 0..1 picks a ramp step."""
        n = len(colors)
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
        bump = 0
        if rough:
            f = fbm(u.shape, max(min(rx, ry) * 0.55, 3), seed) - 0.5
            k = 1 + f * 2 * rough
            u, v = u / k, v / k
            gy, gx = np.gradient(f)
            bump = gy * 1.5 * min(rx, ry) ** 0.5
        r2 = u * u + v * v
        inside = r2 < 1
        if floor is not None:
            inside &= self.Y[s] < floor + ry * 0.14 * (1 - u * u)
        nz = np.sqrt(np.clip(1 - r2, 0, 1))
        lum = 0.40 - 0.46 * v + 0.20 * nz - 0.08 * u + bump
        if tex is not None:
            lum = lum + tex(u, v)
        self.put(s, inside, z + nz * min(rx, ry), lum, colors, **kw)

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
        self.put(s, d < 1, z + nz * rr, lum, colors, **kw)

    def poly(self, points, z, color, dark=None):
        im = Image.new("1", (self.w, self.h))
        ImageDraw.Draw(im).polygon([tuple(p) for p in points], fill=1)
        m = np.array(im) & (z > self.z)
        self.rgb[m], self.id[m], self.z[m] = color, self.next_id, z
        self.dark[m] = color * 0.62 if dark is None else dark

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
