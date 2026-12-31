"""cinema_rooftop_city: Sunlit Tokyo-inspired urban rooftop & surrounding multi-story city skyline
(inspired by @Ferds_world V3 00:08 & 00:26).
"""
import math

import sets_school as K
from sets import Batch, mat, emit_mat, plane


def build(rng, lk):
    # Concrete rooftop deck with parapet walls & HVAC vents
    roof_m = mat("crc_roof", "#8b909a", 0.78)
    parapet_m = mat("crc_par", "#a3a8b2", 0.70)
    trim_m = mat("crc_trim", "#646973", 0.65)
    ac_m = mat("crc_ac", "#d5dae2", 0.55)
    glass_m = mat("crc_glass", "#334155", 0.14)
    sky_win = mat("crc_win_ref", "#93c5fd", 0.18)
    awn_g = mat("crc_awn_g", "#0f766e", 0.72)
    awn_w = mat("crc_awn_w", "#f1f5f9", 0.72)

    B = Batch("crc_main")
    # Rooftop slab (elevated above city canyon!)
    B.box((0, 0, -14.0), (46.0, 34.0, 28.0), mat("crc_bldg", "#c79a82", 0.76))
    B.box((0, 0, -0.15), (46.4, 34.4, 0.32), roof_m)
    # Concrete tile seams
    for x in range(-20, 21, 5):
        B.box((x, 0, 0.02), (0.1, 34.0, 0.02), trim_m)
    for y in range(-15, 16, 5):
        B.box((0, y, 0.02), (46.0, 0.1, 0.02), trim_m)
    # Low rooftop parapet along back & sides
    B.box((0, -16.8, 1.3), (46.4, 0.9, 2.6), parapet_m)
    B.box((-22.8, 0, 1.3), (0.9, 34.4, 2.6), parapet_m)
    B.box((22.8, 0, 1.3), (0.9, 34.4, 2.6), parapet_m)
    # Rooftop utility shed & AC units on edges
    B.box((-17.5, -10.0, 3.8), (6.5, 8.0, 7.6), ac_m)
    B.box((17.5, -12.0, 1.6), (4.2, 3.2, 3.2), ac_m)

    # Surrounding dense multi-story Tokyo office/hotel buildings across the street canyon
    facades = [mat("crc_fac%d" % i, c, 0.74) for i, c in enumerate(("#d6b59c", "#e2a996", "#c4cad4", "#d8c7a3", "#b8c7d4"))]
    sign_cols = [emit_mat("crc_sg%d" % i, c, 1.6) for i, c in enumerate(("#15803d", "#dc2626", "#1d4ed8", "#d97706"))]

    skyline = [
        (-58, -56, 26, 22, 68),
        (-28, -52, 24, 20, 56),
        (2,   -55, 28, 22, 74),
        (34,  -52, 24, 20, 62),
        (64,  -58, 28, 22, 82),
        (-66, -10, 24, 26, 54),
        (66,  -12, 24, 26, 58),
        (-40, -96, 32, 26, 98),
        (16,  -102, 36, 28, 112),
        (62,  -95, 30, 24, 88),
    ]
    for idx, (bx, by, bw, bd, bh) in enumerate(skyline):
        fm = facades[idx % len(facades)]
        B.box((bx, by, bh / 2 - 42), (bw, bd, bh), fm)
        # Rows of recessed office windows & striped awnings facing the rooftop
        if by > -75:
            floors = int(bh / 6.5)
            cols = max(3, int(bw / 4.2))
            for fl in range(floors):
                wz = -36 + fl * 6.5
                if wz < -18:
                    continue
                for c in range(cols):
                    wx = bx - bw * 0.40 + c * (bw * 0.80 / max(1, cols - 1))
                    B.box((wx, by + bd * 0.505, wz), (2.7, 0.14, 3.6), glass_m if (fl + c) % 3 else sky_win)
                # Green/white striped balcony awning on hero building across the street!
                if idx == 2 and fl % 2 == 0:
                    for s in range(10):
                        ax = bx - bw * 0.45 + s * (bw * 0.9 / 10)
                        B.box((ax, by + bd * 0.54, wz + 2.1), (bw * 0.085, 1.0, 0.45), awn_g if s % 2 else awn_w)
            # Rooftop billboard sign
            B.box((bx, by + bd * 0.35, bh - 38.5), (bw * 0.55, 0.6, 5.8), sign_cols[idx % len(sign_cols)])

    # Far street floor far below
    B.box((0, -50, -42.5), (360, 320, 1.0), mat("crc_ground", "#475569", 0.85))
    B.build()
