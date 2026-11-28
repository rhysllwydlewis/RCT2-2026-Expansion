#!/usr/bin/env python3
"""
Draws the "2026 thrills" buildings with a small ray caster (raytrace.py):

  rhys.ride.hologram_dome   3x3 3D cinema     - Hologram Dome 4D (geodesic dome, holo rings)
  rhys.ride.neon_cirque     3x3 circus        - Neon Cirque Arena (big top with marquee)
  rhys.ride.scream_factory  3x3 crooked house - Scream Factory (haunted brick factory)

Usage: make_thrills.py <objects_dir>   (the folder that contains 'custom/')
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sprites as ms
import make_2026  # noqa: F401  (adds extra glyphs to ms.FONT)
from PIL import ImageDraw
import raytrace as rt
from raytrace import Box, Sphere, Cylinder, Cone, Pyramid, hexc, lerp, glyph_hit, text_width

ms.FONT.update({
    '4': ['00110', '01010', '10010', '11111', '00010', '00010', '00010'],
    'Q': ['01110', '10001', '10001', '10001', '10101', '10010', '01101'],
})

W, H, OX, OY = 208, 196, 104, 128


def hsh(a, b=0, c=0):
    v = (int(a) * 73856093) ^ (int(b) * 19349663) ^ (int(c) * 83492791)
    return (v & 0xFFFF) / 65535.0


def frac(v):
    return v - math.floor(v)


def text_pixels(text, u, z, u_centre, z_top, pu, pz):
    """Is the font pixel under (u, z) lit? Text runs left to right along u."""
    width = text_width(text) * pu
    col = (u - (u_centre - width / 2)) / pu
    row = (z_top - z) / pz
    if col < 0 or row < 0:
        return False
    return glyph_hit(text, math.floor(col), math.floor(row))


def overlay_scene(img, rot):
    s = ms.Scene(W, H, OX, OY, rot)
    s.img = img
    s.d = ImageDraw.Draw(img)
    return s


def plinth(half, top_a, top_b, edge, side, trim=None):
    def shader(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = half - max(abs(x), abs(y))
            if e < 1.5:
                return hexc(edge) + (0.5,)
            if e < 4:
                return hexc(side)
            return hexc(top_a if (int(math.floor(x / 8)) + int(math.floor(y / 8))) % 2 == 0 else top_b)
        if trim and z > 2.6:
            return hexc(trim) + (0.6,)
        return hexc(side)
    return Box((0, 0), half, 0, 5 if half > 40 else 4, shader)


# ----------------------------------------------------------------------
# Hologram Dome 4D
# ----------------------------------------------------------------------
def draw_dome(rot):
    prims = []
    prims.append(plinth(46, '#3C4A78', '#34416B', '#2DE6F2', '#2A3558', trim='#2DE6F2'))

    def drum(x, y, z, nx, ny, nz):
        if nz > 0.5:
            r = math.hypot(x, y)
            return hexc('#2DE6F2') + (0.6,) if r > 38 else hexc('#C8D4E4')
        a = math.atan2(y, x) / (2 * math.pi) * 24
        f = frac(a)
        if z > 14.2:
            return hexc('#2DE6F2') + (0.7,)
        if z < 7.2:
            return hexc('#8FA0BA')
        if f < 0.72 and 8 < z < 13.4:
            return lerp(hexc('#18306B'), hexc('#2A63B8'), (z - 8) / 5.4) + (0.35,)
        return hexc('#E4ECF6')
    prims.append(Cylinder((0, 0), 40, 5, 16, drum))

    def dome(x, y, z, nx, ny, nz):
        lat = math.asin(max(-1, min(1, (z - 16) / 37.0)))
        lon = math.atan2(y, x)
        bands = 5
        bf = lat / (math.pi / 2) * bands
        bi = int(bf)
        cnt = 14 if bi < 4 else 6
        lt = lon / (2 * math.pi) * cnt + 0.5 * (bi % 2)
        li = math.floor(lt)
        fl = lt - li
        fb = bf - bi
        if z > 51.4:
            return hexc('#BFF6FF') + (0.8,)
        if lat < 0.07:
            return hexc('#2DE6F2') + (0.75,)
        if fl < 0.07 or fl > 0.93 or fb < 0.07:
            return hexc('#34436B')
        k = int(hsh(bi, li) * 11)
        if k == 0:
            return hexc('#7FE8F5') + (0.5,)
        if k == 5:
            return hexc('#E58BE0') + (0.45,)
        if k in (2, 8):
            return hexc('#8FA9D6')
        return hexc('#EAF0F8')
    prims.append(Sphere((0, 0, 16), 37, dome, zmin=16))

    def porch(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if abs(y) < 9.6 and z < 19.2:
                if abs(y) < 0.7:
                    return hexc('#D6DEE9')
                return lerp(hexc('#38D8F0'), hexc('#7A5BE8'), (z - 5) / 14) + (0.7,)
            return hexc('#D6DEE9')
        return hexc('#C3CEDC')
    prims.append(Box((41.5, 0), (6, 13), 5, 21, porch))

    def canopy(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#2B2F4A')
        return hexc('#FF3DB8') + (0.45,)
    prims.append(Box((43, 0), (7.5, 15), 21, 23.5, canopy))
    for yy in (-12, 12):
        prims.append(Box((44.5, yy), (0.9, 0.9), 5, 21.2, lambda x, y, z, nx, ny, nz: hexc('#B8C2D2')))

    def sign(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('4D', y, z, 0, 35.0, 1.7, 1.1):
                return hexc('#2DE6F2') + (0.9,)
            return hexc('#141B3D') + (0.1,)
        return hexc('#141B3D')
    prims.append(Box((42.2, 0), (1.2, 11.5), 26, 36.5, sign))

    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    # holographic rings above the dome
    cx, cy, cz, R = 0, 0, 70, 15
    for col, plane in ((hexc('#2DE6F2'), 'xy'), (hexc('#FF3DB8'), 'xz'), (hexc('#FFFFFF'), 'yz')):
        pts = []
        for k in range(49):
            a = 2 * math.pi * k / 48
            c, sn = math.cos(a) * R, math.sin(a) * R
            if plane == 'xy':
                p = s.P(cx + c, cy + sn, cz)
            elif plane == 'xz':
                p = s.P(cx + c, cy, cz + sn)
            else:
                p = s.P(cx, cy + c, cz + sn)
            pts.append(p)
        s.d.line(pts, fill=col + (255,), width=2)
    s.ball(0, 0, cz, 3.2, hexc('#E8FFFF') + (255,), outline=False, highlight=False)
    for k in range(4):                             # light beams from the dome to the rings
        a = math.pi / 2 * k + math.pi / 4
        s.d.line([s.P(math.cos(a) * 6, math.sin(a) * 6, 53), s.P(math.cos(a) * 11, math.sin(a) * 11, 62)],
                 fill=hexc('#BFF6FF') + (255,))
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Neon Cirque Arena
# ----------------------------------------------------------------------
def draw_cirque(rot):
    prims = []
    prims.append(plinth(46, '#6A4E8F', '#5D4380', '#FFC83D', '#3D2A5C', trim='#FFC83D'))
    N = 20

    def wall(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#FFC83D')
        a = math.atan2(y, x) / (2 * math.pi) * N
        si, f = math.floor(a), frac(a)
        edge = 19.0 + 2.6 * (1 - math.sin(math.pi * f))
        if z > edge:
            return hexc('#FFC83D') if si % 2 == 0 else hexc('#7C4BE0')
        return hexc('#E8318C') if si % 2 == 0 else hexc('#FFF2D8')
    prims.append(Cylinder((0, 0), 39, 5, 22, wall))

    def roof(x, y, z, nx, ny, nz):
        a = math.atan2(y, x) / (2 * math.pi) * N
        si = math.floor(a)
        col = hexc('#FFC83D') if si % 2 == 0 else hexc('#6B3FD1')
        if z > 54:
            return hexc('#FFE680') + (0.4,)
        if z < 23.4:
            return hexc('#3D2A5C')
        return col
    prims.append(Cone((0, 0), 45, 22, 58, roof))
    prims.append(Cylinder((0, 0), 1.2, 58, 72, lambda x, y, z, nx, ny, nz: hexc('#C8D0DA')))
    prims.append(Sphere((0, 0, 73), 3.4, lambda x, y, z, nx, ny, nz: hexc('#FFE680') + (0.5,)))

    def door(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if abs(y) < 7.2 and z < 17.4:
                folds = 0.75 + 0.25 * math.sin(y * 2.4)
                return tuple(c * folds for c in hexc('#B01E4D')) + (0.0,)
            return hexc('#FFC83D') if (abs(y) < 8.4 and z < 18.6) else hexc('#6A4E8F')
        return hexc('#6A4E8F')
    prims.append(Box((38.5, 0), (5, 9), 5, 21, door))

    def marquee(x, y, z, nx, ny, nz):
        if nx > 0.5:
            e = min(abs(y) - 0, 16 - abs(y), z - 24, 36 - z)
            if min(16 - abs(y), z - 24, 36 - z) < 1.3:
                bulb = (int(abs(y) // 2.2) + int(z // 2.2)) % 2
                return hexc('#FFE680' if bulb else '#FFFFFF') + (0.9,)
            if text_pixels('SHOW', y, z, 0, 33.2, 0.95, 0.95):
                return hexc('#FFC83D') + (0.9,)
            return hexc('#2A1450') + (0.15,)
        return hexc('#2A1450')
    prims.append(Box((45.2, 0), (1.5, 16), 24, 36, marquee))
    for yy in (-14, 14):
        prims.append(Box((45.2, yy), (1.0, 1.0), 5, 24.2, lambda x, y, z, nx, ny, nz: hexc('#C8D0DA')))

    for yy in (-31, 31):
        def booth(x, y, z, nx, ny, nz, yy=yy):
            if nx > 0.5 and abs(y - yy) < 3.6 and 9 < z < 14.6:
                return hexc('#9AD8FF') + (0.5,)
            return hexc('#FFF2D8') if (int(math.floor((y - yy) / 3.0)) % 2 == 0) else hexc('#E8318C')
        prims.append(Box((41, yy), (5, 5.5), 5, 17, booth))

        def booth_roof(x, y, z, nx, ny, nz, yy=yy):
            si = math.floor(math.atan2(y - yy, x - 41) / (2 * math.pi) * 8)
            return hexc('#FFC83D') if si % 2 == 0 else hexc('#6B3FD1')
        prims.append(Cone((41, yy), 8.5, 17, 27, booth_roof))

    for (lx, ly) in ((44, -42), (44, 42), (-30, -44), (-30, 44)):
        prims.append(Cylinder((lx, ly), 0.9, 5, 23, lambda x, y, z, nx, ny, nz: hexc('#4A3A6E')))
        prims.append(Sphere((lx, ly, 24.5), 2.8, lambda x, y, z, nx, ny, nz: hexc('#FFE680') + (0.85,)))

    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    # bunting from the mast to the eaves
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.3
        ex, ey = math.cos(a) * 44, math.sin(a) * 44
        rx, ry = ms.rot_xy(rot, ex, ey)
        if rx + ry < 0:
            continue
        top = s.P(0, 0, 70)
        bot = s.P(ex, ey, 24)
        s.d.line([top, bot], fill=hexc('#2A1450') + (255,))
        for j in range(1, 6):
            t = j / 6.0
            px, py = top[0] + (bot[0] - top[0]) * t, top[1] + (bot[1] - top[1]) * t
            col = (hexc('#FF3DB8'), hexc('#FFE680'), hexc('#2DE6F2'))[(j + k) % 3] + (255,)
            s.d.polygon([(px - 2, py), (px + 2, py), (px, py + 4)], fill=col)
    # balloons by the booths
    for (bx, by, col) in ((46, -39, '#FF3DB8'), (47, -36, '#FFE680'), (46, 36, '#2DE6F2'), (47, 39, '#FF3DB8')):
        p = s.P(bx, by, 24)
        s.d.line([s.P(bx, by, 6), p], fill=(60, 50, 80, 255))
        s.d.ellipse([p[0] - 3, p[1] - 4, p[0] + 3, p[1] + 3], fill=hexc(col) + (255,), outline=ms.OUTLINE)
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Scream Factory
# ----------------------------------------------------------------------
def brick(u, z, base, mortar='#3A2D4A', bw=5.6, bh=2.2):
    course = math.floor(z / bh)
    off = bw * 0.5 if course % 2 else 0.0
    bu = math.floor((u + off) / bw)
    if frac(z / bh) < 0.14 or frac((u + off) / bw) < 0.07:
        return hexc(mortar)
    v = hsh(bu, course) * 0.22 - 0.11
    b = hexc(base)
    return tuple(max(0, min(255, c * (1 + v))) for c in b)


def window(u, z, uc, zc, w, h, kind):
    """Return a colour inside a window or None outside it."""
    du, dz = abs(u - uc), abs(z - zc)
    if du > w / 2 or dz > h / 2:
        return None
    if du > w / 2 - 0.8 or dz > h / 2 - 0.8 or du < 0.4 or abs(z - zc) < 0.4:
        return hexc('#241B30')
    if kind == 0:
        c = hexc('#8CFF7A')
    elif kind == 1:
        c = hexc('#FFB347')
    else:
        c = hexc('#8CFF7A')
        # ghost: head and body
        hx, hz = u - uc, z - (zc + 1.0)
        if hx * hx + hz * hz < 2.4 or (abs(hx) < 1.9 - (zc - 2 - z) * 0.1 and zc - 3 < z < zc + 0.4):
            return hexc('#F2FFF0') + (0.4,)
    return lerp(c, tuple(v * 0.55 for v in c), (zc + h / 2 - z) / h * 0.0) + (0.75,)


def draw_scream(rot):
    prims = []

    def cobbles(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#2A2540')
            k = hsh(math.floor(x / 4), math.floor(y / 4))
            return hexc('#7A7388') if k > 0.5 else hexc('#6B6578')
        return hexc('#4D4760')
    prims.append(Box((0, 0), 46, 0, 4, cobbles))

    HALL_C, HALL_H = (-4, 0), (37, 38)

    def hall(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#3A3550')
        u = y if abs(nx) > 0.5 else x
        if z > 31.6:
            return hexc('#8A8296')                          # stone cornice
        for k, uc in enumerate((-24, -8, 8, 24)):
            w = window(u, z, uc, 24, 6.4, 9.6, int(hsh(k, int(x // 9), int(y // 9)) * 3))
            if w is not None:
                return w
        for uc in (-24, 24):
            w = window(u, z, uc, 10.5, 5.4, 6.0, 1)
            if w is not None:
                return w
        return brick(u, z, '#6A5584')
    prims.append(Box(HALL_C, HALL_H, 4, 34, hall))

    def roof(x, y, z, nx, ny, nz):
        course = math.floor(z / 1.8)
        base = '#34305A' if course % 2 == 0 else '#403A6A'
        return hexc(base)
    prims.append(Pyramid(HALL_C, 41, 34, 50, roof))

    def tower(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#3A3550')
        if nx > 0.5:
            u = y
            # arched doorway
            if abs(u) < 6.2 and (z < 14.5 or (z - 14.5) ** 2 + u * u < 6.2 ** 2):
                g = max(0.0, 1 - (z - 4) / 14.0)
                return lerp(hexc('#0A0612'), hexc('#5CFF4A'), g * 0.9) + (g * 0.8,)
            if abs(u) < 7.6 and (z < 15.2 or (z - 15.2) ** 2 + u * u < 7.6 ** 2):
                return hexc('#9B93A8')
            # skull plaque
            pu, pz = u, z - 46
            rr = math.hypot(pu, pz)
            if rr < 9:
                if rr > 7.6:
                    return hexc('#8A8296')
                skull = (pu * pu + (pz - 1.0) ** 2 < 5.4 ** 2) or (abs(pu) < 3.4 and -5.2 < pz < -2.0)
                if skull:
                    for sgn in (-1, 1):
                        if (pu - sgn * 2.6) ** 2 + (pz - 0.8) ** 2 < 1.9 ** 2:
                            return hexc('#5CFF4A') + (0.9,)
                    if pu * pu < (0.8 + (0.6 - pz) * 0.0) ** 2 + 0.5 and -2.2 < pz < -0.4:
                        return hexc('#1A1226')
                    if -5.2 < pz < -3.6 and (int((pu + 3.4) // 1.1) % 2 == 1):
                        return hexc('#3A3550')
                    return hexc('#DDF5D2') + (0.25,)
                return hexc('#2A2240')
            if 22 < z < 31 and abs(abs(u) - 6) < 1.4:
                return hexc('#8CFF7A') + (0.8,)
            return brick(u, z, '#6A5584')
        u = y if abs(nx) > 0.5 else x
        if 22 < z < 31 and abs(u - 0) < 1.4:
            return hexc('#FFB347') + (0.8,)
        return brick(u, z, '#6A5584')
    prims.append(Box((24, 0), 13, 4, 60, tower))
    prims.append(Pyramid((24, 0), 15.5, 60, 82, lambda x, y, z, nx, ny, nz: hexc('#2D2A52') if (math.floor(z / 1.8) % 2 == 0) else hexc('#3B3668')))
    prims.append(Cylinder((24, 0), 0.7, 82, 96, lambda x, y, z, nx, ny, nz: hexc('#C8D0DA')))

    # turret and chimney
    def turret(x, y, z, nx, ny, nz):
        a = math.atan2(y - 28, x + 28)
        return brick(a * 7.0, z, '#6A5584', bw=4.4)
    prims.append(Cylinder((-28, 28), 8, 4, 52, turret))
    prims.append(Cone((-28, 28), 10.5, 52, 70, lambda x, y, z, nx, ny, nz: hexc('#34305A') if math.floor(z / 1.6) % 2 == 0 else hexc('#403A6A')))

    def chimney(x, y, z, nx, ny, nz):
        u = y if abs(nx) > 0.5 else x
        if nz > 0.5:
            return hexc('#1F1A2C')
        return brick(u, z, '#5A4868')
    prims.append(Box((-26, -26), 5, 34, 66, chimney))
    prims.append(Box((-26, -26), 6.2, 66, 69, lambda x, y, z, nx, ny, nz: hexc('#8A8296') if nz < 0.5 else hexc('#5CFF4A') + (0.7,)))

    # iron fence with a gap for the path
    for yy in range(-42, 43, 6):
        if abs(yy) < 8:
            continue
        prims.append(Box((44, yy), (0.5, 0.5), 4, 11, lambda x, y, z, nx, ny, nz: hexc('#1E1A2A')))
        prims.append(Cone((44, yy), 1.2, 11, 14, lambda x, y, z, nx, ny, nz: hexc('#1E1A2A')))
    prims.append(Box((44, -25), (0.4, 17), 7.5, 8.5, lambda x, y, z, nx, ny, nz: hexc('#1E1A2A')))
    prims.append(Box((44, 25), (0.4, 17), 7.5, 8.5, lambda x, y, z, nx, ny, nz: hexc('#1E1A2A')))
    # lanterns at the gate
    for yy in (-9, 9):
        prims.append(Cylinder((40, yy), 0.9, 4, 17, lambda x, y, z, nx, ny, nz: hexc('#3A3550')))
        prims.append(Sphere((40, yy, 18.4), 2.4, lambda x, y, z, nx, ny, nz: hexc('#8CFF7A') + (0.9,)))

    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    # green smoke from the chimney
    for k, (dz, r_, col) in enumerate(((3, 3.4, '#8FD88A'), (9, 4.4, '#A8E8A2'), (16, 5.4, '#BFF0B8'), (24, 6.2, '#D2F6CC'))):
        p = s.P(-26 + k * 1.4, -26 + k * 1.4, 70 + dz)
        s.d.ellipse([p[0] - r_, p[1] - r_ * 0.8, p[0] + r_, p[1] + r_ * 0.8], fill=hexc(col) + (255,), outline=ms.OUTLINE)
    # lightning near the tower
    bx, by = s.P(24, 0, 100)
    bolt = [(bx + 8, by - 10), (bx + 3, by), (bx + 7, by), (bx, by + 14), (bx + 3, by + 3), (bx - 1, by + 3)]
    s.d.polygon(bolt, fill=hexc('#FFF08A') + (255,), outline=ms.OUTLINE)
    # bats
    for (bx_, by_) in ((-30, -58), (-8, -66), (30, -52)):
        cx, cy = OX + bx_, OY + by_ + 40
        s.d.polygon([(cx - 5, cy - 2), (cx - 2, cy), (cx, cy - 2), (cx + 2, cy), (cx + 5, cy - 2), (cx + 3, cy + 2), (cx, cy + 1), (cx - 3, cy + 2)],
                    fill=(30, 20, 40, 255))
    return ms.quantize(img)


# ----------------------------------------------------------------------
# object writing
# ----------------------------------------------------------------------
OBJECTS = [
    dict(id='rhys.ride.hologram_dome', draw=draw_dome, base='rct2.ride.c3d', category='thrill',
         seats=20, colours=[[["white", "dark_blue", "black"]]],
         name='Hologram Dome 4D',
         desc='Full-sphere 4D cinema with holographic rings, motion seats and wind effects',
         capacity='20 guests'),
    dict(id='rhys.ride.neon_cirque', draw=draw_cirque, base='rct2.ride.circus1', category='thrill',
         seats=30, colours=[[["bright_red", "yellow", "black"]]],
         name='Neon Cirque Arena',
         desc='Acrobats, aerial silks and a drone light finale inside a glowing big top',
         capacity='30 guests'),
    dict(id='rhys.ride.scream_factory', draw=draw_scream, base='rct2.ride.chbuild', category='thrill',
         seats=15, colours=[[["moss_green", "yellow", "black"]]],
         name='Scream Factory',
         desc='A haunted brick factory where the machines have learned to scream',
         capacity='15 guests'),
]


def write_object(root, spec, objects_repo):
    folder = os.path.join(root, 'custom', 'ride', spec['id'])
    os.makedirs(folder, exist_ok=True)
    sprites = []
    for k in range(4):
        img = spec['draw'](k)
        sprites.append((img, OX, OY))
    prev = ms.make_preview(sprites[0][0])
    entries = ms.write_object_images(folder, prev, sprites)
    with open(os.path.join(objects_repo, spec['base'] + '.json')) as fh:
        base = json.load(fh)
    props = base['properties']
    props['category'] = spec['category']
    props['carColours'] = spec['colours']
    # a ride vehicle holds at most 32 guests in the engine (Vehicle::peep[32])
    assert spec['seats'] <= 32, spec['id'] + ': numSeats above 32 would overflow the vehicle'
    props['cars']['numSeats'] = spec['seats']
    # keep the sprite bounds tall enough for the artwork so it is never clipped at the screen edge
    top = min(img.getbbox()[1] for img, _, _ in sprites)
    need = min(255, OY - top + 24)
    props['cars']['spriteHeightNegative'] = max(props['cars'].get('spriteHeightNegative', 0), need)
    obj = {
        "id": spec['id'],
        "authors": ["Rhys Lewis"],
        "version": "1.0",
        "sourceGame": "custom",
        "objectType": "ride",
        "properties": props,
        "images": entries,
        "strings": {
            "name": {"en-GB": spec['name'], "en-US": spec['name']},
            "description": {"en-GB": spec['desc'], "en-US": spec['desc']},
            "capacity": {"en-GB": spec['capacity'], "en-US": spec['capacity']},
        },
    }
    with open(os.path.join(folder, 'object.json'), 'w') as fh:
        json.dump(obj, fh, indent=4, ensure_ascii=False)
        fh.write('\n')


def main():
    root = sys.argv[1]
    only = set(sys.argv[2:])
    repo = os.environ.get('RCT2_OBJECTS', '/home/claude/work/objects/objects/rct2/ride')
    for spec in OBJECTS:
        if only and spec['id'] not in only:
            continue
        write_object(root, spec, repo)
        print('wrote', spec['id'])


if __name__ == '__main__':
    main()
