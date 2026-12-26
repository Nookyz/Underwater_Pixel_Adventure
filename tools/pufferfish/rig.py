"""Pixel-art rig for the pufferfish protagonist.

One 3D-anchored character model, sampled once per pixel at native size and
snapped to a fixed palette. Every frame is a new pose of the SAME model, so
eyes, spots, spines and fins can never drift between frames.

Local axes: +X nose, +Y up, +Z the fish's near side when facing right.
View axes:  +x right, +y up, +z toward the camera.
yaw 0 = right profile, 90 = facing the camera, 180 = left profile.
"""

from dataclasses import dataclass
import numpy as np
from PIL import Image

SIZE = 384
CENTER = 192

# --------------------------------------------------------------- palette
PALETTE = {
    "outline": "#2e1530",
    "outline_warm": "#6b2a2e",
    "body_1": "#8f3a2c",
    "body_2": "#c25a25",
    "body_3": "#ea8622",
    "body_4": "#fbb02d",
    "body_5": "#ffd151",
    "body_6": "#ffef9e",
    "spot_1": "#74302d",
    "spot_2": "#9c4426",
    "spot_3": "#c4611f",
    "spot_4": "#dd8126",
    "belly_1": "#a8747a",
    "belly_2": "#d3a489",
    "belly_3": "#f0cfa0",
    "belly_4": "#fdeac2",
    "belly_5": "#fffaea",
    "fin_1": "#9c2f3f",
    "fin_2": "#d14b3c",
    "fin_3": "#f27a3f",
    "fin_4": "#ffb254",
    "blush": "#f5835a",
    "mouth": "#7a1f3a",
    "eye_white": "#ffffff",
    "eye_shade": "#bfdbe6",
    "iris_1": "#0c4f6e",
    "iris_2": "#1690a0",
    "iris_3": "#4fd6c4",
    "pupil": "#180f2b",
}
NAMES = list(PALETTE)
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array(
    [[int(h[i : i + 2], 16) for i in (1, 3, 5)] for h in PALETTE.values()],
    dtype=np.uint8,
)

BODY = [IDX[f"body_{i}"] for i in range(1, 7)]
SPOT = [IDX[f"spot_{i}"] for i in (1, 1, 2, 3, 4, 4)]
BELLY = [IDX[f"belly_{i}"] for i in (1, 1, 2, 3, 4, 5)]
# one step darker, used for contact shadows
DARKER = {}
for ramp in (
    ["body_1", "body_2", "body_3", "body_4", "body_5", "body_6"],
    ["spot_1", "spot_2", "spot_3", "spot_4"],
    ["belly_1", "belly_2", "belly_3", "belly_4", "belly_5"],
    ["fin_1", "fin_2", "fin_3", "fin_4"],
):
    for lo, hi in zip(ramp, ramp[1:]):
        DARKER[IDX[hi]] = IDX[lo]

# part ids
P_NONE, P_BODY, P_EYE, P_LID, P_FIN, P_SPINE = 0, 1, 2, 3, 10, 50


@dataclass
class Pose:
    yaw: float = 32.0  # degrees
    pitch: float = 0.0  # nose up, degrees
    dx: int = 0  # whole pixels only: no sub-pixel shimmer
    dy: int = 0  # + is down
    inflate: float = 0.0  # 0..1 (small overshoot allowed)
    squash: float = 0.0  # breathing, pixels of extra height
    tail: float = 0.0  # side sweep, pixels at the tail tip
    tail_curl: float = 0.0  # lag of the fin tip relative to the base
    flap: float = 0.0  # pectoral fins, -1 (back) .. 1 (forward/up)
    fan: float = 0.0  # dorsal/anal ripple, -1..1
    lid: float = 0.0  # 0 open .. 1 closed
    cheek: float = 0.0  # how far the lower lid is raised, 0..1
    glad: float = 0.0  # height of the arch that closed eyes make when the fish beams, degrees; 0: asleep
    pupil: float = 1.0  # pupil/iris size multiplier
    gaze: tuple = (0.0, 0.0)  # forward, up
    mouth: str = "smile"  # smile | gulp | puff | relief
    talk: float = 0.0  # how far the smile opens, 0..1
    scale: float = 1.0  # model size; the pixel grid and canvas stay the same


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def _dir(az, el):
    a, e = np.radians(az), np.radians(el)
    return np.array([np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)])


def _ell(p, c, r):
    r = np.asarray(r, float)
    q = p - np.asarray(c, float)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


# spot layout: azimuth from nose, elevation, angular radius
SPOTS = [
    (180, 58, 17),
    (90, 62, 14),
    (124, 40, 15),
    (88, 30, 7),
    (150, 18, 13),
    (112, 12, 7),
    (62, 74, 6),
    (172, 34, 7),
    (132, 66, 6),
    (128, -2, 5),
]

# spine layout: rows staggered over the body (azimuth, elevation)
SPINES = []
for el, start, step in (
    (74, 90, 90),
    (52, 62, 34),
    (29, 80, 28),
    (7, 66, 27),
    (-15, 53, 27),
    (-37, 40, 33),
    (-60, 30, 50),
):
    az = start
    while az <= 172:
        SPINES.append((az, el))
        az += step
SPINES += [(100, 44), (76, 15), (118, 18)]  # flank
SPINES += [(180, 63), (180, 40), (0, -52), (0, -78), (180, -70)]


class Rig:
    def __init__(self, pose: Pose):
        self.p = p = pose
        f = p.inflate
        L = lambda a, b: a + (b - a) * f
        self.r = np.array(
            [
                L(33, 44.5) - 0.3 * p.squash,
                L(27.5, 45) + p.squash,
                L(28.5, 45) - 0.2 * p.squash,
            ]
        )
        y, t = np.radians(p.yaw), np.radians(p.pitch)
        Y = np.array([[np.cos(y), 0, -np.sin(y)], [0, 1, 0], [np.sin(y), 0, np.cos(y)]])
        T = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
        self.R = Y @ T
        self.side = 1 if np.cos(y) >= -1e-9 else -1
        self.eye_r = L(11.6, 13.4)
        ed = _dir(L(37, 33), L(25, 24))
        self.eyes = [np.array([1, 1, s]) * ed * self.r * L(0.86, 0.88) for s in (1, -1)]
        self.col = np.full((SIZE, SIZE), -1, int)
        self.id = np.zeros((SIZE, SIZE), int)
        self.z = np.full((SIZE, SIZE), -1e9)
        self.lock = np.zeros((SIZE, SIZE), bool)

    # ----------------------------------------------------------- transforms
    def view(self, q):
        return np.asarray(q, float) @ self.R.T

    def px(self, q):
        v = self.view(q)
        k = self.p.scale
        return (
            CENTER + self.p.dx + v[..., 0] * k,
            CENTER + self.p.dy - v[..., 1] * k,
            v[..., 2],
        )

    # ----------------------------------------------------------- geometry
    def sdf_body(self, q):
        a, b, c = self.r
        f = self.p.inflate
        q = q.copy()
        back = np.maximum(0, -q[..., 0] - a * 0.6)
        q[..., 2] -= self.p.tail * 0.35 * (back / 20) ** 2
        d = _ell(q, (0, 0, 0), self.r)
        d = _smin(d, _ell(q, (-a * 0.93, 1, 0), (13, 9 + 3 * f, 7 + 4 * f)), 9)
        d = _smin(d, _ell(q, (a * 0.87, -b * 0.2, 0), (9, 8.5, 12)), 7)
        if f > 0.02:  # puffed cheeks
            m = q * [1, 1, 1]
            m[..., 2] = np.abs(m[..., 2])
            d = _smin(d, _ell(m, (a * 0.70, -b * 0.16, c * 0.46), (9 * f + 3,) * 3), 7)
        for e in self.eyes:  # fleshy eye socket
            d = _smin(d, np.linalg.norm(q - e * 0.93, axis=-1) - self.eye_r * 0.98, 5)
        return d

    def sdf_eye(self, q):
        return np.minimum(
            *[np.linalg.norm(q - e, axis=-1) - self.eye_r for e in self.eyes]
        )

    def on_surface(self, d, start=90.0):
        """Point on the body surface along direction d from the body centre."""
        d = _n(d)
        t = np.full(d.shape[:-1], start)
        for _ in range(60):
            t = t - self.sdf_body(d * t[..., None]) * 0.8
        return d * t[..., None]

    def normal(self, q, fn=None):
        fn = fn or self.sdf_body
        e = 0.35
        g = np.stack(
            [fn(q + e * np.eye(3)[i]) - fn(q - e * np.eye(3)[i]) for i in range(3)], -1
        )
        return _n(g)

    # ----------------------------------------------------------- body
    def draw_body(self):
        p = self.p
        gx, gy = np.meshgrid(np.arange(SIZE) + 0.5, np.arange(SIZE) + 0.5)
        o = np.stack(
            [
                (gx - CENTER - p.dx) / p.scale,
                (CENTER + p.dy - gy) / p.scale,
                np.full_like(gx, 80.0),
            ],
            -1,
        )
        t = np.zeros((SIZE, SIZE))
        for _ in range(70):
            v = o - np.stack([0 * t, 0 * t, t], -1)
            q = v @ self.R
            d = np.minimum(self.sdf_body(q), self.sdf_eye(q))
            t += np.where((t < 170) & (d > 0.01), d * 0.85, 0)
        hit = d < 0.3
        q = (o - np.stack([0 * t, 0 * t, t], -1)) @ self.R
        eye = hit & (self.sdf_eye(q) < self.sdf_body(q))
        self.z = np.where(hit, 80 - t, self.z)
        self._shade_body(q, hit & ~eye)
        self._shade_eyes(q, eye)

    def _shade_body(self, q, m):
        a, b, c = self.r
        n = self.normal(q)
        nv = self.view(n)
        # sunlight from straight above + soft camera fill: safe under flip_h
        lum = 0.66 * nv[..., 1] + 0.46 * nv[..., 2]
        lvl = np.digitize(lum, [-0.36, -0.02, 0.30, 0.60, 0.795])
        # reflected light keeps the lowest rim from going muddy
        u = _n(q / self.r)
        az = np.degrees(np.arctan2(np.abs(u[..., 2]), u[..., 0]))
        wave = 0.05 * np.sin(np.radians(az * 5.2)) + 0.035 * np.sin(
            np.radians(az * 11 + 40)
        )
        edge = np.where(az < 60, -0.10 - 0.0018 * az, -0.21)
        belly = u[..., 1] < edge + wave
        spot = np.zeros(m.shape, bool)
        for saz, sel, r in SPOTS:
            for s in (1, -1):
                sd = _dir(saz, sel) * [1, 1, s]
                ang = np.degrees(np.arccos(np.clip(u @ sd, -1, 1)))
                wob = 1 + 0.13 * np.sin(
                    np.arctan2(u[..., 1] - sd[1], u[..., 0] - sd[0]) * 3 + saz
                )
                spot |= ang < r * wob
        spot &= ~belly
        ramp = np.where(belly[..., None], BELLY, np.where(spot[..., None], SPOT, BODY))
        blvl = np.clip(
            np.where(belly, np.digitize(lum, [-0.80, -0.62, -0.36, -0.02, 0.30]), lvl),
            0,
            5,
        )
        col = np.take_along_axis(ramp, blvl[..., None], -1)[..., 0]
        # warm transition row where the back meets the belly
        trans = (~belly) & (u[..., 1] < edge + wave + 0.055) & (lvl >= 2)
        col = np.where(trans, IDX["body_3"], col)
        # blush under each eye
        for s in (1, -1):
            bd = _dir(52, -9) * [1, 1, s]
            w = u - bd
            r2 = (w[..., 1] / 0.085) ** 2 + (
                (w[..., 0] ** 2 + w[..., 2] ** 2) / 0.17**2
            )
            col = np.where(r2 < 1, IDX["blush"], col)
        self.col = np.where(m, col, self.col)
        self.id = np.where(m, P_BODY, self.id)

    def _shade_eyes(self, q, m):
        p = self.p
        for s, e in zip((1, -1), self.eyes):
            n = (q - e) / self.eye_r
            mine = m & (np.linalg.norm(q - e, axis=-1) < self.eye_r + 1)
            g = _n(
                _dir(23 - 9 * p.gaze[0], 8 + 25 * p.gaze[1]) * [1, 1, s]
                # an eye turned away still glances at the camera
                + (0.42 + 0.75 * max(0, 0.5 - self.view(_n(e))[2]))
                * (np.array([0, 0, 1]) @ self.R)
            )
            ang = np.degrees(np.arccos(np.clip(n @ g, -1, 1)))
            col = np.where(n[..., 1] > 0.74, IDX["eye_shade"], IDX["eye_white"])
            ir, pu = 45 * (0.45 + 0.55 * p.pupil), 29 * p.pupil
            up = (n - g)[..., 1]
            iris = np.where(
                up > 0.18,
                IDX["iris_1"],
                np.where(up > -0.30, IDX["iris_2"], IDX["iris_3"]),
            )
            col = np.where(ang < ir, iris, col)
            col = np.where(ang < pu, IDX["pupil"], col)
            # upper lid sweeps down over the ball; a sliver is always visible
            cut = 1.02 - 1.8 * p.lid
            # arched edge, drooping toward the outer corner: sleepy, not angry
            out = _n(np.array([-abs(e[2]), 0, s * e[0]]))
            lat = n @ out
            arch = p.lid * (0.75 * lat**2 + 0.30 * lat - 0.12)
            lidm = mine & (n[..., 1] - 0.06 * n[..., 0] > cut - arch)
            low = mine & (n[..., 1] < -0.93 + 0.33 * p.lid + p.cheek * (1.0 - 0.7 * lat**2))
            lum = 0.66 * self.view(n)[..., 1] + 0.46 * self.view(n)[..., 2]
            lc = np.array(BODY)[np.digitize(lum, [-0.3, 0.02, 0.32, 0.60, 0.80])]
            self.col = np.where(mine, np.where(lidm | low, lc, col), self.col)
            self.id = np.where(mine, np.where(lidm | low, P_LID, P_EYE + 0), self.id)
            self._highlight(e, g, mine & ~lidm & ~low)

    def _highlight(self, e, g, vis):
        x, y, z = self.px(e + g * self.eye_r)
        c = self.view(g)[2]
        if c < 0.30:
            return
        x, y = int(np.floor(x)), int(np.floor(y))
        s = self.side
        q = max(1, int(self.p.scale))
        for _ in range(6 * q):  # keep the sparkle below a lowered lid
            if vis[y - 6 * q, x - 3 * s * q]:
                break
            y += 1
        big = [
            (i, j)
            for i in range(4)
            for j in range(4)
            if (i, j) not in ((0, 0), (3, 0), (0, 3), (3, 3))
        ]
        if c < 0.62:
            big = [(1, 0), (1, 1), (1, 2), (2, 1)]
        k = 1 if self.p.pupil > 0.7 else 0
        for i, j in big:
            self._block(
                x, y, s * (i - 5 + (1 - k) * 2), j - 6 + (1 - k), "eye_white", vis
            )
        if c >= 0.62:
            for i, j in ((2, 3), (3, 3), (3, 2)):
                self._block(x, y, s * i, j, "iris_3" if k else "eye_white", vis)

    def _block(self, x, y, i, j, name, vis=None, part=None, new_id=None):
        """One concept pixel at offset (i, j), as a square that fits the scale."""
        k = max(1, int(self.p.scale))
        sx = 1 if i >= 0 else -1
        for a in range(k):
            for b in range(k):
                xx, yy = x + i * k + sx * a, y + j * k + b
                if part is not None and self.id[yy, xx] != part:
                    continue
                self._dot(xx, yy, name, vis)
                if new_id is not None:
                    self.id[yy, xx] = new_id

    def _dot(self, x, y, name, vis=None):
        if 0 <= x < SIZE and 0 <= y < SIZE and (vis is None or vis[y, x]):
            self.col[y, x] = IDX[name]
            self.lock[y, x] = True

    # ----------------------------------------------------------- lines on surface
    def line(self, pts, color, tol=2.5, part=None):
        x, y, z = self.px(np.asarray(pts))
        x, y = np.floor(x).astype(int), np.floor(y).astype(int)
        out = []
        for i in range(len(x) - 1):
            k = max(abs(x[i + 1] - x[i]), abs(y[i + 1] - y[i]), 1)
            for t in np.linspace(0, 1, k + 1):
                xx, yy = int(round(x[i] + (x[i + 1] - x[i]) * t)), int(
                    round(y[i] + (y[i + 1] - y[i]) * t)
                )
                zz = z[i] + (z[i + 1] - z[i]) * t
                if (
                    0 <= xx < SIZE
                    and 0 <= yy < SIZE
                    and self.id[yy, xx]
                    and zz > self.z[yy, xx] - tol
                    and (part is None or self.id[yy, xx] == part)
                ):
                    if not out or out[-1] != (xx, yy):
                        out.append((xx, yy))
        # pixel-perfect: drop the corner pixel of every L-step
        i = 1
        while i < len(out) - 1:
            (ax, ay), (bx, by), (cx, cy) = out[i - 1 : i + 2]
            if abs(ax - cx) == 1 and abs(ay - cy) == 1:
                out.pop(i)
            else:
                i += 1
        for xx, yy in out:
            self._dot(xx, yy, color)
        return out

    def draw_face(self):
        p = self.p
        a, b, c = self.r
        f = p.inflate
        S = lambda az, el: self.on_surface(
            _dir(np.asarray(az, float), np.asarray(el, float)).T
        )
        my = -14 + 1 * f
        if p.mouth in ("smile", "relief"):
            az = np.linspace(-20, 27, 33)
            w = 22
            el = my - 1 + 9 * (az / w) ** 2
            if p.mouth == "relief":
                az = np.linspace(-9, 11, 15)
                el = my + 1.5 * np.cos(az / 9)
            self.line(S(az, el), "mouth", 3)
            if p.mouth == "smile":
                self.line(S([24, 31], [el[-1] + 3, el[-1] - 2]), "mouth", 3)
                # the tooth slides to the centre while the fish turns
                ta = 13 * np.clip(np.cos(np.radians(p.yaw)) / 0.5, 0, 1)
                te = my - 1.4 + 9 * (ta / w) ** 2
                if p.talk > 0:
                    self._open_smile(S, my, w, p.talk)
                self._tooth(S(np.array([ta]), np.array([te]))[0])
        else:
            q = S(np.array([4.0]), np.array([my + 1]))[0]
            self._o_mouth(q, 3.2 if p.mouth == "gulp" else 2.0)
        # brows give the expression
        for s, e in zip((1, -1), self.eyes):
            if p.lid > 0.85:  # closed-eye crease
                az = np.linspace(-62, 62, 21)
                base = np.arctan2(e[2], e[0])
                k = np.radians(az) + base
                bow = np.cos(np.radians(az * 1.3))
                el = np.radians(p.glad * (bow - 0.5) if p.glad else -20 - 16 * bow)
                pts = np.stack(
                    [np.cos(el) * np.cos(k), np.sin(el), np.cos(el) * np.sin(k)], -1
                )
                self.line(e + pts * (self.eye_r + 0.2), "outline", 3.0 if p.glad else 2.0)

    def _open_smile(self, S, my, w, talk):
        """The lower jaw drops: a dark opening under the line of the smile, with a tongue."""
        middle, half = 5.0, 15.0
        for az in np.linspace(middle - half, middle + half, 90):
            top = my - 1 + 9 * (az / w) ** 2
            depth = 20 * talk * np.sqrt(max(0.0, 1 - ((az - middle) / half) ** 2))
            for t in np.linspace(0, 1, 40):
                x, y, z = self.px(S(np.array([az]), np.array([top - depth * t]))[0])
                x, y = int(np.floor(x)), int(np.floor(y))
                if self.id[y, x] == P_BODY and z > self.z[y, x] - 4:
                    tongue = talk > 0.6 and t > 0.62 and abs(az - middle) < half * 0.62 and depth * (1 - t) > 2.2
                    self._dot(x, y, "fin_2" if tongue else "mouth")

    def _tooth(self, q):
        x, y, z = self.px(q)
        x, y = int(np.floor(x)), int(np.floor(y))
        if z < self.z[min(max(y, 0), SIZE - 1), min(max(x, 0), SIZE - 1)] - 4:
            return
        for j, i in [(j, i) for j in (1, 2, 3, 4) for i in (0, 1, 2)]:
            name = "eye_white" if j < 4 else "mouth"
            self._block(x, y, -self.side * i, j, name, part=P_BODY)
        for i in (-1, 3):
            for j in (1, 2, 3):
                self._block(x, y, -self.side * i, j, "mouth", part=P_BODY)

    def _o_mouth(self, q, r):
        """Pursed-lip ring, foreshortened by the angle of the muzzle."""
        n = self.view(self.normal(q[None])[0])
        x, y, z = self.px(q)
        if n[2] < -0.1:
            return
        k0 = self.p.scale
        r, lip, m = r * k0, 1.8 * k0, int(7 * k0)
        rx = max(1.0, r * max(0.45, n[2]))
        for yy in range(int(y) - m, int(y) + m + 1):
            for xx in range(int(x) - m, int(x) + m + 1):
                if not (0 <= xx < SIZE and 0 <= yy < SIZE) or self.id[yy, xx] != P_BODY:
                    continue
                k = np.hypot((xx + 0.5 - x) / rx, (yy + 0.5 - y) / r)
                k2 = np.hypot((xx + 0.5 - x) / (rx + lip), (yy + 0.5 - y) / (r + lip))
                if k <= 1:
                    self._dot(xx, yy, "mouth")
                elif k2 <= 1:
                    self._dot(xx, yy, "fin_3" if yy < y else "fin_2")

    # ----------------------------------------------------------- fins
    def fin(self, bases, tips, pid, scallop=0.09, bend=None, rim=0.80):
        """Membrane splatted densely, then pixel-perfect rays on top."""
        n = len(bases)
        bases, tips = np.asarray(bases, float), np.asarray(tips, float)
        bend = np.zeros(3) if bend is None else np.asarray(bend, float)
        S, T = np.meshgrid(
            np.linspace(0, n - 1, 60 * n), np.linspace(0, 1, 90), indexing="ij"
        )
        i = np.minimum(S.astype(int), n - 2)
        fr = S - i
        ln = 1 - scallop * np.sin(np.pi * fr)
        t = (T * ln)[..., None]
        B = bases[i] * (1 - fr[..., None]) + bases[i + 1] * fr[..., None]
        E = tips[i] * (1 - fr[..., None]) + tips[i + 1] * fr[..., None]
        q = B + (E - B) * t + bend * (t * (1 - t) * 4)
        x, y, z = self.px(q)
        x, y = np.floor(x).astype(int).ravel(), np.floor(y).astype(int).ravel()
        z, T = z.ravel(), T.ravel()
        ok = (x >= 0) & (x < SIZE) & (y >= 0) & (y < SIZE)
        assert ok.all(), "fin leaves the canvas"
        order = np.argsort(z)
        fz = np.full((SIZE, SIZE), -1e9)
        ft = np.zeros((SIZE, SIZE))
        fz[y[order], x[order]] = z[order]
        ft[y[order], x[order]] = T[order]
        m = fz > self.z + (0.0 if pid != P_FIN else 0)
        shade = np.digitize(ft, [0.22, 0.60 if rim < 0.9 else 0.5, rim])
        col = np.array([IDX["fin_1"], IDX["fin_2"], IDX["fin_3"], IDX["fin_4"]])[shade]
        self.col = np.where(m, col, self.col)
        self.id = np.where(m, pid, self.id)
        self.z = np.where(m, fz, self.z)
        self.lock &= ~m
        for k in range(1, n - 1):
            tt = np.linspace(0.12, 0.86, 14)[:, None]
            pts = bases[k] + (tips[k] - bases[k]) * tt + bend * (tt * (1 - tt) * 4)
            self.line(pts[:9], "fin_1", 2.0, pid)
            self.line(pts[8:], "fin_2", 2.0, pid)

    def draw_fins(self):
        p = self.p
        a, b, c = self.r
        f = p.inflate
        ripple = lambda k: 2.2 * p.fan * np.sin(k * 1.2 + 0.6)
        # tail
        end = np.array(
            [-a * 0.93 - 11.0, 1, p.tail * 0.35 * ((a * 0.33 + 11) / 20) ** 2]
        )
        bs, ts = [], []
        for k, ang in enumerate(np.linspace(52, -52, 6)):
            r = np.radians(ang)
            ln = 20 + 1.6 * abs(ang) / 52 - (2 if k in (2, 3) else 0)
            bs.append(end + [1.5, 4.6 * np.sin(r), 0])
            ts.append(
                end
                + [
                    -ln * np.cos(r * 0.92),
                    ln * 0.98 * np.sin(r),
                    p.tail + ripple(k) * 0.4,
                ]
            )
        self.fin(bs, ts, P_FIN, 0.10, bend=(0, 0, -p.tail_curl))
        # dorsal
        bs, ts = [], []
        for k, (az, el) in enumerate(((180, 72), (180, 57), (180, 43), (180, 30))):
            q = self.on_surface(_dir(az, el)[None])[0]
            bs.append(q * 0.97)
            ts.append(q + np.array([-6 - 1.5 * k, 13.5 - 3.6 * k, ripple(k)]))
        self.fin(bs, ts, P_FIN + 1, 0.09)
        # anal
        bs, ts = [], []
        for k, (az, el) in enumerate(((180, -58), (180, -46), (180, -33))):
            q = self.on_surface(_dir(az, el)[None])[0]
            bs.append(q * 0.97)
            ts.append(q + np.array([-6 - 1.5 * k, -10 + 3.2 * k, -ripple(k)]))
        self.fin(bs, ts, P_FIN + 2, 0.09)
        # pectorals, mirrored
        for j, s in enumerate((-1, 1)):
            bs, ts = [], []
            for k, ang in enumerate(np.linspace(38, -52, 6)):
                q = self.on_surface(
                    (_dir(88 - 1.2 * k, -6 - 3.4 * k) * [1, 1, s])[None]
                )[0]
                r = np.radians(ang + 26 * p.flap)
                spread = np.radians(40 + 24 * p.flap)
                ln = 15.5 - 0.8 * abs(k - 2.2)
                bs.append(q + np.array([0, 0, 0.3 * s]))
                ts.append(
                    q
                    + ln
                    * np.array(
                        [
                            -np.cos(r) * np.cos(spread),
                            np.sin(r),
                            s * np.cos(r) * np.sin(spread) + 0.25 * s,
                        ]
                    )
                )
            self.fin(bs, ts, P_FIN + 3 + j, 0.10)

    # ----------------------------------------------------------- spines
    def draw_spines(self):
        f = np.clip(self.p.inflate, 0, 1.1)
        k = 0
        items = []
        for az, el in SPINES:
            for s in ((1,) if az in (0, 180) else (1, -1)):
                items.append((_dir(az, el) * [1, 1, s], 1.0))
        cow = [((0, 63), 1.9), ((0, 70), 2.5), ((0, 77), 2.0)]  # forehead cowlick
        root = _dir(0, 70)
        items = [it for it in items if it[0] @ root < np.cos(np.radians(27))]
        items += [(_dir(*d), l) for d, l in cow]
        D = np.array([d for d, _ in items]) * self.r
        Q = self.on_surface(D)
        N = self.normal(Q)
        eyes = np.array(self.eyes)
        for (d, scale), q, n in zip(items, Q, N):
            if (np.linalg.norm(eyes - q, axis=1) < self.eye_r + 2.2).any():
                continue
            lean = np.array([-1.0, 0.10, 0]) * (1 - f) * (0.95 if scale == 1 else 0.35)
            # splay spines that point at the camera so they stay readable
            cam = np.array([0, 0, 1]) @ self.R
            dr = _n(n + lean - 0.92 * f * max(0, n @ cam) * cam)
            if scale > 1:
                fan = {1.9: 0.42, 2.5: 0.02, 2.0: -0.55}[scale]
                dr = _n(np.array([fan - 0.12 * (1 - f), 1.0, -0.6 * fan]))
                ln = (4.6 + 2.2 * f) * scale
            else:
                ln = 5.4 + 5.2 * f
            self._spine(
                q - dr * 0.8,
                q + dr * ln,
                n,
                P_SPINE + k,
                ((1.55 if scale == 1 else 1.9) + 0.65 * f) * self.p.scale,
                d[1] < -0.2,
            )
            k += 1

    def _spine(self, b, t, n, pid, hw, on_belly=False):
        nz = self.view(n)[2]
        bx, by, bz = self.px(b)
        tx, ty, tz = self.px(t)
        L = np.hypot(tx - bx, ty - by)
        if nz < -0.45:
            return
        X, Y = np.meshgrid(np.arange(SIZE) + 0.5, np.arange(SIZE) + 0.5)
        if L < 3.2 * self.p.scale:  # pointing at the camera: a small lit stud
            if nz < 0:
                return
            x, y = int(np.floor((bx + tx) / 2)), int(np.floor((by + ty) / 2))
            stud = (
                (0, 0, "belly_5"),
                (1, 0, "belly_4"),
                (0, 1, "belly_3"),
                (1, 1, "belly_2"),
            )
            if self.p.inflate > 0.3:  # erect spine seen end-on
                stud = (
                    (0, -1, "belly_5"),
                    (0, 0, "belly_5"),
                    (1, 0, "belly_4"),
                    (-1, 0, "belly_4"),
                    (-1, 1, "belly_3"),
                    (0, 1, "belly_3"),
                    (1, 1, "belly_2"),
                    (-1, 2, "belly_1" if on_belly else "body_2"),
                    (0, 2, "belly_1" if on_belly else "body_2"),
                    (1, 2, "belly_1" if on_belly else "body_2"),
                    (2, 1, "belly_1" if on_belly else "body_2"),
                )
            for i, j, c in stud:
                self._block(x, y, i, j, c, part=P_BODY, new_id=pid)
            return
        ux, uy = (tx - bx) / L, (ty - by) / L
        s = (X - bx) * ux + (Y - by) * uy
        w = -(X - bx) * uy + (Y - by) * ux
        half = hw * (1 - s / (L + 0.8)) + 0.28
        m = (s >= 0) & (s <= L) & (np.abs(w) <= half)
        zz = bz + (tz - bz) * np.clip(s / L, 0, 1) + 1.0
        free = np.isin(self.id, (P_NONE, P_BODY)) | (self.id >= P_SPINE)
        if nz < 0:
            free = self.id == P_NONE
        m &= free & (zz > self.z - (3 if nz > 0 else 1e9))
        # lit half faces up
        under = w * (1 if ux > 0 else -1) > 0.25
        col = np.where(under, IDX["belly_3"], IDX["belly_5"])
        col = np.where(
            s < L * 0.34,
            np.where(
                under,
                IDX["belly_1" if on_belly else "body_2"],
                IDX["belly_4" if on_belly else "body_4"],
            ),
            col,
        )
        col = np.where((s >= L * 0.34) & (s < L * 0.55) & under, IDX["belly_2"], col)
        self.col = np.where(m, col, self.col)
        self.id = np.where(m, pid, self.id)
        self.z = np.where(m, zz, self.z)
        self.lock |= m

    # ----------------------------------------------------------- pixel passes
    @staticmethod
    def _shift(a, dx, dy, fill):
        out = np.full_like(a, fill)
        h, w = a.shape
        out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = a[
            max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)
        ]
        return out

    def cleanup(self):
        """Dissolve orphan pixels so shading reads as deliberate clusters."""
        for _ in range(3):
            nb = [
                self._shift(self.col, dx, dy, -1)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ]
            ni = [
                self._shift(self.id, dx, dy, 0)
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ]
            same = sum((c == self.col) & (i == self.id) for c, i in zip(nb, ni))
            todo = (same == 0) & (self.id > 0) & (self.id < P_SPINE) & ~self.lock
            for y, x in zip(*np.nonzero(todo)):
                c = [int(a[y, x]) for a, i in zip(nb, ni) if i[y, x] == self.id[y, x]]
                if c:
                    self.col[y, x] = max(sorted(set(c)), key=c.count)

    def separate(self):
        """Inner lines where one part overlaps another, plus contact shadows."""
        idm, col = self.id.copy(), self.col.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nz = self._shift(idm, dx, dy, 0), self._shift(self.z, dx, dy, -1e9)
            behind = (idm > 0) & (ni > 0) & (ni != idm) & (nz > self.z)
            soft = (idm < P_SPINE) & (ni < P_SPINE)
            eyeish = np.isin(idm, (P_EYE, P_LID)) | np.isin(ni, (P_EYE, P_LID))
            self.col = np.where(behind & soft & ~eyeish, IDX["outline_warm"], self.col)
            # crisp dark ring where eyeball meets skin or lid
            skin = np.isin(idm, (P_BODY, P_LID)) & (ni == P_EYE)
            self.col = np.where(skin, IDX["outline"], self.col)
            # shadow directly under each spine
            if (dx, dy) == (0, 1):
                sh = (idm == P_BODY) & (ni >= P_SPINE) & ~self.lock
                dk = np.vectorize(lambda v: DARKER.get(int(v), int(v)))(col)
                self.col = np.where(sh, dk, self.col)

    def outline(self):
        filled = self.id > 0
        n = {
            d: self._shift(filled, *d, False)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1))
        }
        edge = ~filled & (n[1, 0] | n[-1, 0] | n[0, 1] | n[0, -1])
        # sel-out: rim facing the light is warm, the rest is plum
        lit = edge & n[0, -1] & ~n[0, 1]
        self.col = np.where(
            edge, np.where(lit, IDX["outline_warm"], IDX["outline"]), self.col
        )
        self.id = np.where(edge, 99, self.id)

    def drop_specks(self):
        """Keep only the connected character."""
        f = self.id > 0
        seen = np.zeros_like(f)
        best = None
        for y, x in zip(*np.nonzero(f)):
            if seen[y, x]:
                continue
            st, comp = [(y, x)], []
            seen[y, x] = True
            while st:
                a, b = st.pop()
                comp.append((a, b))
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        r, c = a + i, b + j
                        if (
                            0 <= r < SIZE
                            and 0 <= c < SIZE
                            and f[r, c]
                            and not seen[r, c]
                        ):
                            seen[r, c] = True
                            st.append((r, c))
            if best is None or len(comp) > len(best):
                best = comp
        keep = np.zeros_like(f)
        keep[tuple(np.array(best).T)] = True
        self.id[~keep] = 0
        self.col[~keep] = -1

    def render(self):
        self.draw_body()
        self.draw_face()
        self.draw_fins()
        self.draw_spines()
        self.cleanup()
        self.separate()
        self.drop_specks()
        self.outline()
        out = np.zeros((SIZE, SIZE, 4), np.uint8)
        m = self.id > 0
        out[m, :3] = RGB[self.col[m]]
        out[m, 3] = 255
        return Image.fromarray(out, "RGBA")


def render(**kw):
    """Left-facing poses are exact mirrors, so they always match flip_h."""
    p = Pose(**kw)
    if p.yaw > 90:
        p.yaw, p.dx = 180 - p.yaw, -p.dx
        return Rig(p).render().transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return Rig(p).render()
