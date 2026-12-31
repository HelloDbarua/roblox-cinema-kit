"""Blender side of roblox-cinema-kit: renders a baked scene (JSON from core/anim.py Scene.bake) to PNG frames.

    blender -b --python bounce/render/blender_render.py -- <bake.json> <outdir>
            [--res 1920x1080] [--samples 32] [--engine eevee|cycles] [--blur 0.45] [--dof 0]
            [--quality auto|preview|final] [--look cinema_day|cinema_night|...]
            [--view-transform AgX|Standard] [--view-look "AgX - Medium High Contrast"]
            [--ca 0.01] [--rig-style sharp|classic] [--face-pack faces_cinema|faces]

Upgraded for @Ferds_world cinema filmmaking:
- Dual engine: Blender 5 EEVEE Next (raytraced reflections + planar probes + GI) OR Cycles GPU (OPTIX/CUDA + OIDN).
- Filmic AgX color management + Blender Compositor Fog Glow bloom + Lens Distortion radial RGB chromatic aberration.
- Landscape 16:9 AND portrait 9:16 lens-shift accuracy (`sensor_fit = VERTICAL`, scaled by max(1, W/H)).
- Live optical rack-focus (`cam["focus_dist"]` and `cam["fstop"]` animated per frame from bake.json).
- Physical 3D shutter motion blur (`--blur 0.45` default in cinema mode, `motion_blur_steps = 4`).
- Sharp un-beveled R6 rigs (`--rig-style sharp`), custom anime face decals (`faces_cinema`), outfit & damage continuity.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BOUNCE = os.path.dirname(HERE)
ROOT = os.path.dirname(BOUNCE)
sys.path.insert(0, os.path.join(ROOT, "blender"))
sys.path.insert(0, HERE)
import rbx_import  # noqa: E402
import sets as bsets  # noqa: E402
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))
from names import plain  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
bake_path, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


data = json.load(open(bake_path, encoding="utf8"))
frames = data["frames"]
CINEMA_META = data.get("cinema") or {}

RES = [int(v) for v in opt("--res", "1920x1080").split("x")]
IS_LANDSCAPE = RES[0] > RES[1]
ASPECT = RES[0] / max(1.0, float(RES[1]))
SAMPLES = int(opt("--samples", 24))
ENGINE = opt("--engine", CINEMA_META.get("engine") or "eevee").lower()
BLUR = float(opt("--blur", CINEMA_META.get("blur", 0.45 if IS_LANDSCAPE else 0.0)))
DOF = float(opt("--dof", 0))
FR = opt("--frames", None)
QUALITY = opt("--quality", "auto")
if QUALITY == "auto":
    QUALITY = "final" if (max(RES) >= 1080 or SAMPLES >= 24) else "preview"
VIEW_TRANSFORM = opt("--view-transform", CINEMA_META.get("view_transform") or ("AgX" if IS_LANDSCAPE else "Standard"))
VIEW_LOOK = opt("--view-look", CINEMA_META.get("view_look") or ("AgX - Medium High Contrast" if VIEW_TRANSFORM == "AgX" else "None"))
CA_OPT = opt("--ca", None)
RIG_STYLE = opt("--rig-style", CINEMA_META.get("rig_style") or ("sharp" if IS_LANDSCAPE else "classic"))
FACE_PACK = opt("--face-pack", CINEMA_META.get("face_pack") or ("faces_cinema" if IS_LANDSCAPE else "faces"))

FACES_PRIMARY = os.path.join(ROOT, "assets", "generated", FACE_PACK)
FACES_FALLBACK = os.path.join(ROOT, "assets", "generated", "faces")

JOINT_ORDER = data.get("joint_order", {})
SET_NAME = data.get("set", "baseplate")
LOOK = bsets.look_for(SET_NAME, opt("--look", None) or data.get("look"))
CA_STRENGTH = float(CA_OPT) if CA_OPT is not None else float(CINEMA_META.get("chromatic_aberration", LOOK.get("ca", 0.0)))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.fps = data["fps"]
scene.frame_start, scene.frame_end = 1, len(frames)
if FR:
    a, b = FR.split("-")
    scene.frame_start, scene.frame_end = int(a), int(b)

final = QUALITY == "final"

# ------------------------------------------------------------------ render engine (EEVEE Next raytraced or Cycles GPU)
if ENGINE == "cycles":
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.samples = SAMPLES
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02 if final else 0.05
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    cy.max_bounces = 8 if final else 4
    cy.diffuse_bounces = 4 if final else 2
    cy.glossy_bounces = 4 if final else 2
    cy.transmission_bounces = 6 if final else 3
    cy.volume_bounces = 2 if final else 0
    # Auto-enable NVIDIA OPTIX / CUDA / METAL / HIP GPU when available
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP", "METAL"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type != "CPU"]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type != "CPU")
                    cy.device = "GPU"
                    print("CYCLES GPU:", dev_type, [d.name for d in gpus])
                    break
            except Exception:
                continue
    except Exception:
        pass
else:
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = SAMPLES
    use_rt = final or IS_LANDSCAPE
    for attr, val in (("use_shadows", True), ("use_raytracing", use_rt), ("shadow_ray_count", 3 if final else 1),
                      ("shadow_step_count", 12 if final else 6), ("use_fast_gi", True),
                      ("fast_gi_distance", 10.0 if IS_LANDSCAPE else 6.0),
                      ("shadow_resolution_scale", 1.0 if final else 0.5),
                      ("bokeh_max_size", 85.0 if IS_LANDSCAPE else 60.0), ("gi_diffuse_bounces", 2)):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
    try:
        ee.ray_tracing_options.resolution_scale = "1" if (final and IS_LANDSCAPE) else "2"
    except Exception:
        pass

# Color management (AgX filmic in cinema mode; Standard in legacy Shorts mode)
try:
    scene.view_settings.view_transform = VIEW_TRANSFORM
except Exception:
    scene.view_settings.view_transform = "Filmic" if VIEW_TRANSFORM == "AgX" else "Standard"
try:
    scene.view_settings.look = VIEW_LOOK
except Exception:
    scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0

scene.render.use_motion_blur = BLUR > 0
if BLUR > 0:
    scene.render.motion_blur_shutter = BLUR
    try:
        scene.eevee.motion_blur_steps = 4 if IS_LANDSCAPE else 2
    except Exception:
        pass
scene.render.image_settings.file_format = "PNG"
try:
    bpy.context.preferences.system.anisotropic_filter = "FILTER_16"
except Exception:
    pass
scene.render.film_transparent = False

# ------------------------------------------------------------------ camera
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 24.0
cam.data.clip_start = 0.1
cam.data.clip_end = 5000
cam.rotation_mode = "QUATERNION"

# ------------------------------------------------------------------ set
SET = bsets.build(SET_NAME, scene, LOOK)
for p in data.get("props", []):
    bsets.prop(p, data["fps"])
bsets.finish(LOOK)

# ------------------------------------------------------------------ actors
rigs = {}
OUTFITS = data.get("outfits") or {}
DAMAGE = data.get("damage") or {}
for name, avatar in data["actors"].items():
    cdir = os.path.join(ROOT, "assets", "avatars_classic", plain(avatar))
    adir = cdir if os.path.isdir(cdir) and not os.environ.get("PAINTED") else os.path.join(ROOT, "assets", "avatars", avatar)
    outfit_p = OUTFITS.get(name)
    if outfit_p and not os.path.isabs(outfit_p):
        outfit_p = os.path.join(ROOT, outfit_p)
    rig = rbx_import.import_avatar(adir, name, rig_style=RIG_STYLE, outfit_path=outfit_p, damage=DAMAGE.get(name))
    rig["root"].rotation_mode = "XYZ"
    rigs[name] = rig
    for ob in rig["collection"].objects:
        if ob.type == "MESH":
            ob.visible_shadow = True

# hand props / belly / bug kit / holes (unchanged compatibility with story-kit)
HELD = {}
BELLY = {}


def _hand_item(kind, arm):
    def bx(name, size, loc, color, emit=0.0):
        me = bpy.data.meshes.new(name)
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(bsets.emit_mat(name, color, emit) if emit else bsets.mat(name, color, 0.35))
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.parent = arm
        ob.location = loc
        return ob
    if kind == "pistol":
        # When arm swings forward +90 deg, local -Z points forward and local +Y points UP
        return [bx("pistol_slide", (0.24, 0.28, 1.15), (0, 0.22, -1.55), "#9ca3af"),
                bx("pistol_frame", (0.22, 0.16, 0.96), (0, 0.04, -1.50), "#1f2937"),
                bx("pistol_grip", (0.20, 0.58, 0.30), (0, -0.22, -1.16), "#dc2626")]
    if kind == "pistol_yellow":
        return [bx("pistol_slide", (0.24, 0.28, 1.15), (0, 0.22, -1.55), "#9ca3af"),
                bx("pistol_frame", (0.22, 0.16, 0.96), (0, 0.04, -1.50), "#1f2937"),
                bx("pistol_grip", (0.20, 0.58, 0.30), (0, -0.22, -1.16), "#facc15")]
    if kind == "tablet":
        return [bx("tablet_body", (1.25, 0.10, 0.92), (0, 0.26, -1.25), "#f472b6"),
                bx("tablet_scr", (1.10, 0.04, 0.78), (0, 0.20, -1.25), "#fbcfe8", 1.8)]
    if kind == "card":
        return [bx("bank_card", (0.78, 0.04, 0.50), (0, 0.24, -1.18), "#22d3ee"),
                bx("card_chip", (0.14, 0.05, 0.12), (-0.20, 0.24, -1.14), "#facc15")]
    if kind not in ("phone", "camera"):
        import proplib
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
        import propinfo
        if propinfo.PROPS.get(kind, {}).get("wear"):
            head = next(r for r in rigs.values() if r["parts"].get("Right Arm") is arm)["parts"]["Head"]
            bb = [Vector(c) for c in head.bound_box]
            mid = [(min(c[i] for c in bb) + max(c[i] for c in bb)) / 2 for i in range(3)]
            root = proplib.build(kind, parent=head)
            root.location = (mid[0], mid[1], mid[2] - 0.62)
            return [root] + list(root.children_recursive)
        loc, rot = propinfo.grip(kind)
        root = proplib.build(kind, parent=arm)
        root.location = loc
        root.rotation_euler = tuple(math.radians(a) for a in rot)
        root.scale = (propinfo.PROPS.get(kind, {}).get("held_scale", 1.0),) * 3
        return [root] + list(root.children_recursive)
    if kind == "phone":
        return [bx("phone", (0.55, 0.12, 0.95), (0, 0.18, -1.2), "#15161a"),
                bx("phone_screen", (0.45, 0.03, 0.8), (0, 0.11, -1.2), "#7dd3fc", 1.8),
                bx("phone_case", (0.58, 0.06, 0.98), (0, 0.26, -1.2), "#f472b6")]
    return [bx("camera_body", (1.0, 0.6, 0.65), (-0.3, 0.45, -1.15), "#2b2d33"),
            bx("camera_lens", (0.45, 0.45, 0.45), (-0.3, 0.9, -1.15), "#111111"),
            bx("camera_ring", (0.5, 0.06, 0.5), (-0.3, 1.12, -1.15), "#c0c4cc"),
            bx("camera_flash", (0.3, 0.1, 0.18), (-0.55, 0.78, -0.8), "#f8fafc", 0.6)]


for aname, items in (data.get("held") or {}).items():
    arm = rigs[aname]["parts"].get("Right Arm")
    if arm is None:
        continue
    for kind, t0, t1 in items:
        HELD.setdefault(aname, []).append((_hand_item(kind, arm), t0, t1))

for aname, rig in rigs.items():
    if any("girth" in fr["actors"].get(aname, {}) for fr in frames[:: max(1, len(frames) // 40)] + frames[-1:]):
        tor = rig["parts"]["Torso"]
        shell = bpy.data.objects.new(tor.name + "_belly", tor.data)
        scene.collection.objects.link(shell)
        shell.parent = rig["joints"]["Torso"]
        shell.location = tor.location
        shell.rotation_euler = tor.rotation_euler
        shell.hide_render = True
        BELLY[aname] = shell
        rig["collection"].objects.link(shell) if shell.name not in rig["collection"].objects else None

BUGS = {}
HOLES = {}
GROUND = {}

# face swaps: load from FACES_PRIMARY (faces_cinema in cinema mode) with fallback to faces/
face_nodes = {}
for name, rig in rigs.items():
    head = rig["parts"]["Head"]
    for slot in head.material_slots:
        for n in slot.material.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                face_nodes[name] = (n, n.image)
face_imgs = {}


def face_image(fname):
    if fname not in face_imgs:
        clean = plain(fname)
        p1 = os.path.join(FACES_PRIMARY, clean + ".png")
        p2 = os.path.join(FACES_FALLBACK, clean + ".png")
        p = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
        face_imgs[fname] = bpy.data.images.load(p, check_existing=True) if p else None
    return face_imgs[fname]


# ------------------------------------------------------------------ compositor: bloom + chromatic aberration + grade

def build_compositor(lk):
    """Exposure -> Fog Glow / Bloom glare -> Lens Distortion RGB chromatic aberration -> sRGB color trim."""
    ng = bpy.data.node_groups.new("bounce_comp", "CompositorNodeTree")
    try:
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    except Exception:
        pass
    N, L = ng.nodes, ng.links.new
    rl = N.new("CompositorNodeRLayers")
    cur = rl.outputs["Image"]
    if lk.get("exposure"):
        ex = N.new("CompositorNodeExposure")
        ex.inputs["Exposure"].default_value = lk["exposure"]
        L(cur, ex.inputs["Image"])
        cur = ex.outputs["Image"]
    if lk.get("bloom"):
        g = N.new("CompositorNodeGlare")
        for gtype in ("FOG_GLOW", "Bloom"):
            try:
                g.inputs["Type"].default_value = gtype
                break
            except Exception:
                try:
                    g.glare_type = gtype
                    break
                except Exception:
                    pass
        try:
            g.inputs["Quality"].default_value = "High" if final else "Medium"
        except Exception:
            pass
        for nm, val in (("Threshold", lk.get("bloom_threshold", 0.9)),
                        ("Smoothness", 0.30),
                        ("Strength", lk["bloom"]),
                        ("Size", lk.get("bloom_size", 0.60))):
            try:
                g.inputs[nm].default_value = val
            except Exception:
                pass
        L(cur, g.inputs["Image"])
        cur = g.outputs["Image"]
    # Signature @Ferds_world subtle radial RGB chromatic aberration via Lens Distortion
    if CA_STRENGTH > 1e-4:
        try:
            ld = N.new("CompositorNodeLensdist")
            for attr, val in (("use_fit", True), ("use_jitter", False)):
                try:
                    setattr(ld, attr, val)
                except Exception:
                    pass
            for inp, val in (("Fit", True), ("Distortion", 0.0), ("Dispersion", CA_STRENGTH)):
                try:
                    ld.inputs[inp].default_value = val
                except Exception:
                    pass
            L(cur, ld.inputs["Image"])
            cur = ld.outputs["Image"]
        except Exception as e:
            print("LensDistortion skipped:", e)
    to = N.new("CompositorNodeConvertColorSpace")
    to.from_color_space, to.to_color_space = "Linear Rec.709", "sRGB"
    L(cur, to.inputs["Image"])
    cur = to.outputs["Image"]
    if abs(lk.get("sat", 1.0) - 1.0) > 1e-3:
        hs = N.new("CompositorNodeHueSat")
        hs.inputs["Saturation"].default_value = lk["sat"]
        L(cur, hs.inputs["Image"])
        cur = hs.outputs["Image"]
    if abs(lk.get("contrast", 0.0)) > 1e-3:
        bc = N.new("CompositorNodeBrightContrast")
        bc.inputs["Contrast"].default_value = 100.0 * lk["contrast"]
        L(cur, bc.inputs["Image"])
        cur = bc.outputs["Image"]
    lift = lk.get("lift") or (0, 0, 0)
    if any(abs(v) > 1e-4 for v in lift):
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "ADD"
        mx.inputs[0].default_value = 1.0
        L(cur, mx.inputs[6])
        mx.inputs[7].default_value = (lift[0], lift[1], lift[2], 1.0)
        cur = mx.outputs[2]
    back = N.new("CompositorNodeConvertColorSpace")
    back.from_color_space, back.to_color_space = "sRGB", "Linear Rec.709"
    L(cur, back.inputs["Image"])
    out = N.new("NodeGroupOutput")
    L(back.outputs["Image"], out.inputs[0])
    scene.compositing_node_group = ng
    try:
        scene.render.use_compositing = True
    except Exception:
        pass


build_compositor(LOOK)


# ------------------------------------------------------------------ DOF & camera math

def cam_quat(pos, target, roll):
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat("-Z", "Y")
    q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
    return q


def _interp(table, h):
    if h >= table[0][0]:
        return table[0][1]
    for (h0, p0), (h1, p1) in zip(table, table[1:]):
        if h >= h1:
            u = (h0 - h) / (h0 - h1)
            return p0 + (p1 - p0) * u
    return table[-1][1]


def auto_fstop(D, fov_deg, px540, behind=12.0):
    if px540 <= 0.05:
        return 0.0
    f = 12.0 / math.tan(math.radians(fov_deg) / 2)
    Dm, Db = D * 1000.0, (D + behind) * 1000.0
    # Reference pixel blur scaled cleanly to height (960 in portrait, 540 in landscape preview)
    ref_h = 540.0 if IS_LANDSCAPE else 960.0
    coc_mm = px540 * (RES[1] / ref_h) / RES[1] * 24.0
    N = f * f * (Db - Dm) / (coc_mm * Db * max(Dm - f, 1.0))
    return max(0.25, min(64.0, N))


dof_table = LOOK.get("dof")
has_rack = any(fr["cam"].get("focus_dist", 0) > 0 or fr["cam"].get("fstop", 0) > 0 for fr in frames)
use_dof = DOF > 0 or has_rack or (DOF == 0 and bool(dof_table))
cam.data.dof.use_dof = use_dof
if DOF > 0:
    cam.data.dof.aperture_fstop = DOF

# Blender's camera shift_x / shift_y are fractions of max(W, H).
# shots.py outputs shift in frame-height units -> divide by ASPECT when landscape (W > H)!
SHIFT_SCALE = (1.0 / ASPECT) if IS_LANDSCAPE else 1.0

for i, fr in enumerate(frames):
    f = i + 1
    c = fr["cam"]
    cam.location = c["pos"]
    cam.rotation_quaternion = cam_quat(c["pos"], c["target"], c["roll"])
    cam.data.angle = math.radians(c["fov"])
    cam.data.shift_x = c["sx"] * SHIFT_SCALE
    cam.data.shift_y = c["sy"] * SHIFT_SCALE
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cam.data.keyframe_insert("lens", frame=f)
    cam.data.keyframe_insert("shift_x", frame=f)
    cam.data.keyframe_insert("shift_y", frame=f)
    if use_dof:
        D = c.get("focus_dist") or (Vector(c["pos"]) - Vector(c["target"])).length
        cam.data.dof.focus_distance = max(0.2, float(D))
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        if c.get("fstop"):
            cam.data.dof.aperture_fstop = max(0.25, min(64.0, float(c["fstop"])))
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
        elif DOF == 0 and dof_table:
            h = 2 * D * math.tan(math.radians(c["fov"]) / 2)
            px = _interp(dof_table, h)
            N = auto_fstop(D, c["fov"], px)
            cam.data.dof.aperture_fstop = N if N > 0 else 64.0
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
    for name, st in fr["actors"].items():
        rig = rigs[name]
        r = rig["root"]
        r.location = st["loc"]
        r.rotation_euler = (0, 0, st["yaw"])
        r.keyframe_insert("location", frame=f)
        r.keyframe_insert("rotation_euler", frame=f)
        if "scale" in st:
            r.scale = (st["scale"],) * 3
            r.keyframe_insert("scale", frame=f)
        r.hide_render = not st.get("vis", True)
        r.keyframe_insert("hide_render", frame=f)
        for part, e in st["joints"].items():
            j = rig["joints"][part]
            j.rotation_mode = JOINT_ORDER.get(part, "XYZ")
            j.rotation_euler = e
            j.keyframe_insert("rotation_euler", frame=f)


def _apply_frame(scn, *_):
    i = max(0, min(len(frames) - 1, scn.frame_current - 1))
    fr = frames[i]
    for name, st in fr["actors"].items():
        vis = st.get("vis", True)
        for ob in rigs[name]["collection"].objects:
            ob.hide_render = not vis
        t_now = (scn.frame_current - 1) / data["fps"]
        for objs, t0, t1 in HELD.get(name, []):
            show = vis and t0 <= t_now <= t1
            for o in objs:
                o.hide_render = not show
        if name in BELLY:
            g = st.get("girth", 0.0)
            BELLY[name].hide_render = (not vis) or g < 0.03
            BELLY[name].scale = (1.0 + 0.22 * g, 1.0 + 1.25 * g, 0.92 - 0.05 * g)
        fn = st.get("face")
        if name in face_nodes:
            node, orig = face_nodes[name]
            node.image = (face_image(fn) if fn else None) or orig
    bsets.update_effects(scn.frame_current, data, fr)
    bsets.update_cutaways(fr["cam"]["pos"], fr["cam"].get("target"))
    bsets.apply_shot_hides(fr.get("cut", 0), (scn.frame_current - 1) / data["fps"])


bsets.build_effects(data)
bsets.precompute_shot_hides(frames, data["fps"])
bpy.app.handlers.frame_change_pre.append(_apply_frame)

for ob in list(bpy.data.objects) + [cam.data]:
    ad = getattr(ob, "animation_data", None)
    if ad and ad.action:
        try:
            for fc in ad.action.fcurves:
                if fc.data_path == "hide_render":
                    continue
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        except AttributeError:
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            if fc.data_path == "hide_render":
                                for kp in fc.keyframe_points:
                                    kp.interpolation = "CONSTANT"
                                continue
                            for kp in fc.keyframe_points:
                                kp.interpolation = "LINEAR"

os.makedirs(outdir, exist_ok=True)
scene.render.filepath = os.path.join(outdir, "")
scene.render.use_file_extension = True
print("ENGINE", ENGINE, "LOOK", LOOK["name"], "VIEW", VIEW_TRANSFORM, "RIG", RIG_STYLE, "CA", CA_STRENGTH, "BLUR", BLUR)
STILLS = opt("--stills", None)
if STILLS:
    for _f in [int(v) for v in STILLS.split(",")]:
        scene.frame_set(_f)
        scene.render.filepath = os.path.join(outdir, "%04d.png" % _f)
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
print("RENDERED", scene.frame_start, scene.frame_end, "->", outdir)
