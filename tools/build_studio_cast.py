"""Build studio-grade 3D stylized Roblox avatars for all 10 cast members using Blender bmesh + Subsurf.

Run via Blender:
    blender_app/blender.exe -b --python tools/build_studio_cast.py

Stages ALL outputs strictly inside `cast upgrade/preview_avatars/<name>/` without modifying
the active live cast (`assets/avatars_classic/`) until the user approves.

Features:
  - Authentic curvy hourglass Woman proportions for Mia & Zoe (narrow 0.98-stud slim waist,
    curved chest/hips, slender 0.56-stud arms), refined feminine proportions for Lily/Mom/Grandma,
    and beveled stylized R6 proportions for Shxeesh/Max/Dad/Leo/Noob.
  - Real 3D multi-layered clothing geometry (hoodies, varsity jackets, cardigans, halter bikini,
    pleated mini-skirts, baggy flared cargo pants + 3D cargo pockets, knit leg warmers, arm warmers).
  - Real 3D sculpted chunky sneakers (soles, uppers, tongues, crisscross shoelaces).
  - Real 3D metallic chains, pendants, belts, buckles, bunny/star charms, bags, collar headphones.
  - Smooth Curve-sculpted wavy/pigtail/spiky hair + genuine Roblox catalog hair & sunglasses.
  - Upgraded 512x512 stylized anime-Roblox hero faces from `cast upgrade/preview_faces/`.
"""
import json
import math
import os
import shutil
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from rbx import fetch, rbxm  # noqa: E402
from rbx.mesh import parse_mesh  # noqa: E402


def save_rgba_png(arr_rgba_u8, path):
    """Save (H, W, 4) uint8 array to PNG cleanly using Blender's native Image writer."""
    h, w, _ = arr_rgba_u8.shape
    img = bpy.data.images.new("_tmp_out", width=w, height=h, alpha=True)
    # Blender Image pixels are bottom-to-top float32 RGBA
    f = (arr_rgba_u8[::-1].astype(np.float32) / 255.0).ravel()
    img.pixels.foreach_set(f)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def load_rgba_png(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))[::-1].copy()

CLASSIC_BUILT = os.path.join(ROOT, "assets", "avatars_classic")
BASE_AVATAR = os.path.join(CLASSIC_BUILT, "shxeesh", "avatar.json")
PREVIEW_FACES = os.path.join(ROOT, "cast upgrade", "preview_faces")
OUT_BUILT = os.path.join(ROOT, "cast upgrade", "preview_avatars")

ORDER = ["shxeesh", "mia", "max", "zoe", "mom", "dad", "grandma", "leo", "lily", "noob"]


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def rgb_f(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


def rgb_255(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


# ------------------------------------------------------------------ Coordinate & Mesh Export Helpers

def export_blender_obj_to_rbx(obj, part="Torso", name="Mesh", aid=900000, tint_hex="#ffffff", tex=None):
    """Evaluate any Blender object (with Subsurf/Bevel/Solidify/Curves) & export to Roblox avatar.json space.

    Inverse of rbx_import.conv((rx, ry, rz)) = (rx, -rz, ry):
        rbx = (bx, bz, -by)
    """
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])

    # Split UV seam vertices cleanly so per-vertex UV arrays match Blender loop UVs 1:1
    uv_lay = bm.loops.layers.uv.active
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted_safe().transposed()

    verts, normals, uvs, faces = [], [], [], []
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Expand per-face-corner or cache by (vert_idx, q_uv, q_norm) to keep files sleek & seam-free
    vmap = {}
    for f in bm.faces:
        tri = []
        fn = (nmat @ f.normal).normalized()
        for loop in f.loops:
            v = loop.vert
            # Use vertex normal when smooth, face normal when flat
            vn = (nmat @ v.normal).normalized() if f.smooth else fn
            if vn.length < 1e-6:
                vn = fn
            uv = loop[uv_lay].uv if uv_lay else Vector((0.5, 0.5))
            # Remember rbx_import flips v -> (u, 1.0 - v)!
            ru, rv = float(uv.x), float(1.0 - uv.y)
            key = (v.index, round(ru, 4), round(rv, 4), round(vn.x, 3), round(vn.y, 3), round(vn.z, 3))
            idx = vmap.get(key)
            if idx is None:
                wb = mw @ v.co
                # Convert Blender -> Roblox: (bx, bz, -by)
                verts.append([round(float(wb.x), 5), round(float(wb.z), 5), round(float(-wb.y), 5)])
                normals.append([round(float(vn.x), 4), round(float(vn.z), 4), round(float(-vn.y), 4)])
                uvs.append([round(ru, 5), round(rv, 5)])
                idx = len(verts) - 1
                vmap[key] = idx
            tri.append(idx)
        faces.append(tri)

    bm.free()
    bpy.data.meshes.remove(me)
    c = [round(x, 4) for x in rgb_f(tint_hex)]
    return dict(id=aid, name=name, part=part, texture=tex, tint=c,
                verts=verts, normals=normals, uvs=uvs, faces=faces)


def _new_mesh_obj(name, bm, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    for f in bm.faces:
        f.smooth = smooth
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def add_planar_split_uvs(obj, y_cut=0.0):
    """Assign crisp front/back split planar UVs directly in Blender coordinates.

    Front vertices (by >= y_cut): u in [0.02..0.48], v = z mapped cleanly
    Back  vertices (by <  y_cut): u in [0.52..0.98], v = z mapped cleanly
    Duplicates seam edges so per-vertex UVs never bleed front-to-back!
    """
    bpy.context.view_layer.update()
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_lay = bm.loops.layers.uv.verify()

    # Compute bounding box in local object space
    xs = [v.co.x for v in bm.verts] or [-1, 1]
    zs = [v.co.z for v in bm.verts] or [-1, 1]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    dx = max(1e-4, x1 - x0)
    dz = max(1e-4, z1 - z0)

    for f in bm.faces:
        fc = f.calc_center_median()
        is_front = (fc.y >= y_cut)
        for loop in f.loops:
            p = loop.vert.co
            tx = (p.x - x0) / dx
            tz = (p.z - z0) / dz
            if is_front:
                u = 0.02 + 0.46 * tx
            else:
                # Mirror horizontally on back so +X left stays visually left when seen from behind
                u = 0.52 + 0.46 * (1.0 - tx)
            v = 0.02 + 0.96 * tz
            loop[uv_lay].uv = (u, v)

    bm.to_mesh(me)
    bm.free()


# ------------------------------------------------------------------ 3D Body Sculpting (Curvy Female & Stylized Male)

def _rounded_rect_ring(bm, z, rx, ry_front, ry_back, corner_r=0.22, n_corner=3, bust_push=0.0, edge_subdivs=5):
    """Build smooth beveled cross-section ring at height z with intermediate edge verts for clean open-front cuts."""
    pts = []
    # Corners: (+X,+Y) FR, (-X,+Y) FL, (-X,-Y) BL, (+X,-Y) BR
    cr_x = min(corner_r, rx * 0.85)
    cr_f = min(corner_r, ry_front * 0.85)
    cr_b = min(corner_r, ry_back * 0.85)

    def _pt(px, py):
        if bust_push != 0.0 and py > 0:
            arch = max(0.0, 1.0 - (abs(px) / max(0.1, rx)) ** 1.6)
            py += bust_push * arch * (0.55 + 0.45 * abs(math.cos(px * 3.2)))
        return bm.verts.new((px, py, z))

    # 1. Right side (+X) back -> front
    for k in range(1, edge_subdivs):
        t = k / float(edge_subdivs)
        pts.append(_pt(rx, - (ry_back - cr_b) + t * ((ry_front - cr_f) + (ry_back - cr_b))))
    # 2. FR corner
    for k in range(n_corner + 1):
        ang = 0.0 + (math.pi * 0.5) * k / max(1, n_corner)
        pts.append(_pt((rx - cr_x) + cr_x * math.cos(ang), (ry_front - cr_f) + cr_f * math.sin(ang)))
    # 3. Front face (+Y) right -> left (+X -> -X)
    for k in range(1, edge_subdivs):
        t = k / float(edge_subdivs)
        pts.append(_pt((rx - cr_x) * (1.0 - 2.0 * t), ry_front))
    # 4. FL corner
    for k in range(n_corner + 1):
        ang = math.pi * 0.5 + (math.pi * 0.5) * k / max(1, n_corner)
        pts.append(_pt(-(rx - cr_x) + cr_x * math.cos(ang), (ry_front - cr_f) + cr_f * math.sin(ang)))
    # 5. Left side (-X) front -> back
    for k in range(1, edge_subdivs):
        t = k / float(edge_subdivs)
        pts.append(_pt(-rx, (ry_front - cr_f) - t * ((ry_front - cr_f) + (ry_back - cr_b))))
    # 6. BL corner
    for k in range(n_corner + 1):
        ang = math.pi + (math.pi * 0.5) * k / max(1, n_corner)
        pts.append(_pt(-(rx - cr_x) + cr_x * math.cos(ang), -(ry_back - cr_b) + cr_b * math.sin(ang)))
    # 7. Back face (-Y) left -> right (-X -> +X)
    for k in range(1, edge_subdivs):
        t = k / float(edge_subdivs)
        pts.append(_pt(-(rx - cr_x) * (1.0 - 2.0 * t), -ry_back))
    # 8. BR corner
    for k in range(n_corner + 1):
        ang = math.pi * 1.5 + (math.pi * 0.5) * k / max(1, n_corner)
        pts.append(_pt((rx - cr_x) + cr_x * math.cos(ang), -(ry_back - cr_b) + cr_b * math.sin(ang)))
    return pts


def build_lofted_part(name, rings_spec, corner_r=0.20, n_corner=3, smooth=True):
    """Loft smooth closed 3D body part from [(z, rx, ry_front, ry_back, bust_push), ...]."""
    # Dense vertical rings so open-front jackets, tee scoops & sleeve hems cut cleanly without blocky gaps
    zs = [rings_spec[0][0]]
    res_rings = [rings_spec[0]]
    for i in range(len(rings_spec) - 1):
        a, b = rings_spec[i], rings_spec[i + 1]
        steps = max(1, int(round(abs(b[0] - a[0]) / 0.12)))
        for s in range(1, steps + 1):
            t = s / float(steps)
            res_rings.append(tuple(a[k] * (1.0 - t) + b[k] * t for k in range(len(a))))
    bm = bmesh.new()
    rings = [_rounded_rect_ring(bm, z, rx, rf, rb, corner_r, n_corner, bp)
             for (z, rx, rf, rb, bp) in res_rings]
    m = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    # Bottom & top caps (with center pole vertex for ultra-clean shading)
    bot_c = bm.verts.new((0.0, 0.0, rings_spec[0][0]))
    for j in range(m):
        jn = (j + 1) % m
        bm.faces.new((bot_c, rings[0][jn], rings[0][j]))
    top_c = bm.verts.new((0.0, 0.0, rings_spec[-1][0]))
    for j in range(m):
        jn = (j + 1) % m
        bm.faces.new((top_c, rings[-1][j], rings[-1][jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = _new_mesh_obj(name, bm, smooth=smooth)
    return ob


def build_body_meshes_for(char_name, skin_hex, out_dir, base_parts):
    """Create sculpted Torso/Arms/Legs + Head geometry & cleanly painted skin `body.png`."""
    # Female tier classification
    is_curvy_girl = char_name in ("mia", "zoe")
    is_teen_girl = (char_name == "lily")
    is_woman = char_name in ("mom", "grandma")
    is_max = (char_name == "max")

    # Proportions in stud units (z in [-1.0, +1.0])
    if is_curvy_girl:
        # Natural Roblox Woman curvy proportions: tapered upper shoulders, full chest width where bust sits,
        # smooth slim stomach/waist (not pinched artificially), natural curved hips.
        torso_rings = [
            (-1.00, 0.74, 0.42, 0.43, 0.00),
            (-0.74, 0.73, 0.42, 0.43, 0.00),   # hips
            (-0.42, 0.58, 0.34, 0.33, 0.00),   # slim feminine waist/stomach
            (-0.14, 0.61, 0.36, 0.34, 0.03),   # smooth upper stomach / rib blend
            (0.22,  0.73, 0.42, 0.37, 0.11),   # underbust -> bust curve
            (0.46,  0.76, 0.44, 0.38, 0.14),   # full shoulder-wide bust line
            (0.74,  0.74, 0.40, 0.37, 0.04),   # rounded shoulder slope (slightly narrower than bust!)
            (0.98,  0.64, 0.35, 0.35, 0.00),   # graceful neck/collarbone top
        ]
        arm_rx, arm_ry = 0.28, 0.32
        arm_pivot_x = 0.75
        leg_rx, leg_ry = 0.36, 0.39
        leg_x = 0.38
        torso_corner, limb_corner = 0.18, 0.12
    elif is_teen_girl:
        torso_rings = [
            (-1.00, 0.75, 0.42, 0.43, 0.00),
            (-0.70, 0.74, 0.42, 0.42, 0.00),
            (-0.36, 0.62, 0.36, 0.35, 0.00),   # slim teen waist
            (0.08,  0.69, 0.40, 0.37, 0.07),
            (0.48,  0.76, 0.43, 0.39, 0.09),   # chest line
            (0.78,  0.74, 0.40, 0.38, 0.02),   # sloped shoulders
            (0.98,  0.66, 0.36, 0.36, 0.00),
        ]
        arm_rx, arm_ry = 0.30, 0.34
        arm_pivot_x = 0.76
        leg_rx, leg_ry = 0.37, 0.40
        leg_x = 0.39
        torso_corner, limb_corner = 0.17, 0.12
    elif is_woman:
        torso_rings = [
            (-1.00, 0.84, 0.45, 0.45, 0.00),
            (-0.45, 0.72, 0.39, 0.39, 0.00),
            (0.15,  0.78, 0.43, 0.41, 0.05),
            (0.68,  0.87, 0.45, 0.43, 0.04),
            (0.99,  0.78, 0.41, 0.41, 0.00),
        ]
        arm_rx, arm_ry = 0.37, 0.41
        arm_pivot_x = 0.87
        leg_rx, leg_ry = 0.43, 0.45
        leg_x = 0.44
        torso_corner, limb_corner = 0.14, 0.11
    else:
        # Clean stylized beveled male R6 proportions (broad shoulders, clean waist)
        sx = 1.03 if is_max else 0.98
        torso_rings = [
            (-1.00, 0.94 * sx, 0.48, 0.48, 0.00),
            (-0.35, 0.92 * sx, 0.46, 0.46, 0.00),
            (0.35,  0.96 * sx, 0.48, 0.47, 0.02),
            (0.86,  0.98 * sx, 0.48, 0.48, 0.00),
            (1.00,  0.92 * sx, 0.45, 0.45, 0.00),
        ]
        arm_rx, arm_ry = 0.46, 0.47
        arm_pivot_x = 0.98 * sx
        leg_rx, leg_ry = 0.47, 0.48
        leg_x = 0.49 * sx
        torso_corner, limb_corner = 0.10, 0.09

    # Build slim/beveled arms & legs
    arm_rings = [
        (-0.98, arm_rx * 0.92, arm_ry * 0.92, arm_ry * 0.92, 0.0),
        (-0.40, arm_rx * 0.96, arm_ry * 0.96, arm_ry * 0.96, 0.0),
        (0.45,  arm_rx,        arm_ry,        arm_ry,        0.0),
        (0.92,  arm_rx * 0.96, arm_ry * 0.96, arm_ry * 0.96, 0.0),
        (1.00,  arm_rx * 0.86, arm_ry * 0.86, arm_ry * 0.86, 0.0),
    ]
    leg_rings = [
        (-0.98, leg_rx * 0.86, leg_ry * 0.86, leg_ry * 0.86, 0.0),
        (-0.35, leg_rx * 0.92, leg_ry * 0.92, leg_ry * 0.92, 0.0),
        (0.45,  leg_rx,        leg_ry,        leg_ry,        0.0),
        (0.98,  leg_rx * 0.98, leg_ry * 0.98, leg_ry * 0.98, 0.0),
    ]

    torso_ob = build_lofted_part(f"{char_name}_Torso_mesh", torso_rings, torso_corner, n_corner=3, smooth=True)
    larm_ob = build_lofted_part(f"{char_name}_LArm_mesh", arm_rings, limb_corner, n_corner=3, smooth=True)
    rarm_ob = build_lofted_part(f"{char_name}_RArm_mesh", arm_rings, limb_corner, n_corner=3, smooth=True)
    lleg_ob = build_lofted_part(f"{char_name}_LLeg_mesh", leg_rings, limb_corner, n_corner=3, smooth=True)
    rleg_ob = build_lofted_part(f"{char_name}_RLeg_mesh", leg_rings, limb_corner, n_corner=3, smooth=True)

    for ob in (torso_ob, larm_ob, rarm_ob, lleg_ob, rleg_ob):
        add_planar_split_uvs(ob)

    # Export each part cleanly into R6 schema
    def to_part(ob, center, pivot, parent):
        g = export_blender_obj_to_rbx(ob, part="Torso")
        return dict(center=list(center), pivot=list(pivot), parent=parent, texture="body.png",
                    verts=g["verts"], normals=g["normals"], uvs=g["uvs"], faces=g["faces"])

    arm_cx = arm_pivot_x + arm_rx + 0.02
    parts = {
        "Head": json.loads(json.dumps(base_parts["Head"])),
        "Torso": to_part(torso_ob, (0, 0, 0), (0, 0, 0), None),
        "Left Arm": to_part(larm_ob, (-arm_cx, 0, 0), (-arm_pivot_x, 0.5, 0), "Torso"),
        "Right Arm": to_part(rarm_ob, (arm_cx, 0, 0), (arm_pivot_x, 0.5, 0), "Torso"),
        "Left Leg": to_part(lleg_ob, (-leg_x, -2.0, 0), (-leg_x, -1.0, 0), "Torso"),
        "Right Leg": to_part(rleg_ob, (leg_x, -2.0, 0), (leg_x, -1.0, 0), "Torso"),
    }
    parts["Head"]["color"] = rgb_f(skin_hex)

    # Clean skin atlas with subtle anatomical waist/collarbone/belly shading (512x512 crisp RGBA)
    scol = rgb_255(skin_hex)
    W, H = 512, 512
    atlas = np.ones((H, W, 3), dtype=np.float64) * scol[None, None, :]
    yy, xx = np.mgrid[0:H, 0:W]
    u = xx / float(W)
    v = 1.0 - yy / float(H)
    # Soft gradient depth shading + cute subtle navel dot on front center midriff
    v_shade = 0.96 + 0.04 * v
    atlas *= v_shade[:, :, None]
    if is_curvy_girl or is_teen_girl:
        # Subtle collarbone highlight & cute delicate midriff navel dimple on front Torso UV (u ~ 0.25)
        navel = (np.hypot((u - 0.25) * 2.2, v - 0.28) < 0.011)
        atlas[navel] *= 0.82
    rgba = np.dstack([np.clip(atlas, 0, 1), np.ones((H, W), dtype=np.float64)])
    save_rgba_png((rgba * 255 + 0.5).astype(np.uint8), os.path.join(out_dir, "body.png"))

    dims = dict(
        torso_ob=torso_ob, larm_ob=larm_ob, rarm_ob=rarm_ob, lleg_ob=lleg_ob, rleg_ob=rleg_ob,
        torso_rings=torso_rings, arm_rx=arm_rx, arm_ry=arm_ry, leg_rx=leg_rx, leg_ry=leg_ry,
        is_girl=(is_curvy_girl or is_teen_girl), is_curvy=is_curvy_girl,
    )
    return parts, dims


# ------------------------------------------------------------------ 3D Garment & Shoe Sculptors

def make_garment_shell_fn(name, ref_obj, face_keep_fn, inflate=0.045, flare_bot=0.0, flare_z_span=0.55,
                          z_min_ref=-1.0, thickness=0.028, smooth=True, subsurf=0):
    """Build contoured 3D garment shell directly from body geometry using custom per-face predicate."""
    me_copy = ref_obj.data.copy()
    ob = bpy.data.objects.new(name, me_copy)
    bpy.context.scene.collection.objects.link(ob)

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    keep = set(f for f in bm.faces if face_keep_fn(f, f.calc_center_median()))
    del_faces = [f for f in bm.faces if f not in keep]
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    bm.normal_update()

    for v in bm.verts:
        n = v.normal.copy()
        flare = 0.0
        if flare_bot != 0.0 and v.co.z < z_min_ref + flare_z_span:
            t = max(0.0, min(1.0, (z_min_ref + flare_z_span - v.co.z) / flare_z_span))
            flare = flare_bot * (t * t)
        v.co += Vector((n.x * (inflate + flare), n.y * (inflate + flare), 0.0))

    bm.to_mesh(ob.data)
    bm.free()
    add_planar_split_uvs(ob)

    if subsurf > 0:
        smod = ob.modifiers.new("Sub", "SUBSURF")
        smod.levels = subsurf
    if thickness > 0.0:
        mod = ob.modifiers.new("Solid", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = 0.45
        mod.use_rim = True
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def make_garment_shell(name, ref_obj, z_min, z_max, inflate=0.05, flare_bot=0.0, flare_z_span=0.55,
                       open_front_half_x=None, top_scoop=0.0, thickness=0.028, smooth=True):
    """Build real 3D layered garment shell directly from a sculpted body part mesh!"""
    me_copy = ref_obj.data.copy()
    ob = bpy.data.objects.new(name, me_copy)
    bpy.context.scene.collection.objects.link(ob)

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Select side wall faces whose vertical center lies inside [z_min, z_max] (exclude top/bottom caps!)
    bm.normal_update()
    keep = set()
    for f in bm.faces:
        if abs(f.normal.z) > 0.72:
            continue
        fc = f.calc_center_median()
        if z_min <= fc.z <= z_max:
            if open_front_half_x is not None and fc.y > 0.05 and abs(fc.x) < open_front_half_x:
                continue
            if top_scoop > 0.0 and fc.y > 0.05 and fc.z > z_max - top_scoop * (1.0 - min(1.0, abs(fc.x) / 0.55) ** 2):
                continue
            keep.add(f)

    del_faces = [f for f in bm.faces if f not in keep]
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")

    # Remove loose verts
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    bm.normal_update()

    # Push outward along smooth normals + optional bell flare at bottom hem (for baggy cargos / warmers!)
    for v in bm.verts:
        n = v.normal.copy()
        flare = 0.0
        if flare_bot != 0.0 and v.co.z < z_min + flare_z_span:
            t = max(0.0, min(1.0, (z_min + flare_z_span - v.co.z) / flare_z_span))
            flare = flare_bot * (t * t)
        v.co += Vector((n.x * (inflate + flare), n.y * (inflate + flare), 0.0))

    bm.to_mesh(ob.data)
    bm.free()

    add_planar_split_uvs(ob)

    if thickness > 0.0:
        mod = ob.modifiers.new("Solid", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = 0.35
        mod.use_rim = True

    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def make_3d_pleated_skirt(name, waist_rx, waist_ry, hip_rx, hip_ry, z_top, z_bot, pleats=14, flare=0.22):
    """Build genuine 3D flared accordion-pleated mini-skirt shell with crisp UVs."""
    bm = bmesh.new()
    segs = pleats * 4
    rings_z = [z_top, 0.5 * (z_top + z_bot), z_bot]
    rings = []
    for k, z in enumerate(rings_z):
        t = k / 2.0
        rx = waist_rx * (1.0 - t) + (hip_rx + flare) * t
        ry = waist_ry * (1.0 - t) + (hip_ry + flare * 0.9) * t
        ring = []
        for i in range(segs):
            ang = 2 * math.pi * i / segs
            pleat = (0.015 + 0.055 * t) * math.sin(i * 2 * math.pi / 4.0)
            px = (rx + pleat) * math.cos(ang)
            py = (ry + pleat) * math.sin(ang)
            ring.append(bm.verts.new((px, py, z)))
        rings.append(ring)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = _new_mesh_obj(name, bm, smooth=True)
    add_planar_split_uvs(ob)
    mod = ob.modifiers.new("Solid", "SOLIDIFY")
    mod.thickness = 0.032
    mod.offset = 0.5
    return ob


def make_3d_sneaker_meshes(prefix, part, aid_base, rx, ry, z_sole_bot=-1.04,
                           upper_hex="#181920", sole_hex="#f4f5f8", accent_hex="#ffffff",
                           lace_hex="#ffffff", star_on_toe=False):
    """Build multi-part sculpted chunky 3D Roblox sneaker: sole + upper + padded tongue + laces."""
    accs = []
    # 1. Chunky sculpted white rubber sole + rounded toe bumper (protruding forward along +Y!)
    sole_rx = rx + 0.12
    sole_ry_f = ry + 0.28
    sole_ry_b = ry + 0.11
    sole_ob = build_lofted_part(
        f"{prefix}_sole",
        [
            (z_sole_bot,          sole_rx * 0.96, sole_ry_f * 0.94, sole_ry_b * 0.94, 0.0),
            (z_sole_bot + 0.08,   sole_rx,        sole_ry_f,        sole_ry_b,        0.04),
            (z_sole_bot + 0.17,   sole_rx * 0.98, sole_ry_f * 0.98, sole_ry_b * 0.98, 0.02),
        ],
        corner_r=0.19, n_corner=3, smooth=True
    )
    # Shift shoe center subtly forward (+Y) so chunky toe box sits out in front like reference!
    sole_ob.location.y = 0.08
    bpy.context.view_layer.update()
    accs.append(export_blender_obj_to_rbx(sole_ob, part=part, name=f"{prefix}Sole", aid=aid_base, tint_hex=sole_hex))

    # 2. Sculpted sneaker upper + puffy ankle collar
    up_ob = build_lofted_part(
        f"{prefix}_upper",
        [
            (z_sole_bot + 0.15, sole_rx * 0.94, sole_ry_f * 0.94, sole_ry_b * 0.94, 0.02),
            (z_sole_bot + 0.30, sole_rx * 0.90, sole_ry_f * 0.86, sole_ry_b * 0.92, 0.02),
            (z_sole_bot + 0.44, sole_rx * 0.84, sole_ry_f * 0.66, sole_ry_b * 0.88, 0.00),
        ],
        corner_r=0.17, n_corner=3, smooth=True
    )
    up_ob.location.y = 0.07
    bpy.context.view_layer.update()
    accs.append(export_blender_obj_to_rbx(up_ob, part=part, name=f"{prefix}Upper", aid=aid_base + 1, tint_hex=upper_hex))

    # 3. Raised toe vamp accent / shoe tongue & 3D crisscross shoelaces
    bm_l = bmesh.new()
    for lz, ly in ((z_sole_bot + 0.28, sole_ry_f * 0.82 + 0.08),
                   (z_sole_bot + 0.35, sole_ry_f * 0.72 + 0.08),
                   (z_sole_bot + 0.41, sole_ry_f * 0.62 + 0.08)):
        mat = Matrix.Translation((0.0, ly, lz)) @ Matrix.Scale(sole_rx * 0.44, 4, (1, 0, 0)) @ \
              Matrix.Scale(0.032, 4, (0, 1, 0)) @ Matrix.Scale(0.022, 4, (0, 0, 1))
        bmesh.ops.create_cube(bm_l, size=2.0, matrix=mat)
    lace_ob = _new_mesh_obj(f"{prefix}_laces", bm_l, smooth=True)
    bevel = lace_ob.modifiers.new("Bevel", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 2
    accs.append(export_blender_obj_to_rbx(lace_ob, part=part, name=f"{prefix}Laces", aid=aid_base + 2, tint_hex=lace_hex))

    if star_on_toe:
        accs.append(_make_star_obj(f"{prefix}ToeStar", part, aid_base + 3,
                                   pos=(0.0, sole_ry_f * 0.88 + 0.07, z_sole_bot + 0.24),
                                   r_out=0.14, r_in=0.06, depth=0.035, tint_hex=accent_hex, rot_x=65))
    return accs


# ------------------------------------------------------------------ 3D Small Props, Chains, Necklaces, Charms, Stars

def _curve_tube_mesh(name, pts_blender, radius=0.024, res_u=12, bevel_res=3, taper_pts=None):
    """Build silky smooth 3D tube along Blender points (used for wallet chains, necklaces, hair locks, drawstrings!)."""
    cd = bpy.data.curves.new(name + "_cur", "CURVE")
    cd.dimensions = "3D"
    cd.resolution_u = res_u
    cd.bevel_depth = radius
    cd.bevel_resolution = bevel_res
    cd.use_fill_caps = True
    sp = cd.splines.new("NURBS")
    sp.points.add(len(pts_blender) - 1)
    for i, pt in enumerate(pts_blender):
        r_mult = pt[3] if len(pt) > 3 else 1.0
        sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        sp.points[i].radius = r_mult
    sp.use_endpoint_u = True
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def _make_star_obj(name, part, aid, pos, r_out=0.14, r_in=0.06, depth=0.04, tint_hex="#ffffff",
                   rot_x=0.0, rot_y=0.0, rot_z=0.0):
    bm = bmesh.new()
    v_f = bm.verts.new((0, depth * 0.5, 0))
    v_b = bm.verts.new((0, -depth * 0.5, 0))
    ring_f, ring_b = [], []
    for k in range(10):
        ang = math.pi * 0.5 + k * math.pi / 5.0
        r = r_out if k % 2 == 0 else r_in
        ring_f.append(bm.verts.new((r * math.cos(ang), depth * 0.5, r * math.sin(ang))))
        ring_b.append(bm.verts.new((r * math.cos(ang), -depth * 0.5, r * math.sin(ang))))
    for k in range(10):
        kn = (k + 1) % 10
        bm.faces.new((v_f, ring_f[kn], ring_f[k]))
        bm.faces.new((v_b, ring_b[k], ring_b[kn]))
        bm.faces.new((ring_f[k], ring_f[kn], ring_b[kn], ring_b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = _new_mesh_obj(name, bm, smooth=False)
    ob.location = pos
    ob.rotation_euler = (math.radians(rot_x), math.radians(rot_y), math.radians(rot_z))
    bpy.context.view_layer.update()
    return export_blender_obj_to_rbx(ob, part=part, name=name, aid=aid, tint_hex=tint_hex)


def _make_3d_bow_mesh(name, part, aid, pos, scale=1.0, tint_hex="#15161b", rot_deg=(0, 0, 0)):
    """Build smooth rounded 3D satin ribbon bow (knot + sculpted loops + draped tails)."""
    bm = bmesh.new()
    s = scale
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.055 * s,
                              matrix=Matrix.Scale(0.8, 4, (0, 1, 0)))
    for side in (-1, 1):
        # Sculpted oval teardrop loop
        mat_l = Matrix.Translation((side * 0.14 * s, 0.0, 0.02 * s)) @ \
                Matrix.Rotation(math.radians(side * 16), 4, "Y") @ \
                Matrix.Scale(0.11 * s, 4, (1, 0, 0)) @ Matrix.Scale(0.045 * s, 4, (0, 1, 0)) @ \
                Matrix.Scale(0.075 * s, 4, (0, 0, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1.0, matrix=mat_l)
        # Trailing ribbon tail
        mat_t = Matrix.Translation((side * 0.08 * s, 0.015 * s, -0.11 * s)) @ \
                Matrix.Rotation(math.radians(-side * 24), 4, "Y") @ \
                Matrix.Scale(0.032 * s, 4, (1, 0, 0)) @ Matrix.Scale(0.016 * s, 4, (0, 1, 0)) @ \
                Matrix.Scale(0.11 * s, 4, (0, 0, 1))
        bmesh.ops.create_cube(bm, size=2.0, matrix=mat_t)
    ob = _new_mesh_obj(name, bm, smooth=True)
    ob.location = pos
    ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.view_layer.update()
    return export_blender_obj_to_rbx(ob, part=part, name=name, aid=aid, tint_hex=tint_hex)


def make_3d_necklace_accs(name_pfx, torso_rings, y_top, dip, pendant_kind, aid_base, is_girl=False):
    """Build smooth 3D silver chain necklace wrapping collarbone + sculpted 3D cross/heart/medallion/pearls."""
    # Find chest front Y surface near y_top and dip center
    rx_at_neck = 0.56 if is_girl else 0.72
    ry_f = torso_rings[-2][2] + (torso_rings[-2][4] if len(torso_rings[-2]) > 4 else 0.0) + 0.055
    accs = []
    if pendant_kind == "pearls":
        bm = bmesh.new()
        for k in range(-7, 8):
            t = k / 7.0
            px = rx_at_neck * 0.72 * t
            pz = y_top - dip * (1.0 - t * t)
            py = ry_f * math.sqrt(max(0.15, 1.0 - (t * 0.55) ** 2))
            bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.045,
                                      matrix=Matrix.Translation((px, py, pz)))
        ob = _new_mesh_obj(f"{name_pfx}_pearls", bm, smooth=True)
        accs.append(export_blender_obj_to_rbx(ob, part="Torso", name=f"{name_pfx}Pearls", aid=aid_base, tint_hex="#f7f6f1"))
        return accs

    # Smooth curved chain necklace wrapping front collar & sides of neck
    pts = []
    for k in range(13):
        t = -1.0 + 2.0 * k / 12.0
        px = rx_at_neck * 0.62 * t
        pz = y_top - dip * (1.0 - t * t)
        py = (torso_rings[-1][2] + 0.06) * math.sqrt(max(0.1, 1.0 - (t * 0.6) ** 2)) + 0.08 * (1.0 - abs(t))
        pts.append((px, py, pz, 1.0))
    ch_ob = _curve_tube_mesh(f"{name_pfx}_chain", pts, radius=0.017)
    accs.append(export_blender_obj_to_rbx(ch_ob, part="Torso", name=f"{name_pfx}Chain", aid=aid_base, tint_hex="#dfe5ee"))

    # Pendant hanging cleanly at front bottom of chain
    py_pend = pts[6][1] + 0.01
    pz_pend = y_top - dip - 0.11
    bm_p = bmesh.new()
    if pendant_kind == "cross":
        bmesh.ops.create_cube(bm_p, size=2.0, matrix=Matrix.Translation((0, py_pend, pz_pend)) @
                              Matrix.Scale(0.022, 4, (1, 0, 0)) @ Matrix.Scale(0.016, 4, (0, 1, 0)) @ Matrix.Scale(0.11, 4, (0, 0, 1)))
        bmesh.ops.create_cube(bm_p, size=2.0, matrix=Matrix.Translation((0, py_pend, pz_pend + 0.035)) @
                              Matrix.Scale(0.078, 4, (1, 0, 0)) @ Matrix.Scale(0.016, 4, (0, 1, 0)) @ Matrix.Scale(0.020, 4, (0, 0, 1)))
    elif pendant_kind == "heart":
        for sx in (-1, 1):
            bmesh.ops.create_uvsphere(bm_p, u_segments=10, v_segments=8, radius=0.038,
                                      matrix=Matrix.Translation((sx * 0.026, py_pend, pz_pend + 0.03)))
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=10, radius1=0.055, radius2=0.005, depth=0.08,
                              matrix=Matrix.Translation((0, py_pend, pz_pend - 0.01)) @ Matrix.Scale(0.45, 4, (0, 1, 0)) @ Matrix.Rotation(math.pi, 4, "X"))
    else:  # medallion
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=14, radius1=0.065, radius2=0.065, depth=0.025,
                              matrix=Matrix.Translation((0, py_pend, pz_pend + 0.01)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    p_ob = _new_mesh_obj(f"{name_pfx}_pend", bm_p, smooth=True)
    bev = p_ob.modifiers.new("Bev", "BEVEL")
    bev.width = 0.006
    accs.append(export_blender_obj_to_rbx(p_ob, part="Torso", name=f"{name_pfx}Pendant", aid=aid_base + 1, tint_hex="#eef3fa"))
    return accs


def make_3d_belt_and_chains(name_pfx, waist_rx, waist_ry, z_belt, aid_base, buckle_hex="#d8dce4",
                            grommets=False, wallet_chains=True, red_strap=False, charm=None):
    """Build real 3D belt hugging torso/hips + 3D metal buckle + 3D catenary wallet chains + 3D charms."""
    accs = []
    # Belt band as smooth closed oval ring
    bm = bmesh.new()
    segs = 28
    rings = []
    for z in (z_belt - 0.068, z_belt + 0.068):
        ring = []
        for i in range(segs):
            ang = 2 * math.pi * i / segs
            # Slightly boxy rounded rectangle oval to hug Roblox R6/Woman hips seamlessly
            ca, sa = math.cos(ang), math.sin(ang)
            ex = math.copysign(abs(ca) ** 0.72, ca)
            ey = math.copysign(abs(sa) ** 0.72, sa)
            ring.append(bm.verts.new((waist_rx * ex, waist_ry * ey, z)))
        rings.append(ring)
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((rings[0][i], rings[0][inext], rings[1][inext], rings[1][i]))
    b_ob = _new_mesh_obj(f"{name_pfx}_belt", bm, smooth=True)
    sol = b_ob.modifiers.new("Sol", "SOLIDIFY")
    sol.thickness = 0.045
    sol.offset = 0.8
    accs.append(export_blender_obj_to_rbx(b_ob, part="Torso", name=f"{name_pfx}Belt", aid=aid_base, tint_hex="#18191f"))

    # 3D metallic belt buckle on front center (+Y)
    bm_bk = bmesh.new()
    by_f = waist_ry + 0.05
    bmesh.ops.create_cube(bm_bk, size=2.0, matrix=Matrix.Translation((0, by_f, z_belt)) @
                          Matrix.Scale(0.14, 4, (1, 0, 0)) @ Matrix.Scale(0.025, 4, (0, 1, 0)) @ Matrix.Scale(0.095, 4, (0, 0, 1)))
    if grommets:
        for gx_s in (-0.52, -0.32, 0.32, 0.52):
            bmesh.ops.create_uvsphere(bm_bk, u_segments=8, v_segments=6, radius=0.022,
                                      matrix=Matrix.Translation((gx_s * waist_rx, by_f * 0.92, z_belt)))
    bk_ob = _new_mesh_obj(f"{name_pfx}_buckle", bm_bk, smooth=True)
    accs.append(export_blender_obj_to_rbx(bk_ob, part="Torso", name=f"{name_pfx}Buckle", aid=aid_base + 1, tint_hex=buckle_hex))

    # Double curved 3D catenary wallet chains draping off viewer-right hip (-X in Blender!)
    if wallet_chains:
        for k, (drop, z_off, rad) in enumerate(((0.34, 0.0, 0.016), (0.48, -0.02, 0.014))):
            pts = []
            for i in range(9):
                t = i / 8.0
                ang = math.radians(-110 + t * 80)  # wraps from front-right (-X,+Y) around to outer side (-X,0)
                ex = math.copysign(abs(math.cos(ang)) ** 0.72, math.cos(ang))
                ey = math.copysign(abs(math.sin(ang)) ** 0.72, math.sin(ang))
                px = (waist_rx + 0.08) * ex
                py = (waist_ry + 0.07) * ey
                pz = z_belt - drop * math.sin(t * math.pi) + z_off
                pts.append((-abs(px) * 0.96 if i < 4 else px, abs(py) if i < 5 else py, pz, 1.0))
            # Explicit crisp hip arc on -X (viewer right) from front hip (-0.30*rx, +ry) -> side (-rx-0.06, -0.05)
            arc_pts = []
            for i in range(9):
                t = i / 8.0
                px = -waist_rx * (0.28 + 0.76 * t) - 0.04 * math.sin(t * math.pi)
                py = waist_ry * math.cos(t * math.pi * 0.55) + 0.06
                pz = z_belt - drop * math.sin(t * math.pi)
                arc_pts.append((px, py, pz, 1.0))
            c_ob = _curve_tube_mesh(f"{name_pfx}_chain_{k}", arc_pts, radius=rad)
            accs.append(export_blender_obj_to_rbx(c_ob, part="Torso", name=f"{name_pfx}WChain{k}", aid=aid_base + 2 + k, tint_hex="#e2e7f0"))

    # Hanging 3D red leather strap on viewer-left hip (+X in Blender, Shxeesh)
    if red_strap:
        pts_s = [
            (waist_rx * 0.68, waist_ry + 0.05, z_belt - 0.02, 1.0),
            (waist_rx * 0.76, waist_ry + 0.08, z_belt - 0.34, 1.0),
            (waist_rx * 0.80, waist_ry + 0.07, z_belt - 0.68, 0.85),
        ]
        st_ob = _curve_tube_mesh(f"{name_pfx}_rstrap", pts_s, radius=0.042)
        accs.append(export_blender_obj_to_rbx(st_ob, part="Torso", name=f"{name_pfx}RedStrap", aid=aid_base + 5, tint_hex="#e61e24"))

    # 3D Hanging Charm (bunny head for Zoe, silver star for Mia)
    if charm == "star":
        accs.append(_make_star_obj(f"{name_pfx}BeltStar", "Torso", aid_base + 6,
                                   pos=(-waist_rx * 0.74, waist_ry + 0.09, z_belt - 0.30),
                                   r_out=0.11, r_in=0.048, depth=0.032, tint_hex="#eef2f8"))
    elif charm == "bunny":
        cx, cy, cz = -waist_rx * 0.74, waist_ry + 0.11, z_belt - 0.34
        bm_b = bmesh.new()
        bmesh.ops.create_uvsphere(bm_b, u_segments=12, v_segments=10, radius=0.095,
                                  matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Scale(1.1, 4, (1, 0, 0)) @ Matrix.Scale(0.75, 4, (0, 1, 0)))
        for sx in (-1, 1):
            bmesh.ops.create_uvsphere(bm_b, u_segments=10, v_segments=8, radius=1.0,
                                      matrix=Matrix.Translation((cx + sx * 0.048, cy, cz + 0.12)) @ Matrix.Rotation(math.radians(-sx * 12), 4, "Y") @
                                      Matrix.Scale(0.028, 4, (1, 0, 0)) @ Matrix.Scale(0.024, 4, (0, 1, 0)) @ Matrix.Scale(0.085, 4, (0, 0, 1)))
        bun_ob = _new_mesh_obj(f"{name_pfx}_bunny", bm_b, smooth=True)
        accs.append(export_blender_obj_to_rbx(bun_ob, part="Torso", name=f"{name_pfx}BunnyHead", aid=aid_base + 6, tint_hex="#f7f8fc"))
        bm_e = bmesh.new()
        for sx in (-1, 1):
            bmesh.ops.create_uvsphere(bm_e, u_segments=8, v_segments=6, radius=0.014,
                                      matrix=Matrix.Translation((cx + sx * 0.035, cy + 0.068, cz + 0.01)))
        eye_ob = _new_mesh_obj(f"{name_pfx}_bunnyeyes", bm_e, smooth=True)
        accs.append(export_blender_obj_to_rbx(eye_ob, part="Torso", name=f"{name_pfx}BunnyEyes", aid=aid_base + 7, tint_hex="#18191f"))
    return accs


# ------------------------------------------------------------------ 3D Hair & Headwear Builders

def make_smooth_curve_hair(name, strands_spec, hex_color, aid, dome_r=0.64, dome_z=0.14):
    """Build silky smooth multi-strand hair (dome cap + NURBS curved tapered ribbon locks)."""
    # Smooth scalp cap covering dome cleanly with zero exposed boxy head corners
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0,
                              matrix=Matrix.Translation((0.0, -0.05, dome_z)) @
                              Matrix.Scale(dome_r, 4, (1, 0, 0)) @
                              Matrix.Scale(dome_r * 1.04, 4, (0, 1, 0)) @
                              Matrix.Scale(dome_r * 0.90, 4, (0, 0, 1)))
    # Trim bottom under eye-line on front face so scalp cap never covers eyebrows/eyes
    for v in bm.verts:
        if v.co.y > 0.25 and v.co.z < 0.30:
            v.co.z = 0.30
    dome_ob = _new_mesh_obj(f"{name}_dome", bm, smooth=True)

    objs = [dome_ob]
    # Add each curved smooth hair lock with tapered elliptical cross section
    prof = bpy.data.curves.new(f"{name}_prof", "CURVE")
    prof.dimensions = "2D"
    psp = prof.splines.new("NURBS")
    psp.points.add(5)
    # Flat wide soft ribbon profile
    for i, (px, py) in enumerate(((-0.18, 0.0), (-0.10, 0.06), (0.10, 0.06), (0.18, 0.0), (0.10, -0.05), (-0.10, -0.05))):
        psp.points[i].co = (px, py, 0.0, 1.0)
    psp.use_cyclic_u = True
    prof_ob = bpy.data.objects.new(f"{name}_prof_ob", prof)
    bpy.context.scene.collection.objects.link(prof_ob)

    for idx, pts in enumerate(strands_spec):
        cd = bpy.data.curves.new(f"{name}_s{idx}", "CURVE")
        cd.dimensions = "3D"
        cd.resolution_u = 10
        cd.bevel_mode = "OBJECT"
        cd.bevel_object = prof_ob
        cd.use_fill_caps = True
        sp = cd.splines.new("NURBS")
        sp.points.add(len(pts) - 1)
        for j, (bx, by, bz, rad) in enumerate(pts):
            sp.points[j].co = (bx, by, bz, 1.0)
            sp.points[j].radius = rad
        sp.use_endpoint_u = True
        sob = bpy.data.objects.new(f"{name}_strand_{idx}", cd)
        bpy.context.scene.collection.objects.link(sob)
        objs.append(sob)

    bpy.context.view_layer.update()
    # Merge dome + strands into one clean mesh via depsgraph
    bm_all = bmesh.new()
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        m = bpy.data.meshes.new_from_object(ev)
        bm_all.from_mesh(m)
        bpy.data.meshes.remove(m)
    merged_ob = _new_mesh_obj(f"{name}_merged", bm_all, smooth=True)
    return merged_ob, export_blender_obj_to_rbx(merged_ob, part="Head", name=name, aid=aid, tint_hex=hex_color)


def make_mia_hair_and_headphones(out_dir):
    """Mia's silky goth black wavy hair + bangs + smooth cat-ear headphones + BVH-snapped star & bow clips."""
    strands = []
    # Swept center-part forehead bangs (gracefully framing eyes without hiding eyebrows)
    for sx in (-1, 1):
        strands.append([(sx * 0.08, 0.48, 0.62, 0.55), (sx * 0.30, 0.65, 0.42, 0.90), (sx * 0.48, 0.66, 0.14, 0.85), (sx * 0.58, 0.62, -0.20, 0.35)])
        strands.append([(sx * 0.14, 0.52, 0.60, 0.52), (sx * 0.40, 0.64, 0.34, 0.90), (sx * 0.58, 0.58, -0.05, 0.9), (sx * 0.60, 0.52, -0.60, 0.55), (sx * 0.52, 0.46, -1.10, 0.22)])
        # Cheek/chest tendril lock curving forward gently
        strands.append([(sx * 0.48, 0.44, 0.42, 0.8), (sx * 0.64, 0.42, -0.05, 0.85), (sx * 0.58, 0.50, -0.65, 0.6), (sx * 0.48, 0.48, -1.25, 0.22)])
        # Side volume locks
        strands.append([(sx * 0.52, 0.12, 0.56, 1.0), (sx * 0.72, 0.08, 0.12, 1.15), (sx * 0.74, -0.10, -0.60, 1.0), (sx * 0.62, -0.22, -1.45, 0.45)])
    # Center-top wispy bang strands pushed lightly above brow line
    strands.append([(0.0, 0.56, 0.58, 0.45), (-0.12, 0.66, 0.38, 0.55), (-0.18, 0.67, 0.24, 0.20)])
    strands.append([(0.02, 0.56, 0.58, 0.45), (0.14, 0.66, 0.38, 0.55), (0.20, 0.67, 0.24, 0.20)])
    # Thick cascading long wavy black back hair curtain (4 overlapping broad back locks down to mid-back)
    for bx, sc in ((-0.46, 1.15), (-0.16, 1.25), (0.16, 1.25), (0.46, 1.15)):
        strands.append([
            (bx * 0.65, -0.18, 0.56, 0.9 * sc),
            (bx * 1.10, -0.58, 0.12, 1.35 * sc),
            (bx * 1.18, -0.62, -0.62, 1.30 * sc),
            (bx * 1.08, -0.54, -1.35, 1.10 * sc),
            (bx * 0.92, -0.46, -1.88, 0.45 * sc),
        ])

    hair_ob, hair_acc = make_smooth_curve_hair("MiaGothWavyHair", strands, "#15161c", 900400, dome_r=0.64, dome_z=0.14)
    accs = [hair_acc]

    # Smooth Cat-Ear Headphones (Subsurf headband + sculpted smooth cat ears + cylinder cushions + crisp white stars)
    hb_pts = []
    for i in range(15):
        ang = math.radians(-82 + i * (164.0 / 14.0))
        hb_pts.append((0.78 * math.sin(ang), 0.04, 0.06 + 0.78 * math.cos(ang), 1.0))
    hb_ob = _curve_tube_mesh("MiaHB", hb_pts, radius=0.072, res_u=14)
    accs.append(export_blender_obj_to_rbx(hb_ob, part="Head", name="MiaHeadband", aid=900420, tint_hex="#15161b"))

    # Smooth rounded 3D cat ears hugging headband shoulders seamlessly
    bm_e = bmesh.new()
    for sx in (-1, 1):
        bmesh.ops.create_cone(
            bm_e, cap_ends=True, cap_tris=False, segments=4,
            radius1=0.26, radius2=0.05, depth=0.30,
            matrix=Matrix.Translation((sx * 0.52, 0.04, 0.80)) @ Matrix.Rotation(math.radians(-sx * 24), 4, "Y") @
                   Matrix.Rotation(math.radians(45), 4, "Z") @ Matrix.Scale(0.60, 4, (0, 1, 0))
        )
    ear_ob = _new_mesh_obj("MiaCatEars", bm_e, smooth=True)
    sub = ear_ob.modifiers.new("Sub", "SUBSURF")
    sub.levels = 2
    accs.append(export_blender_obj_to_rbx(ear_ob, part="Head", name="MiaCatEars", aid=900421, tint_hex="#15161b"))

    # Plush circular earcups + outer cushions
    for sx in (-1, 1):
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=24, radius1=0.32, radius2=0.29, depth=0.18,
                              matrix=Matrix.Translation((sx * 0.82, 0.02, 0.04)) @ Matrix.Rotation(math.radians(sx * 90), 4, "Y"))
        c_ob = _new_mesh_obj(f"MiaCup_{sx}", bm_c, smooth=True)
        bev = c_ob.modifiers.new("Bev", "BEVEL")
        bev.width = 0.045
        bev.segments = 2
        accs.append(export_blender_obj_to_rbx(c_ob, part="Head", name=f"MiaCup{sx}", aid=900422 + (0 if sx < 0 else 1), tint_hex="#181920"))
        accs.append(_make_star_obj(f"MiaCupStar{sx}", "Head", 900424 + (0 if sx < 0 else 1),
                                   pos=(sx * 0.92, 0.02, 0.04), r_out=0.14, r_in=0.06, depth=0.03,
                                   tint_hex="#f4f6fa", rot_z=90))

    # BVH ray-snap crisp white star clip (viewer-left, +X) & white bow clip (viewer-right, -X) directly onto Mia's bangs!
    dg = bpy.context.evaluated_depsgraph_get()
    for sx, kind, aid_c in ((1, "star", 900430), (-1, "bow", 900431)):
        ok, hit_loc, hit_n, _ = hair_ob.closest_point_on_mesh(Vector((sx * 0.30, 0.68, 0.38)))
        pos = (hit_loc + hit_n * 0.025) if ok else Vector((sx * 0.30, 0.68, 0.38))
        if kind == "star":
            accs.append(_make_star_obj("MiaStarClip", "Head", aid_c, pos=tuple(pos), r_out=0.095, r_in=0.044,
                                       depth=0.028, tint_hex="#f5f6fa", rot_x=-14, rot_z=sx * 10))
        else:
            accs.append(_make_3d_bow_mesh("MiaBowClip", "Head", aid_c, pos=tuple(pos), scale=0.48,
                                          tint_hex="#f5f6fa", rot_deg=(-14, -8, -10)))
    return accs


def make_zoe_hair_and_bows():
    """Zoe's silky pastel-pink anime bangs + lush fluffy S-curved twin pigtails + 3D black bows + BVH clips."""
    strands = []
    # Soft center-part anime bangs framing cheeks nicely
    for sx in (-1, 1):
        strands.append([(sx * 0.04, 0.44, 0.62, 0.6), (sx * 0.25, 0.65, 0.40, 0.92), (sx * 0.46, 0.65, 0.12, 0.85), (sx * 0.54, 0.60, -0.22, 0.32)])
        strands.append([(sx * 0.38, 0.46, 0.46, 0.75), (sx * 0.56, 0.54, 0.02, 0.80), (sx * 0.54, 0.54, -0.56, 0.55), (sx * 0.46, 0.48, -1.04, 0.22)])
        # Fluffy BIG wavy twin pigtails sweeping wide from high ponytail roots (±0.66, -0.05, 0.56)!
        rx0, ry0, rz0 = sx * 0.64, -0.05, 0.56
        # Main thick bouncy wavy curl
        strands.append([
            (rx0, ry0, rz0, 0.65),
            (sx * 0.96, ry0 + 0.02, 0.34, 1.30),
            (sx * 1.12, ry0 - 0.04, -0.18, 1.45),
            (sx * 1.02, ry0 - 0.06, -0.78, 1.25),
            (sx * 0.92, ry0 - 0.02, -1.32, 0.55),
        ])
        # Second layered curl spiraling gently alongside
        strands.append([
            (rx0, ry0, rz0, 0.55),
            (sx * 0.88, ry0 - 0.16, 0.20, 1.15),
            (sx * 1.04, ry0 - 0.22, -0.40, 1.25),
            (sx * 0.94, ry0 - 0.18, -1.04, 0.95),
            (sx * 0.82, ry0 - 0.12, -1.52, 0.38),
        ])
        # Front-sweeping curl lock over back shoulder
        strands.append([
            (rx0, ry0, rz0, 0.50),
            (sx * 0.84, ry0 + 0.18, 0.14, 1.05),
            (sx * 0.96, ry0 + 0.16, -0.42, 1.05),
            (sx * 0.86, ry0 + 0.10, -1.00, 0.65),
            (sx * 0.78, ry0 + 0.06, -1.36, 0.30),
        ])
    # Center bangs wisps + back crown curtain
    strands.append([(0.0, 0.56, 0.58, 0.45), (-0.06, 0.66, 0.32, 0.60), (-0.08, 0.67, 0.14, 0.22)])
    strands.append([(0.02, 0.56, 0.58, 0.45), (0.09, 0.66, 0.32, 0.60), (0.12, 0.67, 0.15, 0.22)])
    strands.append([(0.0, -0.25, 0.56, 1.1), (0.0, -0.58, 0.10, 1.4), (0.0, -0.56, -0.52, 1.0)])

    hair_ob, hair_acc = make_smooth_curve_hair("ZoePinkPigtails", strands, "#ff8bc6", 900800, dome_r=0.64, dome_z=0.14)
    accs = [hair_acc]

    # Smooth 3D black satin ribbon bows hugging BOTH high pigtail bases!
    for sx in (-1, 1):
        accs.append(_make_3d_bow_mesh(f"ZoePigtailBow{sx}", "Head", 900810 + (0 if sx < 0 else 1),
                                      pos=(sx * 0.66, 0.16, 0.60), scale=0.92,
                                      tint_hex="#15161a", rot_deg=(12, -sx * 28, sx * 12)))

    # BVH ray-snap crisp white star clip (+X) & silver safety pins (-X) right onto Zoe's bangs
    ok, hit_loc, hit_n, _ = hair_ob.closest_point_on_mesh(Vector((0.32, 0.68, 0.36)))
    p_star = (hit_loc + hit_n * 0.025) if ok else Vector((0.32, 0.68, 0.36))
    accs.append(_make_star_obj("ZoeStarClip", "Head", 900815, pos=tuple(p_star), r_out=0.095, r_in=0.044,
                               depth=0.028, tint_hex="#f7f8fc", rot_x=-14, rot_z=12))

    ok2, hit_loc2, hit_n2, _ = hair_ob.closest_point_on_mesh(Vector((-0.34, 0.68, 0.34)))
    p_pin = (hit_loc2 + hit_n2 * 0.025) if ok2 else Vector((-0.34, 0.68, 0.34))
    bm_pin = bmesh.new()
    for dz in (-0.032, 0.032):
        bmesh.ops.create_cube(bm_pin, size=2.0, matrix=Matrix.Translation((p_pin.x, p_pin.y, p_pin.z + dz)) @
                              Matrix.Rotation(math.radians(-12), 4, "Y") @ Matrix.Scale(0.085, 4, (1, 0, 0)) @
                              Matrix.Scale(0.015, 4, (0, 1, 0)) @ Matrix.Scale(0.015, 4, (0, 0, 1)))
    pin_ob = _new_mesh_obj("ZoeSafetyPins", bm_pin, smooth=True)
    accs.append(export_blender_obj_to_rbx(pin_ob, part="Head", name="ZoeSafetyPins", aid=900816, tint_hex="#dce1ec"))
    return accs


def make_dad_sculpted_hair(out_dir):
    """Short clean brushed-up spiky dark hair matching Dad screenshot 235314 (from 7k catalog spiky hair)."""
    hair = load_classic_acc("shxeesh", 0)
    copy_recolor_tex(os.path.join(CLASSIC_BUILT, "shxeesh", hair["texture"]),
                     os.path.join(out_dir, "acc_dad_hair.png"), "#17181d", keep_shading=False)
    hair["texture"] = "acc_dad_hair.png"
    hair["name"] = "DadShortSpikyHair"
    V = np.array(hair["verts"], dtype=np.float64)
    # Trim height vertically and pull front bangs cleanly above Dad's brows
    V[:, 0] *= 0.86
    V[:, 1] = V[:, 1] * 0.56 + 0.34
    V[:, 2] = V[:, 2] * 0.82 + 0.08
    # Lift stray low side/bang strands neatly up above eye level (y_rbx < 0.24 & z_rbx < 0.2)
    low_front = (V[:, 1] < 0.26) & (V[:, 2] < 0.20)
    V[low_front, 1] = 0.26 + (V[low_front, 1] - 0.26) * 0.25
    hair["verts"] = np.round(V, 5).tolist()
    return [hair]


def make_catalog_sunglasses_max():
    """Load genuine 4,291-vert catalog designer sunglasses (13395037201) snug on Max's front bangs."""
    root = rbxm.load(fetch.fetch(13395037201))[0]
    h = root.find(name="Handle")
    sm = h.find("SpecialMesh")
    mesh_ref = sm.props["MeshId"] if sm else h.props["MeshId"]
    m = parse_mesh(fetch.fetch(mesh_ref))
    V = np.array(m["verts"], dtype=np.float64)
    N = np.array(m["normals"], dtype=np.float64)
    V = V * np.array([1.08, 1.08, 1.08])
    ang = math.radians(20.0)
    ca, sa = math.cos(ang), math.sin(ang)
    Rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    V = V @ Rx.T + np.array([0.0, 0.62, -0.76])
    N = N @ Rx.T
    return [dict(id=13395037201, name="MaxSunglasses", part="Head", texture=None,
                 tint=rgb_f("#181a20"), verts=np.round(V, 5).tolist(), normals=np.round(N, 4).tolist(),
                 uvs=np.round(np.array(m["uvs"]), 5).tolist(), faces=[list(f) for f in m["faces"]])]


def fix_winding(acc):
    v = np.asarray(acc["verts"], dtype=np.float64)
    n = np.asarray(acc["normals"], dtype=np.float64)
    fixed = []
    for f in acc["faces"]:
        p0, p1, p2 = v[f[0]], v[f[1]], v[f[2]]
        gn = np.cross(p1 - p0, p2 - p0)
        fixed.append([f[0], f[2], f[1]] if np.dot(gn, n[f[0]]) < 0 else f)
    acc["faces"] = fixed
    return acc


def _lift_spiky_bangs(hair_acc, min_eye_y=0.28):
    """Subtly lift only the lowest eye-covering front bang tips so Man Face / expressions read clearly."""
    V = np.array(hair_acc["verts"], dtype=np.float64)
    front_eye = (V[:, 2] < -0.35) & (np.abs(V[:, 0]) < 0.46) & (V[:, 1] < min_eye_y)
    V[front_eye, 1] = min_eye_y + (V[front_eye, 1] - min_eye_y) * 0.22
    hair_acc["verts"] = np.round(V, 5).tolist()
    return hair_acc


def load_classic_acc(char_name, idx=0):
    d = json.load(open(os.path.join(CLASSIC_BUILT, char_name, "avatar.json"), encoding="utf8"))
    return fix_winding(dict(d["accessories"][idx]))


def copy_recolor_tex(src_path, dst_path, target_hex, keep_shading=True, lift=0.0):
    arr = load_rgba_png(src_path).astype(np.float64)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    trg = rgb_255(target_hex)
    if keep_shading:
        m = max(0.15, float(lum.mean()))
        fac = np.clip(lum / m, 0.45, 1.45)
        new_rgb = np.clip(trg[None, None, :] * fac[:, :, None] + lift, 0.0, 1.0)
    else:
        new_rgb = np.broadcast_to(trg, arr[:, :, :3].shape).copy()
    out = np.clip(np.dstack([new_rgb, arr[:, :, 3]]), 0.0, 1.0)
    save_rgba_png((out * 255 + 0.5).astype(np.uint8), dst_path)


# ------------------------------------------------------------------ Garment Texture Painters (1024x1024 Crisp UV)

def paint_uv_texture(dst_path, painter_fn, size=1024):
    """Paint high-res (u in [0..1], v in [0..1] where front=0..0.5, back=0.5..1.0) clothing texture."""
    W = H = size
    yy, xx = np.mgrid[0:H, 0:W]
    u = xx / float(W)
    v = 1.0 - yy / float(H)
    front = (u < 0.5)
    # Normalized local coords tx in [0..1] across each side (left->right)
    tx = np.where(front, np.clip((u - 0.02) / 0.46, 0, 1), np.clip((u - 0.52) / 0.46, 0, 1))
    # Centered horizontal x_c in [-1..+1], vertical y_c in [-1..+1]
    xc = (tx - 0.5) * 2.0
    yc = np.clip((v - 0.02) / 0.96, 0, 1) * 2.0 - 1.0
    out = painter_fn(xc, yc, front)
    # Subtle woven cloth micro-grain for realism
    rnd = np.random.RandomState(42)
    out = np.clip(out + rnd.normal(0, 0.008, (H, W, 1)), 0.0, 1.0)
    rgba = np.dstack([out, np.ones((H, W), dtype=np.float64)])
    save_rgba_png((rgba * 255 + 0.5).astype(np.uint8), dst_path)


def _star(u, v, cx, cy, r_out, r_in=None, rot=0.0):
    r_in = r_in or r_out * 0.42
    dx, dy = u - cx, v - cy
    ang = np.arctan2(dy, dx) - rot
    dist = np.hypot(dx, dy)
    sec = 2 * math.pi / 5.0
    a = np.abs(((ang % sec) + sec) % sec - sec / 2.0) / (sec / 2.0)
    return dist <= (r_out * (1.0 - a) + r_in * a)


def _star_out(u, v, cx, cy, r_out, th=0.035, rot=0.0):
    return _star(u, v, cx, cy, r_out, None, rot) & ~_star(u, v, cx, cy, max(0.01, r_out - th), None, rot)


def _cyber_sigil(xc, yc, sc=1.0):
    u, v = xc / sc, yc / sc
    spine = (np.abs(u) < 0.045) & (v > -0.34) & (v < 0.28)
    top_d = (np.abs(u) + np.abs(v - 0.16) * 0.9 < 0.13)
    w_up = (np.abs(v - (0.04 + 0.42 * np.abs(u) ** 0.75)) < 0.045) & (np.abs(u) < 0.42) & (np.abs(u) > 0.05)
    w_mid = (np.abs(v - (-0.08 + 0.18 * np.abs(u))) < 0.035) & (np.abs(u) < 0.34) & (np.abs(u) > 0.05)
    w_low = (np.abs(v - (-0.18 - 0.25 * np.abs(u))) < 0.03) & (np.abs(u) < 0.24) & (np.abs(u) > 0.05)
    return spine | top_d | w_up | w_mid | w_low


def _flames(xc, yc, y_base=-1.0, height=0.75, freq=5.5):
    t = np.sin(xc * freq) * 0.5 + 0.5
    t2 = np.sin(xc * freq * 2.3 + 1.4) * 0.5 + 0.5
    top = y_base + height * (0.38 + 0.42 * t + 0.20 * t2)
    return (yc >= y_base) & (yc <= top)


def _flowers(xc, yc, centers, r=0.14):
    pet = np.zeros(xc.shape, dtype=bool)
    ctr = np.zeros(xc.shape, dtype=bool)
    for cx, cy in centers:
        ctr |= np.hypot(xc - cx, yc - cy) < r * 0.38
        for k in range(5):
            ang = k * 2 * math.pi / 5.0
            pet |= np.hypot(xc - (cx + math.cos(ang) * r * 0.62), yc - (cy + math.sin(ang) * r * 0.62)) < r * 0.42
    return pet & ~ctr, ctr


# ------------------------------------------------------------------ Character Builders (1..10)

def build_char(char_name):
    clear_scene()
    base = json.load(open(BASE_AVATAR, encoding="utf8"))
    out_dir = os.path.join(OUT_BUILT, char_name)
    os.makedirs(out_dir, exist_ok=True)

    skin_map = {"noob": "#F5CD30"}
    skin = skin_map.get(char_name, "#F5CDB0")
    height_map = {"max": 1.05, "mom": 1.16, "dad": 1.20, "grandma": 1.10}
    height = height_map.get(char_name, 1.0)

    parts, dims = build_body_meshes_for(char_name, skin, out_dir, base["parts"])
    torso_ob = dims["torso_ob"]
    larm_ob, rarm_ob = dims["larm_ob"], dims["rarm_ob"]
    lleg_ob, rleg_ob = dims["lleg_ob"], dims["rleg_ob"]
    tr = dims["torso_rings"]
    arx, ary = dims["arm_rx"], dims["arm_ry"]
    lrx, lry = dims["leg_rx"], dims["leg_ry"]
    is_girl = dims["is_girl"]

    # Hero / User-assigned idle faces:
    #   zoe, mia, mom, lily -> woman_idle.png (download4.jpg)
    #   shxeesh, max, leo, noob -> man_idle.png (download (1)4.jpg)
    #   dad, grandma -> clean classic smile matching their screenshots
    face_map = {
        "zoe": "woman_idle.png",
        "mia": "woman_idle.png",
        "mom": "woman_idle.png",
        "lily": "woman_idle.png",
        "shxeesh": "man_idle.png",
        "max": "man_idle.png",
        "leo": "man_idle.png",
        "noob": "man_idle.png",
    }
    src_face = face_map.get(char_name)
    if src_face and os.path.exists(os.path.join(PREVIEW_FACES, src_face)):
        shutil.copy(os.path.join(PREVIEW_FACES, src_face), os.path.join(out_dir, "face.png"))
    else:
        classic_src = os.path.join(CLASSIC_BUILT, char_name, "face.png")
        shutil.copy(classic_src if os.path.exists(classic_src) else os.path.join(ROOT, "assets", "generated", "faces_classic", "neutral.png"),
                    os.path.join(out_dir, "face.png"))

    accs = []
    # ------------------------------------------------------------------ 1. SHXEEESH
    if char_name == "shxeesh":
        hair = _lift_spiky_bangs(load_classic_acc("shxeesh", 0), 0.30)
        copy_recolor_tex(os.path.join(CLASSIC_BUILT, "shxeesh", hair["texture"]),
                         os.path.join(out_dir, "acc_hair.png"), "#14151a", keep_shading=False)
        hair["texture"] = "acc_hair.png"
        accs.append(hair)
        _, red_str = make_smooth_curve_hair("ShxeeshRedStreak", [[(0.0, 0.46, 0.62, 0.45), (0.04, 0.72, 0.44, 0.60), (0.06, 0.73, 0.26, 0.16)]], "#e61e24", 900103, dome_r=0.05, dome_z=0.5)
        accs.append(red_str)

        # Inner graphic tee w/ crimson cyber sigil
        t_path = os.path.join(out_dir, "acc_tee.png")
        def paint_shx_tee(xc, yc, front):
            dst = np.tile(rgb_255("#111216"), (*xc.shape, 1))
            dst[front & _cyber_sigil(xc, yc - 0.05, 0.75)] = rgb_255("#e61e24")
            return dst
        paint_uv_texture(t_path, paint_shx_tee)
        tee_ob = make_garment_shell("ShxTee", torso_ob, -0.96, 0.96, inflate=0.042, top_scoop=0.10, thickness=0.022)
        accs.append(export_blender_obj_to_rbx(tee_ob, "Torso", "ShxTee", 900110, tex="acc_tee.png"))

        # Open 3D Zip Hoodie + hood collar + crimson flames & big back sigil
        h_path = os.path.join(out_dir, "acc_hoodie.png")
        def paint_shx_hoodie(xc, yc, front):
            dst = np.tile(rgb_255("#15161b"), (*xc.shape, 1))
            dst[~front & _cyber_sigil(xc, yc - 0.04, 0.88)] = rgb_255("#e61e24")
            dst[yc < -0.78] = rgb_255("#d91e24")
            dst[_flames(xc, yc, -0.78, 0.68, 5.2)] = rgb_255("#e61e24")
            return dst
        paint_uv_texture(h_path, paint_shx_hoodie)
        hood_ob = make_garment_shell("ShxHoodie", torso_ob, -0.98, 0.96, inflate=0.078, open_front_half_x=0.38, thickness=0.038)
        accs.append(export_blender_obj_to_rbx(hood_ob, "Torso", "ShxHoodie", 900111, tex="acc_hoodie.png"))
        for sx, aid in ((-1, 900118), (1, 900119)):
            zp_ob = _curve_tube_mesh(f"ShxZip{sx}", [(sx * 0.39, 0.56, 0.82, 1.0), (sx * 0.39, 0.56, -0.92, 1.0)], radius=0.022)
            accs.append(export_blender_obj_to_rbx(zp_ob, "Torso", f"ShxZip{sx}", aid, tint_hex="#d4dae4"))
        # 3D plush draped back hood collar around neck
        hc_ob = _curve_tube_mesh("ShxHoodCollar", [(-0.46, 0.34, 0.88, 1.0), (-0.54, -0.20, 0.86, 1.25), (0.0, -0.58, 0.78, 1.45), (0.54, -0.20, 0.86, 1.25), (0.46, 0.34, 0.88, 1.0)], radius=0.12)
        accs.append(export_blender_obj_to_rbx(hc_ob, "Torso", "ShxHoodCollar", 900112, tint_hex="#181920"))

        # 3D flame hoodie sleeves
        sl_path = os.path.join(out_dir, "acc_sleeve.png")
        def paint_shx_sl(xc, yc, front):
            dst = np.tile(rgb_255("#15161b"), (*xc.shape, 1))
            dst[yc < -0.76] = rgb_255("#d91e24")
            dst[_flames(xc, yc, -0.76, 0.90, 4.8)] = rgb_255("#e61e24")
            return dst
        paint_uv_texture(sl_path, paint_shx_sl, 512)
        for pnm, aob, aid in (("Left Arm", larm_ob, 900113), ("Right Arm", rarm_ob, 900114)):
            sob = make_garment_shell(f"ShxSlv_{aid}", aob, -0.62, 1.02, inflate=0.075, flare_bot=0.04, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"ShxSlv{aid}", aid, tex="acc_sleeve.png"))

        accs += make_3d_necklace_accs("Shx", tr, 0.74, 0.34, "cross", 900120)
        accs += make_3d_belt_and_chains("Shx", 0.96, 0.50, -0.82, 900130, buckle_hex="#d4dae4", wallet_chains=True, red_strap=True)

        # Baggy 3D cargo pants + side cargo pockets + 3D red/black/white sneakers
        pt_path = os.path.join(out_dir, "acc_pants.png")
        def paint_shx_pt(xc, yc, front):
            dst = np.tile(rgb_255("#15161a"), (*xc.shape, 1))
            dst[_flames(xc, yc, -1.0, 0.72, 4.5)] = rgb_255("#e61e24")
            four = (np.sqrt(np.abs(xc) + 1e-5) + np.sqrt(np.abs(yc + 0.05) + 1e-5)) ** 2 <= 0.22
            dst[front & four] = rgb_255("#e61e24")
            return dst
        paint_uv_texture(pt_path, paint_shx_pt, 512)
        for pnm, lob, sx, aid in (("Left Leg", lleg_ob, -1, 900140), ("Right Leg", rleg_ob, 1, 900145)):
            pob = make_garment_shell(f"ShxPant_{aid}", lob, -0.78, 1.02, inflate=0.075, flare_bot=0.14, flare_z_span=0.70, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"ShxPant{aid}", aid, tex="acc_pants.png"))
            # 3D cargo pocket
            bm_pk = bmesh.new()
            bmesh.ops.create_cube(bm_pk, size=2.0, matrix=Matrix.Translation((sx * (lrx + 0.09), 0.02, 0.14)) @
                                  Matrix.Scale(0.08, 4, (1, 0, 0)) @ Matrix.Scale(0.28, 4, (0, 1, 0)) @ Matrix.Scale(0.24, 4, (0, 0, 1)))
            pk_ob = _new_mesh_obj(f"ShxPkt_{aid}", bm_pk, smooth=True)
            accs.append(export_blender_obj_to_rbx(pk_ob, pnm, f"ShxPkt{aid}", aid + 1, tint_hex="#1c1d24"))
            accs += make_3d_sneaker_meshes(f"ShxShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#d92027", sole_hex="#f4f6fa", lace_hex="#ffffff")

    # ------------------------------------------------------------------ 2. MIA (Slim Curvy Hourglass + Smooth Wavy Hair + Headphones + 3D Halter/Warmers/Cargos)
    elif char_name == "mia":
        accs += make_mia_hair_and_headphones(out_dir)

        # Real 3D contoured black triangle halter bikini top hugging her curved bust surface cleanly!
        def mia_bikini_keep(f, fc):
            if abs(f.normal.z) > 0.72:
                return False
            x, y, z = fc.x, fc.y, fc.z
            # Thin horizontal back strap hugging back bra line
            if y < -0.04 and 0.14 <= z <= 0.26:
                return True
            if y >= -0.04:
                # Two contoured triangle cups spanning z = 0.10 .. 0.62 over each breast
                ax = abs(x)
                # Outer curve wraps around chest side smoothly; inner cleavage forms clean V
                if 0.04 <= ax <= 0.68 and 0.10 <= z <= 0.62:
                    apex_x = 0.28
                    if ax <= apex_x:
                        top_edge = 0.10 + (ax - 0.04) / max(0.01, (apex_x - 0.04)) * 0.52
                    else:
                        top_edge = 0.62 - (ax - apex_x) / 0.40 * 0.52
                    return z <= top_edge + 0.03
            return False

        btop_ob = make_garment_shell_fn("MiaHalterCups", torso_ob, mia_bikini_keep,
                                        inflate=0.032, thickness=0.024, smooth=True, subsurf=1)
        accs.append(export_blender_obj_to_rbx(btop_ob, "Torso", "MiaHalterCups", 900440, tint_hex="#131418"))

        # Thin curved 3D halter neck strings from cup apexes neatly up around back of neck
        for sx, aid in ((-1, 900442), (1, 900443)):
            h_pts = [(sx * 0.27, 0.48, 0.58, 1.0), (sx * 0.24, 0.42, 0.80, 0.95),
                     (sx * 0.22, 0.22, 0.99, 0.9), (sx * 0.16, -0.18, 0.99, 0.9)]
            h_ob = _curve_tube_mesh(f"MiaHalterStr_{aid}", h_pts, radius=0.022)
            accs.append(export_blender_obj_to_rbx(h_ob, "Torso", f"MiaHalterStr{aid}", aid, tint_hex="#131418"))

        # Cute center knot bow & delicate hanging strings right at underbust center (z = +0.10)
        accs.append(_make_3d_bow_mesh("MiaBikiniTie", "Torso", 900445, pos=(0.0, 0.50, 0.10), scale=0.42, tint_hex="#131418"))

        accs += make_3d_necklace_accs("Mia", tr, 0.80, 0.22, "cross", 900450, is_girl=True)

        # Real 3D flared striped knit arm warmers on slim lower arms!
        w_path = os.path.join(out_dir, "acc_warmer.png")
        def paint_mia_w(xc, yc, front):
            dst = np.tile(rgb_255("#16171d"), (*xc.shape, 1))
            dst[(np.floor((yc + 1.0) * 6.0) % 2) == 0] = rgb_255("#2e303a")
            return dst
        paint_uv_texture(w_path, paint_mia_w, 512)
        for pnm, aob, aid in (("Left Arm", larm_ob, 900455), ("Right Arm", rarm_ob, 900456)):
            wob = make_garment_shell(f"MiaWarm_{aid}", aob, -0.92, -0.02, inflate=0.055, flare_bot=0.09, flare_z_span=0.55, thickness=0.032)
            accs.append(export_blender_obj_to_rbx(wob, pnm, f"MiaWarm{aid}", aid, tex="acc_warmer.png"))

        # Low-rise hip brief band + 3D studded grommet belt + wallet chain + star charm
        br_ob = make_garment_shell("MiaPelvis", torso_ob, -1.02, -0.68, inflate=0.045, thickness=0.025)
        accs.append(export_blender_obj_to_rbx(br_ob, "Torso", "MiaDenimTop", 900460, tint_hex="#1f2128"))
        accs += make_3d_belt_and_chains("Mia", 0.77, 0.45, -0.78, 900470, buckle_hex="#dce1ea",
                                        grommets=True, wallet_chains=True, charm="star")

        # Baggy flared washed star cargo jeans + cargo pockets + chunky white sneakers!
        mp_path = os.path.join(out_dir, "acc_mia_pants.png")
        def paint_mia_pt(xc, yc, front):
            dst = np.tile(rgb_255("#20222a"), (*xc.shape, 1))
            dst[front & _star(xc, yc, 0.05, 0.25, 0.36)] = rgb_255("#525764")
            dst[_star(xc, yc, -0.10, -0.35, 0.34, rot=0.25)] = rgb_255("#484d58")
            return dst
        paint_uv_texture(mp_path, paint_mia_pt, 512)
        for pnm, lob, sx, aid in (("Left Leg", lleg_ob, -1, 900480), ("Right Leg", rleg_ob, 1, 900485)):
            pob = make_garment_shell(f"MiaPant_{aid}", lob, -0.80, 1.02, inflate=0.085, flare_bot=0.22, flare_z_span=0.80, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"MiaPant{aid}", aid, tex="acc_mia_pants.png"))
            bm_pk = bmesh.new()
            bmesh.ops.create_cube(bm_pk, size=2.0, matrix=Matrix.Translation((sx * (lrx + 0.11), 0.02, 0.10)) @
                                  Matrix.Scale(0.08, 4, (1, 0, 0)) @ Matrix.Scale(0.24, 4, (0, 1, 0)) @ Matrix.Scale(0.24, 4, (0, 0, 1)))
            pk_ob = _new_mesh_obj(f"MiaPkt_{aid}", bm_pk, smooth=True)
            accs.append(export_blender_obj_to_rbx(pk_ob, pnm, f"MiaPkt{aid}", aid + 1, tint_hex="#262832"))
            accs += make_3d_sneaker_meshes(f"MiaShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#ebedf2", sole_hex="#ffffff", lace_hex="#dfe2ea")

    # ------------------------------------------------------------------ 3. MAX (The Bully — Broad Chest + Catalog Sunglasses + Oversized Star Tee + Wrist Wraps)
    elif char_name == "max":
        hair = _lift_spiky_bangs(load_classic_acc("shxeesh", 0), 0.30)
        copy_recolor_tex(os.path.join(CLASSIC_BUILT, "shxeesh", hair["texture"]),
                         os.path.join(out_dir, "acc_hair.png"), "#131418", keep_shading=False)
        hair["texture"] = "acc_hair.png"
        accs.append(hair)
        accs += make_catalog_sunglasses_max()

        # Oversized black distressed star tee
        mt_path = os.path.join(out_dir, "acc_max_tee.png")
        def paint_max_tee(xc, yc, front):
            dst = np.tile(rgb_255("#14151a"), (*xc.shape, 1))
            s1 = _star(xc, yc - 0.02, 0.0, 0.0, 0.48, 0.16, 0.2) & ~_star(xc, yc - 0.02, 0.0, 0.0, 0.34, 0.10, 0.2)
            slash = (np.abs(yc - xc * 0.8) < 0.045) & (np.abs(xc) < 0.46)
            gr = (np.sin(xc * 34.0) * np.cos(yc * 30.0)) > -0.45
            dst[front & (s1 | slash) & gr] = rgb_255("#a4aab8")
            dst[front & _star(xc, yc, -0.14, 0.06, 0.20, 0.07, 0.5)] = rgb_255("#a4aab8")
            return dst
        paint_uv_texture(mt_path, paint_max_tee)
        tee_ob = make_garment_shell("MaxTee", torso_ob, -0.96, 0.94, inflate=0.068, top_scoop=0.14, thickness=0.036)
        accs.append(export_blender_obj_to_rbx(tee_ob, "Torso", "MaxTee", 900610, tex="acc_max_tee.png"))
        for pnm, aob, aid in (("Left Arm", larm_ob, 900612), ("Right Arm", rarm_ob, 900613)):
            # Oversized short tee sleeves + thick 3D cloth wrist wraps
            sl_ob = make_garment_shell(f"MaxSlv_{aid}", aob, 0.05, 1.02, inflate=0.075, flare_bot=0.04, thickness=0.035)
            accs.append(export_blender_obj_to_rbx(sl_ob, pnm, f"MaxSlv{aid}", aid, tint_hex="#14151a"))
            wr_ob = make_garment_shell(f"MaxWrap_{aid}", aob, -0.90, -0.26, inflate=0.052, thickness=0.032)
            accs.append(export_blender_obj_to_rbx(wr_ob, pnm, f"MaxWrap{aid}", aid + 10, tint_hex="#17181e"))

        accs += make_3d_necklace_accs("Max", tr, 0.74, 0.30, "cross", 900625)
        accs += make_3d_belt_and_chains("Max", 1.00, 0.51, -0.84, 900630, buckle_hex="#dce1ea", grommets=True, wallet_chains=True)

        mp_path = os.path.join(out_dir, "acc_max_pants.png")
        def paint_max_pt(xc, yc, front):
            dst = np.tile(rgb_255("#1b1d24"), (*xc.shape, 1))
            dst[_star_out(xc, yc, 0.14, 0.34, 0.32, 0.045, 0.15) | _star_out(xc, yc, -0.14, -0.10, 0.28, 0.042, -0.2) | _star_out(xc, yc, 0.08, -0.44, 0.28, 0.042, 0.3)] = rgb_255("#868c9a")
            return dst
        paint_uv_texture(mp_path, paint_max_pt, 512)
        for pnm, lob, sx, aid in (("Left Leg", lleg_ob, -1, 900640), ("Right Leg", rleg_ob, 1, 900645)):
            pob = make_garment_shell(f"MaxPant_{aid}", lob, -0.80, 1.02, inflate=0.085, flare_bot=0.18, flare_z_span=0.75, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"MaxPant{aid}", aid, tex="acc_max_pants.png"))
            accs += make_3d_sneaker_meshes(f"MaxShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#202228", sole_hex="#f4f6fa", lace_hex="#ffffff")

    # ------------------------------------------------------------------ 4. ZOE (Curvy Slim Girl + Wavy Twin Pigtails + Puffy Off-Shoulder Jacket + 3D Pleated Skirt + Leg Warmers)
    elif char_name == "zoe":
        accs += make_zoe_hair_and_bows()

        # Black star crop tank covering entire bust cleanly (-0.36..+0.64) + straps over shoulders!
        zt_path = os.path.join(out_dir, "acc_zoe_tank.png")
        def paint_z_tank(xc, yc, front):
            dst = np.tile(rgb_255("#14151a"), (*xc.shape, 1))
            dst[front & _star_out(xc, yc, 0.0, -0.10, 0.30, 0.055)] = rgb_255("#ff7ab8")
            return dst
        paint_uv_texture(zt_path, paint_z_tank, 512)
        def zoe_tank_keep(f, fc):
            if abs(f.normal.z) > 0.72:
                return False
            x, y, z = fc.x, fc.y, fc.z
            if -0.38 <= z <= 0.62:
                return True
            if z > 0.62 and 0.34 <= abs(x) <= 0.56:
                return True
            return False
        tk_ob = make_garment_shell_fn("ZoeTank", torso_ob, zoe_tank_keep, inflate=0.036, thickness=0.024)
        accs.append(export_blender_obj_to_rbx(tk_ob, "Torso", "ZoeCropTank", 900830, tex="acc_zoe_tank.png"))

        # Choker + heart necklace
        chk = _curve_tube_mesh("ZoeChoker", [(-0.38, 0.14, 0.88, 1.0), (-0.32, 0.32, 0.88, 1.0), (0.0, 0.38, 0.88, 1.0), (0.32, 0.32, 0.88, 1.0), (0.38, 0.14, 0.88, 1.0)], radius=0.030)
        accs.append(export_blender_obj_to_rbx(chk, "Torso", "ZoeChoker", 900832, tint_hex="#15161b"))
        accs += make_3d_necklace_accs("Zoe", tr, 0.76, 0.24, "heart", 900833, is_girl=True)

        # Open Puffy Pink/White Off-Shoulder Bomber Jacket (-0.46..+0.58) flush with off-shoulder sleeves!
        zj_path = os.path.join(out_dir, "acc_zoe_jkt.png")
        def paint_z_jkt(xc, yc, front):
            dst = np.tile(rgb_255("#f586bc"), (*xc.shape, 1))
            dst[yc < -0.78] = rgb_255("#ffffff")
            dst[yc > 0.74] = rgb_255("#ffffff")
            dst[front & (np.abs(xc) < 0.58)] = rgb_255("#ffffff")
            dst[~front & _star(xc, yc, 0.0, -0.02, 0.44)] = rgb_255("#ffffff")
            return dst
        paint_uv_texture(zj_path, paint_z_jkt)
        jkt_ob = make_garment_shell("ZoeJacket", torso_ob, -0.46, 0.58, inflate=0.068, open_front_half_x=0.38, thickness=0.034)
        accs.append(export_blender_obj_to_rbx(jkt_ob, "Torso", "ZoeJacket", 900835, tex="acc_zoe_jkt.png"))

        # Off-shoulder jacket sleeves (flush with z=+0.56 white collar, pink sleeve w/ stars, white wrist cuff)
        zs_path = os.path.join(out_dir, "acc_zoe_slv.png")
        def paint_z_slv(xc, yc, front):
            dst = np.tile(rgb_255("#f586bc"), (*xc.shape, 1))
            dst[yc > 0.68] = rgb_255("#ffffff")
            dst[yc < -0.72] = rgb_255("#ffffff")
            dst[_star(xc, yc, 0.0, 0.14, 0.28)] = rgb_255("#16171c")
            dst[_star(xc, yc, 0.0, -0.35, 0.22)] = rgb_255("#ffd8ec")
            return dst
        paint_uv_texture(zs_path, paint_z_slv, 512)
        for pnm, aob, aid in (("Left Arm", larm_ob, 900836), ("Right Arm", rarm_ob, 900837)):
            sob = make_garment_shell(f"ZoeSlv_{aid}", aob, -0.62, 0.56, inflate=0.064, flare_bot=0.04, thickness=0.032)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"ZoeSlv{aid}", aid, tex="acc_zoe_slv.png"))

        # Real 3D pleated flared black mini-skirt w/ pink hem stars!
        zsk_path = os.path.join(out_dir, "acc_zoe_skirt.png")
        def paint_z_skirt(xc, yc, front):
            dst = np.tile(rgb_255("#17181e"), (*xc.shape, 1))
            for sx_c in (-0.52, 0.0, 0.52):
                dst[_star(xc, yc, sx_c, -0.46, 0.16)] = rgb_255("#ff7ab8")
            return dst
        paint_uv_texture(zsk_path, paint_z_skirt, 512)
        sk_ob = make_3d_pleated_skirt("ZoePleatedSkirt", 0.72, 0.42, 0.80, 0.46, z_top=-0.72, z_bot=-1.48, pleats=14, flare=0.22)
        accs.append(export_blender_obj_to_rbx(sk_ob, "Torso", "ZoePleatedSkirt", 900840, tex="acc_zoe_skirt.png"))

        accs += make_3d_belt_and_chains("Zoe", 0.74, 0.44, -0.78, 900845, buckle_hex="#dce1ea",
                                        grommets=True, wallet_chains=True, charm="bunny")

        # 3D chunky puffy pink/white striped leg warmers + 3D black satin ribbon bows + chunky black/pink star sneakers!
        zw_path = os.path.join(out_dir, "acc_zoe_warmer.png")
        def paint_z_warm(xc, yc, front):
            dst = np.tile(rgb_255("#f7cde0"), (*xc.shape, 1))
            dst[(np.floor((yc + 1.0) * 5.0) % 2) == 0] = rgb_255("#ffffff")
            dst[_star(xc, yc, 0.0, -0.25, 0.28)] = rgb_255("#ff8bc6")
            return dst
        paint_uv_texture(zw_path, paint_z_warm, 512)
        for pnm, lob, aid in (("Left Leg", lleg_ob, 900860), ("Right Leg", rleg_ob, 900870)):
            wob = make_garment_shell(f"ZoeWarm_{aid}", lob, -0.78, 0.04, inflate=0.10, flare_bot=0.16, flare_z_span=0.55, thickness=0.042)
            accs.append(export_blender_obj_to_rbx(wob, pnm, f"ZoeWarm{aid}", aid, tex="acc_zoe_warmer.png"))
            accs.append(_make_3d_bow_mesh(f"ZoeLegBow{aid}", pnm, aid + 2, pos=(0.0, lry + 0.14, -0.08),
                                          scale=0.68, tint_hex="#15161b"))
            accs += make_3d_sneaker_meshes(f"ZoeShoe{aid}", pnm, aid + 20, lrx, lry,
                                           upper_hex="#1a1b22", sole_hex="#ffffff", accent_hex="#ff7ab8",
                                           lace_hex="#ff8bc6", star_on_toe=True)

    # ------------------------------------------------------------------ 5. MOM (Olive Floral Cardigan + Crop Top + Cream Purse + Denim)
    elif char_name == "mom":
        mom_accs = [load_classic_acc("mom", i) for i in range(6)]
        shutil.copy(os.path.join(CLASSIC_BUILT, "mom", mom_accs[0]["texture"]), os.path.join(out_dir, mom_accs[0]["texture"]))
        accs.append(mom_accs[0])
        accs.append(mom_accs[1])  # MomTopBun
        accs.append(mom_accs[2])  # MomGoldClip

        # White inner tee
        mt_ob = make_garment_shell("MomTee", torso_ob, -0.52, 0.90, inflate=0.036, top_scoop=0.16, thickness=0.022)
        accs.append(export_blender_obj_to_rbx(mt_ob, "Torso", "MomCropTop", 900210, tint_hex="#f4f3ef"))

        # Open 3D olive floral cardigan + sleeve shells
        mc_path = os.path.join(out_dir, "acc_mom_card.png")
        def paint_mom_c(xc, yc, front):
            dst = np.tile(rgb_255("#6c8258"), (*xc.shape, 1))
            pet, ctr = _flowers(xc, yc, [(-0.72, -0.50), (0.72, -0.56), (-0.70, 0.18)], r=0.16)
            dst[front & pet] = rgb_255("#ffffff")
            dst[front & ctr] = rgb_255("#f5c542")
            return dst
        paint_uv_texture(mc_path, paint_mom_c)
        mc_ob = make_garment_shell("MomCard", torso_ob, -0.96, 0.94, inflate=0.075, open_front_half_x=0.40, thickness=0.038)
        accs.append(export_blender_obj_to_rbx(mc_ob, "Torso", "MomCardigan", 900211, tex="acc_mom_card.png"))

        ms_path = os.path.join(out_dir, "acc_mom_slv.png")
        def paint_mom_s(xc, yc, front):
            dst = np.tile(rgb_255("#6c8258"), (*xc.shape, 1))
            pet, ctr = _flowers(xc, yc, [(0.0, -0.50), (0.0, 0.25)], r=0.18)
            dst[pet] = rgb_255("#ffffff")
            dst[ctr] = rgb_255("#f5c542")
            return dst
        paint_uv_texture(ms_path, paint_mom_s, 512)
        for pnm, aob, aid in (("Left Arm", larm_ob, 900212), ("Right Arm", rarm_ob, 900213)):
            sob = make_garment_shell(f"MomSlv_{aid}", aob, -0.64, 1.02, inflate=0.068, thickness=0.032)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"MomSlv{aid}", aid, tex="acc_mom_slv.png"))

        accs += make_3d_necklace_accs("Mom", tr, 0.68, 0.26, "medallion", 900220, is_girl=True)
        # Cream 3D crossbody strap curving cleanly outside olive cardigan + cream purse hanging outside hip!
        stp = _curve_tube_mesh("MomStrap", [(0.42, 0.59, 0.96, 1.0), (0.12, 0.59, 0.26, 1.0), (-0.42, 0.58, -0.32, 1.0),
                                            (-0.94, 0.26, -0.78, 1.0), (-0.90, -0.46, -0.55, 1.0), (-0.10, -0.59, 0.32, 1.0), (0.42, -0.56, 0.96, 1.0)], radius=0.036)
        accs.append(export_blender_obj_to_rbx(stp, "Torso", "MomCrossStrap", 900225, tint_hex="#f3efe6"))
        bm_bag = bmesh.new()
        bmesh.ops.create_cube(bm_bag, size=2.0, matrix=Matrix.Translation((-0.94, 0.28, -0.96)) @
                              Matrix.Scale(0.14, 4, (1, 0, 0)) @ Matrix.Scale(0.22, 4, (0, 1, 0)) @ Matrix.Scale(0.22, 4, (0, 0, 1)))
        bag_ob = _new_mesh_obj("MomPurse3D", bm_bag, smooth=True)
        bev = bag_ob.modifiers.new("Bev", "BEVEL")
        bev.width = 0.04
        bev.segments = 2
        accs.append(export_blender_obj_to_rbx(bag_ob, "Torso", "MomPurse3D", 900226, tint_hex="#f3efe6"))
        accs += make_3d_belt_and_chains("Mom", 0.88, 0.48, -0.88, 900230, buckle_hex="#d8b44c", wallet_chains=False)

        mp_path = os.path.join(out_dir, "acc_mom_jeans.png")
        def paint_mom_j(xc, yc, front):
            dst = np.tile(rgb_255("#365c8d"), (*xc.shape, 1))
            dst[yc < -0.76] = rgb_255("#28466d")
            return dst
        paint_uv_texture(mp_path, paint_mom_j, 512)
        for pnm, lob, aid in (("Left Leg", lleg_ob, 900240), ("Right Leg", rleg_ob, 900245)):
            pob = make_garment_shell(f"MomJean_{aid}", lob, -0.78, 1.02, inflate=0.078, flare_bot=0.14, flare_z_span=0.70, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"MomJean{aid}", aid, tex="acc_mom_jeans.png"))
            accs += make_3d_sneaker_meshes(f"MomShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#f2f2ef", sole_hex="#ffffff", lace_hex="#e0e0dc")

    # ------------------------------------------------------------------ 6. DAD (Tall Stylized + Tapered Spiky Hair + 3D Navy Bomber + Tan Cargos)
    elif char_name == "dad":
        accs += make_dad_sculpted_hair(out_dir)
        t_ob = make_garment_shell("DadTee", torso_ob, -0.94, 0.90, inflate=0.042, top_scoop=0.16, thickness=0.022)
        accs.append(export_blender_obj_to_rbx(t_ob, "Torso", "DadTee", 900310, tint_hex="#141519"))
        j_ob = make_garment_shell("DadBomber", torso_ob, -0.98, 0.94, inflate=0.088, open_front_half_x=0.34, thickness=0.044)
        accs.append(export_blender_obj_to_rbx(j_ob, "Torso", "DadBomber", 900311, tint_hex="#1d273c"))
        hc_ob = _curve_tube_mesh("DadCollar", [(-0.44, 0.32, 0.92, 1.0), (-0.52, -0.18, 0.88, 1.15), (0.0, -0.54, 0.82, 1.3), (0.52, -0.18, 0.88, 1.15), (0.44, 0.32, 0.92, 1.0)], radius=0.10)
        accs.append(export_blender_obj_to_rbx(hc_ob, "Torso", "DadCollar", 900312, tint_hex="#161f32"))
        for pnm, aob, aid in (("Left Arm", larm_ob, 900313), ("Right Arm", rarm_ob, 900314)):
            sob = make_garment_shell(f"DadSlv_{aid}", aob, -0.62, 1.02, inflate=0.075, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"DadSlv{aid}", aid, tint_hex="#1d273c"))
        accs += make_3d_necklace_accs("Dad", tr, 0.72, 0.30, "medallion", 900320)
        for pnm, lob, sx, aid in (("Left Leg", lleg_ob, -1, 900340), ("Right Leg", rleg_ob, 1, 900345)):
            pob = make_garment_shell(f"DadCargo_{aid}", lob, -0.78, 1.02, inflate=0.075, flare_bot=0.14, flare_z_span=0.70, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"DadCargo{aid}", aid, tint_hex="#b09673"))
            bm_pk = bmesh.new()
            bmesh.ops.create_cube(bm_pk, size=2.0, matrix=Matrix.Translation((sx * (lrx + 0.09), 0.02, 0.14)) @
                                  Matrix.Scale(0.08, 4, (1, 0, 0)) @ Matrix.Scale(0.28, 4, (0, 1, 0)) @ Matrix.Scale(0.24, 4, (0, 0, 1)))
            pk_ob = _new_mesh_obj(f"DadPkt_{aid}", bm_pk, smooth=True)
            accs.append(export_blender_obj_to_rbx(pk_ob, pnm, f"DadPkt{aid}", aid + 1, tint_hex="#9c8260"))
            accs += make_3d_sneaker_meshes(f"DadShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#202228", sole_hex="#f4f6fa")

    # ------------------------------------------------------------------ 7. GRANDMA (Grey Space Buns + Glasses + 3D Pearls + Purple Cardigan + Cream Floral Tote)
    elif char_name == "grandma":
        g_accs = [load_classic_acc("grandma", i) for i in range(2)]
        for a in g_accs:
            shutil.copy(os.path.join(CLASSIC_BUILT, "grandma", a["texture"]), os.path.join(out_dir, a["texture"]))
        accs += g_accs
        t_ob = make_garment_shell("GmaTee", torso_ob, -0.96, 0.90, inflate=0.036, top_scoop=0.16, thickness=0.022)
        accs.append(export_blender_obj_to_rbx(t_ob, "Torso", "GmaTee", 900710, tint_hex="#15161b"))
        gc_path = os.path.join(out_dir, "acc_gma_card.png")
        def paint_gma_c(xc, yc, front):
            dst = np.tile(rgb_255("#58256f"), (*xc.shape, 1))
            pet, ctr = _flowers(xc, yc, [(-0.72, -0.48), (0.72, -0.54), (-0.70, 0.16)], r=0.16)
            dst[front & pet] = rgb_255("#b57ce0")
            dst[front & ctr] = rgb_255("#f0d8ff")
            return dst
        paint_uv_texture(gc_path, paint_gma_c)
        gc_ob = make_garment_shell("GmaCard", torso_ob, -0.98, 0.94, inflate=0.078, open_front_half_x=0.38, thickness=0.038)
        accs.append(export_blender_obj_to_rbx(gc_ob, "Torso", "GmaCardigan", 900711, tex="acc_gma_card.png"))
        gs_path = os.path.join(out_dir, "acc_gma_slv.png")
        def paint_gma_s(xc, yc, front):
            dst = np.tile(rgb_255("#58256f"), (*xc.shape, 1))
            pet, ctr = _flowers(xc, yc, [(0.0, 0.28), (0.0, -0.35)], r=0.18)
            dst[pet] = rgb_255("#b57ce0")
            dst[ctr] = rgb_255("#f0d8ff")
            return dst
        paint_uv_texture(gs_path, paint_gma_s, 512)
        for pnm, aob, aid in (("Left Arm", larm_ob, 900712), ("Right Arm", rarm_ob, 900713)):
            sob = make_garment_shell(f"GmaSlv_{aid}", aob, -0.64, 1.02, inflate=0.070, thickness=0.032)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"GmaSlv{aid}", aid, tex="acc_gma_slv.png"))
        accs += make_3d_necklace_accs("Gma", tr, 0.72, 0.28, "pearls", 900720, is_girl=True)
        # Cream canvas tote bag + 3D handle + purple floral patch hanging cleanly beside Left Arm hand!
        bm_tote = bmesh.new()
        bmesh.ops.create_cube(bm_tote, size=2.0, matrix=Matrix.Translation((-0.02, 0.22, -1.26)) @
                              Matrix.Scale(0.24, 4, (1, 0, 0)) @ Matrix.Scale(0.14, 4, (0, 1, 0)) @ Matrix.Scale(0.26, 4, (0, 0, 1)))
        tt_ob = _new_mesh_obj("GmaTote3D", bm_tote, smooth=True)
        bev = tt_ob.modifiers.new("Bev", "BEVEL")
        bev.width = 0.035
        bev.segments = 2
        accs.append(export_blender_obj_to_rbx(tt_ob, "Left Arm", "GmaTote3D", 900725, tint_hex="#ece3d0"))
        th_ob = _curve_tube_mesh("GmaToteH", [(-0.14, 0.22, -1.02, 1.0), (-0.12, 0.22, -0.78, 1.0), (0.12, 0.22, -0.78, 1.0), (0.14, 0.22, -1.02, 1.0)], radius=0.025)
        accs.append(export_blender_obj_to_rbx(th_ob, "Left Arm", "GmaToteHandle", 900726, tint_hex="#cbbba0"))
        accs.append(_make_star_obj("GmaToteFlw", "Left Arm", 900727, pos=(-0.02, 0.37, -1.26), r_out=0.11, r_in=0.06, depth=0.02, tint_hex="#8b4bb8"))
        for pnm, lob, sx, aid in (("Left Leg", lleg_ob, -1, 900740), ("Right Leg", rleg_ob, 1, 900745)):
            pob = make_garment_shell(f"GmaPant_{aid}", lob, -0.78, 1.02, inflate=0.080, flare_bot=0.14, flare_z_span=0.70, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"GmaPant{aid}", aid, tint_hex="#202127"))
            accs += make_3d_sneaker_meshes(f"GmaShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#f2f3f6", sole_hex="#ffffff")

    # ------------------------------------------------------------------ 8. LEO (Blond Hair + 3D Collar Headphones + 3D Varsity Jacket)
    elif char_name == "leo":
        hair = load_classic_acc("leo", 0)
        shutil.copy(os.path.join(CLASSIC_BUILT, "leo", hair["texture"]), os.path.join(out_dir, hair["texture"]))
        accs.append(hair)
        # Sculpted smooth white & charcoal over-ear collar headphones clearly draped on front collar!
        hb = _curve_tube_mesh("LeoNPhones", [(-0.52, 0.62, 0.96, 1.0), (-0.58, 0.04, 1.02, 1.0), (0.0, -0.54, 1.02, 1.0), (0.58, 0.04, 1.02, 1.0), (0.52, 0.62, 0.96, 1.0)], radius=0.072)
        accs.append(export_blender_obj_to_rbx(hb, "Torso", "LeoCollarBand", 900510, tint_hex="#1e222c"))
        for sx, aid in ((-1, 900511), (1, 900512)):
            bm_c = bmesh.new()
            bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=22, radius1=0.22, radius2=0.19, depth=0.14,
                                  matrix=Matrix.Translation((sx * 0.54, 0.68, 0.88)) @ Matrix.Rotation(math.radians(sx * 64), 4, "Y") @ Matrix.Rotation(math.radians(18), 4, "X"))
            cob = _new_mesh_obj(f"LeoEarC_{sx}", bm_c, smooth=True)
            accs.append(export_blender_obj_to_rbx(cob, "Torso", f"LeoCup{sx}", aid, tint_hex="#f4f5f8"))
            bm_pd = bmesh.new()
            bmesh.ops.create_cone(bm_pd, cap_ends=True, cap_tris=False, segments=20, radius1=0.20, radius2=0.20, depth=0.08,
                                  matrix=Matrix.Translation((sx * 0.44, 0.68, 0.88)) @ Matrix.Rotation(math.radians(sx * 64), 4, "Y") @ Matrix.Rotation(math.radians(18), 4, "X"))
            pob = _new_mesh_obj(f"LeoEarP_{sx}", bm_pd, smooth=True)
            accs.append(export_blender_obj_to_rbx(pob, "Torso", f"LeoPad{sx}", aid + 4, tint_hex="#232834"))

        t_ob = make_garment_shell("LeoTee", torso_ob, -0.94, 0.90, inflate=0.040, top_scoop=0.16, thickness=0.022)
        accs.append(export_blender_obj_to_rbx(t_ob, "Torso", "LeoTee", 900520, tint_hex="#f4f5f8"))
        lv_path = os.path.join(out_dir, "acc_leo_varsity.png")
        def paint_leo_v(xc, yc, front):
            dst = np.tile(rgb_255("#1d448f"), (*xc.shape, 1))
            dst[yc < -0.78] = rgb_255("#f4f5f8")
            dst[(yc < -0.84) & (yc > -0.92)] = rgb_255("#1d448f")
            cx, cy = 0.56, 0.24  # Left chest
            L_v = (np.abs(xc - (cx - 0.10)) < 0.060) & (yc > cy - 0.24) & (yc < cy + 0.24)
            L_h = (xc >= cx - 0.16) & (xc < cx + 0.18) & (np.abs(yc - (cy - 0.19)) < 0.060)
            dst[front & (L_v | L_h)] = rgb_255("#f5c63d")
            return dst
        paint_uv_texture(lv_path, paint_leo_v)
        v_ob = make_garment_shell("LeoVarsity", torso_ob, -0.98, 0.94, inflate=0.085, open_front_half_x=0.28, thickness=0.042)
        accs.append(export_blender_obj_to_rbx(v_ob, "Torso", "LeoVarsity", 900521, tex="acc_leo_varsity.png"))
        ls_path = os.path.join(out_dir, "acc_leo_slv.png")
        def paint_leo_s(xc, yc, front):
            dst = np.tile(rgb_255("#f4f5f8"), (*xc.shape, 1))
            dst[yc > 0.56] = rgb_255("#1d448f")
            dst[yc < -0.70] = rgb_255("#1d448f")
            dst[(yc < -0.78) & (yc > -0.85)] = rgb_255("#f4f5f8")
            return dst
        paint_uv_texture(ls_path, paint_leo_s, 512)
        for pnm, aob, aid in (("Left Arm", larm_ob, 900522), ("Right Arm", rarm_ob, 900523)):
            sob = make_garment_shell(f"LeoSlv_{aid}", aob, -0.62, 1.02, inflate=0.075, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"LeoSlv{aid}", aid, tex="acc_leo_slv.png"))
        for pnm, lob, sx, aid in (("Left Leg", lleg_ob, -1, 900540), ("Right Leg", rleg_ob, 1, 900545)):
            pob = make_garment_shell(f"LeoPant_{aid}", lob, -0.78, 1.02, inflate=0.075, flare_bot=0.14, flare_z_span=0.70, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"LeoPant{aid}", aid, tint_hex="#1e222a"))
            accs += make_3d_sneaker_meshes(f"LeoShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#1d2f52", sole_hex="#f4f6fa")

    # ------------------------------------------------------------------ 9. LILY (Silver Wavy Hair + Blue Bow + Off-Shoulder Knit + Denim Skirt + Mismatched Warmers)
    elif char_name == "lily":
        hair = load_classic_acc("lily", 0)
        shutil.copy(os.path.join(CLASSIC_BUILT, "lily", hair["texture"]), os.path.join(out_dir, hair["texture"]))
        accs.append(hair)
        accs.append(_make_3d_bow_mesh("LilyBlueBow", "Head", 900905, pos=(0.58, 0.42, 0.48), scale=0.82, tint_hex="#5d8ad6", rot_deg=(0, 22, 12)))

        # Asymmetrical off-shoulder blue ribbed knit matching Lily screenshot 235333:
        # Left shoulder (-X) bare off-shoulder down to z=0.48; Right shoulder (+X) rises smoothly onto shoulder strap!
        lk_path = os.path.join(out_dir, "acc_lily_top.png")
        def paint_lil_t(xc, yc, front):
            dst = np.tile(rgb_255("#86b3e2"), (*xc.shape, 1))
            dst[np.abs(np.sin(xc * 12.0)) > 0.72] = rgb_255("#739fd0")
            dst[yc > 0.80] = rgb_255("#78a5d6")
            return dst
        paint_uv_texture(lk_path, paint_lil_t, 512)
        def lily_knit_keep(f, fc):
            if abs(f.normal.z) > 0.72:
                return False
            x, y, z = fc.x, fc.y, fc.z
            # Top asymmetrical collar: low off-shoulder on -X (0.48), curving smoothly up to +X shoulder strap
            top_lim = 0.48 + 0.16 * max(0.0, min(1.0, (x + 0.25) / 0.90))
            if -0.64 <= z <= top_lim:
                return True
            if z > top_lim and 0.34 <= x <= 0.68:
                return True
            return False
        kt_ob = make_garment_shell_fn("LilyKnit", torso_ob, lily_knit_keep, inflate=0.056, thickness=0.032)
        accs.append(export_blender_obj_to_rbx(kt_ob, "Torso", "LilyKnit", 900910, tex="acc_lily_top.png"))
        for pnm, aob, aid in (("Left Arm", larm_ob, 900911), ("Right Arm", rarm_ob, 900912)):
            # Right Arm (+X) covered higher (0.64), Left Arm (-X) off-shoulder bare upper arm (0.48)
            sl_top = 0.64 if "Right" in pnm else 0.48
            sob = make_garment_shell(f"LilySlv_{aid}", aob, -0.62, sl_top, inflate=0.056, thickness=0.030)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"LilySlv{aid}", aid, tex="acc_lily_top.png"))
        accs += make_3d_necklace_accs("Lily", tr, 0.68, 0.24, "medallion", 900915, is_girl=True)

        sk_ob = make_3d_pleated_skirt("LilyDenimSkirt", 0.73, 0.42, 0.80, 0.46, z_top=-0.72, z_bot=-1.46, pleats=12, flare=0.18)
        accs.append(export_blender_obj_to_rbx(sk_ob, "Torso", "LilySkirt", 900920, tint_hex="#3a5d8e"))
        accs += make_3d_belt_and_chains("Lily", 0.75, 0.44, -0.78, 900925, buckle_hex="#dce1ea", wallet_chains=False)

        # Mismatched 3D warmers (Right Leg viewer-left = denim w/ white star; Left Leg viewer-right = white sock w/ denim lower cuff)
        lw_r = os.path.join(out_dir, "acc_lil_wr.png")
        paint_uv_texture(lw_r, lambda xc, yc, front: np.where(_star(xc, yc, 0.0, 0.05, 0.34)[..., None], rgb_255("#f2f4fa"), rgb_255("#4a6e9e")), 512)
        wr_ob = make_garment_shell("LilWR", rleg_ob, -0.76, 0.04, inflate=0.095, flare_bot=0.12, thickness=0.038)
        accs.append(export_blender_obj_to_rbx(wr_ob, "Right Leg", "LilWarmR", 900930, tex="acc_lil_wr.png"))

        lw_l = os.path.join(out_dir, "acc_lil_wl.png")
        def paint_lil_l(xc, yc, front):
            dst = np.tile(rgb_255("#f2f4f8"), (*xc.shape, 1))
            dst[yc < -0.15] = rgb_255("#4a6e9e")
            dst[_star(xc, yc, 0.0, -0.52, 0.28)] = rgb_255("#f4f6fa")
            return dst
        paint_uv_texture(lw_l, paint_lil_l, 512)
        wl_ob = make_garment_shell("LilWL", lleg_ob, -0.76, 0.04, inflate=0.095, flare_bot=0.12, thickness=0.038)
        accs.append(export_blender_obj_to_rbx(wl_ob, "Left Leg", "LilWarmL", 900931, tex="acc_lil_wl.png"))
        for pnm, aid in (("Left Leg", 900940), ("Right Leg", 900945)):
            accs += make_3d_sneaker_meshes(f"LilShoe{aid}", pnm, aid, lrx, lry, upper_hex="#eef2f6", sole_hex="#ffffff", accent_hex="#4e74ab")

    # ------------------------------------------------------------------ 10. NOOB (Yellow Skin + 3D Open Zip Hoodie w/ White Drawstrings + Olive Cargos + Sneakers)
    elif char_name == "noob":
        t_ob = make_garment_shell("NoobTee", torso_ob, -0.94, 0.90, inflate=0.042, top_scoop=0.18, thickness=0.022)
        accs.append(export_blender_obj_to_rbx(t_ob, "Torso", "NoobBlueTee", 900950, tint_hex="#1b6be6"))
        h_ob = make_garment_shell("NoobHoodie", torso_ob, -0.98, 0.94, inflate=0.088, open_front_half_x=0.35, thickness=0.042)
        accs.append(export_blender_obj_to_rbx(h_ob, "Torso", "NoobHoodie", 900951, tint_hex="#202228"))
        hc_ob = _curve_tube_mesh("NoobCollar", [(-0.44, 0.32, 0.92, 1.0), (-0.52, -0.18, 0.88, 1.15), (0.0, -0.54, 0.82, 1.3), (0.52, -0.18, 0.88, 1.15), (0.44, 0.32, 0.92, 1.0)], radius=0.10)
        accs.append(export_blender_obj_to_rbx(hc_ob, "Torso", "NoobHood", 900952, tint_hex="#1c1d22"))
        # 3D curved white hoodie drawstrings!
        for sx, aid in ((-1, 900953), (1, 900954)):
            ds_ob = _curve_tube_mesh(f"NoobDS_{sx}", [(sx * 0.28, 0.54, 0.80, 1.0), (sx * 0.30, 0.56, 0.52, 1.0), (sx * 0.29, 0.55, 0.22, 1.0)], radius=0.022)
            accs.append(export_blender_obj_to_rbx(ds_ob, "Torso", f"NoobDrawstring{sx}", aid, tint_hex="#f4f6fa"))
        for pnm, aob, aid in (("Left Arm", larm_ob, 900955), ("Right Arm", rarm_ob, 900956)):
            sob = make_garment_shell(f"NoobSlv_{aid}", aob, -0.62, 1.02, inflate=0.075, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(sob, pnm, f"NoobSlv{aid}", aid, tint_hex="#202228"))
        for pnm, lob, sx, aid in (("Left Leg", lleg_ob, -1, 900960), ("Right Leg", rleg_ob, 1, 900965)):
            pob = make_garment_shell(f"NoobCargo_{aid}", lob, -0.78, 1.02, inflate=0.075, flare_bot=0.14, flare_z_span=0.70, thickness=0.036)
            accs.append(export_blender_obj_to_rbx(pob, pnm, f"NoobCargo{aid}", aid, tint_hex="#53633c"))
            bm_pk = bmesh.new()
            bmesh.ops.create_cube(bm_pk, size=2.0, matrix=Matrix.Translation((sx * (lrx + 0.09), 0.02, 0.14)) @
                                  Matrix.Scale(0.08, 4, (1, 0, 0)) @ Matrix.Scale(0.28, 4, (0, 1, 0)) @ Matrix.Scale(0.24, 4, (0, 0, 1)))
            pk_ob = _new_mesh_obj(f"NoobPkt_{aid}", bm_pk, smooth=True)
            accs.append(export_blender_obj_to_rbx(pk_ob, pnm, f"NoobPkt{aid}", aid + 1, tint_hex="#465432"))
            accs += make_3d_sneaker_meshes(f"NoobShoe{aid}", pnm, aid + 20, lrx, lry, upper_hex="#202228", sole_hex="#f4f6fa")

    av = dict(name=char_name, rig="R6", height=height, parts=parts, accessories=accs)
    json.dump(av, open(os.path.join(out_dir, "avatar.json"), "w"))
    print("BUILT 3D STUDIO %-10s (height %.2f, accs %d)" % (char_name, height, len(accs)), flush=True)


def main():
    os.makedirs(OUT_BUILT, exist_ok=True)
    for cname in ORDER:
        build_char(cname)


if __name__ == "__main__":
    main()
