#!/usr/bin/env python3
"""
More world landmarks and a film-set hotel (ray caster):

  rhys.ride.clock_tower      3x3  Westminster Clock Tower (gothic tower, clock faces on all sides)
  rhys.ride.colosseum        3x3  Roman Colosseum Arena (ruined ring of arches around a sand arena)
  rhys.ride.liberty_statue   3x3  Lady Liberty Statue (patina statue on a fort pedestal)
  rhys.ride.opera_house      3x3  Harbour Opera House (white sails on a harbour podium)
  rhys.ride.star_hotel       3x3  Hollywood Star Hotel (art-deco tower, searchlights, red carpet)

Usage: make_landmarks2.py <objects_dir> [object ids]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sprites as ms
import make_thrills as mt
import make_landmarks as ml
from make_thrills import W, H, OX, OY, hsh, frac, overlay_scene, text_pixels
import raytrace as rt
from raytrace import Box, Sphere, Cylinder, Cone, Pyramid, Frustum, hexc, lerp
from make_landmarks import lamp, tree


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def street(edge='#F2EFE6', a='#8E8A80', b='#847F75'):
    def sh(x, y, z, nx, ny, nz):
        if nz > 0.5:
            if 46 - max(abs(x), abs(y)) < 1.4:
                return hexc(edge)
            return hexc(a) if (math.floor(x / 6) + math.floor(y / 6)) % 2 == 0 else hexc(b)
        return hexc('#5E5A52')
    return Box((0, 0), 46, 0, 4, sh)


# ----------------------------------------------------------------------
# Westminster Clock Tower
# ----------------------------------------------------------------------
def draw_clock(rot):
    prims = [street()]
    TX, TY = 18.0, -26.0
    stone = '#CDB57E'

    def block(base):
        def sh(x, y, z, nx, ny, nz):
            if nz > 0.5:
                return hexc('#8A8A92')
            u = y if abs(nx) > 0.5 else x
            if frac(z / 11.0) < 0.07:
                return hexc('#A58E5C')
            col = (u + 100) / 7.0
            if frac(col) < 0.12:
                return hexc('#B9A26E')
            return hexc(base)
        return sh

    # parliament block along y with pointed windows
    def hall(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#6E7A8A')
        u = y if abs(nx) > 0.5 else x
        col = (u + 100) / 8.0
        f = frac(col)
        zz = z - 8.0
        if 0.28 < f < 0.72 and 0 < zz < 12:
            arch = 12 - 6 * abs(f - 0.5) * 7
            if zz < arch:
                return hexc('#FFE9A0') + (0.5,) if hsh(int(col), 7) > 0.35 else hexc('#3A4C6A')
        if frac(z / 14.0) < 0.06:
            return hexc('#A58E5C')
        return hexc(stone)
    prims.append(Box((-24, 0), (13, 40), 4, 28, hall))
    for yy in range(-34, 36, 14):                      # pinnacles
        prims.append(Cone((-11.5, yy), 2.0, 28, 40, lambda *a: hexc('#6E7A8A')))
        prims.append(Cone((-36.5, yy), 2.0, 28, 40, lambda *a: hexc('#6E7A8A')))

    prims.append(Box((TX, TY), 12, 4, 72, block(stone)))

    def clock_stage(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#8A8A92')
        u = (y - TY) if abs(nx) > 0.5 else (x - TX)
        zc = 81.0
        dz = z - zc
        r = math.hypot(u, dz)
        if r < 9.6:
            if r > 8.2:
                return hexc('#E9C16B')                 # gold bezel
            ang = math.atan2(u, dz)                    # 0 at 12 o'clock
            if r > 6.2 and abs(frac(ang / (math.pi / 6) + 0.5) - 0.5) < 0.09:
                return hexc('#2A2A3A')                 # hour marks
            if seg_dist(u, dz, 0, 0, 0.0, 6.6) < 0.7:
                return hexc('#1B1B2A')                 # minute hand at 12
            if seg_dist(u, dz, 0, 0, -2.6, 3.8) < 0.9:
                return hexc('#1B1B2A')                 # hour hand
            return hexc('#F4F0E0') + (0.25,)
        if frac(z / 9.0) < 0.08:
            return hexc('#A58E5C')
        return hexc(stone)
    prims.append(Box((TX, TY), 14, 72, 90, clock_stage))

    def belfry(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#8A8A92')
        u = (y - TY) if abs(nx) > 0.5 else (x - TX)
        f = frac((u + 100) / 8.4)
        if 0.18 < f < 0.82 and z < 96.5:
            return hexc('#2A2230')
        return hexc(stone)
    prims.append(Box((TX, TY), 12.4, 90, 99, belfry))
    prims.append(Pyramid((TX, TY), 14.2, 99, 124, lambda x, y, z, nx, ny, nz: hexc('#4F8A78') if int(z / 2.0) % 2 == 0 else hexc('#447A69')))
    prims.append(Cylinder((TX, TY), 0.7, 124, 136, lambda *a: hexc('#E9C16B')))
    for (cx, cy) in ((TX - 12, TY - 12), (TX + 12, TY - 12), (TX - 12, TY + 12), (TX + 12, TY + 12)):
        prims.append(Cone((cx, cy), 2.4, 72, 90, lambda *a: hexc('#6E7A8A')))
    # red phone boxes and bus-stop trees
    for (bx, by) in ((40, 14), (40, 20), (40, 26)):
        prims.append(Box((bx, by), (1.6, 1.6), 4, 12, lambda x, y, z, nx, ny, nz: hexc('#D8322A') if not (nx > 0.5 and 7 < z < 11) else hexc('#FFE9A0') + (0.5,)))
    for (tx, ty) in ((32, 36), (-4, 38), (-4, -38), (36, 0)):
        prims += tree(tx, ty, 4.2, 6)
    for (lx, ly) in ((42, -40), (42, 40), (-44, 42), (-44, -42)):
        prims += lamp(lx, ly, 14)
    img = rt.render(W, H, OX, OY, rot, prims)
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Colosseum
# ----------------------------------------------------------------------
def draw_colosseum(rot):
    prims = [street('#EFE6CC', '#B9A87C', '#B09F73')]
    R, RI = 40.0, 35.0
    N = 36

    def wall_h(ang):
        # ruined: the wall drops away on one side
        d = abs(math.atan2(math.sin(ang - 2.2), math.cos(ang - 2.2)))
        return 33.0 if d > 1.1 else 33.0 - (1.1 - d) * 17.0

    def stone(x, y, z, nx, ny, nz, inner=False):
        ang = math.atan2(y, x)
        if z > wall_h(ang):
            return None
        k = ang / (2 * math.pi) * N
        f = frac(k)
        for tier, (z0, z1) in enumerate(((4, 14), (14, 23), (23, 32))):
            if z0 <= z < z1:
                zz = z - z0
                if 0.22 < f < 0.78:
                    top = (z1 - z0) - 3.0
                    arch = top - 2.5 * (abs(f - 0.5) / 0.28) ** 2
                    if 2.0 <= zz < arch:
                        return hexc('#2B2230') if hsh(int(k), tier) > 0.12 else hexc('#5A4A58')
                if zz > (z1 - z0) - 1.2:
                    return hexc('#C9B27A')              # cornice
                return hexc('#E6D09A') if hsh(int(k), tier, 3) > 0.3 else hexc('#DCC58C')
        if z >= 32:
            return hexc('#C9B27A') if not inner else hexc('#B8A06A')
        return hexc('#D8C288')

    def outer(x, y, z, nx, ny, nz):
        if nz > 0.5:
            r = math.hypot(x, y)
            ang = math.atan2(y, x)
            if r < RI or z > wall_h(ang) + 0.01:
                return None
            return hexc('#B8A06A')
        return stone(x, y, z, nx, ny, nz)
    prims.append(Cylinder((0, 0), R, 4, 33, outer))

    def inner_wall(x, y, z, nx, ny, nz):
        ang = math.atan2(y, x)
        if z > wall_h(ang):
            return None
        # seating terraces
        if frac(z / 3.5) < 0.2:
            return hexc('#A89468')
        return hexc('#D4BD84') if hsh(int(math.atan2(y, x) * 9), int(z // 3.5)) > 0.3 else hexc('#C9B27A')
    prims.append(Cylinder((0, 0), RI, 4, 33, inner_wall, back=True))

    def arena(x, y, z, nx, ny, nz):
        if nz > 0.5:
            r = math.hypot(x, y)
            if r < 6 or abs(x) < 1 or abs(y) < 1:
                return hexc('#8A6E48')                   # hypogeum lines
            return hexc('#E9D3A0') if (int(r // 4)) % 2 == 0 else hexc('#E0C892')
        return hexc('#C4AE78')
    prims.append(Cylinder((0, 0), RI - 0.5, 4, 8, arena))

    def sign(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if text_pixels('ROMA', y, z, 0, 8.8, 1.5, 1.0):
                return hexc('#FFE9A0') + (0.9,)
            return hexc('#5A1F1F')
        return hexc('#3A1010')
    prims.append(Box((45.8, 0), (0.8, 7.5), 4, 10, sign))
    # fallen columns and cypress trees
    for (cx, cy) in ((42, -30), (44, 28), (-42, 40), (-44, -36)):
        prims.append(Cylinder((cx, cy), 1.4, 4, 18, lambda *a: hexc('#E6D9B8')))
    for (tx, ty) in ((-42, 8), (42, 12), (8, -43), (8, 44), (-30, -43)):
        prims.append(Cone((tx, ty), 2.4, 4, 24, lambda x, y, z, nx, ny, nz: hexc('#2F6F3F') if int(z / 3) % 2 == 0 else hexc('#3F8A4F')))
    img = rt.render(W, H, OX, OY, rot, prims)
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Lady Liberty
# ----------------------------------------------------------------------
def draw_liberty(rot):
    prims = []

    def island(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 5:
                wave = frac((x * 0.8 + y * 0.4) / 6.0)
                return hexc('#9AD8F4') if wave < 0.1 else (hexc('#59B8E8') if (int(x // 5) + int(y // 5)) % 2 == 0 else hexc('#4AA8DA'))
            if e < 7:
                return hexc('#D2CBB2')
            if abs(x) < 3 and x > 0:
                return hexc('#E0D8BE')                      # path to the stairs
            return hexc('#5DA05A') if (math.floor(x / 5) + math.floor(y / 5)) % 2 == 0 else hexc('#54964F')
        return hexc('#6E6A5E')
    prims.append(Box((0, 0), 46, 0, 4, island))

    def fort(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#B8B09A')
        u = y if abs(nx) > 0.5 else x
        if frac((u + 100) / 6.0) < 0.1 or frac(z / 4.0) < 0.1:
            return hexc('#8E8672')
        return hexc('#A89F8A')
    prims.append(Frustum((0, 0), 31, 27, 4, 14, fort))
    prims.append(Frustum((0, 0), 25, 22, 14, 22, fort))
    for (bx, by) in ((27, 27), (27, -27), (-27, 27), (-27, -27)):
        prims.append(Cylinder((bx, by), 5.0, 4, 18, fort))

    def pedestal(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#CFC8B2')
        u = y if abs(nx) > 0.5 else x
        if frac((z - 22) / 6.0) < 0.1:
            return hexc('#8E8672')
        if nx > 0.5 and abs(u) < 3.2 and z < 34:
            return hexc('#2A2A3A')                              # doorway
        if 33 < z < 40 and abs(u) < 8 and frac(u / 2.0) > 0.35:
            return hexc('#8E8672')                              # columns frieze
        return hexc('#C2BAA3') if hsh(int(u // 5), int((z - 22) // 6)) > 0.3 else hexc('#B8B09A')
    prims.append(Frustum((0, 0), 16, 12, 22, 44, pedestal))
    prims.append(Box((0, 0), 13.5, 44, 47, lambda x, y, z, nx, ny, nz: hexc('#D6CFB8') if nz > 0.5 else hexc('#A8A08A')))
    for i in range(4):
        prims.append(Box((28 - i * 2.4, 0), (2.6, 9 - i * 1.2), 22 - 4 + i * 4, 22 + i * 4, lambda x, y, z, nx, ny, nz: hexc('#D6CFB8')))

    # robe: stacked rings give a flared gown, folds are dark vertical grooves
    GOWN = [(47, 11.5), (54, 10.8), (62, 9.8), (70, 8.8), (78, 8.0), (86, 7.4), (93, 6.8)]

    def robe(x, y, z, nx, ny, nz):
        ang = math.atan2(y, x)
        fold = math.sin(ang * 8.0 + 0.6 * math.sin(z * 0.15))
        if z < 49.5:
            return hexc('#7FD0AE')                              # hem
        if fold > 0.72:
            return hexc('#8FDCC0')                              # highlight
        if fold < -0.55:
            return hexc('#3F9078')                              # groove
        return hexc('#5CB696') if hsh(int(ang * 4), int(z // 5)) > 0.25 else hexc('#52AA8C')
    for k in range(len(GOWN) - 1):
        z0, r0 = GOWN[k]
        z1, r1 = GOWN[k + 1]
        prims.append(Cylinder((0, 0), (r0 + r1) / 2.0, z0, z1 + 0.2, robe))
    prims.append(Cylinder((0, 0), 4.8, 93, 98, robe))                # neck/shoulder cape
    prims.append(Cylinder((0, 0), 8.2, 90, 93.5, robe))              # shoulders

    # head and crown
    def face(x, y, z, nx, ny, nz):
        if nx > 0.45 and abs(y) < 2.6 and 98 < z < 103:
            if abs(y) > 0.9 and 100.2 < z < 101.2:
                return hexc('#2E6C58')                          # eyes
            return hexc('#7ACBAA')
        return hexc('#68BE9E')
    prims.append(Sphere((0, 0, 100), 4.4, face))
    prims.append(Cylinder((0, 0), 4.7, 103, 105, lambda *a: hexc('#4E9C80')))   # crown band
    for k in range(7):
        a = math.radians(-100 + k * 200.0 / 6.0)                # spikes fan across the back and sides
        cx, cy = math.cos(a + math.pi) * 4.6, math.sin(a + math.pi) * 4.6
        prims.append(Cone((cx, cy), 1.3, 105, 113, lambda *a_: hexc('#8FDCC0')))

    # raised torch arm (viewer's left of the front), gold flame
    for (z0, z1, r) in ((88, 96, 3.4), (96, 108, 2.6), (108, 118, 2.2)):
        prims.append(Cylinder((0, 7.5), r, z0, z1, robe))
    prims.append(Cylinder((0, 7.5), 1.2, 118, 121, lambda *a: hexc('#C9A23A')))
    prims.append(Cylinder((0, 7.5), 3.4, 121, 123, lambda x, y, z, nx, ny, nz: hexc('#E9C16B')))
    prims.append(Cone((0, 7.5), 2.6, 123, 135, lambda x, y, z, nx, ny, nz: hexc('#FFE070') + (0.95,)))
    prims.append(Sphere((0, 7.5, 124), 4.4, lambda *a: hexc('#FFD24A') + (0.35,), zmin=123))

    # tablet arm and tablet on the other side
    prims.append(Cylinder((0, -7.5), 2.6, 76, 90, robe))
    def tablet(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if abs(y + 10.5) < 3.0 and frac((z - 70) / 2.4) < 0.45:
                return hexc('#E9C16B')                          # inscription lines
            return hexc('#C2D8C8')
        return hexc('#4E9C80')
    prims.append(Box((4.2, -10.5), (1.3, 3.8), 68, 84, tablet))

    for (tx, ty) in ((-38, 20), (36, -36), (-36, -34), (36, 36)):
        prims += tree(tx, ty, 3.6, 4)
    for (lx, ly) in ((40, -12), (40, 12)):
        prims += lamp(lx, ly, 10)
    prims.append(Box((-39, 39), (5.5, 3.0), 4, 6.5, lambda x, y, z, nx, ny, nz: hexc('#FFFFFF') if nz < 0.5 else hexc('#D8D8E0')))
    prims.append(Box((-39, 39), (2.2, 2.2), 6.5, 10, lambda x, y, z, nx, ny, nz: hexc('#E24A4A')))
    img = rt.render(W, H, OX, OY, rot, prims)
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Harbour Opera House
# ----------------------------------------------------------------------
def draw_opera(rot):
    prims = []

    def harbour(x, y, z, nx, ny, nz):
        if nz > 0.5:
            e = 46 - max(abs(x), abs(y))
            if e < 1.4:
                return hexc('#F2EFE6')
            on_land = abs(x) < 40 and abs(y) < 40 and (x < 40)
            if on_land and abs(y) < 38 and x < 38:
                if x > 24:
                    return hexc('#D8D2C0') if int((x + 100) // 3) % 2 == 0 else hexc('#CAC4B2')   # steps
                return hexc('#BDB6A2')
            wave = frac((x * 0.7 + y * 0.3) / 6.0)
            return hexc('#8FD0F0') if wave < 0.12 else (hexc('#4AA8DA') if (int(x // 5) + int(y // 5)) % 2 == 0 else hexc('#3F9CD0'))
        return hexc('#6E6A5E')
    prims.append(Box((0, 0), 46, 0, 4, harbour))
    prims.append(Box((-4, 0), (34, 36), 4, 10, lambda x, y, z, nx, ny, nz: hexc('#CFC8B4') if nz > 0.5 else hexc('#A8A28E')))

    def sail(cx, cy, cz, r):
        def sh(x, y, z, nx, ny, nz):
            h = (z - cz) / r
            lon = math.atan2(y - cy, x - cx)
            rib = frac(lon / (2 * math.pi) * 20)
            if h < 0.08:
                return hexc('#CFC8B4')                          # podium rim
            if nx > 0.3 and h < 0.55:
                return hexc('#9CC8F0') + (0.25,) if hsh(int(rib * 8), int(h * 9)) > 0.25 else hexc('#3A5A8A')   # glass front
            if rib < 0.07 and h < 1.1:
                return hexc('#DCD4BE')
            if frac(h * 6.0) < 0.06:
                return hexc('#E6DFCA')
            return hexc('#FBF8EE') if (nx + ny) > -0.2 else hexc('#EAE4D2')
        return sh
    shells = [(-6, -22, 10, 17, 40), (-6, 2, 10, 21, 52), (-6, 26, 10, 15, 36),
              (-20, -22, 10, 11, 26), (-20, 2, 10, 13, 32), (-20, 26, 10, 10, 24)]
    for (cx, cy, cz, r, top) in shells:
        prims.append(Cone((cx, cy), r, cz, top, sail(cx, cy, cz, r * 1.3)))
        prims.append(Sphere((cx, cy, cz), r, sail(cx, cy, cz, r), zmin=cz))
    for (tx, ty) in ((38, -36), (38, 36), (-38, 40), (-38, -40)):
        prims += lamp(tx, ty, 14, '#FFF2B0')
    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    # little ferry on the water
    for (fx, fy) in ((-42, -34),):
        a = s.P(fx, fy, 5)
        s.d.polygon([(a[0] - 7, a[1]), (a[0] + 7, a[1]), (a[0] + 4, a[1] + 4), (a[0] - 4, a[1] + 4)], fill=hexc('#FFFFFF') + (255,), outline=ms.OUTLINE)
        s.d.rectangle([a[0] - 3, a[1] - 4, a[0] + 3, a[1]], fill=hexc('#E24A4A') + (255,))
    return ms.quantize(img)


# ----------------------------------------------------------------------
# Hollywood Star Hotel
# ----------------------------------------------------------------------
def draw_star_hotel(rot):
    prims = []

    def court(x, y, z, nx, ny, nz):
        if nz > 0.5:
            if 46 - max(abs(x), abs(y)) < 1.4:
                return hexc('#FFD24A')
            if x > 22 and abs(y) < 6:
                return hexc('#C0182C')                      # red carpet
            return hexc('#59586E') if (math.floor(x / 6) + math.floor(y / 6)) % 2 == 0 else hexc('#4E4D63')
        return hexc('#33324A')
    prims.append(Box((0, 0), 46, 0, 4, court))

    def tier(half_u, z0, z1, seed):
        def sh(x, y, z, nx, ny, nz):
            if nz > 0.5:
                return hexc('#E9D9A8')
            u = y if abs(nx) > 0.5 else x
            f = frac((u + 100) / 7.0)
            if f < 0.14:
                return hexc('#E9C16B')                      # gold fins
            if frac((z - z0) / 7.0) < 0.2:
                return hexc('#CDBD8A')
            if hsh(int((u + 100) // 7), int((z - z0) // 7), seed) < 0.5:
                return hexc('#FFE9A0') + (0.55,)
            return hexc('#2C3B6A')
        return sh
    prims.append(Box((-6, 0), (28, 24), 4, 50, tier(28, 4, 50, 1)))
    prims.append(Box((-6, 0), (22, 19), 50, 78, tier(22, 50, 78, 2)))
    prims.append(Box((-6, 0), (15, 14), 78, 100, tier(15, 78, 100, 3)))
    prims.append(Pyramid((-6, 0), 11, 100, 118, lambda x, y, z, nx, ny, nz: hexc('#E9C16B') if int(z / 2) % 2 == 0 else hexc('#D8AE50')))
    prims.append(Cylinder((-6, 0), 0.8, 118, 130, lambda *a: hexc('#C8D0DA')))

    # entrance marquee and sign
    def marquee(x, y, z, nx, ny, nz):
        if nz > 0.5:
            return hexc('#C0182C')
        if nx > 0.5:
            if text_pixels('STAR', y, z, 0, 27.5, 1.9, 1.3):
                return hexc('#FFE9A0') + (0.95,)
            return hexc('#141B3D')
        return hexc('#8A101E')
    prims.append(Box((38, 0), (8, 14), 14, 29.5, marquee))
    for yy in (-12, 12):
        prims.append(Cylinder((43, yy), 0.9, 4, 14, lambda *a: hexc('#F2EFE6')))

    def door(x, y, z, nx, ny, nz):
        if nx > 0.5:
            if abs(y) < 8 and z < 13:
                return lerp(hexc('#FFE9A0'), hexc('#8FD0FF'), (z - 4) / 9.0) + (0.55,)
            return hexc('#E9D9A8')
        return hexc('#E9D9A8')
    prims.append(Box((32, 0), (4, 12), 4, 14, door))
    for (px, py) in ((34, -22), (34, 22), (-2, -40), (-2, 40), (20, 40), (20, -40)):
        out = [Cylinder((px, py), 1.0, 4, 20, lambda *a: hexc('#8A5A30'))]
        for k in range(5):
            a = k * 2 * math.pi / 5
            out.append(Sphere((px + math.cos(a) * 3.6, py + math.sin(a) * 3.6, 21), 2.8, lambda *a_: hexc('#3E9B4F')))
        out.append(Sphere((px, py, 22), 2.6, lambda *a_: hexc('#4BB05A')))
        prims += out
    for (lx, ly) in ((44, -22), (44, 22)):
        prims += lamp(lx, ly, 14)
    img = rt.render(W, H, OX, OY, rot, prims)
    s = overlay_scene(img, rot)
    # searchlights into the sky and a gold star on the roof
    base = s.P(-6, 0, 119)
    for k, dx in enumerate((-26, -9, 9, 26)):
        end = (base[0] + dx, 0)
        s.d.line([base, end], fill=hexc('#BFF6FF') + (255,), width=2)
    cx, cy = s.P(-6, 0, 124)
    pts = []
    for k in range(10):
        r = 7 if k % 2 == 0 else 3
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((cx + math.cos(a) * r, cy - 3 + math.sin(a) * r))
    s.d.polygon(pts, fill=hexc('#FFD24A') + (255,), outline=ms.OUTLINE)
    return ms.quantize(img)


OBJECTS = [
    dict(id='rhys.ride.clock_tower', draw=draw_clock, base='rct2.ride.chbuild', category='gentle',
         seats=24, colours=[[["light_brown", "yellow", "black"]]],
         name='Westminster Clock Tower', desc='Climb the gothic clock tower beside the parliament hall',
         capacity='24 guests'),
    dict(id='rhys.ride.colosseum', draw=draw_colosseum, base='rct2.ride.c3d', category='gentle',
         seats=30, colours=[[["light_brown", "yellow", "black"]]],
         name='Roman Colosseum Arena', desc='Walk the tiers of a ruined arena where gladiators once fought',
         capacity='30 guests'),
    dict(id='rhys.ride.liberty_statue', draw=draw_liberty, base='rct2.ride.chbuild', category='gentle',
         seats=24, colours=[[["aquamarine", "yellow", "black"]]],
         name='Lady Liberty Statue', desc='A giant patina statue on a harbour island: torch, crown and a very long climb',
         capacity='24 guests'),
    dict(id='rhys.ride.opera_house', draw=draw_opera, base='rct2.ride.c3d', category='gentle',
         seats=30, colours=[[["white", "dark_blue", "black"]]],
         name='Harbour Opera House', desc='White sails over the harbour: take your seat for the evening show',
         capacity='30 guests'),
    dict(id='rhys.ride.star_hotel', draw=draw_star_hotel, base='rct2.ride.circus1', category='gentle',
         seats=30, colours=[[["yellow", "dark_blue", "black"]]],
         name='Hollywood Star Hotel', desc='Art-deco film-star hotel with a red carpet and searchlights',
         capacity='30 guests'),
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
