"""cinema_bedroom: Warm wood-paneled gamer bedroom inspired by @Ferds_world V1 (00:00-01:55).

Features vertical wood paneling, cutaway walls, gaming desk with dual monitors & RGB mechanical
keyboard, warm tungsten desk lamp vs moody blue monitor light, poster wall, skateboard, and bed.
Use with look="cinema_thriller" (night blue screen glow) or look="cinema_day" (warm afternoon).
"""
import math

import bpy
import cinema_fx as CFX
import sets_school as K
from sets import Batch, mat, emit_mat, cutaway

X, Y0, Y1, H = 14.0, -13.0, 12.0, 11.5


def build(rng, lk):
    night = bool(lk.get("night")) or lk.get("name") in ("cinema_thriller", "cinema_night", "night")

    # Warm hardwood floorboards
    F = Batch("cb_floor")
    boards = [mat("cb_fl%d" % i, c, 0.36) for i, c in enumerate(("#6e4427", "#633c22", "#784c2c", "#5c371e"))]
    y = -40.0
    while y < 40.0:
        x = -40.0 + rng.uniform(0, 5)
        while x < 40.0:
            w = rng.uniform(6, 11)
            F.box((x + w / 2, y + 0.75, -0.08), (w - 0.04, 1.46, 0.16), rng.choice(boards))
            x += w
        y += 1.5
    F.box((0, 0, -0.22), (96, 96, 0.18), mat("cb_gap", "#2d1a0e", 0.85))
    F.build()

    # Vertical wood wainscoting + matte upper plaster walls
    w1, w2 = mat("cb_pan1", "#6b4226", 0.48), mat("cb_pan2", "#5c381f", 0.52)
    trim = mat("cb_trim", "#3d2414", 0.42)
    plaster = mat("cb_wall", "#343b4a" if night else "#cfc4b2", 0.85)
    dark = mat("cb_dark", "#141720", 0.35)
    metal = mat("cb_metal", "#94a3b8", 0.25)

    def wall(name, center, along, length, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        k = int(length * 1.4)
        for i in range(k):
            o = -length / 2 + (i + 0.5) * length / k
            px = cx + (o if along == "x" else 0)
            py = cy + (o if along == "y" else 0)
            sx, sy = (length / k * 0.96, 0.5) if along == "x" else (0.5, length / k * 0.96)
            B.box((px, py, 2.7), (sx, sy, 5.4), w1 if i % 2 else w2)
        B.box((cx, cy, 8.4), (length, 0.48, H - 5.4) if along == "x" else (0.48, length, H - 5.4), plaster)
        for z, th in ((5.45, 0.35), (0.3, 0.6), (H - 0.25, 0.45)):
            B.box((cx, cy, z), (length, 0.72, th) if along == "x" else (0.72, length, th), trim)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        y = Y0 + 0.32
        # Framed dark poster ("LAST SQUAD" vibe)
        B.box((-1.5, y + 0.12, 7.8), (5.8, 0.18, 3.6), dark)
        B.box((-1.5, y + 0.22, 7.8), (5.2, 0.06, 3.0), mat("cb_poster", "#1e293b", 0.6))
        B.box((-1.5, y + 0.26, 8.4), (3.8, 0.05, 0.55), emit_mat("cb_p_gold", "#f59e0b", 0.85))
        B.box((-1.5, y + 0.26, 7.2), (4.2, 0.05, 0.25), emit_mat("cb_p_sub", "#fbbf24", 0.55))
        # Window on right showing night moonlit sky or bright day sky
        B.box((7.5, y + 0.12, 6.9), (5.2, 0.45, 4.6), trim)
        B.box((7.5, y + 0.32, 6.9), (4.5, 0.06, 3.9),
              emit_mat("cb_win", "#10203a" if night else "#93c5fd", 1.1 if night else 1.4))
        B.box((7.5, y + 0.42, 6.9), (0.18, 0.14, 3.9), trim)
        B.box((7.5, y + 0.42, 6.9), (4.5, 0.14, 0.18), trim)

    def left_side(B):
        x = -X + 0.32
        # Door with yellow "KEEP OUT" warning plaque
        B.box((x + 0.15, 2.5, 4.2), (0.32, 4.2, 8.4), mat("cb_door", "#7c4d2e", 0.45))
        B.box((x + 0.35, 1.0, 4.0), (0.28, 0.28, 0.28), mat("cb_brass", "#eab308", 0.25))
        B.box((x + 0.35, 2.5, 5.6), (0.08, 1.8, 1.2), mat("cb_sign", "#facc15", 0.55))

    def right_side(B):
        x = X - 0.32
        # Leaning skateboard + wall shelves
        B.box((x - 0.4, -2.0, 2.2), (0.18, 1.1, 3.6), mat("cb_skate", "#ef4444", 0.42))
        B.box((x - 0.55, 3.5, 6.4), (1.1, 4.4, 0.24), trim)
        for i, col in enumerate(("#38bdf8", "#f43f5e", "#facc15")):
            B.box((x - 0.55, 2.2 + i * 1.2, 7.1), (0.65, 0.75, 1.1), mat("cb_book%d" % i, col, 0.6))

    wall("cb_back", (0, Y0 - 0.25), "x", 2 * X, (0, Y0, 0), (0, 1, 0), back)
    wall("cb_front", (0, Y1 + 0.25), "x", 2 * X, (0, Y1, 0), (0, -1, 0))
    wall("cb_left", (-X - 0.25, (Y0 + Y1) / 2), "y", Y1 - Y0, (-X, 0, 0), (1, 0, 0), left_side)
    wall("cb_right", (X + 0.25, (Y0 + Y1) / 2), "y", Y1 - Y0, (X, 0, 0), (-1, 0, 0), right_side)

    # Gaming desk along back wall with RGB keyboard, PC tower, and warm lamp
    D = Batch("cb_desk")
    dy = -8.6
    D.box((-1.5, dy, 2.9), (9.8, 3.4, 0.28), mat("cb_dtop", "#4a2e1b", 0.35))
    for lx in (-6.0, 3.0):
        D.box((lx, dy, 1.4), (0.36, 3.0, 2.8), dark)
    # PC tower w/ RGB glow strip
    D.box((2.1, dy - 0.3, 4.15), (1.2, 2.3, 2.2), dark)
    D.box((2.1, dy + 0.87, 4.15), (0.12, 0.05, 1.8), emit_mat("cb_rgb", "#38bdf8", 3.5))
    # Mechanical keyboard with glowing RGB underglow
    D.box((-1.6, dy + 0.8, 3.12), (2.8, 1.0, 0.14), dark)
    D.box((-1.6, dy + 0.8, 3.06), (2.9, 1.08, 0.05), emit_mat("cb_kb_rgb", "#60a5fa", 2.4))
    # Warm articulated desk lamp on left edge
    D.cone((-5.4, dy - 0.4, 3.05), 0.55, 0.45, 0.18, dark, sides=16)
    D.box((-5.4, dy - 0.4, 4.3), (0.14, 0.14, 2.4), metal)
    D.cone((-4.8, dy - 0.2, 5.1), 0.65, 0.22, 0.65, dark, sides=16)
    D.box((-4.8, dy - 0.2, 5.05), (0.45, 0.45, 0.12), emit_mat("cb_bulb", "#ffd27d", 6.0))
    # Floor rug
    D.box((0.0, 0.5, 0.03), (11.5, 8.2, 0.06), mat("cb_rug", "#263348", 0.92))
    D.build()

    # Built-in secondary squad-chat side monitor (primary monitor can also be placed via plan.json diegetic_screen!)
    CFX.make_diegetic_screen(dict(
        name="squad_chat_monitor", screen_kind="chat", pos=(-4.6, dy - 0.7, 4.65),
        screen_size=[1.7, 2.5], yaw=22.0, title="#squad-chat", accent="#38bdf8",
        emit=1.8 if night else 1.2, glow_energy=18.0 if night else 4.0,
    ))

    # Ceiling (cutaway)
    C = Batch("cb_ceiling")
    C.box((0, 0, H + 0.2), (2 * X + 50, Y1 - Y0 + 50, 0.4), mat("cb_ceil", "#242936" if night else "#e6dfd3", 0.9))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))

    # Cinema lighting: warm tungsten lamp key + cool blue monitor/window fill + clear face key + subtle wood wall wash
    if night:
        K.area_light((-4.4, dy + 0.5, 5.6), (3.0, 3.0), 520.0, "#ffbe6b", shadow=True)
        K.area_light((0.5, 2.5, 5.8), (8.5, 5.5), 340.0, "#8ac2ff", shadow=False, rot=(math.radians(-68), 0, 0))
        K.area_light((0.0, dy + 2.5, 4.8), (5.5, 3.0), 240.0, "#5ba4ff", shadow=False, rot=(math.radians(78), 0, 0))
        K.area_light((0.0, -4.5, 6.2), (14.0, 6.0), 1100.0, "#6e88b8", shadow=False, rot=(math.radians(85), 0, 0))
        K.area_light((0.0, 1.5, H - 0.8), (16.0, 12.0), 420.0, "#7492c9", shadow=False)
    else:
        K.area_light((7.2, Y0 + 2.0, 7.0), (5.0, 4.2), 540.0, "#fff2dc", shadow=True, rot=(math.radians(82), 0, 0))
        K.area_light((-4.4, dy + 0.5, 5.2), (2.4, 2.4), 220.0, "#ffc878", shadow=False)
        K.area_light((0.0, 4.0, H - 0.8), (14.0, 9.0), 320.0, "#e6eeff", shadow=False)
