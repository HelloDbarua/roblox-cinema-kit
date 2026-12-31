"""cinema_street_night: Foggy suburban cul-de-sac with wet reflective asphalt, glowing house windows,
volumetric streetlamps, and encircling parked cars with headlights (inspired by @Ferds_world V1 00:05 & 04:52).
"""
import math

import bpy
import cinema_fx as CFX
from sets import Batch, mat, emit_mat, plane


def _car(B, cx, cy, yaw, body_m, dark, glass, hl_m, tl_m):
    """Low-poly cinema suburban sedan with blazing headlights & red taillights."""
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)

    def loc(lx, ly, lz):
        return (cx + lx * c - ly * s, cy + lx * s + ly * c, lz)

    B.box(loc(0, 0, 1.35), (4.8, 10.2, 1.85), body_m, yaw)
    B.box(loc(0, -0.4, 2.85), (4.2, 5.2, 1.45), body_m, yaw)
    B.box(loc(0, 2.15, 2.75), (3.8, 0.25, 1.15), glass, yaw)
    B.box(loc(0, -2.95, 2.75), (3.8, 0.25, 1.15), glass, yaw)
    for sx in (-2.2, 2.2):
        for sy in (-3.2, 3.2):
            B.box(loc(sx, sy, 0.8), (0.65, 1.55, 1.55), dark, yaw)
    # Glowing headlights (+Y front) & taillights (-Y rear)
    for sx in (-1.6, 1.6):
        B.box(loc(sx, 5.15, 1.45), (0.95, 0.14, 0.52), hl_m, yaw)
        B.box(loc(sx, -5.15, 1.45), (1.0, 0.14, 0.45), tl_m, yaw)


def build(rng, lk):
    # Wet mirror-reflective asphalt + Blender planar reflection probe!
    wet = CFX.wet_asphalt_mat("csn_wet_asphalt", base="#121620", puddle_rough=0.035, dry_rough=0.38)
    plane("csn_road", -220, -220, 220, 220, 0.0, wet)
    CFX.add_reflection_plane("csn_road_probe", loc=(0, 0, 0.04), size=(160, 160))

    curb = mat("csn_curb", "#3a404d", 0.72)
    lawn = mat("csn_lawn", "#16241d", 0.90)
    siding = [mat("csn_sid%d" % i, c, 0.72) for i, c in enumerate(("#2c3444", "#363847", "#3f3838", "#2b393c"))]
    roof = mat("csn_roof", "#161922", 0.80)
    trim = mat("csn_trim", "#8e96a6", 0.62)
    dark = mat("csn_dark", "#101218", 0.45)
    glass = mat("csn_glass", "#1c2638", 0.15)
    win_warm = emit_mat("csn_win_warm", "#ffbe63", 4.2)
    win_dim = emit_mat("csn_win_dim", "#2a3b58", 0.7)
    hl_m = emit_mat("csn_headlight", "#eef6ff", 14.0)
    tl_m = emit_mat("csn_taillight", "#ff2233", 8.5)
    lamp_m = emit_mat("csn_lamp", "#ffe2a8", 12.0)

    # Raised sidewalks & lawns framing the wide street
    B = Batch("csn_env")
    for sy in (-1, 1):
        B.box((0, sy * 44, 0.25), (260, 48, 0.5), lawn)
        B.box((0, sy * 20.5, 0.22), (260, 5.2, 0.44), curb)
    # Yellow dashed center road stripes
    for x in range(-120, 121, 12):
        B.box((x, 0, 0.02), (5.5, 0.35, 0.03), mat("csn_stripe", "#ca8a04", 0.45))

    # Multi-story suburban houses lining both sides with warm glowing upstairs windows
    for idx, hx in enumerate((-54, -24, 6, 36, 66)):
        for sy in (-1, 1):
            hy = sy * 35.0
            sm = siding[(idx + (1 if sy > 0 else 0)) % len(siding)]
            B.box((hx, hy, 9.5), (22.0, 16.0, 19.0), sm)
            B.box((hx, hy, 19.8), (23.6, 17.6, 2.2), roof)
            # Porch roof + warm front door glow
            py = hy - sy * 9.5
            B.box((hx, py, 6.4), (9.0, 3.6, 0.6), roof)
            B.box((hx - 4.0, py - sy * 1.4, 3.2), (0.45, 0.45, 6.4), trim)
            B.box((hx + 4.0, py - sy * 1.4, 3.2), (0.45, 0.45, 6.4), trim)
            # Glowing upstairs windows (selective warm lights like V1 00:05)
            wy = hy - sy * 8.15
            for wx, wz, lit in ((-6.0, 13.5, (idx % 2 == 0)), (6.0, 13.5, (idx == 2 and sy == -1)), (-6.0, 5.5, False), (6.0, 5.5, (idx == 1))):
                B.box((hx + wx, wy, wz), (4.0, 0.28, 4.2), trim)
                B.box((hx + wx, wy - sy * 0.1, wz), (3.4, 0.12, 3.6), win_warm if lit else win_dim)
            # Garage + dark trees
            B.box((hx + 14.5, hy + sy * 1.5, 5.0), (8.0, 12.0, 10.0), sm)
            B.box((hx + 14.5, hy - sy * 4.6, 4.0), (6.4, 0.2, 7.2), trim)
            B.cone((hx - 14.5, hy - sy * 6.0, 4.0), 3.6, 0.2, 12.0, mat("csn_tree", "#0f1c18", 0.9), sides=7)

    # Streetlamps along both sidewalks
    lamp_locs = []
    for lx in (-48, -16, 16, 48):
        for sy in (-1, 1):
            ly = sy * 18.2
            B.box((lx, ly, 7.5), (0.45, 0.45, 15.0), dark)
            B.box((lx, ly - sy * 1.4, 14.9), (0.4, 3.0, 0.35), dark)
            B.box((lx, ly - sy * 2.5, 14.6), (0.9, 1.3, 0.32), lamp_m)
            lamp_locs.append((lx, ly - sy * 2.5, 14.2))

    # Parked cars angled around the cul-de-sac pointing headlights inward!
    car_cols = [mat("csn_car%d" % i, c, 0.22) for i, c in enumerate(("#1a1f2c", "#2d2525", "#24302c", "#3a3c42", "#1e293b"))]
    car_ring = [(-22, -16, -32), (0, -19, 0), (22, -16, 32), (-26, 12, -135), (26, 12, 135)]
    for i, (cx, cy, yaw) in enumerate(car_ring):
        _car(B, cx, cy, yaw, car_cols[i % len(car_cols)], dark, glass, hl_m, tl_m)
        # Real spot headlight beam shining toward origin!
        ld = bpy.data.lights.new("hl_spot_%d" % i, type="SPOT")
        ld.energy = 6500.0
        ld.color = (0.92, 0.96, 1.0)
        ld.spot_size = math.radians(46)
        ld.spot_blend = 0.55
        ld.shadow_soft_size = 0.6
        lo = bpy.data.objects.new("hl_spot_%d" % i, ld)
        bpy.context.scene.collection.objects.link(lo)
        rad = math.radians(yaw)
        fx, fy = -math.sin(rad), math.cos(rad)
        lo.location = (cx + fx * 5.2, cy + fy * 5.2, 1.6)
        d = (bpy.mathutils.Vector((0, 0, 1.4)) if hasattr(bpy, "mathutils") else None)
        from mathutils import Vector
        lo.rotation_mode = "QUATERNION"
        lo.rotation_quaternion = (Vector((0, 0, 1.4)) - Vector(lo.location)).to_track_quat("-Z", "Y")

    B.build()

    # Warm amber streetlamp pools onto the wet asphalt
    for i, (lx, ly, lz) in enumerate(lamp_locs[:6]):
        ld = bpy.data.lights.new("sl_%d" % i, type="SPOT")
        ld.energy = 3200.0
        ld.color = (1.0, 0.80, 0.52)
        ld.spot_size = math.radians(72)
        ld.spot_blend = 0.65
        ld.shadow_soft_size = 1.2
        lo = bpy.data.objects.new("sl_%d" % i, ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = (lx, ly, lz)
        lo.rotation_euler = (0, 0, 0)
