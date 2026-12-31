"""Blender side: build a posable R6 avatar from assets/avatars/<name>/avatar.json.

Roblox space (x right, y up, -z forward, studs) -> Blender (x, -z, y). 1 stud = 1 unit.
The avatar faces Blender +Y.

Upgraded for roblox-cinema-kit (@Ferds_world aesthetic):
- rig_style="sharp": crisp 90-degree flat-shaded cuboid limbs & torso (keeping the beveled cylindrical R6
  head smooth-shaded) with full Roblox UV clothing alignment.
- rig_style="classic": original smooth-shaded beveled Roblox meshes (for legacy Shorts mode).
- outfit_path: optional per-beat clothing texture override (persistent wardrobe continuity).
- damage: optional "soot" | "mud" | "scuff" procedural shader blend for cross-act battle damage.
"""
import json
import os

import bpy
from mathutils import Vector


def conv(p):
    return Vector((p[0], -p[2], p[1]))


def lin(c):
    """sRGB 0..1 -> linear, for colours typed in as hex."""
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c[:3])


def _image(path):
    img = bpy.data.images.load(path, check_existing=True)
    return img


def _principled(name, roughness=0.58):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    return mat, nt, bsdf


def _tex_node(nt, path, interpolation="Linear"):
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = _image(path)
    node.interpolation = interpolation
    node.extension = "EXTEND"
    return node


def _apply_damage(nt, color_socket, bsdf, damage):
    """Procedural soot/mud/scuff smudge overlay mixed into Base Color & Roughness (continuity damage)."""
    if not damage:
        return color_socket
    pal = {
        "soot":  ((0.03, 0.025, 0.022, 1.0), 0.58, 0.92, 4.5),
        "mud":   ((0.09, 0.055, 0.028, 1.0), 0.65, 0.85, 3.2),
        "scuff": ((0.12, 0.10, 0.085, 1.0), 0.42, 0.80, 6.0),
    }
    col, strength, rough, scale = pal.get(str(damage).lower(), pal["soot"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.52
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (strength, strength, strength, 1.0)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(ramp.outputs["Color"], mix.inputs[0])
    nt.links.new(color_socket, mix.inputs[6])
    mix.inputs[7].default_value = col
    bsdf.inputs["Roughness"].default_value = rough
    return mix.outputs[2]


def body_material(name, tex_path, damage=None, sharp=False):
    mat, nt, bsdf = _principled(name, 0.56 if sharp else 0.62)
    tex = _tex_node(nt, tex_path)
    out = _apply_damage(nt, tex.outputs["Color"], bsdf, damage)
    nt.links.new(out, bsdf.inputs["Base Color"])
    return mat


def head_material(name, face_path, color, damage=None, sharp=False):
    """Skin colour with the face decal alpha-blended on top (how Roblox draws faces)."""
    mat, nt, bsdf = _principled(name, 0.50 if sharp else 0.62)
    color = lin(color)
    tex = _tex_node(nt, face_path, "Cubic")
    tex.extension = "CLIP"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (color[0], color[1], color[2], 1)
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    out = _apply_damage(nt, mix.outputs[2], bsdf, damage)
    nt.links.new(out, bsdf.inputs["Base Color"])
    return mat


def accessory_material(name, tex_path, tint, sharp=False):
    mat, nt, bsdf = _principled(name, 0.42 if sharp else 0.70)
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55 if sharp else 0.35
    except KeyError:
        pass
    tint = lin(tint)
    if tex_path:
        tex = _tex_node(nt, tex_path)
        if tuple(round(t, 3) for t in tint) != (1, 1, 1):
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs[0].default_value = 1
            mul.inputs[7].default_value = (tint[0], tint[1], tint[2], 1)
            nt.links.new(tex.outputs["Color"], mul.inputs[6])
            nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1)
    return mat


def make_mesh(name, g, material, collection, sharp_cuboid=False):
    me = bpy.data.meshes.new(name)
    verts = [conv(v) for v in g["verts"]]
    if sharp_cuboid and verts:
        # Snap micro-beveled Roblox R6 limb corners outward toward crisp 90-degree flat faces
        xs, ys, zs = [v.x for v in verts], [v.y for v in verts], [v.z for v in verts]
        mn = Vector((min(xs), min(ys), min(zs)))
        mx = Vector((max(xs), max(ys), max(zs)))
        mid = (mn + mx) * 0.5
        half = (mx - mn) * 0.5
        snapped = []
        for v in verts:
            q = [v.x, v.y, v.z]
            for ax in range(3):
                h = half[ax]
                if h > 1e-4:
                    d = q[ax] - mid[ax]
                    if abs(d) > 0.78 * h:
                        q[ax] = mid[ax] + (h if d > 0 else -h)
            snapped.append(Vector(q))
        verts = snapped
    me.from_pydata(verts, [], g["faces"])
    uv = me.uv_layers.new(name="UVMap")
    uvs = g["uvs"]
    for loop in me.loops:
        u, v = uvs[loop.vertex_index]
        uv.data[loop.index].uv = (u, 1.0 - v)
    for p in me.polygons:
        p.use_smooth = not sharp_cuboid
    me.validate()
    me.update()
    if not sharp_cuboid and len(me.vertices) == len(g["normals"]):
        try:
            me.normals_split_custom_set_from_vertices([conv(n).normalized() for n in g["normals"]])
        except Exception as e:
            print("custom normals skipped for", name, e)
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob


def _empty(name, collection, size=0.3):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    collection.objects.link(e)
    return e


def import_avatar(avatar_dir, name=None, rig_style="classic", outfit_path=None, damage=None):
    data = json.load(open(os.path.join(avatar_dir, "avatar.json")))
    name = name or data["name"]
    sharp = (rig_style == "sharp")
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)

    root = _empty(name + "_root", col, 1.0)
    parts, joints = {}, {}
    body_mats = {}

    def body_mat_for(tex):
        key = outfit_path or tex
        if key not in body_mats:
            p = outfit_path if (outfit_path and os.path.isfile(outfit_path)) else os.path.join(avatar_dir, tex)
            body_mats[key] = body_material("%s_%s" % (name, os.path.basename(key)[:-4]), p, damage=damage, sharp=sharp)
        return body_mats[key]

    order = sorted(data["parts"], key=lambda k: data["parts"][k]["parent"] is not None)
    for pname in order:
        p = data["parts"][pname]
        is_body = p["texture"] == "body.png" or p["texture"].startswith("limb_")
        if is_body:
            mat = body_mat_for(p["texture"])
        else:
            mat = head_material(name + "_head", os.path.join(avatar_dir, p["texture"]), p["color"], damage=damage, sharp=sharp)
        joint = _empty("%s_%s_joint" % (name, pname), col)
        # In @Ferds_world sharp mode: Torso/Arms/Legs are crisp 90-degree cuboids; Head remains smooth beveled cylinder!
        ob = make_mesh("%s_%s" % (name, pname), p, mat, col, sharp_cuboid=(sharp and is_body))
        if p["parent"] is None:
            joint.parent = root
            joint.location = conv(p["center"]) + Vector((0, 0, 3.0))
            ob.parent = joint
        else:
            joint.parent = parts[p["parent"]]
            joint.location = conv(p["pivot"])
            ob.parent = joint
            ob.location = conv(p["center"]) - conv(p["pivot"])
        parts[pname], joints[pname] = ob, joint

    for a in data["accessories"]:
        tex = os.path.join(avatar_dir, a["texture"]) if a["texture"] else None
        mat = accessory_material("%s_acc_%s" % (name, a["id"]), tex, a["tint"], sharp=sharp)
        # Faceted low-poly glossy hair aesthetic in sharp cinema mode
        is_hair = any(w in a.get("name", "").lower() for w in ("hair", "spik", "bang", "pony", "bun", "curl"))
        ob = make_mesh("%s_%s" % (name, a["name"]), a, mat, col, sharp_cuboid=False)
        if sharp and is_hair:
            for poly in ob.data.polygons:
                poly.use_smooth = False
        ob.parent = parts[a["part"]]

    return dict(root=root, joints=joints, parts=parts, collection=col, height=data.get("height", 1.0),
                type=data.get("rig", "R6"), root_part=data.get("root_part", "Torso"), data=data)
