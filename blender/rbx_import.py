"""Blender side: build a posable R6 avatar from assets/avatars/<name>/avatar.json.

Roblox space (x right, y up, -z forward, studs) -> Blender (x, -z, y). 1 stud = 1 unit.
The avatar faces Blender +Y.

Returned rig: dict with 'root' (empty at the feet) and 'joints' {part name: empty}.
Rotate a joint empty to pose that limb (R6 parts are rigid, exactly like in Roblox).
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


def _principled(name, roughness=0.52, spec=0.42, metallic=0.0, coat=0.0, sheen=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    for k, val in (
        ("Specular IOR Level", spec),
        ("Metallic", metallic),
        ("Coat Weight", coat),
        ("Coat Roughness", 0.24),
        ("Sheen Weight", sheen),
        ("Sheen Roughness", 0.45),
    ):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = val
    return mat, nt, bsdf


def _tex_node(nt, path, interpolation="Linear"):
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = _image(path)
    node.interpolation = interpolation
    node.extension = "EXTEND"
    return node


def body_material(name, tex_path):
    mat, nt, bsdf = _principled(name, roughness=0.46, spec=0.48, coat=0.08, sheen=0.22)
    tex = _tex_node(nt, tex_path)
    # Subtle grazing rim mix so dark hoodies/jackets separate cleanly under rim light
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    mix_rim = nt.nodes.new("ShaderNodeMix")
    mix_rim.data_type = "RGBA"
    mix_rim.blend_type = "SCREEN"
    nt.links.new(lw.outputs["Facing"], mix_rim.inputs[0])
    nt.links.new(tex.outputs["Color"], mix_rim.inputs[6])
    mix_rim.inputs[7].default_value = (0.10, 0.09, 0.13, 1.0)
    nt.links.new(mix_rim.outputs[2], bsdf.inputs["Base Color"])
    # Fine procedural woven cloth bump for studio shading fidelity
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 140.0
    nz.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.06
    bmp.inputs["Distance"].default_value = 0.015
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.05
    return mat


def head_material(name, face_path, color):
    """Skin colour with soft light wrap, subtle Fresnel rim glow, and crisp face decal alpha-blended on top."""
    mat, nt, bsdf = _principled(name, roughness=0.44, spec=0.46, coat=0.08)
    color = lin(color)
    tex = _tex_node(nt, face_path, "Cubic")
    tex.extension = "CLIP"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    # Mix node (RGBA mode): inputs 0=Factor, 6=A colour, 7=B colour; outputs 2=colour result
    mix.inputs[6].default_value = (color[0], color[1], color[2], 1)
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.20
    rim_mix = nt.nodes.new("ShaderNodeMix")
    rim_mix.data_type = "RGBA"
    rim_mix.blend_type = "SCREEN"
    nt.links.new(lw.outputs["Facing"], rim_mix.inputs[0])
    nt.links.new(mix.outputs[2], rim_mix.inputs[6])
    rim_mix.inputs[7].default_value = (0.09, 0.06, 0.05, 1.0)
    nt.links.new(rim_mix.outputs[2], bsdf.inputs["Base Color"])
    if "Subsurface Weight" in bsdf.inputs:
        # Mask subsurface cleanly away from dark face strokes so eyes/lashes stay crisp
        inv_a = nt.nodes.new("ShaderNodeMath")
        inv_a.operation = "SUBTRACT"
        inv_a.inputs[0].default_value = 1.0
        nt.links.new(tex.outputs["Alpha"], inv_a.inputs[1])
        mul_s = nt.nodes.new("ShaderNodeMath")
        mul_s.operation = "MULTIPLY"
        mul_s.inputs[1].default_value = 0.12
        nt.links.new(inv_a.outputs[0], mul_s.inputs[0])
        nt.links.new(mul_s.outputs[0], bsdf.inputs["Subsurface Weight"])
    return mat


def accessory_material(name, tex_path, tint, acc_name=""):
    low = (acc_name or name or "").lower()
    is_hair = ("hair" in low) or ("buns" in low) or ("pigtail" in low) or (tex_path and "acc_hair" in tex_path.lower())
    is_metal = any(k in low for k in ("chain", "buckle", "crown", "armor", "metal", "ring", "sword", "shield", "star", "clip", "choker", "pendant", "glasses"))
    is_leather = any(k in low for k in ("belt", "boot", "shoe", "strap", "phone", "headphone"))
    if is_hair:
        mat, nt, bsdf = _principled(name, roughness=0.38, spec=0.48, coat=0.08, sheen=0.22)
    elif is_metal:
        mat, nt, bsdf = _principled(name, roughness=0.18, spec=0.85, metallic=0.92, coat=0.45)
    elif is_leather:
        mat, nt, bsdf = _principled(name, roughness=0.36, spec=0.58, coat=0.16, sheen=0.12)
    else:
        mat, nt, bsdf = _principled(name, roughness=0.58, spec=0.36, sheen=0.30)
    tint = lin(tint)
    base_col = None
    if tex_path:
        tex = _tex_node(nt, tex_path)
        if tuple(round(t, 3) for t in tint) != (1, 1, 1):
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs[0].default_value = 1
            mul.inputs[7].default_value = (tint[0], tint[1], tint[2], 1)
            nt.links.new(tex.outputs["Color"], mul.inputs[6])
            base_col = mul.outputs[2]
        else:
            base_col = tex.outputs["Color"]

        # Optional high-detail normal & roughness maps generated beside tex_path (<stem>_nrm.png / _rough.png)
        stem, ext = os.path.splitext(tex_path)
        nrm_path = stem + "_nrm" + ext
        if os.path.exists(nrm_path):
            ntex = _tex_node(nt, nrm_path)
            ntex.image.colorspace_settings.name = "Non-Color"
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = 0.85
            nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        rgh_path = stem + "_rough" + ext
        if os.path.exists(rgh_path):
            rtex = _tex_node(nt, rgh_path)
            rtex.image.colorspace_settings.name = "Non-Color"
            nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        base_col = (tint[0], tint[1], tint[2], 1)

    if is_hair:
        # Subtle Fresnel grazing sheen so dark hair catches dreamy anime/Roblox rim highlights
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.28
        mix_rim = nt.nodes.new("ShaderNodeMix")
        mix_rim.data_type = "RGBA"
        mix_rim.blend_type = "SCREEN"
        nt.links.new(lw.outputs["Facing"], mix_rim.inputs[0])
        if isinstance(base_col, tuple):
            mix_rim.inputs[6].default_value = base_col
        else:
            nt.links.new(base_col, mix_rim.inputs[6])
        mix_rim.inputs[7].default_value = (0.16, 0.14, 0.20, 1.0)
        nt.links.new(mix_rim.outputs[2], bsdf.inputs["Base Color"])
    elif isinstance(base_col, tuple):
        bsdf.inputs["Base Color"].default_value = base_col
    else:
        nt.links.new(base_col, bsdf.inputs["Base Color"])
    return mat


def make_mesh(name, g, material, collection):
    me = bpy.data.meshes.new(name)
    me.from_pydata([conv(v) for v in g["verts"]], [], g["faces"])
    uv = me.uv_layers.new(name="UVMap")
    uvs = g["uvs"]
    for loop in me.loops:
        u, v = uvs[loop.vertex_index]
        uv.data[loop.index].uv = (u, 1.0 - v)
    for p in me.polygons:
        p.use_smooth = True
    me.validate()
    me.update()
    if len(me.vertices) == len(g["normals"]):
        try:
            me.normals_split_custom_set_from_vertices([conv(n).normalized() for n in g["normals"]])
        except Exception as e:  # keep going with auto normals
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


def import_avatar(avatar_dir, name=None):
    data = json.load(open(os.path.join(avatar_dir, "avatar.json")))
    name = name or data["name"]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)

    root = _empty(name + "_root", col, 1.0)          # at the feet
    parts, joints = {}, {}
    body_mats = {}

    def body_mat_for(tex):
        if tex not in body_mats:          # R6: one atlas (body.png); R15: one texture per limb (limb_*.png)
            body_mats[tex] = body_material("%s_%s" % (name, tex[:-4]), os.path.join(avatar_dir, tex))
        return body_mats[tex]

    # Torso first, then everything hanging off it
    order = sorted(data["parts"], key=lambda k: data["parts"][k]["parent"] is not None)
    for pname in order:
        p = data["parts"][pname]
        if p["texture"] == "body.png" or p["texture"].startswith("limb_"):
            mat = body_mat_for(p["texture"])
        else:
            mat = head_material(name + "_head", os.path.join(avatar_dir, p["texture"]), p["color"])
        joint = _empty("%s_%s_joint" % (name, pname), col)
        ob = make_mesh("%s_%s" % (name, pname), p, mat, col)
        if p["parent"] is None:
            joint.parent = root
            joint.location = conv(p["center"]) + Vector((0, 0, 3.0))   # torso centre is 3 studs above the feet
            ob.parent = joint
        else:
            joint.parent = parts[p["parent"]]
            joint.location = conv(p["pivot"])
            ob.parent = joint
            ob.location = conv(p["center"]) - conv(p["pivot"])
        parts[pname], joints[pname] = ob, joint

    hair_piv = _empty(name + "_hair_piv", col, 0.2)
    hair_piv.parent = parts["Head"]
    hair_piv.location = (0.0, 0.0, 0.35)
    hair_objs = []
    for a in data["accessories"]:
        tex = os.path.join(avatar_dir, a["texture"]) if a["texture"] else None
        aname = a.get("name", "")
        mat = accessory_material("%s_acc_%s" % (name, a["id"]), tex, a["tint"], acc_name=aname)
        ob = make_mesh("%s_%s" % (name, aname), a, mat, col)
        alow = aname.lower()
        is_h = (a.get("part") == "Head") and (
            "hair" in alow or "buns" in alow or "pigtail" in alow or "bow" in alow or "clip" in alow
            or (a.get("texture") or "").lower().startswith("acc_hair")
        )
        if is_h:
            ob.parent = hair_piv
            ob.location = (0.0, 0.0, -0.35)
            hair_objs.append(ob)
        else:
            ob.parent = parts[a["part"]]

    return dict(root=root, joints=joints, parts=parts, collection=col, hair_piv=hair_piv, hair_objs=hair_objs,
                height=data.get("height", 1.0), type=data.get("rig", "R6"), root_part=data.get("root_part", "Torso"),
                data=data)
