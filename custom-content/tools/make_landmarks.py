#!/usr/bin/env python3
"""
Draws the world landmarks and the hotel with the ray caster:

  rhys.ride.golden_pyramid   3x3  Golden Pyramid Experience (glass pyramid, sphinx, light beam)
  rhys.ride.paris_tower      3x3  Paris Tower Walk (lattice tower replica on a plaza)
  rhys.ride.grand_hotel      3x3  Grand Skyline Hotel (guests queue to check in)

Usage: make_landmarks.py <objects_dir>
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sprites as ms
import make_thrills as mt
from make_thrills import W, H, OX, OY, hsh, frac, plinth, overlay_scene, text_pixels
import raytrace as rt
from raytrace import Box, Sphere, Cylinder, Cone, Pyramid, hexc, lerp


def lamp(x, y, h=20, col='#FFE680'):
    return [Cylinder((x, y), 0.9, 4, h, lambda *a: hexc('#3E3A52')),
            Sphere((x, y, h + 1.5), 2.4, lambda *a: hexc(col) + (0.85,))]


def tree(x, y, r=5.5, trunk=7, col='#3E9B4F'):
    def leaves(px, py, z, nx, ny, nz):
        k = hsh(int(px), int(py), int(z)) * 0.25
        return tuple(c * (0.85 + k) for c in hexc(col))
    return [Cylinder((x, y), 1.2, 4, 4 + trunk, lambda *a: hexc('#6B4A2F')),
            Sphere((x, y, 4 + trunk + r * 0.7), r, leaves)]


# ----------------------------------------------------------------------
# Golden Pyramid
# ----------------------------------------------------------------------
def draw_pyramid(rot):
    prims = []

    def sand(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#FFD24A')
            return hexc('#E6C888') if hsh(math.floor(x / 5), math.floor(y / 5)) > 0.45 else hexc('#DDBC78')
        return hexc('#B89553')
    prims.append(Box((0, 0), 46, 0, 4, sand))

    A, Z0, ZT = 40.0, 4.0, 92.0

    def glass(x, y, z, nx, ny, nz):
        u = y if abs(nx) > abs(ny) else x
        w = A * (ZT - z) / (ZT - Z0)
        row = (z - Z0) / 6.0
        col = (u + 60) / 7.5
        if z < Z0 + 3.0:
            return hexc('#FFD24A')                          # gold plinth band
        if frac(row) < 0.11 or frac(col) < 0.09:
            return hexc('#E4B93A')                          # gold frame
        k = hsh(int(row), int(math.floor(col)))
        base = lerp(hexc('#1C2A4A'), hexc('#3B6FA8'), (z - Z0) / (ZT - Z0))
        if k > 0.88:
            return hexc('#8FE9FF') + (0.45,)                # bright pane
        if k < 0.1:
            return hexc('#7A5BD8') + (0.25,)
        return base + (0.0,)
    prims.append(Pyramid((0, 0), A, Z0, ZT, glass))

    # entrance porch with gold doors
    def porch(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if abs(y) < 6 and z < 17:
                return lerp(hexc('#FFE9A0'), hexc('#C98B2B'), (z - 4) / 13.0) + (0.65,)
            return hexc('#E4B93A') if (abs(y) < 7.2 and z < 18.2) else hexc('#2A3558')
        return hexc('#2A3558')
    prims.append(Box((38.5, 0), (3.5, 9), 4, 19, porch))
    prims.append(Box((38.5, 0), (4.5, 10), 19, 21, lambda x, y, z, nx, ny, nz: hexc('#FFD24A') if nz > 0.5 else hexc('#C98B2B')))

    # sphinx
    def stone(x, y, z, nx, ny, nz):
        return hexc('#E6C27A') if hsh(int(x / 2), int(y / 2), int(z)) > 0.3 else hexc('#D9B56C')
    prims.append(Box((44.5, 0), (7.5, 3.4), 4, 9.5, stone))        # body
    prims.append(Box((50.8, 0), (3, 1.2), 4, 6.4, stone))          # paws (left)
    prims.append(Box((50.8, 0), (3, 2.6), 4, 6.0, stone))
    prims.append(Box((40.6, 0), (2.4, 2.4), 9.5, 14.4, stone))     # head
    prims.append(Box((40.6, 0), (3.2, 1.0), 12.4, 13.2, lambda x, y, z, nx, ny, nz: hexc('#2D6BD1') if nz < 0.5 else hexc('#3C7BE0')))   # headdress

    # obelisks
    for yy in (-30, 30):
        prims.append(Box((42, yy), 2.2, 4, 34, lambda x, y, z, nx, ny, nz: hexc('#D8B968') if (hsh(int(z / 3)) > 0.15) else hexc('#BFA056')))
        prims.append(Pyramid((42, yy), 2.2, 34, 40, lambda *a: hexc('#FFD24A') + (0.5,)))
    # palms
    for (px, py) in ((-30, 42), (30, 42), (-30, -42), (30, -42), (-8, 44), (-8, -44)):
        prims += tree(px, py, 4.5, 9, '#4BA05A')
    # sign
    def sign(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('LUXOR', y, z, 0, 9.2, 1.3, 1.0):
                return hexc('#FFE9A0') + (0.9,)
            return hexc('#141B3D')
        return hexc('#141B3D')
    prims.append(Box((45.8, 0), (0.8, 8.5), 4, 10, sign))

    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    # sky beam from the apex
    top = s.P(0, 0, ZT)
    far = s.P(0, 0, ZT + 40)
    for wdt, col in ((5, hexc('#8FE9FF')), (3, hexc('#D8F8FF')), (1, hexc('#FFFFFF'))):
        s.d.line([top, (far[0], max(0, far[1]))], fill=col + (255,), width=wdt)
    s.ball(0, 0, ZT + 1, 3, hexc('#FFFFFF') + (255,), outline=False, highlight=False)
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Paris Tower: curved iron lattice, built from a stack of frusta (front + back walls)
# ----------------------------------------------------------------------
TW_Z0, TW_H, TW_W0 = 4.0, 114.0, 31.0
TW_PTS = [(0.0, 1.0), (0.176, 0.52), (0.355, 0.25), (0.60, 0.17), (0.85, 0.115), (1.0, 0.05)]
P1, P2, P3 = TW_Z0 + 0.176 * TW_H, TW_Z0 + 0.355 * TW_H, TW_Z0 + 0.85 * TW_H


def tw_half(z):
    t = max(0.0, min(1.0, (z - TW_Z0) / TW_H))
    for (t0, r0), (t1, r1) in zip(TW_PTS, TW_PTS[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            f = f * f * (3 - 2 * f) * 0.35 + f * 0.65         # gentle ease, keeps the curve smooth
            return TW_W0 * math.exp(math.log(r0) + (math.log(r1) - math.log(r0)) * f)
    return TW_W0 * TW_PTS[-1][1]


def tower_shader(x, y, z, nx, ny, nz):
    u = y if abs(nx) > abs(ny) else x
    w = tw_half(z)
    iron = hexc('#8C6B54') if z < P2 else hexc('#9A7A60')
    gold = hexc('#F0C860')
    leg_t = max(1.9, 0.14 * w)
    edge = w - abs(u)
    if edge < leg_t:
        return iron                                         # legs / corner posts
    # horizontal girders at the platforms and the first-floor band
    for zp in (P1, P2, P3):
        if abs(z - zp) < 1.7:
            return gold if abs(z - zp) < 0.6 else iron
    if z >= P3 or w < 3.2:
        return iron                                         # slim top shaft
    if z < P1:
        inner = w - leg_t
        r = abs(u) / inner
        archtop = TW_Z0 + (P1 - 4.5 - TW_Z0) * math.sqrt(max(0.0, 1 - r * r))
        if r < 1 and z < archtop - 1.4:
            return None                                     # the big arch
        if r < 1 and z < archtop + 1.3:
            return iron                                     # arch rim
        if z > P1 - 6:
            return iron if (int(z * 0.5 + abs(u) * 0.35) % 2 == 0) else None
        return iron if abs(abs(u) - w * 0.55) < 1.0 or (z - TW_Z0) % 9 < 1.3 else None
    lo, hi, bays = (P1, P2, 3) if z < P2 else (P2, P3, 6)
    bay = (hi - lo) / bays
    v = ((z - lo) % bay) / bay
    xn = (u / max(w - leg_t, 0.5) + 1) / 2
    th = 1.15 / max(2 * (w - leg_t), 3)
    if abs(xn - v) < th * 1.5 or abs(xn - (1 - v)) < th * 1.5:
        return iron
    if (z - lo) % bay < 0.9:
        return iron
    return None


def draw_tower(rot):
    prims = []

    def plaza(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#F2EFE6')
            if abs(x) < 4.5 or abs(y) < 4.5 or math.hypot(x, y) < 12:
                return hexc('#D8CFB4') if (math.floor(x / 4) + math.floor(y / 4)) % 2 == 0 else hexc('#CCC3A8')
            stripe = (math.floor(x / 5) + math.floor(y / 5)) % 2
            return hexc('#5DA05A') if stripe == 0 else hexc('#54964F')
        return hexc('#8E8878')
    prims.append(Box((0, 0), 46, 0, 4, plaza))

    n = 30
    zs = [TW_Z0 + TW_H * i / n for i in range(n + 1)]
    for i in range(n):
        a0, a1 = tw_half(zs[i]), tw_half(zs[i + 1])
        prims.append(rt.Frustum((0, 0), a0, a1, zs[i], zs[i + 1], tower_shader, back=True))
    for i in range(n):
        a0, a1 = tw_half(zs[i]), tw_half(zs[i + 1])
        prims.append(rt.Frustum((0, 0), a0, a1, zs[i], zs[i + 1], tower_shader))

    def deck(zp, extra):
        half = tw_half(zp) + extra

        def sh(x, y, z, nx, ny, nz):
            if nz > 0.5:
                if half - max(abs(x), abs(y)) < 1.6:
                    return hexc('#F0C860') + (0.4,)
                return hexc('#D9BC7A')
            return hexc('#B08A45') if z > zp else hexc('#7A5C46')
        return Box((0, 0), half, zp - 1.8, zp + 1.4, sh)
    prims.append(deck(P1, 2.6))
    prims.append(deck(P2, 2.0))
    prims.append(deck(P3, 1.6))
    top = TW_Z0 + TW_H
    prims.append(Box((0, 0), 2.6, top - 1.5, top + 1.5, lambda x, y, z, nx, ny, nz: hexc('#D9BC7A') if nz > 0.5 else hexc('#8C6B54')))
    prims.append(Cylinder((0, 0), 1.0, top + 1.5, top + 11, lambda *a: hexc('#9A7A60')))
    prims.append(Cone((0, 0), 1.0, top + 11, top + 17, lambda *a: hexc('#C8D0DA')))

    for (lx, ly) in ((42, -42), (42, 42), (-42, 42), (-42, -42), (42, 0), (0, 42), (0, -42), (-42, 0)):
        prims += lamp(lx, ly, 14)
    for (tx, ty) in ((-24, -24), (-24, 24), (24, -24), (24, 24), (-36, 0), (0, -36), (0, 36), (36, 0)):
        prims += tree(tx, ty, 4.0, 5)

    def sign(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('PARIS', y, z, 0, 9.4, 1.4, 1.1):
                return hexc('#FFFFFF') + (0.9,)
            return hexc('#1F3B8A')
        return hexc('#1F3B8A')
    prims.append(Box((45.8, -22), (0.8, 9), 4, 10.2, sign))

    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    # tricolour flag and beacon
    x0, y0 = s.P(0, 0, top + 17)
    for k, col in enumerate(('#2D5BD6', '#FFFFFF', '#E23B3B')):
        s.d.rectangle([x0 + 1 + k * 3, y0 - 1, x0 + 3 + k * 3, y0 + 4], fill=hexc(col) + (255,))
    s.ball(0, 0, top + 18, 1.6, hexc('#FFF2B0') + (255,), outline=False, highlight=False)
    # twinkle lights on the decks
    for zp, r in ((P1, tw_half(P1) + 2.6), (P2, tw_half(P2) + 2.0), (P3, tw_half(P3) + 1.6)):
        for (a, b) in ((r, r), (-r, r), (r, -r), (-r, -r)):
            s.ball(a, b, zp + 2.6, 1.3, hexc('#FFF2B0') + (255,), outline=False, highlight=False)
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Grand Skyline Hotel
# ----------------------------------------------------------------------
def draw_hotel(rot):
    prims = []

    def forecourt(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#FFD24A')
            return hexc('#59586E') if (math.floor(x / 6) + math.floor(y / 6)) % 2 == 0 else hexc('#4E4D63')
        return hexc('#33324A')
    prims.append(Box((0, 0), 46, 0, 4, forecourt))

    def podium(x, y, z, nx, ny, nz):
        if nz > 0.5:
            if math.hypot(x + 10, y + 18) < 8:
                return hexc('#59C3F0') + (0.2,)              # rooftop pool
            return hexc('#8A8FA6')
        u = y if abs(nx) > 0.5 else x
        if z > 14.2:
            return hexc('#E9D9A8')
        if 7 < z < 13 and abs(u) < 36 and not (nx > 0.5 and abs(u) < 10):
            return hexc('#FFE9A0') + (0.55,) if hsh(int(u // 5), int(x // 20 + y // 20)) > 0.3 else hexc('#3A4C78')
        return hexc('#C9B88A')
    prims.append(Box((-2, 0), (36, 40), 4, 16, podium))

    def tower(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#D8C48A')
        u = y if abs(nx) > 0.5 else x
        if z > 106:
            return hexc('#FFD24A') + (0.3,)
        if z > 96 and nx > 0.5:
            if text_pixels('GRAND', y, z, 0, 105, 2.0, 1.4):
                return hexc('#FFE680') + (0.95,)
            return hexc('#1B2140')
        col = (u + 40) / 6.0
        row = (z - 16) / 6.4
        if frac(col) < 0.2 or frac(row) < 0.22:
            return hexc('#D8C48A') if frac(col) < 0.2 else hexc('#B8A370')
        k = hsh(int(math.floor(col)), int(row), 1 if abs(nx) > 0.5 else 2)
        if k > 0.46:
            return hexc('#FFE9A0') + (0.55,)
        return hexc('#2C3B6A')
    prims.append(Box((-8, 0), (21, 25), 16, 112, tower))
    prims.append(Box((-8, 0), (23.5, 27.5), 112, 117, lambda x, y, z, nx, ny, nz: hexc('#FFD24A') if nz > 0.5 else hexc('#C98B2B')))
    prims.append(Cylinder((-8, 0), 1.0, 117, 132, lambda *a: hexc('#C8D0DA')))
    prims.append(Sphere((-8, 0, 133), 2.0, lambda *a: hexc('#FF4A4A') + (0.9,)))

    # entrance canopy and HOTEL sign
    def canopy(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#FFD24A')
        return hexc('#C98B2B') if nx > 0.5 else hexc('#8A5F1E')
    prims.append(Box((42.5, 0), (4.5, 14), 17, 19.5, canopy))
    for yy in (-12, 12):
        prims.append(Cylinder((45.5, yy), 0.9, 4, 17, lambda *a: hexc('#F2EFE6')))

    def door(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if abs(y) < 8 and z < 15:
                if abs(y) < 0.6:
                    return hexc('#C98B2B')
                return lerp(hexc('#FFE9A0'), hexc('#8FD0FF'), (z - 4) / 11.0) + (0.55,)
            return hexc('#C9B88A')
        return hexc('#C9B88A')
    prims.append(Box((38.5, 0), (1.5, 10), 4, 17, door))

    def sign(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('HOTEL', y, z, 0, 27.5, 1.45, 1.1):
                return hexc('#FF5CC8') + (0.95,)
            return hexc('#141B3D')
        return hexc('#141B3D')
    prims.append(Box((46.2, 0), (0.8, 11), 21, 29, sign))
    for (lx, ly) in ((44, -40), (44, 40), (-40, -42), (-40, 42)):
        prims += lamp(lx, ly, 16)
    for (tx, ty) in ((30, -34), (30, 34), (-26, 44)):
        prims += tree(tx, ty, 4.2, 6, '#3E9B4F')

    img = rt.render(W, H, OX, OY, rot, prims)
    return ms.quantize(img)


# ----------------------------------------------------------------------
# More hotels
# ----------------------------------------------------------------------
def window_grid(u, z, z0, pitch_u, pitch_z, seed, lit_p=0.5, lit='#FFE9A0', dark='#2C3B6A', frame='#D8C48A', fr=0.2):
    col = (u + 200) / pitch_u
    row = (z - z0) / pitch_z
    if frac(col) < fr or frac(row) < fr * 1.1:
        return hexc(frame)
    k = hsh(int(math.floor(col)), int(row), seed)
    return hexc(lit) + (0.55,) if k < lit_p else hexc(dark)


def draw_inn(rot):
    prims = []

    def lot(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#E8E4D8')
            if 16 < x < 40 and -42 < y < -22:
                return hexc('#59C3F0') + (0.25,) if (e > 3 and 18 < x < 38 and -40 < y < -24) else hexc('#E8E4D8')   # pool
            if x > 14 and (abs(((y + 4) % 12) - 6) < 0.7):
                return hexc('#F2EFE6')                                   # bay lines
            return hexc('#55546A')
        return hexc('#3A394F')
    prims.append(Box((0, 0), 46, 0, 4, lot))

    def block(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#B8A98C')
        u = y if abs(nx) > 0.5 else x
        if z > 29:
            return hexc('#C75A3A')                                       # fascia
        if 13.5 < z < 15.5:
            return hexc('#8A8296') if nx > 0.5 or True else hexc('#8A8296')   # balcony floor line
        if nx > 0.5:
            if z < 13.5:
                k = frac((u + 100) / 8.0)
                return hexc('#7A4A2A') if 0.38 < k < 0.62 else (hexc('#FFE9A0') + (0.5,) if (0.1 < k < 0.3) and hsh(int((u + 100) // 8), 1) < 0.6 else hexc('#D8CDB4'))
            k = frac((u + 100) / 8.0)
            return hexc('#7A4A2A') if 0.38 < k < 0.62 else (hexc('#FFE9A0') + (0.5,) if (0.1 < k < 0.3) and hsh(int((u + 100) // 8), 2) < 0.6 else hexc('#D8CDB4'))
        return hexc('#D8CDB4') if (z < 27) else hexc('#C75A3A')
    prims.append(Box((-12, 0), (12, 38), 4, 30, block))
    # balcony rail
    prims.append(Box((0.6, 0), (0.5, 38), 15.5, 19.5, lambda x, y, z, nx, ny, nz: hexc('#4A3A6E') if (int(y // 2) % 2 == 0) else hexc('#6A5A8E')))
    # office and canopy
    prims.append(Box((30, 22), (7, 9), 4, 17, lambda x, y, z, nx, ny, nz: (hexc('#9AD8FF') + (0.45,) if (nx > 0.5 and 6 < z < 14) else hexc('#E8E4D8'))))
    prims.append(Box((30, 22), (8.5, 10.5), 17, 19.5, lambda x, y, z, nx, ny, nz: hexc('#C75A3A') if nz < 0.5 else hexc('#8A3A22')))
    # pole sign
    prims.append(Cylinder((40, 38), 1.2, 4, 44, lambda *a: hexc('#6A6A80')))

    def sign(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('INN', y - 38, z, 0, 53, 2.2, 1.7):
                return hexc('#FFF2B0') + (0.95,)
            return hexc('#C0224A')
        return hexc('#7A1530')
    prims.append(Box((40, 38), (2, 8.5), 42, 56, sign))
    # parked cars
    for (cy, col) in ((-6, '#3A86E0'), (6, '#E24A4A'), (18, '#F0C030')):
        prims.append(Box((24, cy), (4.2, 2.8), 4.4, 8, lambda x, y, z, nx, ny, nz, col=col: hexc(col)))
        prims.append(Box((24, cy), (2.2, 2.4), 8, 10.4, lambda x, y, z, nx, ny, nz: hexc('#9AD8FF') + (0.2,)))
    for (tx, ty) in ((-36, -42), (-36, 42), (40, -6)):
        prims += tree(tx, ty, 4.0, 5)
    img = rt.render(W, H, OX, OY, rot, prims)
    return ms.quantize(img)


def draw_resort(rot):
    prims = []

    def ground(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#F2EFE6')
            r = math.hypot(x - 8, y + 4)
            if r < 17:
                return hexc('#7AE0F5') if r > 2 else hexc('#BFF6FF')    # round pool
            if r < 19.5:
                return hexc('#F2EFE6')
            if x > 22 and abs(y) < 8:
                return hexc('#C9B88A')
            return hexc('#EBD9A0') if hsh(int(x // 3), int(y // 3)) > 0.4 else hexc('#E2CE92')
        return hexc('#B89553')
    prims.append(Box((0, 0), 46, 0, 4, ground))

    def wing(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#D9744A')
        u = y if abs(nx) > 0.5 else x
        if z > 25:
            return hexc('#D9744A')
        if nx > 0.5 and 8 < z < 22:
            k = frac((u + 100) / 9.0)
            if 0.2 < k < 0.8:
                return hexc('#7AE0F5') + (0.45,) if hsh(int((u + 100) // 9), 3) < 0.6 else hexc('#2F7AB8')
            return hexc('#F8F4E8')
        return hexc('#F8F4E8')
    prims.append(Box((-33, 0), (11, 40), 4, 26, wing))
    for yy in (-27, 0, 27):
        prims.append(Pyramid((-33, yy), 13, 26, 38, lambda x, y, z, nx, ny, nz: hexc('#D9744A') if int(z / 2.0) % 2 == 0 else hexc('#C4633B')))
    for yy in (-14, 14):                                     # arched walkway posts
        prims.append(Box((-20, yy), (1.2, 1.2), 4, 14, lambda *a: hexc('#F8F4E8')))
    prims.append(Box((-21, 0), (2.2, 38), 14, 16, lambda x, y, z, nx, ny, nz: hexc('#D9744A') if nz > 0.5 else hexc('#F8F4E8')))

    # tiki bar
    prims.append(Cylinder((22, 32), 6.5, 4, 11, lambda x, y, z, nx, ny, nz: hexc('#B5753A') if int((math.atan2(y - 32, x - 22) + 4) * 4) % 2 else hexc('#9A5E2C')))
    prims.append(Cone((22, 32), 11, 11, 27, lambda x, y, z, nx, ny, nz: hexc('#D9B050') if int(z / 1.5) % 2 == 0 else hexc('#C49A3A')))
    # palms
    def palm(x, y):
        out = [Cylinder((x, y), 1.1, 4, 26, lambda *a: hexc('#8A5A30'))]
        for k in range(6):
            a = k * math.pi / 3
            out.append(Sphere((x + math.cos(a) * 4.5, y + math.sin(a) * 4.5, 27 - (k % 2) * 1.5), 3.4, lambda *a_: hexc('#3E9B4F')))
        out.append(Sphere((x, y, 28), 3.2, lambda *a_: hexc('#4BB05A')))
        return out
    for (px, py) in ((34, -38), (-6, 42), (14, -38), (36, 12), (-8, -42)):
        prims += palm(px, py)
    # sun loungers and parasols
    for (lx, ly, col) in ((8, 18, '#E24A4A'), (-2, 14, '#F0C030'), (18, -22, '#E24A4A'), (-2, -26, '#F0C030')):
        prims.append(Cylinder((lx, ly), 0.6, 4, 15, lambda *a: hexc('#F2EFE6')))
        prims.append(Cone((lx, ly), 6.5, 13, 18, lambda x, y, z, nx, ny, nz, col=col: hexc(col) if int((math.atan2(y - ly, x - lx) + 4) * 3) % 2 else hexc('#F8F4E8')))

    def gate(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('RESORT', y, z, 0, 21, 1.35, 1.1):
                return hexc('#FFF2B0') + (0.9,)
            return hexc('#1F7AA8')
        return hexc('#1F7AA8')
    prims.append(Box((44, 0), (1.2, 14), 4, 23, gate))
    img = rt.render(W, H, OX, OY, rot, prims)
    return ms.quantize(img)


def draw_castle(rot):
    prims = []

    def courtyard(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#5A5648')
            return hexc('#6FA05A') if hsh(int(x // 4), int(y // 4)) > 0.4 else hexc('#639554')
        return hexc('#4A4638')
    prims.append(Box((0, 0), 46, 0, 4, courtyard))

    def stone(base='#9A968E', band=0):
        def sh(x, y, z, nx, ny, nz):
            if nz > 0.5:
                return hexc('#7A766E')
            u = y if abs(nx) > 0.5 else x
            course = math.floor(z / 3.0)
            off = 3.0 if course % 2 else 0.0
            if frac(z / 3.0) < 0.12 or frac((u + off) / 6.0) < 0.07:
                return hexc('#5E5A54')
            v = hsh(math.floor((u + off) / 6.0), course) * 0.18 - 0.09
            return tuple(max(0, min(255, c * (1 + v))) for c in hexc(base))
        return sh

    def curtain(c, half, h):
        def sh(x, y, z, nx, ny, nz):
            u = y if abs(nx) > 0.5 else x
            if z > h - 3.2:                                          # battlements
                if nz > 0.5:
                    return hexc('#7A766E')
                if int(math.floor((u + 100) / 3.0)) % 2 == 1:
                    return None
            return stone()(x, y, z, nx, ny, nz)
        return Box(c, half, 4, h, sh)
    prims.append(curtain((40, 0), (3, 40), 24))
    prims.append(curtain((-40, 0), (3, 40), 24))
    prims.append(curtain((0, 40), (40, 3), 24))
    prims.append(curtain((0, -40), (40, 3), 24))

    # gatehouse arch on the +x wall
    def gate(x, y, z, nx, ny, nz):
        if nx > 0.5:
            r = abs(y)
            if r < 8 and (z < 14 or (z - 14) ** 2 + y * y < 64):
                bars = 1 if (int((y + 20) // 2.2) % 2 == 0 or int(z // 3) % 2 == 0) else 0
                return hexc('#2A2018') if bars else hexc('#9A7A3A')
        return stone('#A8A49C')(x, y, z, nx, ny, nz)
    prims.append(Box((42, 0), (6, 13), 4, 34, gate))
    prims.append(Box((42, 0), (6.6, 13.6), 34, 38, lambda x, y, z, nx, ny, nz: hexc('#7A766E') if nz > 0.5 else (hexc('#8A867E') if int((y + 30) // 3) % 2 == 0 else hexc('#6A665E'))))

    # corner towers with conical roofs
    for (tx, ty, col) in ((40, 40, '#C0392B'), (40, -40, '#2F6FD0'), (-40, 40, '#2F6FD0'), (-40, -40, '#C0392B')):
        prims.append(Cylinder((tx, ty), 9, 4, 44, lambda x, y, z, nx, ny, nz, tx=tx, ty=ty: stone('#A8A49C')(x, y, z, 1.0 if True else nx, 0, nz) if False else (hexc('#2A2018') + (0.0,) if (z > 30 and z < 36 and int((math.atan2(y - ty, x - tx) + 4) * 5) % 2 == 0) else hexc('#A8A49C') if int(z / 3.0 + (math.atan2(y - ty, x - tx)) * 2.2) % 2 else hexc('#9A968E'))))
        prims.append(Cone((tx, ty), 11, 44, 68, lambda x, y, z, nx, ny, nz, col=col: hexc(col) if int((z) / 2.2) % 2 == 0 else tuple(c * 0.85 for c in hexc(col))))
    # central keep
    prims.append(Box((-6, 0), 17, 4, 64, curtain_keep := (lambda x, y, z, nx, ny, nz: (
        hexc('#7A766E') if nz > 0.5 else
        (None if (z > 60.8 and int(math.floor(((y if abs(nx) > 0.5 else x) + 100) / 3.0)) % 2 == 1) else
         (hexc('#1F2A5A') + (0.0,) if ((nx > 0.5 and abs(y) < 3 and 40 < z < 52) or (abs(nx) < 0.5 and abs(x + 6) < 3 and 40 < z < 52)) else stone('#B0ACA4')(x, y, z, nx, ny, nz)))))))
    prims.append(Cone((-6, 0), 14, 64, 88, lambda x, y, z, nx, ny, nz: hexc('#D9A62B') if int(z / 2.4) % 2 == 0 else hexc('#C8941F')))

    def banner(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('CASTLE', y, z, 0, 36.5, 1.5, 1.1):
                return hexc('#FFE680') + (0.9,)
            return hexc('#7A1530')
        return hexc('#5A0F22')
    prims.append(Box((46.2, 0), (0.7, 11.5), 24, 38, banner))
    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    for (fx, fy, col) in ((40, 40, '#FFE680'), (40, -40, '#FFFFFF'), (-40, 40, '#FFFFFF'), (-40, -40, '#FFE680')):
        a = s.P(fx, fy, 68)
        s.d.line([a, (a[0], a[1] - 8)], fill=(80, 70, 70, 255))
        s.d.polygon([(a[0], a[1] - 8), (a[0] + 6, a[1] - 6), (a[0], a[1] - 4)], fill=hexc(col) + (255,))
    a = s.P(-6, 0, 88)
    s.d.line([a, (a[0], a[1] - 9)], fill=(80, 70, 70, 255))
    s.d.polygon([(a[0], a[1] - 9), (a[0] + 7, a[1] - 7), (a[0], a[1] - 5)], fill=hexc('#C0392B') + (255,))
    return ms.quantize(img)


def draw_orbit(rot):
    prims = []

    def pad(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#2DE6F2') + (0.5,)
            r = math.hypot(x, y)
            if 36 < r < 38:
                return hexc('#2DE6F2') + (0.6,)
            return hexc('#3F4468') if (math.floor(x / 6) + math.floor(y / 6)) % 2 == 0 else hexc('#383D5E')
        return hexc('#272B48')
    prims.append(Box((0, 0), 46, 0, 4, pad))

    def base(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#C8D4E4')
        a = math.atan2(y, x) / (2 * math.pi) * 30
        if 8 < z < 14 and frac(a) < 0.75:
            return hexc('#7FE8F5') + (0.6,)
        return hexc('#E4ECF6') if z < 15 else hexc('#2DE6F2') + (0.5,)
    prims.append(Cylinder((0, 0), 34, 4, 17, base))

    def shaft(x, y, z, nx, ny, nz):
        a = math.atan2(y, x) / (2 * math.pi) * 16
        if int(z // 5) % 6 == 0 and z > 20:
            return hexc('#2DE6F2') + (0.8,)
        if frac(a) < 0.1:
            return hexc('#8FA0BA')
        return hexc('#E4ECF6') if (hsh(int(a), int(z // 4)) > 0.45) else hexc('#7A90B8')
    prims.append(Cylinder((0, 0), 11, 17, 112, shaft))

    # saucer: lower bowl, rim ring, glass dome
    def bowl(x, y, z, nx, ny, nz):
        a = math.atan2(y, x) / (2 * math.pi) * 24
        return hexc('#B8C4D8') if frac(a) > 0.1 else hexc('#7A90B8')
    prims.append(Sphere((0, 0, 100), 27, bowl, zmin=None) if False else Cylinder((0, 0), 27, 94, 99, bowl))
    prims.append(Cylinder((0, 0), 30, 99, 102, lambda x, y, z, nx, ny, nz: hexc('#FF3DB8') + (0.8,) if nz < 0.5 else hexc('#2DE6F2') + (0.7,)))
    prims.append(Cylinder((0, 0), 22, 102, 104, lambda *a: hexc('#B8C4D8')))

    def glass(x, y, z, nx, ny, nz):
        lat = (z - 104) / 14.0
        a = math.atan2(y, x) / (2 * math.pi) * 14
        if frac(a) < 0.08 or frac(lat * 3) < 0.1:
            return hexc('#34436B')
        return hexc('#BFF6FF') + (0.4,) if hsh(int(a), int(lat * 3)) > 0.5 else hexc('#7A90D8') + (0.3,)
    prims.append(Sphere((0, 0, 104), 17, glass, zmin=104))
    prims.append(Cylinder((0, 0), 0.7, 118, 134, lambda *a: hexc('#C8D0DA')))

    def entrance(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if abs(y) < 7 and z < 15:
                return lerp(hexc('#2DE6F2'), hexc('#7A5BE8'), (z - 4) / 11.0) + (0.8,)
            return hexc('#E4ECF6')
        return hexc('#C8D4E4')
    prims.append(Box((36.5, 0), (5, 11), 4, 17, entrance))

    def sign(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('ORBIT', y, z, 0, 31, 1.7, 1.2):
                return hexc('#2DE6F2') + (0.95,)
            return hexc('#141B3D')
        return hexc('#141B3D')
    prims.append(Box((43.5, 0), (1.0, 11), 22, 32, sign))
    for (lx, ly) in ((40, -30), (40, 30), (-40, -30), (-40, 30)):
        prims += lamp(lx, ly, 14, '#2DE6F2')

    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    s.ball(0, 0, 135, 2.2, hexc('#FF3DB8') + (255,), outline=False, highlight=False)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        s.d.line([s.P(math.cos(a) * 12, math.sin(a) * 12, 90), s.P(math.cos(a) * 14, math.sin(a) * 14, 80)], fill=hexc('#BFF6FF') + (255,))
    return ms.quantize(img)


OBJECTS = [
    dict(id='rhys.ride.golden_pyramid', draw=draw_pyramid, base='rct2.ride.c3d', category='gentle',
         seats=30, colours=[[["yellow", "dark_blue", "black"]]],
         name='Golden Pyramid Experience',
         desc='A glass pyramid with a sphinx at the door and a beam of light you can see for miles',
         capacity='30 guests'),
    dict(id='rhys.ride.paris_tower', draw=draw_tower, base='rct2.ride.chbuild', category='gentle',
         seats=24, colours=[[["light_brown", "yellow", "black"]]],
         name='Paris Tower Walk',
         desc='Queue up and climb the lattice tower for the view over the whole park',
         capacity='24 guests'),
    dict(id='rhys.ride.roadside_inn', draw=draw_inn, base='rct2.ride.circus1', category='gentle',
         seats=30, colours=[[["bright_red", "yellow", "black"]]],
         name='Roadside Inn',
         desc='Cheap, cheerful budget rooms: a quick kip and back to the rides',
         capacity='30 guests'),
    dict(id='rhys.ride.palm_bay_resort', draw=draw_resort, base='rct2.ride.circus1', category='gentle',
         seats=40, colours=[[["white", "bright_red", "yellow"]]],
         name='Palm Bay Resort',
         desc='Pool, palms and a tiki bar: guests arrive relaxed and leave beaming',
         capacity='40 guests'),
    dict(id='rhys.ride.castle_keep', draw=draw_castle, base='rct2.ride.circus1', category='gentle',
         seats=40, colours=[[["grey", "bright_red", "yellow"]]],
         name='Castle Keep Hotel',
         desc='A fairytale castle hotel with a portcullis, battlements and golden spire',
         capacity='40 guests'),
    dict(id='rhys.ride.orbit_sky', draw=draw_orbit, base='rct2.ride.circus1', category='gentle',
         seats=40, colours=[[["white", "light_blue", "bright_pink"]]],
         name='Orbit Sky Hotel',
         desc='Five-star flying-saucer tower for guests with the biggest wallets',
         capacity='40 guests'),
    dict(id='rhys.ride.grand_hotel', draw=draw_hotel, base='rct2.ride.circus1', category='gentle',
         seats=40, colours=[[["yellow", "dark_blue", "black"]]],
         name='Grand Skyline Hotel',
         desc='Guests queue to check in, get a good night\'s rest and arrive fresh and happy',
         capacity='40 guests'),
]


def main():
    root = sys.argv[1]
    only = set(sys.argv[2:])
    repo = os.environ.get('RCT2_OBJECTS', '/home/claude/work/objects/objects/rct2/ride')
    for spec in OBJECTS:
        if only and spec['id'] not in only:
            continue
        mt.write_object(root, spec, repo)
        print('wrote', spec['id'])


if __name__ == '__main__':
    main()
