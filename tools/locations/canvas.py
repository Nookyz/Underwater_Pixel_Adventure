"""Pixel canvas with simple lit 3D primitives, shared by all location builders.

Shapes are solid: per pixel at native resolution they have depth and a surface
direction, are lit together and snapped to color ramps (dark to light). Builders work in units
of one art pixel: a 640x360 scene fills 1920x1080 with 3x3 pixel blocks.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BAYER = (
    np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5
) / 16 - 0.5


K = 1  # art pixels per unit
ASSETS = Path(__file__).resolve().parents[2] / "assets"
SCALE = 3  # screen pixels per art pixel; the files are saved enlarged


def enlarge(image, scale=SCALE):
    return image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)


def save_parts(folders, names, root=ASSETS, scale=SCALE):
    """Draws the named parts, or all of them. `folders` maps a folder to its parts: {name: function}."""
    unknown = set(names) - {name for parts in folders.values() for name in parts}
    if unknown:
        raise SystemExit(f"Unknown parts: {', '.join(sorted(unknown))}")
    for folder, parts in folders.items():
        for name, draw in parts.items():
            if not names or name in names:
                path = root / folder / f"{name}.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                enlarge(draw(), scale).save(path, optimize=True)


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


def facets(shape, cell, seed):
    """Relief of flat, randomly tilted faces, like broken stone. About -1..1."""
    h, w = shape
    size = cell * K
    rng = np.random.default_rng(seed)
    ny, nx = int(h / size) + 3, int(w / size) + 3
    jy, jx = rng.random((ny, nx)), rng.random((ny, nx))
    ty, tx, level = (rng.uniform(-1, 1, (ny, nx)) for _ in range(3))
    y, x = np.mgrid[:h, :w] / size
    iy, ix = y.astype(int), x.astype(int)
    best, out = np.full(shape, 9.0), np.zeros(shape)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cy, cx = np.clip(iy + oy, 0, ny - 1), np.clip(ix + ox, 0, nx - 1)
            dy, dx = y - (iy + oy + jy[cy, cx]), x - (ix + ox + jx[cy, cx])
            d = np.hypot(dy, dx)
            near = d < best
            out = np.where(near, tx[cy, cx] * dx + ty[cy, cx] * dy + level[cy, cx] * 0.45, out)
            best = np.minimum(best, d)
    return out


def unit(n):
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)


def normals(z):
    """Surface directions of a depth map given in units."""
    gy, gx = np.gradient(z)
    return unit(np.stack([-gx * K, -gy * K, np.ones(z.shape)], -1))


def tilt(n, relief):
    """Bend surface directions by a small relief."""
    if not np.any(relief) or min(relief.shape) < 2:
        return n
    gy, gx = np.gradient(relief)
    return unit(n - np.stack([gx * K, gy * K, np.zeros(gx.shape)], -1))


def shift(a, dx, dy, fill):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    if abs(dx) < w and abs(dy) < h:
        out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = a[
            max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)
        ]
    return out


def blur(a, radius):
    """Box blur of a float map."""
    r = max(int(radius), 1)
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, "edge"), axis)
        n = a.shape[axis]
        hi, lo = np.arange(2 * r + 1, 2 * r + 1 + n), np.arange(n)
        a = (np.take(c, hi, axis) - np.take(c, lo, axis)) / (2 * r + 1)
    return a


def one_piece(mask, x, y):
    """Drop fragments of a mask that are not joined to the pixel (x, y)."""
    small = Image.fromarray(mask[::K, ::K].astype(np.uint8)).copy()
    seed = min(max(int(x) // K, 0), small.width - 1), min(max(int(y) // K, 0), small.height - 1)
    if not small.getpixel(seed):
        return mask
    ImageDraw.floodfill(small, seed, 2)
    # one step wider, so the fine edge of the mask itself is kept
    joined = np.array(small.point(lambda v: 255 * (v == 2)).filter(ImageFilter.MaxFilter(3))) > 0
    joined = joined.repeat(K, 0).repeat(K, 1)[: mask.shape[0], : mask.shape[1]]
    return mask & joined


def joined_to_edge(mask):
    """Drop islands that touch no side of the picture."""
    framed = Image.fromarray(np.pad(mask, 1, constant_values=True).astype(np.uint8)).copy()
    ImageDraw.floodfill(framed, (0, 0), 2)
    return np.array(framed)[1:-1, 1:-1] == 2


class Canvas:
    """Scene of solid shapes. Each pixel keeps depth, surface direction and
    material; light, shadows and color steps are computed for the whole scene
    at once in shade(), so everything is lit like one 3D model."""

    # direction to the sun: from above, a little left and toward the viewer
    SUN = np.array([-0.52, -0.78, 0.35])

    def __init__(self, w, h):
        w, h = w * K, h * K
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3))
        self.dark = np.zeros((h, w, 3))  # outline color of whatever is drawn there
        self.id = np.zeros((h, w), int)
        self.z = np.full((h, w), -1e9)
        self.n = np.zeros((h, w, 3))
        self.n[..., 2] = 1
        self.tex = np.zeros((h, w))  # painted brightness offset
        self.mat = np.zeros((h, w), int)
        self.ramps = []
        self.X, self.Y = np.meshgrid((np.arange(w) + 0.5) / K, (np.arange(h) + 0.5) / K)
        self.floor = np.zeros((h, w), bool)  # sand, which takes shadows of what stands on it
        self.next_id = 0
        self.shaded = False
        self.key = None  # main light: x, y, reach, power
        self.ambient = 0.2
        self.shadow = 0.21
        self.lights = []  # small colored lights: x, y, reach, power, color

    def new(self):
        """Start a new object; outlines appear between objects."""
        self.next_id += 1
        return self.next_id

    def box(self, x0, y0, x1, y1):
        x0, x1 = np.clip([int(x0 * K) - 1, int(x1 * K) + 2], 0, self.w)
        y0, y1 = np.clip([int(y0 * K) - 1, int(y1 * K) + 2], 0, self.h)
        return slice(y0, y1), slice(x0, x1)

    def material(self, colors):
        self.ramps.append(dense(colors))
        return len(self.ramps) - 1

    def put(self, s, mask, z, normal, colors, tex=0.0, dark=None):
        m = mask & (z > self.z[s])
        self.z[s][m] = z[m]
        self.floor[s][m] = False
        self.n[s][m] = normal[m]
        self.tex[s][m] = np.broadcast_to(tex, m.shape)[m]
        self.mat[s][m] = self.material(colors)
        self.dark[s][m] = colors[0] * 0.55 if dark is None else dark
        self.id[s][m] = self.next_id
        return m

    def ball(self, x, y, z, rx, ry, colors, tex=None, bump=None, rough=0.0, seed=0, floor=None, rz=None, **kw):
        """Ellipsoid. tex(u, v) paints brightness, bump(u, v) carves relief in
        units, floor cuts the shape with a slightly curved base line."""
        pad = 1 + rough
        s = self.box(x - rx * pad, y - ry * pad, x + rx * pad, y + ry * pad)
        u, v = (self.X[s] - x) / rx, (self.Y[s] - y) / ry
        if u.size == 0:
            return
        rz = rz or min(rx, ry)
        relief = np.zeros(u.shape)
        if rough:
            f = fbm(u.shape, max(min(rx, ry) * 0.55, 3), seed) - 0.5
            k = 1 + f * 2 * rough
            u, v = u / k, v / k
            relief = f * rz * rough * 4
        if bump is not None:
            relief = relief + bump(u, v)
        r2 = u * u + v * v
        inside = r2 < 1
        if floor is not None:
            inside &= self.Y[s] < floor + ry * 0.14 * (1 - u * u)
        nz = np.sqrt(np.clip(1 - r2, 0, 1))
        n = np.stack([u / rx, v / ry, nz / rz + 1e-6], -1) * rz
        n = tilt(unit(n), relief)
        t = tex(u, v) if tex is not None else 0.0
        self.put(s, inside, z + nz * rz + relief, n, colors, t, **kw)

    def limb(self, a, b, ra, rb, z, colors, tex=None, z2=None, **kw):
        """Tapered round branch from a to b, depth going from z to z2."""
        (ax, ay), (bx, by), r = a, b, max(ra, rb)
        s = self.box(min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)
        X, Y = self.X[s], self.Y[s]
        if X.size == 0:
            return
        dx, dy = bx - ax, by - ay
        t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        rr = ra + (rb - ra) * t
        ox, oy = (X - ax - dx * t) / rr, (Y - ay - dy * t) / rr
        d2 = ox * ox + oy * oy
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        zz = z + ((z if z2 is None else z2) - z) * t
        tt = np.broadcast_to(tex(t) if tex is not None else 0.0, t.shape)
        if r > 2.5:  # small pores
            q = np.hypot((X * 0.9 + Y * 0.35) % 2.6 - 1.3, (Y * 0.95 - X * 0.3) % 2.4 - 1.2)
            tt = tt + np.where(q < 0.62, 0.07, 0.0)
        self.put(s, d2 < 1, zz + nz * rr, np.stack([ox, oy, nz + 1e-6], -1), colors, tt, **kw)

    def surface(self, s, mask, z, colors, tex=0.0, **kw):
        """Any relief given directly as depth in units."""
        return self.put(s, mask, z, normals(z), colors, tex, **kw)

    def dot(self, x, y, r, color, z=900, ry=None):
        """Flat spot on top of everything, for eyes and small marks."""
        self.ball(x, y, z, r, ry or r, ramp(color))

    def seat(self, x, y, half):
        """Lower y until solid matter lies under the whole base, then sink in."""
        x0, x1 = max(int((x - half) * K), 0), min(int((x + half) * K) + 1, self.w)
        solid = (self.id[:, x0:x1] > 0).all(1)
        row = int(y * K)
        while row < self.h and not solid[row : row + 3 * K].all():
            row += 1
        assert row < self.h - 1, f"nothing to stand on at x={x}, y={y}"
        depth = np.median(self.z[row : row + 2 * K, x0:x1])
        return row / K, float(depth)

    # --------------------------------------------------------------- light
    def shade(self):
        """Light every pixel from its surface direction, then snap to clean
        steps of each material's ramp. Colored lights tint what they reach."""
        if self.shaded:
            return
        self.shaded = True
        solid = self.id > 0
        z = np.where(solid, self.z, -60.0)
        n = self.n
        if self.key is None:  # small sprites: plain light from above
            v = (0.66 * -n[..., 1] + 0.46 * n[..., 2] - 0.14 * n[..., 0] + 0.60) / 1.40
        else:
            v = self.ambient * (0.55 + 0.45 * n[..., 2]) + self._reach(*self.key)
        v = v - self.shadow * self._shadow(z) - 0.30 * self._hollows(z, solid) + self.tex
        glow = np.zeros(self.rgb.shape)
        for x, y, reach, power, color in self.lights:
            light = self._reach(x, y, reach, power, 14)
            v = v + light * 0.55
            glow += (np.round(light * 7) / 7)[..., None] * rgb(color) * 0.42
        v = np.clip(v, 0, 1)
        for i, colors in enumerate(self.ramps):
            m = solid & (self.mat == i)
            if m.any():
                self.rgb[m] = colors[np.clip((v[m] * len(colors)).astype(int), 0, len(colors) - 1)]
        self.rgb = self.rgb + glow

    def _reach(self, x, y, reach, power, height=60):
        """Light arriving from a point in front of the picture plane."""
        way = np.stack([x - self.X, y - self.Y, np.full(self.X.shape, float(height))], -1)
        d = np.linalg.norm(way, axis=-1)
        facing = np.clip((way / d[..., None] * self.n).sum(-1), 0, 1)
        return power * facing / (1 + (d / reach) ** 2)

    def _shadow(self, z):
        dark = np.zeros(z.shape)
        for soft in (0.85, 1.15):  # two sun rays give a softer edge
            sx, sy, sz = self.SUN * [soft, 1, 1]
            hit = np.zeros(z.shape, bool)
            for t in np.arange(2.0, 64.0, 1.0 + 1.0 / K):
                dx, dy = int(round(sx * t * K)), int(round(sy * t * K))
                over = shift(z, -dx, -dy, -1e9) - (z + sz * t)
                # sand rises in depth steeply, so without this lean things
                # standing on it would never throw a shadow
                over = over + self.floor * 0.85 * t * abs(sy)
                hit |= (over > 1.2) & (over < 46) & (~self.floor | (t < 24))
            dark += hit * 0.5
        im = Image.fromarray((dark * 255).astype(np.uint8))
        return np.array(im.filter(ImageFilter.MedianFilter(3))) / 255

    def _hollows(self, z, solid):
        total = np.zeros(z.shape)
        for r in (3.0, 9.0):
            around = blur(np.where(solid, np.minimum(z, 1e4), 0), r * K)
            weight = np.maximum(blur(solid.astype(float), r * K), 1e-3)
            total += np.clip((around / weight - z) / (r * 1.5), 0, 1) * 0.6
        return np.clip(total, 0, 1)

    def outline(self, inner=True, outer=True):
        """Dark line where an object ends or passes in front of another one."""
        self.shade()
        edge = np.zeros_like(self.id, bool)
        rim, col = np.zeros_like(edge), self.dark.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nz = shift(self.id, dx, dy, 0), shift(self.z, dx, dy, -1e9)
            edge |= (self.id > 0) & (ni > 0) & (ni != self.id) & (nz > self.z + 2)
            new = (self.id == 0) & (ni > 0) & ~rim
            col[new] = shift(self.dark, dx, dy, 0)[new]
            rim |= new
        if inner:
            self.rgb[edge] = self.dark[edge]
        if outer:
            self.rgb[rim], self.id[rim] = col[rim], 9999

    def image(self):
        self.shade()
        a = np.zeros((self.h, self.w, 4), np.uint8)
        m = self.id > 0
        a[m, :3] = np.clip(self.rgb[m], 0, 255)
        a[m, 3] = 255
        return Image.fromarray(a)
