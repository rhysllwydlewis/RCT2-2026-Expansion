#!/usr/bin/env python3
"""
Generates the sprites for two custom OpenRCT2 objects:

  rhys.ride.munchkin_kiosk  - 1x1 stall (fruit juice + cookies)
  rhys.ride.play_centre     - 3x3 indoor play centre building

Everything is drawn from scratch with PIL polygons using OpenRCT2's isometric
projection:

    screen_x = y - x
    screen_y = (x + y) / 2 - z

The four direction sprites are real rotations of one 3D model. OpenRCT2 picks
sprite number `direction`, and view rotation r maps world (x, y) to
rotate(r): 1 -> (y, -x), 2 -> (-x, -y), 3 -> (-y, x), so sprite r is the model
rendered with that rotation about the footprint centre.

Usage: make_sprites.py <objects_dir>   (the folder that contains 'custom/')
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

OUTLINE = (40, 36, 48, 255)


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def shade(c, f):
    return (min(255, int(c[0] * f)), min(255, int(c[1] * f)), min(255, int(c[2] * f)), 255)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


# ----------------------------------------------------------------------
# Palette handling.
# The repo build (gxc, default mode) only keeps pixels whose RGB exactly
# matches the RCT2 palette, so snap every pixel to the nearest allowed
# palette entry. Special entries are skipped: transparent (0), near-black
# text shades (1-9), the three remap ramps (46-57, 202-213, 243-254) and
# the animated water range (230-242).
# ----------------------------------------------------------------------
_PAL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rct2_palette.json')))
_BLOCKED = set(range(0, 10)) | set(range(46, 58)) | set(range(202, 214)) | set(range(230, 255))
_ALLOWED = [(i, tuple(c)) for i, c in enumerate(_PAL) if i not in _BLOCKED]
_cache = {}


def nearest(c3):
    if c3 not in _cache:
        best = min(_ALLOWED, key=lambda ic: sum((ic[1][k] - c3[k]) ** 2 for k in range(3)))
        _cache[c3] = best[1]
    return _cache[c3]


def quantize(img):
    img = img.convert('RGBA')
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a < 128:
                px[x, y] = (0, 0, 0, 0)
            else:
                c = nearest((r, g, b))
                px[x, y] = (c[0], c[1], c[2], 255)
    return img


# ----------------------------------------------------------------------
# A tiny 3D scene helper.
# Model coordinates are relative to the footprint centre. `rot` is the view
# rotation. Faces are indexed by outward normal:
#   0: (1, 0)  1: (0, 1)  2: (-1, 0)  3: (0, -1)
# and each face has a tangent t = (-ny, nx) which always runs left -> right on
# screen once the face is visible, so pixel text reads correctly.
# ----------------------------------------------------------------------
NORMALS = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def rot_xy(r, x, y):
    r &= 3
    if r == 0:
        return x, y
    if r == 1:
        return y, -x
    if r == 2:
        return -x, -y
    return -y, x


class Scene:
    def __init__(self, w, h, ox, oy, rot, centre=(16, 16)):
        self.w, self.h, self.ox, self.oy, self.rot, self.centre = w, h, ox, oy, rot, centre
        self.img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.items = []

    # ---- projection ----
    def P(self, mx, my, z):
        rx, ry = rot_xy(self.rot, mx, my)
        x, y = rx + self.centre[0], ry + self.centre[1]
        return (self.ox + (y - x), self.oy + (x + y) / 2.0 - z)

    def depth(self, mx, my):
        rx, ry = rot_xy(self.rot, mx, my)
        return rx + ry

    def vis(self, fi):
        n = NORMALS[fi]
        rn = rot_xy(self.rot, *n)
        if rn == (1, 0):
            return 'L'
        if rn == (0, 1):
            return 'R'
        return None

    def side_shade(self, fi, col, amount=0.78):
        return col if self.vis(fi) == 'L' else shade(col, amount)

    def fpt(self, fi, u, z, off=0.0, h=0.0, c=(0, 0)):
        """Point on face fi of a block of half-size h centred on c."""
        n = NORMALS[fi]
        t = (-n[1], n[0])
        return self.P(c[0] + n[0] * (h + off) + t[0] * u, c[1] + n[1] * (h + off) + t[1] * u, z)

    def poly(self, pts, fill, outline=True):
        self.d.polygon(pts, fill=fill, outline=OUTLINE if outline else None)

    # ---- face level drawing ----
    def fquad(self, fi, h, u0, u1, z0, z1, fill, off=0.0, c=(0, 0), outline=False, dark=0.78):
        if self.vis(fi) is None:
            return
        col = fill if self.vis(fi) == 'L' else shade(fill, dark)
        pts = [self.fpt(fi, u0, z0, off, h, c), self.fpt(fi, u1, z0, off, h, c),
               self.fpt(fi, u1, z1, off, h, c), self.fpt(fi, u0, z1, off, h, c)]
        self.poly(pts, col, outline)

    def fpoly(self, fi, h, uz_points, fill, off=0.0, c=(0, 0), outline=False, dark=0.78):
        if self.vis(fi) is None:
            return
        col = fill if self.vis(fi) == 'L' else shade(fill, dark)
        self.poly([self.fpt(fi, u, z, off, h, c) for (u, z) in uz_points], col, outline)

    def fcircle(self, fi, h, u, z, r, fill, off=0.0, c=(0, 0), outline=False, n=20, dark=0.78):
        pts = [(u + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        self.fpoly(fi, h, pts, fill, off, c, outline, dark)

    def farch(self, fi, h, u, z, r_in, r_out, fill, off=0.0, c=(0, 0), outline=False, a0=0.0, a1=math.pi, seg=14):
        pts = []
        for k in range(seg + 1):
            a = a0 + (a1 - a0) * k / seg
            pts.append((u + r_out * math.cos(a), z + r_out * math.sin(a)))
        for k in range(seg, -1, -1):
            a = a0 + (a1 - a0) * k / seg
            pts.append((u + r_in * math.cos(a), z + r_in * math.sin(a)))
        self.fpoly(fi, h, pts, fill, off, c, outline)

    def ftext(self, fi, h, text, u_centre, z0, pu, pz, colours, off=0.0, c=(0, 0)):
        if self.vis(fi) is None:
            return
        total = len(text) * 6 - 1
        u_start = u_centre - total * pu / 2.0
        for li, ch in enumerate(text):
            glyph = FONT.get(ch)
            if not glyph:
                continue
            col = colours[li % len(colours)]
            for row, bits in enumerate(glyph):
                for cx_, b in enumerate(bits):
                    if b == '1':
                        ua = u_start + (li * 6 + cx_) * pu
                        za = z0 + (6 - row) * pz
                        self.fquad(fi, h, ua, ua + pu, za, za + pz, col, off + 0.05, c)

    # ---- solids ----
    def block(self, h, z0, z1, left, right, top, c=(0, 0), outline=True, hy=None):
        hx = h
        hy = h if hy is None else hy
        # faces (draw only visible)
        for fi in range(4):
            v = self.vis(fi)
            if v is None:
                continue
            n = NORMALS[fi]
            half_u = hy if n[0] != 0 else hx
            half_n = hx if n[0] != 0 else hy
            pts = [self.fpt(fi, -half_u, z0, 0, half_n, c), self.fpt(fi, half_u, z0, 0, half_n, c),
                   self.fpt(fi, half_u, z1, 0, half_n, c), self.fpt(fi, -half_u, z1, 0, half_n, c)]
            self.poly(pts, left if v == 'L' else right, outline)
        corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        self.poly([self.P(c[0] + a, c[1] + b, z1) for a, b in corners], top, outline)

    def frustum(self, h0, z0, h1, z1, left, right, top, bands=0, band_alt=None, c=(0, 0), outline=True):
        for fi in range(4):
            v = self.vis(fi)
            if v is None:
                continue
            base = left if v == 'L' else right
            alt = None if band_alt is None else (band_alt if v == 'L' else shade(band_alt, 0.78))
            n = max(1, bands)
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                ha, hb = h0 + (h1 - h0) * t0, h0 + (h1 - h0) * t1
                za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
                col = base if (alt is None or k % 2 == 0) else alt
                pts = [self.fpt(fi, -ha, za, 0, ha, c), self.fpt(fi, ha, za, 0, ha, c),
                       self.fpt(fi, hb, zb, 0, hb, c), self.fpt(fi, -hb, zb, 0, hb, c)]
                self.poly(pts, col, False)
            if outline:
                pts = [self.fpt(fi, -h0, z0, 0, h0, c), self.fpt(fi, h0, z0, 0, h0, c),
                       self.fpt(fi, h1, z1, 0, h1, c), self.fpt(fi, -h1, z1, 0, h1, c)]
                self.d.line(pts + [pts[0]], fill=OUTLINE)
        corners = [(-h1, -h1), (h1, -h1), (h1, h1), (-h1, h1)]
        self.poly([self.P(c[0] + a, c[1] + b, z1) for a, b in corners], top, outline)

    def ball(self, mx, my, mz, r, fill, outline=True, highlight=True):
        sx, sy = self.P(mx, my, mz)
        self.d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=fill, outline=OUTLINE if outline else None)
        if highlight:
            hr = max(0.8, r * 0.28)
            self.d.ellipse([sx - r * 0.5 - hr, sy - r * 0.5 - hr, sx - r * 0.5 + hr, sy - r * 0.5 + hr],
                           fill=mix(fill, (255, 255, 255), 0.65))

    def striped_ball(self, mx, my, mz, r, bands):
        sx, sy = self.P(mx, my, mz)
        n = len(bands)
        base = Image.new('RGBA', (self.w, self.h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(base)
        for i in range(n):
            xa = sx - r + 2 * r * i / n
            xb = sx - r + 2 * r * (i + 1) / n
            bd.rectangle([xa, sy - r - 1, xb, sy + r + 1], fill=bands[i])
        mask = Image.new('L', (self.w, self.h), 0)
        ImageDraw.Draw(mask).ellipse([sx - r, sy - r, sx + r, sy + r], fill=255)
        self.img.paste(base, (0, 0), mask)
        self.d = ImageDraw.Draw(self.img)
        self.d.ellipse([sx - r, sy - r, sx + r, sy + r], outline=OUTLINE)
        self.d.ellipse([sx - r * 0.65, sy - r * 0.7, sx - r * 0.25, sy - r * 0.3], fill=(255, 255, 255, 255))

    def line3(self, a, b, col, width=1):
        self.d.line([self.P(*a), self.P(*b)], fill=col, width=width)

    def dice(self, cx, cy, z0, size, body, pip=(255, 255, 255, 255), hide_outline=False):
        h = size / 2.0
        self.block(h, z0, z0 + size, body, shade(body, 0.72), mix(body, (255, 255, 255), 0.35), c=(cx, cy))
        zc = z0 + h
        # one pip on each visible side, three on top
        for fi in range(4):
            v = self.vis(fi)
            if v is None:
                continue
            u_pips = [0] if fi % 2 == 0 else [-h * 0.45, h * 0.45]
            for u in u_pips:
                p = self.fpt(fi, u, zc, 0.05, h, (cx, cy))
                self.d.ellipse([p[0] - 1.2, p[1] - 1.2, p[0] + 1.2, p[1] + 1.2], fill=pip if v == 'L' else shade(pip, 0.85))
        zt = z0 + size
        for dx, dy in ((-h * 0.45, -h * 0.45), (0, 0), (h * 0.45, h * 0.45)):
            p = self.P(cx + dx, cy + dy, zt)
            self.d.ellipse([p[0] - 1.3, p[1] - 0.8, p[0] + 1.3, p[1] + 0.8], fill=pip)

    def finish(self):
        return quantize(self.img)

    # ---- painter ordering of independent items ----
    def add(self, mx, my, fn, bias=0.0):
        self.items.append((self.depth(mx, my) + bias, fn))

    def flush(self):
        for _, fn in sorted(self.items, key=lambda it: it[0]):
            fn()
        self.items = []


# ----------------------------------------------------------------------
# 5x7 pixel font for the signs
# ----------------------------------------------------------------------
FONT = {
    'P': ['11110', '10001', '10001', '11110', '10000', '10000', '10000'],
    'L': ['10000', '10000', '10000', '10000', '10000', '10000', '11111'],
    'A': ['01110', '10001', '10001', '11111', '10001', '10001', '10001'],
    'Y': ['10001', '10001', '01010', '00100', '00100', '00100', '00100'],
    'F': ['11111', '10000', '10000', '11110', '10000', '10000', '10000'],
    'U': ['10001', '10001', '10001', '10001', '10001', '10001', '01110'],
    'N': ['10001', '11001', '10101', '10011', '10001', '10001', '10001'],
}

RAINBOW = [rgb('#E8383D'), rgb('#FF9A1F'), rgb('#FFD23A'), rgb('#4CC95A'), rgb('#3DB5E8')]


# ----------------------------------------------------------------------
# Shared details
# ----------------------------------------------------------------------
def ballpit_window(s, fi, h, u0, u1, z0, z1, off=0.0, seed=0):
    """A window you can see into: ball pit at the bottom, climbing frame bars."""
    frame = rgb('#FFFFFF')
    glass = rgb('#A9DDF2')
    s.fquad(fi, h, u0 - 1.4, u1 + 1.4, z0 - 1.4, z1 + 1.4, frame, off + 0.1)
    s.fquad(fi, h, u0, u1, z0, z1, glass, off + 0.2)
    # lighter sky tone at the top
    s.fquad(fi, h, u0, u1, z0 + (z1 - z0) * 0.62, z1, rgb('#C9ECF8'), off + 0.25)
    # ball pit
    pit_top = z0 + (z1 - z0) * 0.34
    s.fquad(fi, h, u0, u1, z0, pit_top, rgb('#3D8FD0'), off + 0.3)
    cols = [rgb('#E8383D'), rgb('#FFD23A'), rgb('#4CC95A'), rgb('#FF9A1F'), rgb('#B65BD9'), rgb('#FFFFFF')]
    n = max(3, int((u1 - u0) / 2.6))
    k = 0
    for row in range(2):
        for i in range(n):
            u = u0 + (u1 - u0) * (i + 0.5 + (0.5 if row else 0)) / (n + 0.5)
            z = z0 + 1.3 + row * 1.8
            s.fcircle(fi, h, u, z, 1.25, cols[(i * 2 + row * 3 + seed) % len(cols)], off + 0.35, n=8)
            k += 1
    # soft-play foam shapes
    um0 = u0 + (u1 - u0) * 0.2
    s.fquad(fi, h, um0, um0 + (u1 - u0) * 0.22, pit_top, pit_top + 4.5, rgb('#E8383D'), off + 0.3)
    s.fpoly(fi, h, [(u0 + (u1 - u0) * 0.52, pit_top), (u0 + (u1 - u0) * 0.82, pit_top),
                    (u0 + (u1 - u0) * 0.67, pit_top + 6)], rgb('#FFD23A'), off + 0.3)
    # shine
    s.fpoly(fi, h, [(u0 + (u1 - u0) * 0.62, z1), (u0 + (u1 - u0) * 0.80, z1),
                    (u0 + (u1 - u0) * 0.52, z0 + (z1 - z0) * 0.4), (u0 + (u1 - u0) * 0.34, z0 + (z1 - z0) * 0.4)],
            rgb('#EAF8FC'), off + 0.4)
    # frame mullion
    um = (u0 + u1) / 2
    s.fquad(fi, h, um - 0.5, um + 0.5, z0, z1, frame, off + 0.45)


# ----------------------------------------------------------------------
# 3x3 building: Indoor Play Centre
# ----------------------------------------------------------------------
def draw_play_centre(rot):
    W, H, OX, OY = 208, 196, 104, 128
    s = Scene(W, H, OX, OY, rot)

    HP = 46            # plinth half-size (footprint is 92 across, 2 inside the tile edge)
    HW = 45            # wall half-size
    Z0, Z1 = 5, 58     # wall base / top

    cream_l, cream_r = rgb('#FBF3DC'), rgb('#DCCFAE')
    teal_l = rgb('#2FA7A0')
    plinth = (rgb('#3E5C86'), rgb('#304A6C'), rgb('#5E7FAD'))
    frame = rgb('#FFFFFF')

    # ---------- entrance dressing ----------
    decos = []
    def steps():
        # two low steps in front of face 0 (model x = 45..)
        s.block(5, 0, 2.5, rgb('#C9C2B1'), rgb('#A8A18F'), rgb('#E2DCCB'), c=(48.5, 0), hy=12)
        s.block(3.5, 2.5, 5, rgb('#D6CFBE'), rgb('#B5AE9C'), rgb('#EDE7D8'), c=(47, 0), hy=11)

    def bush(my_):
        def _():
            s.block(3.5, 0, 4, rgb('#B8653A'), rgb('#8F4C2B'), rgb('#C97A4C'), c=(52, my_), outline=True)
            s.ball(52, my_, 9, 5.2, rgb('#2FA84F'))
            s.ball(54.5, my_ + 2, 8, 3.4, rgb('#4CC95A'))
            s.ball(49.5, my_ - 2, 9.5, 3.2, rgb('#238A3F'))
            for dx, dy, dz, col in ((1, 2, 12, '#FF5A5F'), (-1, -2, 11, '#FFD23A'), (3, -1, 8, '#FF5A5F')):
                p = s.P(52 + dx, my_ + dy, dz)
                s.d.ellipse([p[0] - 0.9, p[1] - 0.9, p[0] + 0.9, p[1] + 0.9], fill=rgb(col))
        return _

    def balloons(my_):
        def _():
            base = (49, my_, 5)
            for dx, dz, col, dy in ((0, 34, '#E8383D', -1), (0, 38, '#FFD23A', 3), (0, 30, '#3DB5E8', 5)):
                bx, by = s.P(49, my_ + dy, 5 + dz)
                s.d.line([s.P(*base), (bx, by + 3)], fill=(90, 90, 100, 255))
                s.ball(49, my_ + dy, 5 + dz, 3.4, rgb(col))
        return _

    for (mx, my, fn, bias) in ((48, 0, steps, 0), (52, -26, bush(-26), 1), (52, 26, bush(26), 1),
                              (49, -31, balloons(-31), 2), (49, 31, balloons(31), 2)):
        decos.append((s.depth(mx, my) + bias, fn))
    for _, fn in sorted([d for d in decos if d[0] < 0], key=lambda d: d[0]):
        fn()

    # ---------- shell ----------
    s.block(HP, 0, Z0, *plinth)
    s.block(HW, Z0, Z1, cream_l, cream_r, cream_l)

    # corner pilasters in alternating colours + wainscot
    pil_cols = [rgb('#2FA7A0'), rgb('#FF9A1F'), rgb('#2FA7A0'), rgb('#FF9A1F')]
    for fi in range(4):
        # wainscot band
        s.fquad(fi, HW, -HW, HW, Z0, 14, rgb('#4DBFD0'), 0.1)
        s.fquad(fi, HW, -HW, HW, 14, 15.5, frame, 0.12)
        # pilasters (each face carries the pilaster of the corner it leads into)
        s.fquad(fi, HW, HW - 7, HW, Z0, Z1, pil_cols[fi], 0.3)
        s.fquad(fi, HW, -HW, -HW + 7, Z0, Z1, pil_cols[(fi + 1) % 4], 0.3)
        # rainbow cornice
        for k, col in enumerate(RAINBOW):
            s.fquad(fi, HW, -HW, HW, Z1 - 10 + k * 2, Z1 - 8 + k * 2, col, 0.15)

    # ---------- face 0: main entrance ----------
    f = 0
    # sign board above the door (covers the rainbow cornice)
    s.fquad(f, HW, -30, 30, Z1 - 15, Z1 - 0.5, rgb('#27406E'), 0.5, outline=True)
    s.fquad(f, HW, -28.5, 28.5, Z1 - 13.8, Z1 - 1.7, rgb('#1C2F52'), 0.6)
    s.ftext(f, HW, 'PLAY', 0, Z1 - 12.6, 2.3, 1.5, [rgb('#FF5A5F'), rgb('#FFD23A'), rgb('#4CC95A'), rgb('#3DB5E8')], 0.7)
    # door and rainbow arch
    # draw the arch properly: outer to inner so the colours read as a rainbow
    for k, (r_out, col) in enumerate(zip((14.2, 12.1, 10.0), (rgb('#E8383D'), rgb('#FFD23A'), rgb('#3DB5E8')))):
        s.farch(f, HW, 0, 27, r_out - 2.1, r_out, col, 0.4, a0=0, a1=math.pi)
    s.fquad(f, HW, -8, 8, Z0, 27, rgb('#1F3B80'), 0.5)
    s.fcircle(f, HW, 0, 27, 8, rgb('#1F3B80'), 0.5)
    s.fquad(f, HW, -0.6, 0.6, Z0, 35, frame, 0.65)
    s.fquad(f, HW, -7, -1.2, 11, 25, rgb('#7FC6E4'), 0.6)
    s.fquad(f, HW, 1.2, 7, 11, 25, rgb('#7FC6E4'), 0.6)
    s.fpoly(f, HW, [(-5.5, 23), (-3.5, 23), (-6, 16), (-6.5, 16)], rgb('#D9F1FA'), 0.7)
    s.fpoly(f, HW, [(3.5, 23), (5.5, 23), (3, 16), (2.6, 16)], rgb('#D9F1FA'), 0.7)
    s.fquad(f, HW, -8, -1.2, 9, 11, rgb('#F2C14E'), 0.62)      # kick plates
    s.fquad(f, HW, 1.2, 8, 9, 11, rgb('#F2C14E'), 0.62)
    # windows either side
    ballpit_window(s, f, HW, -37, -19, 17, 41, 0.0, seed=0)
    ballpit_window(s, f, HW, 19, 37, 17, 41, 0.0, seed=2)

    # ---------- face 1: mural + big windows ----------
    f = 1
    ballpit_window(s, f, HW, -35, -19, 17, 41, 0.0, seed=1)
    ballpit_window(s, f, HW, -7, 7, 17, 41, 0.0, seed=3)
    ballpit_window(s, f, HW, 19, 35, 17, 41, 0.0, seed=4)
    # mural on the wainscot band: shapes
    shapes = [('c', rgb('#E8383D')), ('t', rgb('#FFD23A')), ('s', rgb('#FFFFFF')), ('c', rgb('#FF9A1F')),
              ('t', rgb('#E8383D')), ('s', rgb('#FFD23A')), ('c', rgb('#FFFFFF')), ('t', rgb('#FF9A1F')), ('s', rgb('#E8383D'))]
    for i, (kind, col) in enumerate(shapes):
        u = -36 + i * 9
        if kind == 'c':
            s.fcircle(f, HW, u, 9.5, 3.0, col, 0.25, n=10)
        elif kind == 't':
            s.fpoly(f, HW, [(u - 3, 6.5), (u + 3, 6.5), (u, 12.7)], col, 0.25)
        else:
            s.fquad(f, HW, u - 2.6, u + 2.6, 6.8, 12.2, col, 0.25)
    # FUN sign
    s.fquad(f, HW, -22, 22, Z1 - 15, Z1 - 0.5, rgb('#27406E'), 0.5, outline=True)
    s.fquad(f, HW, -20.5, 20.5, Z1 - 13.8, Z1 - 1.7, rgb('#1C2F52'), 0.6)
    s.ftext(f, HW, 'FUN', 0, Z1 - 12.6, 2.3, 1.5, [rgb('#FF9A1F'), rgb('#4CC95A'), rgb('#3DB5E8')], 0.7)

    # ---------- faces 2 and 3: side door + windows ----------
    f = 2
    ballpit_window(s, f, HW, -35, -19, 17, 41, 0.0, seed=5)
    ballpit_window(s, f, HW, 19, 35, 17, 41, 0.0, seed=6)
    s.fquad(f, HW, -8, 8, Z0, 32, frame, 0.3)
    s.fquad(f, HW, -6.8, 6.8, Z0, 31, rgb('#2FA84F'), 0.4)
    s.fquad(f, HW, -0.5, 0.5, Z0, 31, frame, 0.5)
    s.fquad(f, HW, -4, 4, 33.5, 38, rgb('#2FA84F'), 0.4)       # exit sign
    f = 3
    ballpit_window(s, f, HW, -35, -19, 17, 41, 0.0, seed=7)
    ballpit_window(s, f, HW, -7, 7, 17, 41, 0.0, seed=8)
    ballpit_window(s, f, HW, 19, 35, 17, 41, 0.0, seed=9)

    # ---------- roof ----------
    # eaves / fascia
    s.block(50, Z1, Z1 + 3, rgb('#FFFFFF'), rgb('#D8DDE3'), rgb('#FFFFFF'))
    tile_l, tile_r, tile_t = rgb('#3F86C8'), rgb('#2F68A0'), rgb('#4F9AE0')
    s.frustum(49, Z1 + 3, 31, Z1 + 17, tile_l, tile_r, rgb('#A3ADB8'), bands=7, band_alt=rgb('#5BA5E6'))
    # ridge cap
    s.block(31, Z1 + 17, Z1 + 19, rgb('#E8383D'), rgb('#B82B30'), rgb('#A3ADB8'))

    RZ = Z1 + 19
    s.items = []

    # skylight dormers on the roof slope are skipped; arch + dice + flag on the deck
    def rainbow_arch():
        h = 0
        for fi_plane in (0,):
            pass
        # arch stands in the plane x = 4 (model), spanning y, drawn as a flat strip on face 0 of a thin slab
        for k, (r_out, col) in enumerate(zip((17, 14.6, 12.2, 9.8), (rgb('#E8383D'), rgb('#FF9A1F'), rgb('#FFD23A'), rgb('#4CC95A')))):
            s.farch(0, 4, 0, RZ, r_out - 2.4, r_out, col, 0.0, outline=False, seg=16)
        s.farch(0, 4, 0, RZ, 7.4, 9.8, rgb('#3DB5E8'), 0.0, outline=False, seg=16)
        # thin outline around the whole arch
        pts_out, pts_in = [], []
        for k in range(17):
            a = math.pi * k / 16
            pts_out.append(s.fpt(0, 17 * math.cos(a), RZ + 17 * math.sin(a), 0.0, 4))
            pts_in.append(s.fpt(0, 7.4 * math.cos(a), RZ + 7.4 * math.sin(a), 0.0, 4))
        if s.vis(0) is None:
            # arch is only drawn once; if face 0 is hidden use face 2 so it is still visible
            for k, (r_out, col) in enumerate(zip((17, 14.6, 12.2, 9.8), (rgb('#E8383D'), rgb('#FF9A1F'), rgb('#FFD23A'), rgb('#4CC95A')))):
                s.farch(2, -4, 0, RZ, r_out - 2.4, r_out, col, 0.0, outline=False, seg=16)
            s.farch(2, -4, 0, RZ, 7.4, 9.8, rgb('#3DB5E8'), 0.0, outline=False, seg=16)
            pts_out = [s.fpt(2, 17 * math.cos(math.pi * k / 16), RZ + 17 * math.sin(math.pi * k / 16), 0.0, -4) for k in range(17)]
            pts_in = [s.fpt(2, 7.4 * math.cos(math.pi * k / 16), RZ + 7.4 * math.sin(math.pi * k / 16), 0.0, -4) for k in range(17)]
        s.d.line(pts_out, fill=OUTLINE, width=1)
        s.d.line(pts_in, fill=OUTLINE, width=1)

    def flag():
        s.block(1, RZ, RZ + 22, rgb('#B8C0C8'), rgb('#8F98A1'), rgb('#DDE3E8'), c=(-12, -12), outline=False)
        fx, fy = s.P(-12, -12, RZ + 22)
        s.d.polygon([(fx, fy - 1), (fx + 13, fy + 3), (fx, fy + 7)], fill=rgb('#E8383D'), outline=OUTLINE)
        s.d.polygon([(fx + 3, fy + 1), (fx + 9, fy + 3), (fx + 3, fy + 5)], fill=rgb('#FFD23A'))

    s.add(4, 0, rainbow_arch, bias=-2)
    s.add(-12, -12, flag, bias=-1)
    s.add(16, 12, lambda: s.dice(16, 12, RZ, 10, rgb('#E8383D')), 0)
    s.add(14, -16, lambda: s.dice(14, -16, RZ, 7, rgb('#3DB5E8')), 0)
    s.add(18, -6, lambda: s.dice(18, -6, RZ, 5, rgb('#FFD23A')), 0)
    s.flush()

    # ---------- front decorations (those in front of the shell) ----------
    for _, fn in sorted([d for d in decos if d[0] >= 0], key=lambda d: d[0]):
        fn()
    return s


def draw_play_centre_full(rot):
    """Wrapper: paint back-side decorations first, then shell, then front decorations."""
    s = draw_play_centre(rot)
    return s.finish(), 104, 128


# ----------------------------------------------------------------------
# 1x1 stall: Munchkin Munch Kiosk
# ----------------------------------------------------------------------
def draw_kiosk(rot):
    W, H, OX, OY = 76, 104, 38, 70
    s = Scene(W, H, OX, OY, rot)
    HB = 11.5          # body half-size
    plinth = (rgb('#7B6A5A'), rgb('#5F5143'), rgb('#9A8978'))
    cream, orange = rgb('#FFF1CF'), rgb('#FFAA3B')
    dark = rgb('#4A2F1E')
    red, white = rgb('#E8383D'), rgb('#FFFFFF')

    s.block(13, 0, 3, *plinth)
    s.block(HB, 3, 28, cream, shade(cream, 0.8), cream)
    for fi in range(4):
        # orange base band and corner posts
        s.fquad(fi, HB, -HB, HB, 3, 6.5, orange, 0.1)
        s.fquad(fi, HB, -HB, -HB + 2.2, 6.5, 28, orange, 0.1)
        s.fquad(fi, HB, HB - 2.2, HB, 6.5, 28, orange, 0.1)
        # serving hatch
        s.fquad(fi, HB, -7.5, 7.5, 7, 20.5, dark, 0.2, outline=True)
        s.fquad(fi, HB, -7.5, 7.5, 13.6, 14.4, rgb('#7A5230'), 0.3)          # back shelf
        # a tall glass of orange juice, a pink one, a cookie jar and a stack of cookies
        s.fquad(fi, HB, -6.4, -3.4, 7.6, 12.4, rgb('#DDF1FA'), 0.3)
        s.fquad(fi, HB, -6.1, -3.7, 7.6, 11.2, rgb('#FF9A1F'), 0.35)
        s.fquad(fi, HB, -5.0, -4.4, 11.2, 14.6, red, 0.4)                    # straw
        s.fquad(fi, HB, -2.6, 0.4, 7.6, 12.4, rgb('#DDF1FA'), 0.3)
        s.fquad(fi, HB, -2.3, 0.1, 7.6, 10.8, rgb('#FF5A8A'), 0.35)
        s.fcircle(fi, HB, 3.4, 16.6, 1.9, rgb('#E8A33A'), 0.3, n=8)          # jar lid on shelf
        for k in range(3):
            s.fcircle(fi, HB, 4.6, 8.8 + k * 1.5, 2.1, rgb('#C27A2C') if k % 2 == 0 else rgb('#D9953F'), 0.3 + k * 0.02, n=8)
        # counter ledge
        s.fquad(fi, HB, -8.6, 8.6, 6.4, 7.8, rgb('#D9A868'), 1.2, outline=True)

    # striped awnings
    for fi in range(4):
        if s.vis(fi) is None:
            continue
        stripes = 5
        for i in range(stripes):
            ua = -HB - 1.5 + (2 * HB + 3) * i / stripes
            ub = -HB - 1.5 + (2 * HB + 3) * (i + 1) / stripes
            col = red if i % 2 == 0 else white
            col = col if s.vis(fi) == 'L' else shade(col, 0.8)
            a_top = s.fpt(fi, ua, 28, 0, HB)
            b_top = s.fpt(fi, ub, 28, 0, HB)
            a_low = s.fpt(fi, ua, 23.6, 0, HB + 3.8)
            b_low = s.fpt(fi, ub, 23.6, 0, HB + 3.8)
            s.poly([a_top, b_top, b_low, a_low], col, True)

    # hip roof
    s.block(13.4, 28, 30, rgb('#FFFFFF'), rgb('#D8DDE3'), rgb('#FFFFFF'))
    s.frustum(13.4, 30, 5, 35, rgb('#3C93D6'), rgb('#2C74AC'), rgb('#6CBCF2'), bands=3, band_alt=rgb('#5AAAE6'))

    # topper pole + giant orange with a leaf
    s.block(0.9, 35, 39, rgb('#9AA3AD'), rgb('#7C858F'), rgb('#C3CBD3'), outline=False)
    s.ball(0, 0, 44.5, 5.6, rgb('#FF9A1F'))
    p = s.P(0, 0, 44.5)
    for k in range(6):
        a_ = math.pi * k / 3
        s.d.line([(p[0], p[1]), (p[0] + 4.2 * math.cos(a_), p[1] + 4.2 * math.sin(a_))], fill=rgb('#FFD27A'))
    q = s.P(0, 0, 50.2)
    s.d.polygon([(q[0], q[1]), (q[0] + 4, q[1] - 1.6), (q[0] + 1.2, q[1] - 4)], fill=rgb('#2FA84F'), outline=OUTLINE)
    return s.finish(), OX, OY


# ----------------------------------------------------------------------
def make_preview(sprite, size=112, scale=None):
    bbox = sprite.getbbox()
    crop = sprite.crop(bbox)
    if scale is None:
        scale = min((size - 6) / crop.width, (size - 6) / crop.height)
    nw, nh = max(1, int(crop.width * scale)), max(1, int(crop.height * scale))
    resample = Image.NEAREST if scale >= 1 else Image.LANCZOS
    crop = crop.resize((nw, nh), resample)
    out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    out.paste(crop, ((size - nw) // 2, (size - nh) // 2), crop)
    return quantize(out)


def write_object_images(folder, preview, sprites):
    img_dir = os.path.join(folder, 'images')
    os.makedirs(img_dir, exist_ok=True)
    entries = []
    for i in range(3):
        n = f'preview{i}.png'
        preview.save(os.path.join(img_dir, n))
        entries.append({'path': f'images/{n}', 'x': 0, 'y': 0})
    for i, (img, ox, oy) in enumerate(sprites):
        n = f'{i}.png'
        img.save(os.path.join(img_dir, n))
        entries.append({'path': f'images/{n}', 'x': -ox, 'y': -oy})
    return entries


def update_object(folder, entries):
    """Keep the images array in object.json in step with the generated sprite sizes/offsets."""
    path = os.path.join(folder, 'object.json')
    with open(path) as fh:
        obj = json.load(fh)
    obj['images'] = entries
    with open(path, 'w') as fh:
        json.dump(obj, fh, indent=4, ensure_ascii=False)
        fh.write('\n')


def main():
    root = sys.argv[1]
    kfolder = os.path.join(root, 'custom', 'ride', 'rhys.ride.munchkin_kiosk')
    sprites = [draw_kiosk(k) for k in range(4)]
    prev = make_preview(sprites[0][0], scale=1.4)
    entries = write_object_images(kfolder, prev, sprites)
    update_object(kfolder, entries)

    pfolder = os.path.join(root, 'custom', 'ride', 'rhys.ride.play_centre')
    sprites = [draw_play_centre_full(k) for k in range(4)]
    prev = make_preview(sprites[0][0])
    entries = write_object_images(pfolder, prev, sprites)
    update_object(pfolder, entries)
    print('ok')


if __name__ == '__main__':
    main()
