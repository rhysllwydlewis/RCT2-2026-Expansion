"""
A tiny orthographic ray caster for drawing RCT2-style building sprites.

It uses the same projection as make_sprites.Scene:
    screen_x = ox + (ry - rx)
    screen_y = oy + 16 + (rx + ry) / 2 - z
where (rx, ry) is the model point rotated by the view rotation. Every pixel is a ray
travelling along -(1, 1, 1) in view space; the nearest primitive wins, so rotations,
occlusion and perspective-correct patterns on curved surfaces come for free.

Primitives (all in model coordinates, origin at the footprint centre, z up):
    Box, Sphere (optionally a dome above zmin), Cylinder, Cone, Pyramid
Each has a shader: f(x, y, z, nx, ny, nz) -> (r, g, b) or (r, g, b, emissive 0..1)
or None to let the ray pass through (used for cut-outs such as doorways).
"""
import math
import numpy as np
from PIL import Image

import make_sprites as ms

LIGHT = np.array([0.62, 0.28, 0.73])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
NEG = -1e9


def _rot_arr(r, x, y):
    r &= 3
    if r == 0:
        return x, y
    if r == 1:
        return y, -x
    if r == 2:
        return -x, -y
    return -y, x


class Prim:
    def __init__(self, shader):
        self.shader = shader

    def hit(self, p0, d):  # returns t, nx, ny, nz arrays
        raise NotImplementedError


def _empty(shape):
    return np.full(shape, NEG), np.zeros(shape), np.zeros(shape), np.zeros(shape)


class Box(Prim):
    def __init__(self, c, half, z0, z1, shader):
        super().__init__(shader)
        self.cx, self.cy = c
        self.hx, self.hy = half if isinstance(half, tuple) else (half, half)
        self.z0, self.z1 = z0, z1

    def hit(self, p0, d):
        px, py, pz = p0
        dx, dy, dz = d
        lo = (self.cx - self.hx, self.cy - self.hy, self.z0)
        hi = (self.cx + self.hx, self.cy + self.hy, self.z1)
        t_lo = np.full(px.shape, -np.inf)
        t_hi = np.full(px.shape, np.inf)
        axis_hi = np.zeros(px.shape, dtype=int)
        for i, (p, dd) in enumerate(((px, dx), (py, dy), (pz, dz))):
            t1 = (lo[i] - p) / dd
            t2 = (hi[i] - p) / dd
            tmin, tmax = np.minimum(t1, t2), np.maximum(t1, t2)
            t_lo = np.maximum(t_lo, tmin)
            upd = tmax < t_hi
            axis_hi = np.where(upd, i, axis_hi)
            t_hi = np.minimum(t_hi, tmax)
        ok = t_hi >= t_lo
        t = np.where(ok, t_hi, NEG)
        nx = np.zeros(px.shape)
        ny = np.zeros(px.shape)
        nz = np.zeros(px.shape)
        sgn = (np.sign(dx), np.sign(dy), np.sign(dz))
        nx = np.where(axis_hi == 0, sgn[0], 0.0)
        ny = np.where(axis_hi == 1, sgn[1], 0.0)
        nz = np.where(axis_hi == 2, sgn[2], 0.0)
        return t, nx, ny, nz


class Sphere(Prim):
    def __init__(self, c, r, shader, zmin=None):
        super().__init__(shader)
        self.c, self.r, self.zmin = c, r, zmin

    def hit(self, p0, d):
        cx, cy, cz = self.c
        qx, qy, qz = p0[0] - cx, p0[1] - cy, p0[2] - cz
        a = d[0] ** 2 + d[1] ** 2 + d[2] ** 2
        b = qx * d[0] + qy * d[1] + qz * d[2]
        cc = qx * qx + qy * qy + qz * qz - self.r ** 2
        disc = b * b - a * cc
        ok = disc >= 0
        sq = np.sqrt(np.where(ok, disc, 0))
        t = (-b + sq) / a
        hx = qx + t * d[0]
        hy = qy + t * d[1]
        hz = qz + t * d[2]
        if self.zmin is not None:
            ok &= (hz + cz) >= self.zmin - 1e-6
        t = np.where(ok, t, NEG)
        return t, hx / self.r, hy / self.r, hz / self.r


class Cylinder(Prim):
    def __init__(self, c, r, z0, z1, shader, cap=None, back=False):
        super().__init__(shader)
        self.c, self.r, self.z0, self.z1 = c, r, z0, z1
        self.cap = cap
        self.back = back              # far inner wall of a hollow ring (inward normal, no caps)

    def hit(self, p0, d):
        qx, qy = p0[0] - self.c[0], p0[1] - self.c[1]
        a = d[0] ** 2 + d[1] ** 2
        b = qx * d[0] + qy * d[1]
        cc = qx * qx + qy * qy - self.r ** 2
        disc = b * b - a * cc
        ok = disc >= 0
        sq = np.sqrt(np.where(ok, disc, 0))
        if self.back:
            t_b = (-b - sq) / a
            hz = p0[2] + t_b * d[2]
            ok_b = ok & (hz >= self.z0) & (hz <= self.z1)
            sx, sy = qx + t_b * d[0], qy + t_b * d[1]
            return (np.where(ok_b, t_b, NEG), -sx / self.r, -sy / self.r, np.zeros(sx.shape))
        t_side = (-b + sq) / a
        hz = p0[2] + t_side * d[2]
        ok_side = ok & (hz >= self.z0) & (hz <= self.z1)
        t_side = np.where(ok_side, t_side, NEG)
        t_cap = (self.z1 - p0[2]) / d[2]
        hx = qx + t_cap * d[0]
        hy = qy + t_cap * d[1]
        ok_cap = hx * hx + hy * hy <= self.r ** 2
        t_cap = np.where(ok_cap, t_cap, NEG)
        use_cap = t_cap > t_side
        t = np.where(use_cap, t_cap, t_side)
        sx = qx + t_side * d[0]
        sy = qy + t_side * d[1]
        nx = np.where(use_cap, 0.0, sx / self.r)
        ny = np.where(use_cap, 0.0, sy / self.r)
        nz = np.where(use_cap, 1.0, 0.0)
        return t, nx, ny, nz


class Cone(Prim):
    """Right circular cone: radius R at z0 shrinking to the apex at zt."""

    def __init__(self, c, R, z0, zt, shader):
        super().__init__(shader)
        self.c, self.R, self.z0, self.zt = c, R, z0, zt

    def hit(self, p0, d):
        k = self.R / (self.zt - self.z0)
        qx, qy, qz = p0[0] - self.c[0], p0[1] - self.c[1], p0[2] - self.zt
        k2 = k * k
        a = d[0] ** 2 + d[1] ** 2 - k2 * d[2] ** 2
        b = qx * d[0] + qy * d[1] - k2 * qz * d[2]
        cc = qx * qx + qy * qy - k2 * qz * qz
        disc = b * b - a * cc
        ok = disc >= 0
        sq = np.sqrt(np.where(ok, disc, 0))
        t1 = (-b + sq) / a
        t2 = (-b - sq) / a
        best = np.full(p0[0].shape, NEG)
        for t in (t1, t2):
            hz = p0[2] + t * d[2]
            good = ok & (hz >= self.z0) & (hz <= self.zt)
            best = np.maximum(best, np.where(good, t, NEG))
        # base disc
        t_base = (self.z0 - p0[2]) / d[2]
        bx = qx + t_base * d[0]
        by = qy + t_base * d[1]
        base_ok = (bx * bx + by * by <= self.R ** 2) & (d[2] < 0)
        t = best
        hx = qx + t * d[0]
        hy = qy + t * d[1]
        hz = (p0[2] + t * d[2]) - self.zt
        n = np.sqrt(hx * hx + hy * hy + (k2 * hz) ** 2)
        n = np.where(n == 0, 1, n)
        return t, hx / n, hy / n, (-k2 * hz) / n


class Pyramid(Prim):
    """Square pyramid: half-size a at z0 shrinking to the apex at zt."""

    def __init__(self, c, a, z0, zt, shader):
        super().__init__(shader)
        self.c, self.a, self.z0, self.zt = c, a, z0, zt

    def hit(self, p0, d):
        k = self.a / (self.zt - self.z0)
        qx, qy, qz = p0[0] - self.c[0], p0[1] - self.c[1], p0[2] - self.zt
        best = np.full(p0[0].shape, NEG)
        bn = [np.zeros(p0[0].shape) for _ in range(3)]
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            # plane: sx*x + sy*y = -k*z'  (z' = z - zt <= 0)  ->  s.q + t*s.d + k*(qz + t*dz) = 0
            den = sx * d[0] + sy * d[1] + k * d[2]
            with np.errstate(divide='ignore', invalid='ignore'):
                t = -(sx * qx + sy * qy + k * qz) / den
            hx, hy, hz = qx + t * d[0], qy + t * d[1], p0[2] + t * d[2]
            lim = k * (self.zt - hz)
            if sx != 0:
                inside = np.abs(hy) <= lim + 1e-6
            else:
                inside = np.abs(hx) <= lim + 1e-6
            good = inside & (hz >= self.z0) & (hz <= self.zt) & np.isfinite(t)
            upd = good & (t > best)
            best = np.where(upd, t, best)
            n = math.sqrt(1 + k * k)
            bn[0] = np.where(upd, sx / n, bn[0])
            bn[1] = np.where(upd, sy / n, bn[1])
            bn[2] = np.where(upd, k / n, bn[2])
        return best, bn[0], bn[1], bn[2]



class Frustum(Prim):
    """Square frustum: half-size a0 at z0 to a1 at z1. back=True returns the far wall
    (normal flipped) so hollow lattices show their inside."""

    def __init__(self, c, a0, a1, z0, z1, shader, back=False):
        super().__init__(shader)
        self.c, self.a0, self.a1, self.z0, self.z1, self.back = c, a0, a1, z0, z1, back

    def hit(self, p0, d):
        m = (self.a1 - self.a0) / (self.z1 - self.z0)
        qx, qy = p0[0] - self.c[0], p0[1] - self.c[1]
        pz = p0[2]
        best = np.full(p0[0].shape, NEG if not self.back else 1e9)
        bn = [np.zeros(p0[0].shape) for _ in range(3)]
        n = math.sqrt(1 + m * m)
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            den = sx * d[0] + sy * d[1] - m * d[2]
            with np.errstate(divide='ignore', invalid='ignore'):
                t = (self.a0 + m * (pz - self.z0) - sx * qx - sy * qy) / den
            hx, hy, hz = qx + t * d[0], qy + t * d[1], pz + t * d[2]
            lim = self.a0 + m * (hz - self.z0)
            inside = (np.abs(hy) if sx != 0 else np.abs(hx)) <= lim + 1e-6
            good = inside & (hz >= self.z0) & (hz <= self.z1) & np.isfinite(t)
            upd = good & ((t > best) if not self.back else (t < best))
            best = np.where(upd, t, best)
            f = -1.0 if self.back else 1.0
            bn[0] = np.where(upd, f * sx / n, bn[0])
            bn[1] = np.where(upd, f * sy / n, bn[1])
            bn[2] = np.where(upd, f * (-m) / n, bn[2])
        if self.back:
            best = np.where(best > 1e8, NEG, best)
        return best, bn[0], bn[1], bn[2]

def render(w, h, ox, oy, rot, prims, ambient=0.56, diffuse=0.62, outline=True):
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    u = xs - ox + 0.5
    v = ys - oy - 16 + 0.5
    # particular solution for (u, v) = A (rx, ry, z)
    rx = -u / 2 + 0.5 * v / 1.5
    ry = u / 2 + 0.5 * v / 1.5
    z = -v / 1.5
    inv = (4 - rot) % 4
    mx, my = _rot_arr(inv, rx, ry)
    ddx, ddy = _rot_arr(inv, np.array(1.0), np.array(1.0))
    p0 = (mx, my, z)
    d = (float(ddx), float(ddy), 1.0)

    best_t = np.full((h, w), NEG)
    best_id = np.full((h, w), -1, dtype=int)
    nxs = np.zeros((h, w))
    nys = np.zeros((h, w))
    nzs = np.zeros((h, w))
    for i, p in enumerate(prims):
        t, nx, ny, nz = p.hit(p0, d)
        # cut-out shaders: skip pixels the shader rejects by re-testing later
        upd = t > best_t
        best_t = np.where(upd, t, best_t)
        best_id = np.where(upd, i, best_id)
        nxs = np.where(upd, nx, nxs)
        nys = np.where(upd, ny, nys)
        nzs = np.where(upd, nz, nzs)

    img = np.zeros((h, w, 4), dtype=np.uint8)
    hx_all = p0[0] + best_t * d[0]
    hy_all = p0[1] + best_t * d[1]
    hz_all = p0[2] + best_t * d[2]
    L = LIGHT
    # pixels whose shader returns None (cut-outs) are peeled: the surface is skipped for that pixel
    # and the next nearest one is tried, a few layers deep.
    alive = best_id >= 0
    todo = [tuple(v) for v in np.argwhere(alive)]
    pending = []                                      # (yy, xx, pid, px, py, pz, nx, ny, nz)

    def paint(yy, xx, res, nx_, ny_, nz_):
        emit = res[3] if len(res) > 3 else 0.0
        vx, vy = _rot_arr(rot, np.array(nx_), np.array(ny_))
        f = ambient + diffuse * max(0.0, float(vx) * L[0] + float(vy) * L[1] + nz_ * L[2])
        f = f * (1 - emit) + 1.0 * emit
        img[yy, xx] = (min(255, int(res[0] * f)), min(255, int(res[1] * f)), min(255, int(res[2] * f)), 255)

    for yy, xx in todo:
        pid = best_id[yy, xx]
        nx_, ny_, nz_ = nxs[yy, xx], nys[yy, xx], nzs[yy, xx]
        res = prims[pid].shader(hx_all[yy, xx], hy_all[yy, xx], hz_all[yy, xx], nx_, ny_, nz_)
        if res is None:
            pending.append((yy, xx, pid))
        else:
            paint(yy, xx, res, nx_, ny_, nz_)
    if pending:
        ys_ = np.array([q[0] for q in pending])
        xs_ = np.array([q[1] for q in pending])
        skip = np.zeros((len(prims), len(pending)), dtype=bool)
        for k, q in enumerate(pending):
            skip[q[2], k] = True
        sub = (p0[0][ys_, xs_], p0[1][ys_, xs_], p0[2][ys_, xs_])
        live = np.ones(len(pending), dtype=bool)
        alive[ys_, xs_] = False
        for _layer in range(6):
            if not live.any():
                break
            bt = np.full(len(pending), NEG)
            bi = np.full(len(pending), -1)
            bnx, bny, bnz = np.zeros(len(pending)), np.zeros(len(pending)), np.zeros(len(pending))
            for i, p in enumerate(prims):
                t, nx, ny, nz = p.hit(sub, d)
                t = np.where(skip[i], NEG, t)
                upd = t > bt
                bt = np.where(upd, t, bt)
                bi = np.where(upd, i, bi)
                bnx, bny, bnz = np.where(upd, nx, bnx), np.where(upd, ny, bny), np.where(upd, nz, bnz)
            for k in np.nonzero(live)[0]:
                if bi[k] < 0 or bt[k] <= NEG / 2:
                    live[k] = False
                    continue
                px_ = sub[0][k] + bt[k] * d[0]
                py_ = sub[1][k] + bt[k] * d[1]
                pz_ = sub[2][k] + bt[k] * d[2]
                res = prims[bi[k]].shader(px_, py_, pz_, bnx[k], bny[k], bnz[k])
                if res is None:
                    skip[bi[k], k] = True
                else:
                    live[k] = False
                    alive[ys_[k], xs_[k]] = True
                    best_t[ys_[k], xs_[k]] = bt[k]
                    paint(ys_[k], xs_[k], res, bnx[k], bny[k], bnz[k])

    out = Image.fromarray(img, 'RGBA').copy()
    if outline:
        a = alive
        px = out.load()
        dark = ms.OUTLINE
        pad = np.pad(a, 1)
        tp = np.pad(best_t, 1, constant_values=NEG)
        for yy in range(h):
            for xx in range(w):
                if not a[yy, xx]:
                    continue
                edge = False
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    if not pad[yy + 1 + dy, xx + 1 + dx]:
                        edge = True
                        break
                    if tp[yy + 1 + dy, xx + 1 + dx] - best_t[yy, xx] > 5.0:
                        edge = True
                        break
                if edge:
                    px[xx, yy] = dark
    return out


def _recast(prims, p0, d, skip):
    """Single-pixel fallback when a shader punched a hole in a surface."""
    p0a = tuple(np.array([[c]]) for c in p0)
    for _ in range(4):
        best_t, best_i, best_n = NEG, -1, None
        for i, p in enumerate(prims):
            if i in skip:
                continue
            t, nx, ny, nz = p.hit(p0a, d)
            if t[0, 0] > best_t:
                best_t, best_i, best_n = t[0, 0], i, (nx[0, 0], ny[0, 0], nz[0, 0])
        if best_i < 0 or best_t <= NEG / 2:
            return None, None
        px, py, pz = p0[0] + best_t * d[0], p0[1] + best_t * d[1], p0[2] + best_t * d[2]
        res = prims[best_i].shader(px, py, pz, *best_n)
        if res is not None:
            return res, best_n
        skip = skip | {best_i}
    return None, None


# ----------------------------------------------------------------------
# little helpers for shaders
# ----------------------------------------------------------------------
def hexc(s):
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def glyph_hit(text, col, row):
    """True when the 5x7 font pixel (col, row) of the text is lit. Row 0 is the top."""
    from make_sprites import FONT
    if row < 0 or row > 6 or col < 0:
        return False
    idx, sub = divmod(int(col), 6)
    if idx >= len(text) or sub > 4:
        return False
    g = FONT.get(text[idx])
    if g is None:
        return False
    return g[int(row)][sub] == '1'


def text_width(text):
    return 6 * len(text) - 1
