"""Cinema VFX, shaders, diegetic 3D screens, ambient particles, volumetric blasts, laser grids,
cyan tactical blueprints, planar reflection probes, fur props, and instanced R6 crowds.

Built for roblox-cinema-kit to achieve the @Ferds_world Blender production look (V1, V2, V3)
natively inside Blender 4.2+ / 5.x (EEVEE Next raytracing & Cycles GPU).
"""
import math
import os
import random
import tempfile

import bpy
from mathutils import Euler, Vector


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _hex(h, a=1.0):
    if not isinstance(h, str):
        return tuple(h) if len(h) == 4 else (h[0], h[1], h[2], a)
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


def _principled(name, color="#cccccc", rough=0.5, metal=0.0, spec=0.5, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = _hex(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if emit and emit_str > 0:
        b.inputs["Emission Color"].default_value = _hex(emit)
        b.inputs["Emission Strength"].default_value = emit_str
    return m


def _emit_mat(name, color, strength=3.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _hex(color)
    em.inputs["Strength"].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    m["no_haze"] = True
    return m


def _box_mesh(name, size):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    return me


def _key_life(ob, f0, f1):
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=max(0, f0 - 1))
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=f0)
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=f1 + 1)


# ------------------------------------------------------------------ 1. Planar Reflection & Wet Asphalt

def add_reflection_plane(name="wet_reflection_probe", loc=(0, 0, 0.05), size=(140.0, 140.0)):
    """Blender 5 EEVEE Next planar reflection probe for crisp mirror-wet roads, marble lobbies & monitors."""
    try:
        lp = bpy.data.lightprobes.new(name, type="PLANE")
        lp.influence_distance = 12.0
        lp.falloff = 0.2
        ob = _link(bpy.data.objects.new(name, lp))
        ob.location = loc
        ob.scale = (size[0] * 0.5, size[1] * 0.5, 1.0)
        return ob
    except Exception:
        return None


def wet_asphalt_mat(name="wet_asphalt", base="#151822", puddle_rough=0.04, dry_rough=0.42):
    """Puddle-spotted wet reflective road shader (Ferds V1 04:52 rainy highway look)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = _hex(base)
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.08
    nz.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = (puddle_rough, puddle_rough, puddle_rough, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (dry_rough, dry_rough, dry_rough, 1.0)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])

    # Fine asphalt micro-grain bump (damped inside smooth puddles)
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 8.5
    grain.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], grain.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    bp.inputs["Distance"].default_value = 0.015
    nt.links.new(grain.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def voronoi_caustics_mat(name="underwater_caustics", base="#0e4852", caustic="#7cf2f0"):
    """Procedural Voronoi underwater caustics shader (Ferds V2 09:40 river dive)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.55
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = _hex(caustic)
    ramp.color_ramp.elements[1].position = 0.14
    ramp.color_ramp.elements[1].color = _hex(base)
    nt.links.new(vor.outputs["Distance"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = _hex(caustic)
    bsdf.inputs["Emission Strength"].default_value = 0.22
    return m


# ------------------------------------------------------------------ 2. Diegetic 3D Screens (Monitors, Phones, Jumbotrons)

def _render_screen_png(spec, out_path):
    """Render crisp 2D diegetic UI via host Python (Pillow) so Blender's Python needs zero extra packages."""
    import json
    import shutil
    import subprocess
    try:
        from PIL import Image  # noqa: F401
        tools_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
        import sys
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)
        import render_screen_png
        return render_screen_png.render(spec, out_path)
    except Exception:
        pass
    py = os.environ.get("HOST_PYTHON") or shutil.which("python") or shutil.which("python3")
    script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "render_screen_png.py")
    if py and os.path.isfile(script):
        fd, jpath = tempfile.mkstemp(prefix="rck_scr_", suffix=".json")
        os.close(fd)
        try:
            with open(jpath, "w", encoding="utf8") as f:
                json.dump(spec, f)
            subprocess.run([py, script, jpath, out_path], check=True)
            if os.path.isfile(out_path) and os.path.getsize(out_path) > 100:
                return out_path
        finally:
            if os.path.exists(jpath):
                os.remove(jpath)
    return None


def make_diegetic_screen(p, fps=30):
    """3D glowing monitor / TV / Jumbotron with dynamic PIL graphic and emissive face-bounce light."""
    x, y, z = p.get("pos", (0, 0, 3))
    w, h = p.get("screen_size", [5.2, 3.0])
    yaw = p.get("yaw", 0.0)
    emit_strength = float(p.get("emit", 2.2))

    root = _link(bpy.data.objects.new(p.get("name") or "diegetic_screen", None))
    root.location = (x, y, z)
    root.rotation_euler = (0, 0, math.radians(yaw))

    # Sleek dark bezel housing
    bez_me = _box_mesh("screen_bezel", (w + 0.28, 0.22, h + 0.28))
    bez_me.materials.append(_principled("screen_bezel_mat", "#11141c", rough=0.32, metal=0.25))
    bez = _link(bpy.data.objects.new("screen_bezel", bez_me))
    bez.parent = root

    # Emissive textured screen plane facing +Y (local)
    img_path = p.get("image")
    if not img_path or not os.path.isfile(img_path):
        fd, img_path = tempfile.mkstemp(prefix="rck_screen_", suffix=".png")
        os.close(fd)
        _render_screen_png(p, img_path)

    me = bpy.data.meshes.new("screen_face")
    hw, hh = w * 0.5, h * 0.5
    # Viewed from +Y looking toward -Y: +X is screen-left (u=0) and -X is screen-right (u=1)
    me.from_pydata([(-hw, 0.125, -hh), (hw, 0.125, -hh), (hw, 0.125, hh), (-hw, 0.125, hh)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for idx, co in enumerate(((1, 0), (0, 0), (0, 1), (1, 1))):
        uv.data[idx].uv = co
    mat = bpy.data.materials.new("screen_emit")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = emit_strength
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(img_path, check_existing=True)
    nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mat["no_haze"] = True
    me.materials.append(mat)
    face = _link(bpy.data.objects.new("screen_face", me))
    face.parent = root

    # Optional real screen bounce area light onto characters facing the monitor!
    glow = float(p.get("glow_energy", 35.0))
    if glow > 0:
        ld = bpy.data.lights.new("screen_glow", type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = w * 0.9
        ld.size_y = h * 0.9
        ld.energy = glow
        ld.color = _hex(p.get("accent", "#60a5fa"))[:3]
        lo = _link(bpy.data.objects.new("screen_glow", ld))
        lo.parent = root
        lo.location = (0, 0.35, 0)
        lo.rotation_euler = (math.radians(-90), 0, 0)
    return root


# ------------------------------------------------------------------ 3. Ambient 3D Particles (V3 anti-freeze layer)

def build_ambient_particles(e, n_frames, fps):
    """Pervasive 30fps 3D drifting particles (feathers, sakura, confetti, snow, rain, sparks, embers).
    Eliminates dead static frames while giving true depth + physical shutter motion blur."""
    style = e.get("style", "feathers")
    count = int(e.get("n", 45))
    center = Vector(e.get("pos", (0, 0, 5.5)))
    span = e.get("span", [24.0, 18.0, 11.0])
    seed = int(e.get("seed", 42))
    rng = random.Random(seed)

    palette = {
        "feathers": ("#f8fafc", (0.36, 0.14, 0.02), 1.6, 0.8),
        "sakura":   ("#fbcfe8", (0.20, 0.14, 0.02), 1.4, 1.4),
        "confetti": ("#facc15", (0.18, 0.14, 0.02), 2.2, 0.6),
        "snow":     ("#f1f5f9", (0.10, 0.10, 0.10), 2.5, 0.9),
        "rain":     ("#bae6fd", (0.025, 0.025, 1.35), 26.0, 2.2),
        "embers":   ("#fb923c", (0.08, 0.08, 0.08), -2.8, 1.5),
        "sparks":   ("#fde047", (0.06, 0.06, 0.24), -4.0, 3.0),
    }
    col, sz, fall_spd, drift_spd = palette.get(style, palette["feathers"])
    colors = ["#facc15", "#f472b6", "#38bdf8", "#4ade80"] if style == "confetti" else [e.get("color") or col]
    mats = [_emit_mat("ap_%s_%d" % (style, i), c, strength=2.6 if style in ("embers", "sparks") else 1.05)
            if style in ("embers", "sparks", "rain") else _principled("ap_%s_%d" % (style, i), c, rough=0.45)
            for i, c in enumerate(colors)]

    me = _box_mesh("ambient_p_" + style, sz)
    if style in ("feathers", "sakura", "confetti"):
        # Taper into diamond/petal silhouette
        for v in me.vertices:
            if abs(v.co.x) > sz[0] * 0.25:
                v.co.y *= 0.35

    f_start = max(1, int(round(e.get("t", 0.0) * fps)) + 1)
    f_end = min(n_frames, int(round(e.get("until", n_frames / fps) * fps)) + 1)
    step = max(1, int(round(fps / 15)))   # key every 1-2 frames (linear interp -> continuous 30fps blur!)

    for i in range(count):
        ob = _link(bpy.data.objects.new("ap_%s_%02d" % (style, i), me.copy()))
        ob.data.materials.append(mats[i % len(mats)])
        ob.visible_shadow = False
        x0 = center.x + rng.uniform(-span[0] / 2, span[0] / 2)
        y0 = center.y + rng.uniform(-span[1] / 2, span[1] / 2)
        z0 = center.z + rng.uniform(-span[2] / 2, span[2] / 2)
        ph = rng.uniform(0, 6.28)
        rx0, ry0, rz0 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        spin = rng.uniform(1.5, 4.5) * (0.0 if style == "rain" else 1.0)
        sc = rng.uniform(0.75, 1.35)
        ob.scale = (sc, sc, sc)
        if f_start > 1 or f_end < n_frames:
            _key_life(ob, f_start, f_end)
        for f in range(f_start, f_end + 1, step):
            dt = (f - f_start) / fps
            z = center.z - span[2] / 2 + ((z0 - (center.z - span[2] / 2) - fall_spd * dt) % span[2])
            sway = 0.0 if style == "rain" else 0.7 * math.sin(dt * 2.1 + ph)
            x = center.x - span[0] / 2 + ((x0 - (center.x - span[0] / 2) + drift_spd * dt + sway) % span[0])
            y = y0 + (0.0 if style == "rain" else 0.4 * math.cos(dt * 1.7 + ph))
            ob.location = (x, y, z)
            if style == "rain":
                ob.rotation_euler = (0.0, math.radians(-10), 0.0)
            else:
                ob.rotation_euler = (rx0 + dt * spin, ry0 + dt * spin * 0.7, rz0 + dt * spin * 0.4)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_euler", frame=f)


# ------------------------------------------------------------------ 4. Volumetric Fireball & Debris Blast

def build_volumetric_blast(e, n_frames, fps):
    """Billowing 3D fireball/smoke plume + real-time orange bounce point light + flying 3D debris (V1/V2/V3)."""
    f0 = int(round(e.get("t", 0.0) * fps)) + 1
    dur = max(6, int(round(e.get("dur", 1.8) * fps)))
    pos = Vector(e.get("pos", (0, -8, 1.0)))
    scale = float(e.get("scale", 1.0))
    rng = random.Random(int(e.get("seed", 19)))

    # Turbulent procedural fire & smoke shaders + 3D Clouds displacement (genuine billowing explosion clouds!)
    def _turbulent_fire_mat(name, hot=False):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = _hex("#2d241f")
        b.inputs["Roughness"].default_value = 0.96
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 2.6
        nz.inputs["Detail"].default_value = 8.0
        nz.inputs["Roughness"].default_value = 0.68
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.34 if hot else 0.48
        ramp.color_ramp.elements[0].color = _hex("#1f1a17")
        e1 = ramp.color_ramp.elements.new(0.54 if hot else 0.66)
        e1.color = _hex("#ff5a0a")
        ramp.color_ramp.elements[-1].position = 0.72 if hot else 0.85
        ramp.color_ramp.elements[-1].color = _hex("#ffe484")
        nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
        nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 9.5 if hot else 4.2
        return m

    core_m = _turbulent_fire_mat("blast_core", hot=True)
    fire_m = _turbulent_fire_mat("blast_fire", hot=False)
    smoke_m = _principled("blast_smoke", "#3f3833", rough=0.98, spec=0.04)
    debris_m = _principled("blast_debris", "#3b2c22", rough=0.82)

    disp_tex = bpy.data.textures.new("blast_clouds_tex", type="CLOUDS")
    disp_tex.noise_scale = 0.75
    disp_tex.noise_depth = 3

    # Dynamic orange flash bounce light onto nearby characters & ground
    ld = bpy.data.lights.new("blast_light", type="POINT")
    ld.color = (1.0, 0.48, 0.14)
    ld.shadow_soft_size = 2.0 * scale
    lo = _link(bpy.data.objects.new("blast_light", ld))
    lo.location = pos + Vector((0, 2.5, 2.8 * scale))
    ld.energy = 0.0
    ld.keyframe_insert("energy", frame=max(0, f0 - 1))
    ld.energy = 14000.0 * scale * scale
    ld.keyframe_insert("energy", frame=f0 + 1)
    ld.energy = 4500.0 * scale * scale
    ld.keyframe_insert("energy", frame=f0 + int(dur * 0.35))
    ld.energy = 0.0
    ld.keyframe_insert("energy", frame=f0 + dur)

    # Billowing displaced multi-lobe fire + smoke clouds
    n_puffs = int(e.get("n", 30))
    for i in range(n_puffs):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
        ob = bpy.context.object
        bpy.ops.object.shade_smooth()
        dm = ob.modifiers.new("turbulence", "DISPLACE")
        dm.texture = disp_tex
        dm.strength = 0.48
        is_fire = i < n_puffs * 0.50
        ob.data.materials.append(core_m if i < 6 else (fire_m if is_fire else smoke_m))
        ob.visible_shadow = not is_fire
        ang = rng.uniform(0, 6.28)
        rad = rng.uniform(0.4, 5.2) * scale
        h_max = rng.uniform(2.2, 10.5) * scale
        sz0 = rng.uniform(1.1, 2.6) * scale
        p0 = pos + Vector((math.cos(ang) * rad * 0.25, math.sin(ang) * rad * 0.25, 0.4))
        p1 = pos + Vector((math.cos(ang) * rad, math.sin(ang) * rad, h_max))
        _key_life(ob, f0, min(n_frames, f0 + dur))
        for step in (0, 2, int(dur * 0.35), int(dur * 0.75), dur):
            u = step / max(1, dur)
            eu = 1 - (1 - u) ** 2.2
            ob.location = p0.lerp(p1, eu)
            s = sz0 * (0.30 + 1.35 * eu) * (max(0.15, 1.0 - max(0.0, (u - 0.60) / 0.40)) if is_fire else 1.0)
            ob.scale = (s, s, s * 0.92)
            ob.rotation_euler = (u * 1.4 + i, u * 0.9, i * 0.7)
            ob.keyframe_insert("location", frame=f0 + step)
            ob.keyframe_insert("scale", frame=f0 + step)
            ob.keyframe_insert("rotation_euler", frame=f0 + step)

    # Rigid-body style tumbling debris planks
    for i in range(18):
        me = _box_mesh("debris_%d" % i, (rng.uniform(0.2, 0.9) * scale, rng.uniform(0.1, 0.25) * scale, rng.uniform(0.1, 0.3) * scale))
        me.materials.append(debris_m)
        ob = _link(bpy.data.objects.new("debris_%d" % i, me))
        ang = rng.uniform(0, 6.28)
        vx = math.cos(ang) * rng.uniform(4.0, 14.0) * scale
        vy = math.sin(ang) * rng.uniform(4.0, 14.0) * scale
        vz = rng.uniform(8.0, 18.0) * scale
        _key_life(ob, f0, min(n_frames, f0 + dur))
        for f in range(f0, min(n_frames, f0 + dur) + 1, 2):
            dt = (f - f0) / fps
            ob.location = (pos.x + vx * dt, pos.y + vy * dt, max(0.1, pos.z + vz * dt - 14.0 * dt * dt))
            ob.rotation_euler = (dt * 9.0 + i, dt * 6.5, dt * 4.2)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_euler", frame=f)


# ------------------------------------------------------------------ 5. Converging Sniper Laser Grid (V3 Hook)

def build_laser_grid(e, n_frames, fps):
    """Converging emissive red sniper laser beams + target dots (Ferds V3 00:05 opening)."""
    f0 = max(1, int(round(e.get("t", 0.0) * fps)) + 1)
    f1 = min(n_frames, int(round(e.get("until", n_frames / fps) * fps)) + 1)
    tgt = Vector(e.get("target", (0, 0, 2.8)))
    origin = Vector(e.get("from", (0, -35, 16)))
    n = int(e.get("n", 24))
    spread = float(e.get("spread", 22.0))
    rng = random.Random(int(e.get("seed", 7)))
    beam_m = _emit_mat("laser_beam", e.get("color", "#ff1a2a"), strength=10.0, alpha=0.82)
    dot_m = _emit_mat("laser_dot", "#ff4d5a", strength=16.0)

    for i in range(n):
        p0 = origin + Vector((rng.uniform(-spread, spread), rng.uniform(-4, 4), rng.uniform(-spread * 0.45, spread * 0.45)))
        p1 = tgt + Vector((rng.uniform(-0.9, 0.9), rng.uniform(-0.5, 0.5), rng.uniform(-0.9, 0.9)))
        d = p1 - p0
        L = d.length
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.025, depth=L)
        ob = bpy.context.object
        ob.data.materials.append(beam_m)
        ob.visible_shadow = False
        ob.location = (p0 + p1) * 0.5
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = d.to_track_quat("Z", "Y")
        _key_life(ob, f0, f1)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.07)
        dot = bpy.context.object
        dot.data.materials.append(dot_m)
        dot.visible_shadow = False
        dot.location = p1
        _key_life(dot, f0, f1)


# ------------------------------------------------------------------ 6. Glowing Cyan Tactical Blueprints (V2 Infinite IQ)

def build_cyan_blueprint(e, n_frames, fps):
    """Glowing additive #00F0FF holographic 3D wireframe box / dashed seam / target reticle (Ferds V2)."""
    f0 = max(1, int(round(e.get("t", 0.0) * fps)) + 1)
    f1 = min(n_frames, int(round(e.get("until", e.get("t", 0.0) + 2.5) * fps)) + 1)
    pos = Vector(e.get("pos", (0, 0, 3.0)))
    sz = e.get("size", [3.2, 3.2, 4.5])
    col = e.get("color", "#00f0ff")
    mat = _emit_mat("cyan_holo", col, strength=11.0, alpha=0.92)
    t_thick = float(e.get("thickness", 0.06))
    kind = e.get("shape", "box")

    objs = []
    if kind == "ring":
        bpy.ops.mesh.primitive_torus_add(major_radius=sz[0] * 0.5, minor_radius=t_thick, location=pos)
        ob = bpy.context.object
        ob.data.materials.append(mat)
        ob.visible_shadow = False
        objs.append(ob)
    elif kind == "seam":
        # Dashed glowing fracture line along X
        segs = int(e.get("segments", 10))
        length = sz[0]
        for k in range(segs):
            me = _box_mesh("holo_dash_%d" % k, (length / (segs * 1.6), t_thick * 2, t_thick * 2))
            me.materials.append(mat)
            ob = _link(bpy.data.objects.new("holo_dash_%d" % k, me))
            ob.location = pos + Vector((-length / 2 + (k + 0.5) * length / segs, 0, 0))
            ob.visible_shadow = False
            objs.append(ob)
    else:
        # Glowing wireframe bounding box
        me = _box_mesh("holo_box", sz)
        ob = _link(bpy.data.objects.new("holo_box", me))
        ob.location = pos
        wf = ob.modifiers.new("wire", "WIREFRAME")
        wf.thickness = t_thick
        ob.data.materials.append(mat)
        ob.visible_shadow = False
        objs.append(ob)

    for ob in objs:
        _key_life(ob, f0, f1)


# ------------------------------------------------------------------ 7. Instanced Modular R6 Crowd Ring / Formation

def build_crowd_ring(p, fps=30):
    """Memory-efficient instanced R6 crowd ring or parade grid (50-100 distinct silhouettes with ties/hats).
    Uses shared mesh datablocks so 100 hitmen render smoothly on 6-8 GB GPUs (Ferds V1/V2/V3)."""
    cx, cy, cz = p.get("pos", (0, 0, 0))
    n = int(p.get("n", 36))
    radius = float(p.get("radius", 16.0))
    rows = int(p.get("rows", 2))
    tie_col = p.get("tie", "#dc2626")          # red ties or yellow ties!
    rng = random.Random(int(p.get("seed", 101)))

    # Shared sharp R6 primitive meshes (instanced across all N crowd members!)
    me_torso = _box_mesh("cr_torso", (2.0, 1.0, 2.0))
    me_arm = _box_mesh("cr_arm", (1.0, 1.0, 2.0))
    me_leg = _box_mesh("cr_leg", (1.0, 1.0, 2.0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.62, depth=1.2)
    me_head = bpy.context.object.data.copy()
    bpy.data.objects.remove(bpy.context.object, do_unlink=True)
    me_tie = _box_mesh("cr_tie", (0.28, 0.08, 1.35))
    me_hat_brim = _box_mesh("cr_hat_b", (1.8, 1.8, 0.14))
    me_hat_top = _box_mesh("cr_hat_t", (1.15, 1.15, 0.85))
    me_gun = _box_mesh("cr_gun", (0.22, 1.15, 0.34))

    suits = [_principled("cr_suit_%d" % i, c, rough=0.55)
             for i, c in enumerate(p.get("suits") or ("#181b24", "#232630", "#2f3542", "#1f2937", "#3f3a36"))]
    skins = [_principled("cr_skin_%d" % i, c, rough=0.52)
             for i, c in enumerate(("#f2c8a2", "#e4b28a", "#c68b63", "#f6d5b8"))]
    tie_m = _principled("cr_tie_m", tie_col, rough=0.45)
    gun_m = _principled("cr_gun_m", "#111318", rough=0.32, metal=0.65)
    hat_ms = [_principled("cr_hat_%d" % i, c, rough=0.6) for i, c in enumerate(("#111318", "#3b2f2f", "#475569", "#78350f"))]

    root = _link(bpy.data.objects.new(p.get("name") or "crowd_ring", None))
    root.location = (cx, cy, cz)

    per_row = max(1, n // rows)
    for k in range(n):
        row = k // per_row
        idx = k % per_row
        ang = 2 * math.pi * (idx + 0.5 * (row % 2)) / per_row + rng.uniform(-0.04, 0.04)
        rad = radius + row * 3.6 + rng.uniform(-0.5, 0.5)
        px, py = math.cos(ang) * rad, math.sin(ang) * rad
        yaw = math.degrees(math.atan2(-px, -py))   # face inward toward center!

        h = _link(bpy.data.objects.new("cr_%03d" % k, None))
        h.parent = root
        h.location = (px, py, 0.0)
        h.rotation_euler = (0, 0, math.radians(yaw))
        sc = rng.uniform(0.96, 1.06)
        h.scale = (sc, sc, sc)

        suit = suits[k % len(suits)]
        skin = skins[k % len(skins)]

        def add_part(name, mesh, loc, mat, rot=(0, 0, 0)):
            o = _link(bpy.data.objects.new(name, mesh))
            o.parent = h
            o.location = loc
            o.rotation_euler = rot
            if not o.data.materials:
                o.data.materials.append(mat)
            else:
                o.material_slots[0].link = "OBJECT"
                o.material_slots[0].material = mat
            return o

        add_part("t", me_torso, (0, 0, 3.0), suit)
        add_part("ll", me_leg, (-0.5, 0, 1.0), suit)
        add_part("rl", me_leg, (0.5, 0, 1.0), suit)
        add_part("la", me_arm, (-1.5, 0, 3.0), suit)
        # Right arm aiming forward if armed
        armed = p.get("armed", True)
        if armed:
            add_part("ra", me_arm, (1.5, 0.5, 3.5), suit, rot=(math.radians(90), 0, 0))
            add_part("g", me_gun, (1.5, 1.75, 3.55), gun_m)
        else:
            add_part("ra", me_arm, (1.5, 0, 3.0), suit)
        add_part("hd", me_head, (0, 0, 4.6), skin)
        add_part("tie", me_tie, (0, 0.54, 3.05), tie_m)
        if rng.random() < 0.65:
            hm = hat_ms[k % len(hat_ms)]
            add_part("hb", me_hat_brim, (0, 0, 5.22), hm)
            add_part("ht", me_hat_top, (0, 0, 5.65), hm)
    return root
