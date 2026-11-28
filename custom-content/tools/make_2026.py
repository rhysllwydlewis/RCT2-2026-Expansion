#!/usr/bin/env python3
"""
Generates the "2026 Expansion" objects (sprites + object.json):

  rhys.ride.bubble_tea       1x1 drink stall   (iced tea + soy milk tea)
  rhys.ride.flat_white_van   1x1 drink stall   (coffee + doughnuts)
  rhys.ride.plant_grill      1x1 food stall    (plant-based burgers + subs)
  rhys.ride.selfie_booth     1x1 shop          (sunglasses + hats, selfie booth)
  rhys.ride.app_point        1x1 info kiosk    (park app point, phone charging)
  rhys.ride.cash_point       1x1 cash machine  (tap & go contactless cash point)
  rhys.ride.esports_arcade   3x3 building      (VR & esports arcade)

Reuses the Scene / palette pipeline from make_sprites.py.

Usage: make_2026.py <objects_dir>   (the folder that contains 'custom/')
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sprites as ms
from make_sprites import Scene, rgb, shade, mix, OUTLINE, FONT, make_preview, write_object_images, update_object

# ---- extra glyphs for the signs ----
FONT.update({
    'T': ['11111', '00100', '00100', '00100', '00100', '00100', '00100'],
    'E': ['11111', '10000', '10000', '11110', '10000', '10000', '11111'],
    'C': ['01111', '10000', '10000', '10000', '10000', '10000', '01111'],
    'R': ['11110', '10001', '10001', '11110', '10100', '10010', '10001'],
    'D': ['11110', '10001', '10001', '10001', '10001', '10001', '11110'],
    'G': ['01111', '10000', '10000', '10011', '10001', '10001', '01111'],
    'V': ['10001', '10001', '10001', '10001', '10001', '01010', '00100'],
    'I': ['01110', '00100', '00100', '00100', '00100', '00100', '01110'],
    'S': ['01111', '10000', '10000', '01110', '00001', '00001', '11110'],
    'O': ['01110', '10001', '10001', '10001', '10001', '10001', '01110'],
    'M': ['10001', '11011', '10101', '10101', '10001', '10001', '10001'],
    'B': ['11110', '10001', '10001', '11110', '10001', '10001', '11110'],
    'H': ['10001', '10001', '10001', '11111', '10001', '10001', '10001'],
    'X': ['10001', '01010', '00100', '00100', '00100', '01010', '10001'],
    'K': ['10001', '10010', '10100', '11000', '10100', '10010', '10001'],
    'W': ['10001', '10001', '10001', '10101', '10101', '11011', '10001'],
})

W1, H1, OX1, OY1 = 76, 104, 38, 70     # 1x1 stall canvas (same as the kiosk)
HB = 11.5


# ----------------------------------------------------------------------
# shared stall pieces
# ----------------------------------------------------------------------
def awning(s, c1, c2, stripes=5, drop=3.8, z_top=28, z_low=23.6):
    for fi in range(4):
        if s.vis(fi) is None:
            continue
        for i in range(stripes):
            ua = -HB - 1.5 + (2 * HB + 3) * i / stripes
            ub = -HB - 1.5 + (2 * HB + 3) * (i + 1) / stripes
            col = c1 if i % 2 == 0 else c2
            col = col if s.vis(fi) == 'L' else shade(col, 0.8)
            s.poly([s.fpt(fi, ua, z_top, 0, HB), s.fpt(fi, ub, z_top, 0, HB),
                    s.fpt(fi, ub, z_low, 0, HB + drop), s.fpt(fi, ua, z_low, 0, HB + drop)], col, True)


def roof_hip(s, base, l, r, top, alt):
    s.block(13.4, 28, 30, base[0], base[1], base[2])
    s.frustum(13.4, 30, 5, 35, l, r, top, bands=3, band_alt=alt)


def roof_flat(s, l, r, top, trim):
    s.block(13.4, 28, 31, trim, shade(trim, 0.78), trim)
    s.block(12, 31, 32.2, l, r, top)


def stall_shell(s, spec):
    plinth = spec.get('plinth', (rgb('#7B6A5A'), rgb('#5F5143'), rgb('#9A8978')))
    body, accent, hatch_bg = spec['body'], spec['accent'], spec.get('hatch_bg', rgb('#3A2A22'))
    s.block(13, 0, 3, *plinth)
    s.block(HB, 3, 28, body, shade(body, 0.8), body)
    for fi in range(4):
        s.fquad(fi, HB, -HB, HB, 3, 6.5, accent, 0.1)
        s.fquad(fi, HB, -HB, -HB + 2.2, 6.5, 28, accent, 0.1)
        s.fquad(fi, HB, HB - 2.2, HB, 6.5, 28, accent, 0.1)
        if spec.get('slats'):
            for u in range(-9, 10, 3):
                s.fquad(fi, HB, u - 0.15, u + 0.15, 6.5, 28, shade(body, 0.82), 0.12)
        s.fquad(fi, HB, -7.5, 7.5, 7, 20.5, hatch_bg, 0.2, outline=True)
        spec['contents'](s, fi)
        s.fquad(fi, HB, -8.6, 8.6, 6.4, 7.8, spec.get('ledge', rgb('#D9A868')), 1.2, outline=True)


def disc_icon(s, mx, my, mz, r, fill, ring=None):
    sx, sy = s.P(mx, my, mz)
    s.d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=fill, outline=OUTLINE)
    if ring:
        s.d.ellipse([sx - r + 1.2, sy - r + 1.2, sx + r - 1.2, sy + r - 1.2], outline=ring)
    return sx, sy


# ----------------------------------------------------------------------
# 1. Bubble Tea Stall
# ----------------------------------------------------------------------
def tea_contents(s, fi):
    cups = [(-4.6, rgb('#D9A877')), (0, rgb('#F4A6C8')), (4.6, rgb('#8FD16A'))]
    clear = rgb('#EAF7FB')
    for u, liquid in cups:
        s.fquad(fi, HB, u - 1.9, u + 1.9, 7.6, 14, clear, 0.3)
        s.fquad(fi, HB, u - 1.6, u + 1.6, 8.2, 12.6, liquid, 0.35)
        s.fquad(fi, HB, u - 1.6, u + 1.6, 8.2, 9.6, rgb('#3A2418'), 0.4)           # tapioca pearls
        for k in (-1.0, 0.0, 1.0):
            s.fcircle(fi, HB, u + k, 9.9, 0.55, rgb('#3A2418'), 0.4, n=6)
        s.fquad(fi, HB, u - 1.9, u + 1.9, 14, 14.8, rgb('#FFFFFF'), 0.36)          # sealed lid
        s.fquad(fi, HB, u + 0.5, u + 1.1, 12, 18.6, rgb('#FF5A8A') if liquid != cups[1][1] else rgb('#3CC4B8'), 0.42)
    s.fquad(fi, HB, -7.5, 7.5, 19.6, 20.5, rgb('#B79CE8'), 0.3)                    # fairy-light rail
    for k, col in enumerate(('#FFD23A', '#FF5A8A', '#3CC4B8', '#FFD23A', '#FF5A8A')):
        s.fcircle(fi, HB, -6 + k * 3, 19.5, 0.7, rgb(col), 0.5, n=6)


def tea_topper(s):
    # giant cup with dome lid, straw and pearls
    cup_l, cup_r = rgb('#F6F1FF'), rgb('#CFC6E8')
    s.frustum(3.4, 36, 5.4, 49, cup_l, cup_r, rgb('#FFFFFF'), bands=4, band_alt=rgb('#F4A6C8'))
    s.ball(0, 0, 49.5, 5.0, rgb('#EFE9FB'), highlight=True)
    s.block(0.8, 50, 60, rgb('#FF5A8A'), rgb('#C93D6A'), rgb('#FF8FB0'), c=(1.2, 0.6), outline=False)
    for dx, dy in ((-1.3, 0.2), (0.9, -0.6), (0.2, 1.1)):
        s.ball(dx, dy, 38.2, 1.15, rgb('#3A2418'), highlight=False, outline=False)


def draw_bubble_tea(rot):
    s = Scene(W1, H1, OX1, OY1, rot)
    stall_shell(s, dict(body=rgb('#FFD6E8'), accent=rgb('#3CC4B8'), hatch_bg=rgb('#5B3A6E'),
                        ledge=rgb('#FFFFFF'), contents=tea_contents))
    awning(s, rgb('#FF8FB8'), rgb('#FFFFFF'))
    roof_hip(s, (rgb('#FFFFFF'), rgb('#D8DDE3'), rgb('#FFFFFF')), rgb('#B79CE8'), rgb('#8E74C4'), rgb('#CDB9F5'), rgb('#A58BDB'))
    tea_topper(s)
    return s.finish(), OX1, OY1


# ----------------------------------------------------------------------
# 2. Flat White Coffee Van
# ----------------------------------------------------------------------
def coffee_contents(s, fi):
    steel, steel_d = rgb('#C9D0D6'), rgb('#8E979F')
    s.fquad(fi, HB, -6.6, 1.6, 7.6, 14.2, steel, 0.3, outline=True)               # espresso machine
    s.fquad(fi, HB, -6.6, 1.6, 14.2, 15.8, steel_d, 0.33)
    s.fquad(fi, HB, -5.4, -3.6, 8.2, 11.2, rgb('#2B2B2F'), 0.4)                    # group heads
    s.fquad(fi, HB, -2.8, -1.0, 8.2, 11.2, rgb('#2B2B2F'), 0.4)
    s.fcircle(fi, HB, -2.4, 13.0, 1.0, rgb('#FFFFFF'), 0.4, n=8)                   # pressure gauge
    s.fquad(fi, HB, -2.7, -2.1, 12.9, 13.1, rgb('#E8383D'), 0.45)
    s.fquad(fi, HB, 1.6, 2.2, 8.5, 16.5, steel_d, 0.3)                              # steam wand
    # cups stack
    for k in range(3):
        s.fquad(fi, HB, 3.6, 5.8, 7.6 + k * 1.5, 8.9 + k * 1.5, rgb('#FFFFFF'), 0.3 + 0.02 * k, outline=True)
    # bean hopper
    s.fpoly(fi, HB, [(5.4, 15.2), (7.2, 15.2), (6.8, 19.4), (5.8, 19.4)], rgb('#6B4226'), 0.3)
    s.fquad(fi, HB, 5.6, 7.0, 10.2, 15.2, rgb('#3F3F46'), 0.3)
    # copper lintel
    s.fquad(fi, HB, -7.5, 7.5, 19.6, 20.5, rgb('#C9803E'), 0.3)


def coffee_topper(s):
    # big cup with steam on a pole, plus a chalkboard A-frame feel on the roof
    s.block(0.9, 33, 37, rgb('#9AA3AD'), rgb('#7C858F'), rgb('#C3CBD3'), outline=False)
    s.frustum(4.4, 37, 5.8, 46, rgb('#FFFFFF'), rgb('#D9DEE4'), rgb('#6B4226'), bands=2, band_alt=rgb('#2F7D5B'))
    # handle
    hx, hy = s.P(0, 6.4, 42)
    s.d.ellipse([hx - 3, hy - 3, hx + 3, hy + 3], outline=OUTLINE, width=2)
    # steam
    for k, dx in enumerate((-2.2, 0.2, 2.4)):
        sx, sy = s.P(dx, 0, 47)
        pts = [(sx + (1.4 if j % 2 else -1.4), sy - j * 2.6) for j in range(5)]
        s.d.line(pts, fill=rgb('#E4EAF0'), width=1)


def draw_coffee_van(rot):
    s = Scene(W1, H1, OX1, OY1, rot)
    stall_shell(s, dict(body=rgb('#2F4A40'), accent=rgb('#C9803E'), hatch_bg=rgb('#241A14'),
                        ledge=rgb('#C9803E'), plinth=(rgb('#4A4A52'), rgb('#37373D'), rgb('#6A6A72')),
                        contents=coffee_contents))
    awning(s, rgb('#2F7D5B'), rgb('#F5EBD3'))
    roof_flat(s, rgb('#3A3A42'), rgb('#2A2A31'), rgb('#4C4C56'), rgb('#C9803E'))
    # roof vent
    s.block(3, 32.2, 35, rgb('#8E979F'), rgb('#6C757D'), rgb('#B7BFC6'), c=(6, 6))
    coffee_topper(s)
    return s.finish(), OX1, OY1


# ----------------------------------------------------------------------
# 3. Plant-Based Grill
# ----------------------------------------------------------------------
def burger(s, fi, u, z0, w):
    bun, patty = rgb('#E0A458'), rgb('#5B3A29')
    s.fquad(fi, HB, u - w, u + w, z0, z0 + 1.4, bun, 0.3)
    s.fquad(fi, HB, u - w, u + w, z0 + 1.4, z0 + 2.8, patty, 0.32)
    s.fquad(fi, HB, u - w, u + w, z0 + 2.8, z0 + 3.6, rgb('#E8383D'), 0.34)
    s.fquad(fi, HB, u - w - 0.8, u + w + 0.8, z0 + 3.6, z0 + 4.6, rgb('#4CC95A'), 0.36)
    pts = [(u + w * math.cos(math.pi * k / 10), z0 + 4.6 + 3.0 * math.sin(math.pi * k / 10)) for k in range(11)]
    s.fpoly(fi, HB, pts, bun, 0.38)
    for du in (-1.6, 0, 1.6):
        s.fquad(fi, HB, u + du - 0.3, u + du + 0.3, z0 + 6.4, z0 + 6.9, rgb('#FFF1CF'), 0.42)


def plant_contents(s, fi):
    burger(s, fi, -3.6, 7.6, 3.0)
    burger(s, fi, 3.8, 7.6, 3.0)
    # herb planters on the shelf
    s.fquad(fi, HB, -7.2, 7.2, 15.8, 16.6, rgb('#8A5A32'), 0.3)
    for k in range(6):
        s.fcircle(fi, HB, -6 + k * 2.4, 17.4, 1.2, rgb('#3FA34D') if k % 2 else rgb('#68CF6A'), 0.35, n=7)
    s.fquad(fi, HB, -7.5, 7.5, 19.6, 20.5, rgb('#3FA34D'), 0.3)


def leaf_badge(s, mz):
    sx, sy = s.P(0, 0, mz)
    s.d.ellipse([sx - 6.5, sy - 6.5, sx + 6.5, sy + 6.5], fill=rgb('#FFFFFF'), outline=OUTLINE)
    leaf = [(sx - 3.8, sy + 3.4), (sx - 3.0, sy - 1.2), (sx + 0.4, sy - 4.2), (sx + 3.8, sy - 3.8),
            (sx + 3.2, sy + 0.4), (sx - 0.4, sy + 3.6)]
    s.d.polygon(leaf, fill=rgb('#2FA84F'), outline=rgb('#1F7A38'))
    s.d.line([(sx - 3.2, sy + 3.2), (sx + 2.4, sy - 2.6)], fill=rgb('#DFF5E1'))


def draw_plant_grill(rot):
    s = Scene(W1, H1, OX1, OY1, rot)
    stall_shell(s, dict(body=rgb('#C89A5E'), accent=rgb('#2F7D3B'), hatch_bg=rgb('#2B2418'),
                        ledge=rgb('#E2C48E'), slats=True, contents=plant_contents))
    awning(s, rgb('#3FA34D'), rgb('#FFFFFF'))
    # living roof
    s.block(13.4, 28, 30, rgb('#FFFFFF'), rgb('#D8DDE3'), rgb('#FFFFFF'))
    s.frustum(13.4, 30, 8, 33, rgb('#7A5230'), rgb('#5C3D22'), rgb('#4CB05A'), bands=2, band_alt=rgb('#68CF6A'))
    for dx, dy, r_, col in ((-5, -4, 3.2, '#2FA84F'), (4, -5, 2.8, '#68CF6A'), (-3, 5, 3.0, '#68CF6A'),
                            (5, 4, 3.4, '#2FA84F'), (0, 0, 3.8, '#3FA34D')):
        s.add(dx, dy, (lambda dx=dx, dy=dy, r_=r_, col=col: s.ball(dx, dy, 35 + r_ * 0.5, r_, rgb(col))), bias=0)
    s.flush()
    s.block(0.9, 36, 41, rgb('#8A5A32'), rgb('#6B4426'), rgb('#A87442'), outline=False)
    leaf_badge(s, 47)
    return s.finish(), OX1, OY1


# ----------------------------------------------------------------------
# 4. Selfie Booth (shop)
# ----------------------------------------------------------------------
def draw_selfie_booth(rot):
    s = Scene(W1, H1, OX1, OY1, rot)
    HBB = 8.5
    mag, mag_r = rgb('#E8318C'), rgb('#B01E6A')
    s.block(11, 0, 3, rgb('#4A4A52'), rgb('#37373D'), rgb('#6A6A72'))
    s.block(HBB, 3, 36, mag, mag_r, mag)
    for fi in range(4):
        # black trim top & bottom, curtain opening, screen and flash
        s.fquad(fi, HBB, -HBB, HBB, 3, 6, rgb('#1E1E26'), 0.1)
        s.fquad(fi, HBB, -HBB, HBB, 33, 36, rgb('#1E1E26'), 0.1)
        s.fquad(fi, HBB, -5.4, 5.4, 6.5, 24, rgb('#1E1E26'), 0.15, outline=True)
        # curtain (purple, drawn half drawn) with gold ring
        s.fquad(fi, HBB, -5.0, 1.4, 6.8, 23.6, rgb('#7A3FB5'), 0.25)
        for k in range(4):
            s.fquad(fi, HBB, -5.0 + k * 1.6, -4.6 + k * 1.6, 6.8, 23.6, rgb('#5D2D8E'), 0.28)
        s.fquad(fi, HBB, 1.4, 5.0, 6.8, 23.6, rgb('#FFE8F3'), 0.2)                  # lit interior
        s.fcircle(fi, HBB, 3.2, 15, 1.3, rgb('#FFC8E0'), 0.25, n=8)                  # head silhouette
        s.fcircle(fi, HBB, 1.6, 13.5, 0.6, rgb('#FFD23A'), 0.3, n=6)                # gold curtain ring
        # LCD screen with a smiley
        s.fquad(fi, HBB, -5.4, 5.4, 25.2, 32, rgb('#14142A'), 0.15, outline=True)
        s.fcircle(fi, HBB, 0, 28.6, 2.6, rgb('#FFD23A'), 0.25, n=12)
        s.fcircle(fi, HBB, -1.0, 29.3, 0.45, rgb('#14142A'), 0.3, n=5)
        s.fcircle(fi, HBB, 1.0, 29.3, 0.45, rgb('#14142A'), 0.3, n=5)
        s.fquad(fi, HBB, -1.2, 1.2, 27.4, 27.9, rgb('#14142A'), 0.3)
    # roof: black cap, stand and ring light
    s.block(10, 36, 38.5, rgb('#2A2A33'), rgb('#1B1B22'), rgb('#3A3A46'))
    s.block(0.9, 38.5, 46, rgb('#B7BFC6'), rgb('#8E979F'), rgb('#DDE3E8'), outline=False)
    cx, cy = s.P(0, 0, 54)
    s.d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=rgb('#FFFFFF'), outline=OUTLINE)
    s.d.ellipse([cx - 6.4, cy - 6.4, cx + 6.4, cy + 6.4], fill=rgb('#3A3A46'), outline=OUTLINE)
    s.d.ellipse([cx - 1.7, cy - 1.7, cx + 1.7, cy + 1.7], fill=rgb('#9AD8FF'), outline=OUTLINE)   # phone lens
    for a in range(0, 360, 45):
        px_, py_ = cx + 7.7 * math.cos(math.radians(a)), cy + 7.7 * math.sin(math.radians(a))
        s.d.ellipse([px_ - 0.8, py_ - 0.8, px_ + 0.8, py_ + 0.8], fill=rgb('#FFD23A'))
    return s.finish(), OX1, OY1


# ----------------------------------------------------------------------
# 5. Park App Point (information kiosk)
# ----------------------------------------------------------------------
def draw_app_point(rot):
    s = Scene(W1, H1, OX1, OY1, rot)
    HBA = 9
    blue, navy = rgb('#2B7DE9'), rgb('#14264F')
    s.block(12, 0, 3, rgb('#7B6A5A'), rgb('#5F5143'), rgb('#9A8978'))
    s.block(HBA, 3, 32, rgb('#F2F5F8'), rgb('#CBD3DB'), rgb('#F2F5F8'))
    for fi in range(4):
        s.fquad(fi, HBA, -HBA, HBA, 3, 7, blue, 0.1)
        # big touchscreen
        s.fquad(fi, HBA, -6.6, 6.6, 15.5, 29.5, rgb('#1B1B24'), 0.15, outline=True)
        s.fquad(fi, HBA, -5.8, 5.8, 16.3, 28.7, navy, 0.2)
        # mini map: green park, blue lake, path, red pin
        s.fquad(fi, HBA, -5.8, 5.8, 16.3, 24.7, rgb('#3FA34D'), 0.25)
        s.fpoly(fi, HBA, [(-4.8, 17.2), (-1.0, 17.2), (-0.4, 20.4), (-4.2, 21.2)], rgb('#3DB5E8'), 0.3)
        s.fpoly(fi, HBA, [(-5.8, 22), (-1.5, 22.6), (5.8, 19.4), (5.8, 18.2), (-1.5, 21.4), (-5.8, 20.8)], rgb('#F2E6B8'), 0.3)
        s.fcircle(fi, HBA, 3.2, 21.6, 1.35, rgb('#E8383D'), 0.35, n=8)
        s.fquad(fi, HBA, -5.8, 5.8, 24.7, 28.7, rgb('#2B7DE9'), 0.25)
        s.fquad(fi, HBA, -4.6, 4.6, 25.6, 27.8, rgb('#FFFFFF'), 0.35)
        s.fcircle(fi, HBA, -3.2, 26.7, 0.7, rgb('#2B7DE9'), 0.4, n=6)
        s.fquad(fi, HBA, -1.8, 3.6, 26.4, 27.0, rgb('#9AA3AD'), 0.4)
        # three charging bays with phones plugged in
        for k, col in enumerate(('#FFD23A', '#4CC95A', '#E8383D')):
            u = -5.0 + k * 5.0
            s.fquad(fi, HBA, u - 1.7, u + 1.7, 8, 14, rgb('#1B1B24'), 0.2, outline=True)
            s.fquad(fi, HBA, u - 1.1, u + 1.1, 8.8, 12.6, rgb('#9AD8FF'), 0.25)
            s.fquad(fi, HBA, u - 0.4, u + 0.4, 13.3, 13.9, rgb(col), 0.3)             # status LED
    # canopy and a map-pin finial
    s.block(11, 32, 34, rgb('#2B7DE9'), rgb('#1F5DB0'), rgb('#4F9AF5'))
    s.block(0.8, 34, 40, rgb('#9AA3AD'), rgb('#7C858F'), rgb('#C3CBD3'), outline=False)
    px_, py_ = s.P(0, 0, 47)
    s.d.polygon([(px_ - 4.4, py_ - 1), (px_ + 4.4, py_ - 1), (px_, py_ + 7.2)], fill=rgb('#E8383D'), outline=OUTLINE)
    s.d.ellipse([px_ - 5, py_ - 6.4, px_ + 5, py_ + 3.6], fill=rgb('#E8383D'), outline=OUTLINE)
    s.d.ellipse([px_ - 1.9, py_ - 3.2, px_ + 1.9, py_ + 0.6], fill=rgb('#FFFFFF'))
    return s.finish(), OX1, OY1


# ----------------------------------------------------------------------
# 6. Tap & Go Cash Point
# ----------------------------------------------------------------------
def draw_cash_point(rot):
    s = Scene(W1, H1, OX1, OY1, rot)
    HBA = 7.5
    navy, navy_r = rgb('#1E3F8F'), rgb('#152D68')
    s.block(11, 0, 2.5, rgb('#8A8A92'), rgb('#6A6A72'), rgb('#A9A9B1'))
    s.block(HBA, 2.5, 31, navy, navy_r, navy)
    for fi in range(4):
        s.fquad(fi, HBA, -HBA, HBA, 2.5, 5, rgb('#0E1C45'), 0.1)
        # screen
        s.fquad(fi, HBA, -5.4, 5.4, 20, 28.5, rgb('#101018'), 0.15, outline=True)
        s.fquad(fi, HBA, -4.8, 4.8, 20.6, 27.9, rgb('#9AD8FF'), 0.2)
        s.fquad(fi, HBA, -4.8, 4.8, 24.8, 27.9, rgb('#FFFFFF'), 0.22)
        s.fquad(fi, HBA, -3.8, 3.8, 25.6, 27.1, rgb('#1E3F8F'), 0.25)
        s.fquad(fi, HBA, -3.6, 0.4, 21.4, 23.4, rgb('#2FA84F'), 0.25)               # "withdraw"
        s.fquad(fi, HBA, 1.0, 4.2, 21.4, 23.4, rgb('#E8383D'), 0.25)
        # contactless tap pad with waves
        s.fquad(fi, HBA, -5.4, -0.4, 10.5, 17.5, rgb('#E7ECF2'), 0.2, outline=True)
        for r_ in (1.2, 2.2, 3.2):
            s.farch(fi, HBA, -4.2, 14.0, r_ - 0.5, r_, rgb('#2B7DE9'), 0.3, a0=-math.pi / 3, a1=math.pi / 3, seg=8)
        # keypad and slots
        for r in range(3):
            for c in range(3):
                s.fquad(fi, HBA, 1.2 + c * 1.5, 2.0 + c * 1.5, 15.6 - r * 1.8, 16.7 - r * 1.8, rgb('#C7CED6'), 0.25)
        s.fquad(fi, HBA, 0.8, 5.2, 8.6, 9.8, rgb('#101018'), 0.2)                   # card slot
        s.fquad(fi, HBA, -5.0, 5.0, 5.8, 7.4, rgb('#101018'), 0.2, outline=True)     # cash tray
        s.fquad(fi, HBA, -3.6, 3.6, 6.1, 6.7, rgb('#59C26B'), 0.3)
    # lit sign
    s.block(HBA + 1.5, 31, 41, rgb('#FFD23A'), rgb('#D9A81F'), rgb('#FFE680'))
    for fi in range(4):
        s.fcircle(fi, HBA + 1.5, -4.2, 36, 1.5, rgb('#1E3F8F'), 0.15, n=8)
        for r_ in (3.0, 5.0, 7.0):
            s.farch(fi, HBA + 1.5, -4.2, 36, r_ - 1.1, r_, rgb('#1E3F8F'), 0.15, a0=-math.pi / 3.2, a1=math.pi / 3.2, seg=8)
        s.fquad(fi, HBA + 1.5, 3.2, 7.2, 34.6, 37.4, rgb('#1E3F8F'), 0.15)
        s.fquad(fi, HBA + 1.5, 3.8, 6.6, 35.2, 36.8, rgb('#FFE680'), 0.2)
    s.block(HBA + 2.5, 41, 42.4, rgb('#2B7DE9'), rgb('#1F5DB0'), rgb('#4F9AF5'))
    return s.finish(), OX1, OY1


# ----------------------------------------------------------------------
# 7. VR & Esports Arcade (3x3)
# ----------------------------------------------------------------------
NEON = [rgb('#2DE6F2'), rgb('#FF3DB8'), rgb('#FFE23A')]


def game_window(s, fi, h, u0, u1, z0, z1, seed=0):
    off = 0.0
    s.fquad(fi, h, u0 - 1.4, u1 + 1.4, z0 - 1.4, z1 + 1.4, rgb('#0B0B16'), off + 0.1)
    # glow gradient: bands from magenta (top) to cyan (bottom)
    bands = [rgb('#7A2DB8'), rgb('#9A34C8'), rgb('#5A3FD0'), rgb('#2F6FE0'), rgb('#27A8E8')]
    n = len(bands)
    for k in range(n):
        za = z1 - (z1 - z0) * (k + 1) / n
        zb = z1 - (z1 - z0) * k / n
        s.fquad(fi, h, u0, u1, za, zb, bands[(k + seed) % n], off + 0.2)
    # row of arcade cabinets (dark silhouettes with lit screens)
    cab_w = (u1 - u0) / 4.0
    for i in range(4):
        ua = u0 + cab_w * i + 0.8
        ub = u0 + cab_w * (i + 1) - 0.8
        s.fquad(fi, h, ua, ub, z0, z0 + (z1 - z0) * 0.62, rgb('#12122A'), off + 0.3)
        s.fquad(fi, h, ua + 0.7, ub - 0.7, z0 + (z1 - z0) * 0.34, z0 + (z1 - z0) * 0.52, NEON[(i + seed) % 3], off + 0.35)
        s.fquad(fi, h, ua + 0.7, ub - 0.7, z0 + 1.0, z0 + 2.6, rgb('#3A3A52'), off + 0.35)
    # a gamer in a VR headset (head + visor) between cabinets 1 and 2 shine
    um = (u0 + u1) / 2
    s.fcircle(fi, h, um, z0 + (z1 - z0) * 0.78, 2.1, rgb('#1A1A30'), off + 0.38, n=10)
    s.fquad(fi, h, um - 2.3, um + 2.3, z0 + (z1 - z0) * 0.72, z0 + (z1 - z0) * 0.82, rgb('#D8DEE8'), off + 0.4)
    s.fquad(fi, h, u0 + (u1 - u0) * 0.1, u0 + (u1 - u0) * 0.16, z0, z1, rgb('#FFFFFF'), off + 0.45)


def neon_outline(s, fi, h, u0, u1, z0, z1, col, off=0.5, t=1.0):
    s.fquad(fi, h, u0 - t, u0, z0, z1 + t, col, off)
    s.fquad(fi, h, u1, u1 + t, z0, z1 + t, col, off)
    s.fquad(fi, h, u0 - t, u1 + t, z1, z1 + t, col, off)


def draw_arcade(rot):
    W, H, OX, OY = 208, 196, 104, 128
    s = Scene(W, H, OX, OY, rot)
    HP, HW, Z0, Z1 = 46, 45, 5, 58
    wall_l, wall_r = rgb('#232B52'), rgb('#161C3B')
    cyan, mag, yel = NEON

    # entrance steps + planters with glowing orbs
    def steps():
        s.block(5, 0, 2.5, rgb('#4A4A58'), rgb('#383846'), rgb('#6A6A7A'), c=(48.5, 0), hy=12)
        s.block(3.5, 2.5, 5, rgb('#5A5A6A'), rgb('#444454'), rgb('#7A7A8C'), c=(47, 0), hy=11)

    def orb(my_, col):
        def _():
            s.block(3.2, 0, 7, rgb('#2A2A38'), rgb('#1C1C28'), rgb('#3A3A4C'), c=(52, my_))
            s.ball(52, my_, 13, 4.6, col)
        return _

    decos = [(s.depth(48, 0), steps), (s.depth(52, -26) + 1, orb(-26, cyan)), (s.depth(52, 26) + 1, orb(26, mag))]
    for d, fn in sorted(decos, key=lambda x: x[0]):
        if d < 0:
            fn()

    s.block(HP, 0, Z0, rgb('#4A4A58'), rgb('#383846'), rgb('#6A6A7A'))
    s.block(HW, Z0, Z1, wall_l, wall_r, wall_l)

    for fi in range(4):
        # neon base band and corner neon tubes
        s.fquad(fi, HW, -HW, HW, Z0, 8, rgb('#0B0B16'), 0.1)
        s.fquad(fi, HW, -HW, HW, 8, 9, cyan if fi % 2 == 0 else mag, 0.12)
        s.fquad(fi, HW, HW - 3, HW, Z0, Z1, mag if fi % 2 == 0 else cyan, 0.3)
        s.fquad(fi, HW, -HW, -HW + 3, Z0, Z1, cyan if fi % 2 == 0 else mag, 0.3)
        # pixel LED cornice
        s.fquad(fi, HW, -HW, HW, Z1 - 7, Z1, rgb('#0B0B16'), 0.15)
        for k in range(-HW + 3, HW - 3, 4):
            s.fquad(fi, HW, k, k + 2.6, Z1 - 5.6, Z1 - 1.6, NEON[((k + HW) // 4) % 3], 0.2)

    # ---- face 0: entrance ----
    f = 0
    s.fquad(f, HW, -32, 32, Z1 - 22, Z1 - 8.6, rgb('#0B0B16'), 0.5, outline=True)
    neon_outline(s, f, HW, -31, 31, Z1 - 21, Z1 - 10, mag, 0.55, 0.9)
    s.ftext(f, HW, 'ARCADE', 0, Z1 - 20.2, 1.75, 1.5, [cyan, mag, yel, cyan, mag, yel], 0.7)
    # glowing double door
    s.fquad(f, HW, -10.5, 10.5, Z0, 30, rgb('#0B0B16'), 0.45)
    neon_outline(s, f, HW, -9.2, 9.2, Z0, 28.2, cyan, 0.55, 1.0)
    s.fquad(f, HW, -8.2, -0.5, Z0 + 0.5, 28.2, rgb('#7A2DB8'), 0.6)
    s.fquad(f, HW, 0.5, 8.2, Z0 + 0.5, 28.2, rgb('#2F6FE0'), 0.6)
    s.fquad(f, HW, -0.5, 0.5, Z0, 28.2, rgb('#FFFFFF'), 0.65)
    s.fpoly(f, HW, [(-7, 26), (-4.2, 26), (-7.2, 14), (-7.6, 14)], rgb('#C8A8F0'), 0.7)
    s.fpoly(f, HW, [(1.6, 26), (4.4, 26), (1.4, 14), (1.0, 14)], rgb('#9AC8FF'), 0.7)
    game_window(s, f, HW, -38, -17, 13, 31, seed=0)
    game_window(s, f, HW, 17, 38, 13, 31, seed=2)

    # ---- face 1: VR sign + windows ----
    f = 1
    game_window(s, f, HW, -36, -18, 13, 31, seed=1)
    game_window(s, f, HW, -9, 9, 13, 31, seed=3)
    game_window(s, f, HW, 18, 36, 13, 31, seed=4)
    s.fquad(f, HW, -14, 14, Z1 - 22, Z1 - 8.6, rgb('#0B0B16'), 0.5, outline=True)
    neon_outline(s, f, HW, -13, 13, Z1 - 21, Z1 - 10, cyan, 0.55, 0.9)
    s.ftext(f, HW, 'VR', 0, Z1 - 20.2, 3.2, 1.5, [mag, cyan], 0.7)

    # ---- faces 2 and 3: side exit + windows ----
    f = 2
    game_window(s, f, HW, -36, -18, 13, 31, seed=5)
    game_window(s, f, HW, 18, 36, 13, 31, seed=6)
    s.fquad(f, HW, -8, 8, Z0, 32, rgb('#0B0B16'), 0.3)
    s.fquad(f, HW, -6.8, 6.8, Z0, 31, rgb('#2FA84F'), 0.4)
    s.fquad(f, HW, -0.5, 0.5, Z0, 31, rgb('#FFFFFF'), 0.5)
    f = 3
    game_window(s, f, HW, -36, -18, 13, 31, seed=7)
    game_window(s, f, HW, -9, 9, 13, 31, seed=8)
    game_window(s, f, HW, 18, 36, 13, 31, seed=9)

    # ---- roof ----
    s.block(50, Z1, Z1 + 3, rgb('#0B0B16'), rgb('#07070F'), rgb('#161626'))
    for fi in range(4):
        s.fquad(fi, 50, -50, 50, Z1 + 1.2, Z1 + 2.2, cyan if fi % 2 == 0 else mag, 0.1)
    s.block(46, Z1 + 3, Z1 + 5, rgb('#3B4468'), rgb('#2A3252'), rgb('#56628C'))
    RZ = Z1 + 5
    s.items = []

    def headset():
        # giant VR headset: visor body with lens eyes, strap on top
        s.block(10, RZ, RZ + 15, rgb('#F2F5F8'), rgb('#C4CCD6'), rgb('#FFFFFF'), c=(2, 0), hy=21)
        s.block(10.4, RZ + 3.6, RZ + 11.4, rgb('#16161E'), rgb('#0B0B12'), rgb('#2A2A36'), c=(2, 0), hy=21.4)
        if s.vis(0) is not None:
            s.fcircle(0, 10.4, -10, RZ + 7.5, 5.6, rgb('#2DE6F2'), 0.3, c=(2, 0), n=16)
            s.fcircle(0, 10.4, 10, RZ + 7.5, 5.6, rgb('#FF3DB8'), 0.3, c=(2, 0), n=16)
            s.fcircle(0, 10.4, -10, RZ + 7.5, 2.6, rgb('#16161E'), 0.4, c=(2, 0), n=10)
            s.fcircle(0, 10.4, 10, RZ + 7.5, 2.6, rgb('#16161E'), 0.4, c=(2, 0), n=10)
        # head strap loop behind the visor
        s.block(4, RZ + 15, RZ + 17.5, rgb('#16161E'), rgb('#0B0B12'), rgb('#2A2A36'), c=(-2, 0), hy=17)

    def gamepad():
        s.block(5, RZ, RZ + 3, rgb('#E8383D'), rgb('#B82B30'), rgb('#FF6A6E'), c=(0, 0), hy=9)
        s.block(5.6, RZ + 0.6, RZ + 3.2, rgb('#E8383D'), rgb('#B82B30'), rgb('#FF6A6E'), c=(0, -7.5), hy=3.2)
        s.block(5.6, RZ + 0.6, RZ + 3.2, rgb('#E8383D'), rgb('#B82B30'), rgb('#FF6A6E'), c=(0, 7.5), hy=3.2)
        for dx, dy, col in ((2.2, 4.8, '#FFD23A'), (-1.6, 6.4, '#3DB5E8'), (2.2, 8, '#4CC95A'), (-1.6, 3.6, '#FFFFFF')):
            p = s.P(dx, dy, RZ + 3.4)
            s.d.ellipse([p[0] - 1.1, p[1] - 0.7, p[0] + 1.1, p[1] + 0.7], fill=rgb(col))
        d = s.P(0, -7.5, RZ + 3.4)
        s.d.rectangle([d[0] - 2, d[1] - 0.6, d[0] + 2, d[1] + 0.6], fill=rgb('#2A2A36'))
        s.d.rectangle([d[0] - 0.6, d[1] - 1.4, d[0] + 0.6, d[1] + 1.4], fill=rgb('#2A2A36'))

    def mast():
        s.block(1, RZ, RZ + 30, rgb('#B8C0C8'), rgb('#8F98A1'), rgb('#DDE3E8'), c=(-22, 22), outline=False)
        fx, fy = s.P(-22, 22, RZ + 30)
        s.d.polygon([(fx, fy - 1), (fx + 13, fy + 3), (fx, fy + 7)], fill=rgb('#FF3DB8'), outline=OUTLINE)
        s.d.polygon([(fx + 3, fy + 1), (fx + 9, fy + 3), (fx + 3, fy + 5)], fill=rgb('#2DE6F2'))

    s.add(2, 0, headset, bias=0)
    s.add(-26, -22, gamepad, bias=0)
    s.add(-22, 22, mast, bias=-1)
    s.flush()

    for d, fn in sorted(decos, key=lambda x: x[0]):
        if d >= 0:
            fn()
    return s.finish(), 104, 128


# ----------------------------------------------------------------------
# object definitions
# ----------------------------------------------------------------------
CARS_FLAT = {"spacing": 139456, "spriteWidth": 1, "spriteHeightNegative": 1, "spriteHeightPositive": 1,
             "carVisual": 1, "drawOrder": 6, "frames": {"flat": True}, "recalculateSpriteBounds": True}
STALL_COLOURS = [[["black", "black", "black"]]]


def stall_props(rtype, sells, clearance=64, cars=False):
    p = {"type": rtype, "category": "stall", "clearance": clearance}
    if sells:
        p["sells"] = sells
    p["disablePainting"] = True
    p["carsPerFlatRide"] = 1
    p["carColours"] = STALL_COLOURS
    if cars:
        p["cars"] = CARS_FLAT
    return p


OBJECTS = [
    dict(id='rhys.ride.bubble_tea', draw=draw_bubble_tea, scale=1.4,
         props=stall_props('drink_stall', ['iced_tea', 'soybean_milk']),
         name=('Bubble Tea Stall', 'Bubble Tea Stall'),
         desc=('Pastel pop-up serving iced milk tea with tapioca pearls and oat-style soy milk teas',
               'Pastel pop-up serving iced milk tea with tapioca pearls and oat-style soy milk teas')),
    dict(id='rhys.ride.flat_white_van', draw=draw_coffee_van, scale=1.4,
         props=stall_props('drink_stall', ['coffee', 'doughnut']),
         name=('Flat White Coffee Van', 'Flat White Coffee Van'),
         desc=('Specialty coffee cart with a proper espresso machine, plus fresh doughnuts to dunk',
               'Specialty coffee cart with a proper espresso machine, plus fresh doughnuts to dunk')),
    dict(id='rhys.ride.plant_grill', draw=draw_plant_grill, scale=1.4,
         props=stall_props('food_stall', ['burger', 'sub_sandwich']),
         name=('Plant-Based Grill', 'Plant-Based Grill'),
         desc=('Living-roof grill serving plant-based burgers and loaded subs',
               'Living-roof grill serving plant-based burgers and loaded subs')),
    dict(id='rhys.ride.selfie_booth', draw=draw_selfie_booth, scale=1.4,
         props=stall_props('shop', ['sunglasses', 'hat']),
         name=('Selfie Booth & Style Stall', 'Selfie Booth & Style Stall'),
         desc=('Ring-lit photo booth that sells shades and hats. Makes nearby rides more shareable',
               'Ring-lit photo booth that sells shades and hats. Makes nearby rides more shareable')),
    dict(id='rhys.ride.app_point', draw=draw_app_point, scale=1.4,
         props=stall_props('information_kiosk', ['map', 'umbrella'], clearance=64, cars=True),
         name=('Park App Point', 'Park App Point'),
         desc=('Touchscreen map and phone charging station. Guests nearby recharge and cheer up',
               'Touchscreen map and phone charging station. Guests nearby recharge and cheer up')),
    dict(id='rhys.ride.cash_point', draw=draw_cash_point, scale=1.4,
         props=stall_props('cash_machine', None, clearance=64, cars=True),
         name=('Tap & Go Cash Point', 'Tap & Go Cash Point'),
         desc=('Contactless cash point that tops up guests who are running low',
               'Contactless cash point that tops up guests who are running low')),
]

ARCADE = dict(
    id='rhys.ride.esports_arcade', draw=draw_arcade, scale=None,
    name=('VR & Esports Arcade', 'VR & Esports Arcade'),
    desc=('Neon indoor arcade with VR rigs and a tournament floor. Great for guests who want a break from the rides',
          'Neon indoor arcade with VR rigs and a tournament floor. Great for guests who want a break from the rides'))


def write_object(root, spec, props, sprite_count=4):
    folder = os.path.join(root, 'custom', 'ride', spec['id'])
    os.makedirs(folder, exist_ok=True)
    sprites = [spec['draw'](k) for k in range(4)]
    prev = make_preview(sprites[0][0], scale=spec['scale']) if spec['scale'] else make_preview(sprites[0][0])
    entries = write_object_images(folder, prev, sprites)
    obj = {
        "id": spec['id'],
        "authors": ["Rhys Lewis"],
        "version": "1.0",
        "sourceGame": "custom",
        "objectType": "ride",
        "properties": props,
        "images": entries,
        "strings": {
            "name": {"en-GB": spec['name'][0], "en-US": spec['name'][1]},
            "description": {"en-GB": spec['desc'][0], "en-US": spec['desc'][1]},
        },
    }
    with open(os.path.join(folder, 'object.json'), 'w') as fh:
        json.dump(obj, fh, indent=4, ensure_ascii=False)
        fh.write('\n')
    return folder


def arcade_props(root):
    """Same 3x3 crooked_house base as the play centre, with its own colours/seats."""
    with open(os.path.join(root, 'custom', 'ride', 'rhys.ride.play_centre', 'object.json')) as fh:
        base = json.load(fh)
    props = base['properties']
    props['carColours'] = [[["black", "white", "black"]]]
    props['cars']['numSeats'] = 16
    return props


def main():
    root = sys.argv[1]
    only = set(sys.argv[2:])
    for spec in OBJECTS:
        if only and spec['id'] not in only:
            continue
        write_object(root, spec, spec['props'])
    if not only or ARCADE['id'] in only:
        write_object(root, ARCADE, arcade_props(root))
    print('ok')


if __name__ == '__main__':
    main()
