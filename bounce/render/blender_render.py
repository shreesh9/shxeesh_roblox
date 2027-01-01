"""Blender side of the bounce engine: renders a baked scene (JSON from core/anim.py Scene.bake) to PNG frames.

    blender -b --python bounce/render/blender_render.py -- <bake.json> <outdir> [--res 540x960] [--samples 16]
            [--frames a-b] [--blur 0.5] [--dof 0] [--quality auto|preview|final] [--look day|night|interior]

Uses the project's R6 avatars (assets/avatars/<name>, real Roblox meshes) through blender/rbx_import.py.
EEVEE, Standard view transform, Roblox "Future"-like look (render/sets.py LOOKS): sun with a 2 deg penumbra,
blue-violet ambient, compositor bloom + saturation/contrast grade, distance haze, auto depth of field.

--dof   0 (default) = automatic from the look: background blur by shot size (framed height at the camera
          target): wides sharp, mediums ~3 px, close-ups ~6 px by day; night 5/8.5/11 px (at 540 wide).
        >0 = fixed physical f-stop (old behaviour), <0 = off.
--quality  preview (fast, ~0.2 s/frame at 540x960) | final (more shadow rays, raytraced GI, AO). auto = final
          when the width is >= 1080 or --samples >= 32.
--look  override the set's look. bake.json may also carry "look": "<name>" or {key: value} overrides.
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
import sets as bsets  # noqa: E402  (bounce/render/sets.py)

argv = sys.argv[sys.argv.index("--") + 1:]
bake_path, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


RES = [int(v) for v in opt("--res", "540x960").split("x")]
SAMPLES = int(opt("--samples", 16))
BLUR = float(opt("--blur", 0.5))
DOF = float(opt("--dof", 0))          # 0 = auto from the look, >0 fixed f-stop, <0 off
FR = opt("--frames", None)
QUALITY = opt("--quality", "auto")
if QUALITY == "auto":
    QUALITY = "final" if (RES[0] >= 1080 or SAMPLES >= 32) else "preview"
FACES = os.path.join(ROOT, "assets", "generated", "faces")

data = json.load(open(bake_path))
frames = data["frames"]
# per-joint euler order (limbs "XZY" = Roblox CFrame.Angles(raise, twist, swing)); old bakes: all "XYZ"
JOINT_ORDER = data.get("joint_order", {})
SET_NAME = data.get("set", "baseplate")
LOOK = bsets.look_for(SET_NAME, opt("--look", None) or data.get("look"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.fps = data["fps"]
scene.frame_start, scene.frame_end = 1, len(frames)
if FR:
    a, b = FR.split("-")
    scene.frame_start, scene.frame_end = int(a), int(b)
ee = scene.eevee
ee.taa_render_samples = SAMPLES
final = QUALITY == "final"
for attr, val in (("use_shadows", True), ("use_raytracing", True), ("shadow_ray_count", 2),
                  ("shadow_step_count", 10 if final else 8), ("use_fast_gi", True),
                  ("fast_gi_distance", 16.0), ("shadow_resolution_scale", 1.0 if final else 0.75),
                  ("bokeh_max_size", 110.0), ("gi_diffuse_bounces", 2)):
    try:
        setattr(ee, attr, val)
    except Exception:
        pass
try:
    ee.ray_tracing_options.resolution_scale = "2" if final else "4"
except Exception:
    pass
if final:
    try:
        vl = scene.view_layers[0]
        vl.use_pass_normal = True
        vl.use_pass_diffuse_color = True
        scene.render.compositor_denoise_device = "GPU"
    except Exception:
        pass
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0
scene.render.use_motion_blur = BLUR > 0
if BLUR > 0:
    scene.render.motion_blur_shutter = BLUR
    try:
        ee.motion_blur_steps = 2
    except Exception:
        pass
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.compression = 0   # skip CPU zlib compression; temp frames auto-clean after export
try:
    bpy.context.preferences.system.anisotropic_filter = "FILTER_16"   # keeps the stud grid crisp to the horizon
except Exception:
    pass
scene.render.film_transparent = False

# ------------------------------------------------------------------ camera (first: billboards track it)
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
for name, avatar in data["actors"].items():
    cdir = os.path.join(ROOT, "assets", "avatars_classic", avatar)      # real catalogue shirts/pants
    adir = cdir if os.path.isdir(cdir) and not os.environ.get("PAINTED") else os.path.join(ROOT, "assets", "avatars", avatar)
    rig = rbx_import.import_avatar(adir, name)
    rig["root"].rotation_mode = "XYZ"
    rigs[name] = rig
    for ob in rig["collection"].objects:
        if ob.type == "MESH":
            ob.visible_shadow = True

# hand props (phone / camera) on the right hand, shown in their windows; belly shell for heavy characters
HELD = {}
BELLY = {}


def _hand_item(kind, arm):
    import bmesh  # noqa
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
    if kind not in ("phone", "camera"):           # prop library item, gripped per core/propinfo.py
        import proplib
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
        import propinfo
        loc, rot = propinfo.grip(kind)
        root = proplib.build(kind, parent=arm)
        root.location = loc
        root.rotation_euler = tuple(math.radians(a) for a in rot)
        return [root] + list(root.children_recursive)
    if kind == "phone":       # sleek metallic smartphone held upright vertically out front: pink back + triple lens + glowing REC screen
        import math as _m
        root_p = bpy.data.objects.new("phone_grip", None)
        scene.collection.objects.link(root_p)
        root_p.parent = arm
        root_p.location = (0, 0.20, -1.28)
        root_p.rotation_euler = (_m.radians(82), 0.0, _m.radians(-14))
        objs = [
            bx("phone_frame", (0.64, 0.10, 1.18), (0, 0, 0), "#1e293b"),
            bx("phone_back", (0.58, 0.04, 1.12), (0, 0.06, 0), "#f472b6"),
            bx("phone_cam_bump", (0.26, 0.05, 0.28), (0.12, 0.09, 0.36), "#0f172a"),
            bx("phone_lens1", (0.08, 0.06, 0.08), (0.07, 0.11, 0.42), "#38bdf8", 0.35),
            bx("phone_lens2", (0.08, 0.06, 0.08), (0.07, 0.11, 0.30), "#38bdf8", 0.35),
            bx("phone_lens3", (0.08, 0.06, 0.08), (0.18, 0.11, 0.36), "#94a3b8"),
            bx("phone_flash", (0.06, 0.05, 0.06), (0.18, 0.11, 0.44), "#fef08a", 1.8),
            bx("phone_screen", (0.54, 0.03, 1.06), (0, -0.06, 0), "#38bdf8", 1.4),
            bx("phone_rec_dot", (0.08, 0.04, 0.08), (-0.16, -0.08, 0.38), "#ef4444", 2.4),
        ]
        for ob in objs:
            ob.parent = root_p
        return [root_p] + objs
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
        shell = bpy.data.objects.new(tor.name + "_belly", tor.data)      # same mesh + shirt texture, widened
        scene.collection.objects.link(shell)
        shell.parent = rig["joints"]["Torso"]
        shell.location = tor.location
        shell.rotation_euler = tor.rotation_euler
        shell.hide_render = True
        BELLY[aname] = shell
        rig["collection"].objects.link(shell) if shell.name not in rig["collection"].objects else None

# cooties bug kit (baked "bug" 0..3): green spots climb the body (0-1), antennae pop out (2), wings flap (3)
BUGS = {}


def _bug_kit(aname, rig):
    import bmesh
    import random as _r
    from mathutils import Vector as _V
    rng = _r.Random(sum(map(ord, aname)) * 7919)
    spot_m = bsets.mat("cootie_spot", "#5fd13f", 0.45)
    dark_m = bsets.mat("cootie_spot_dk", "#3c9a2a", 0.5)
    me = bpy.data.meshes.new("cootie_spot")                         # one shared flattened-sphere mesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(spot_m)
    spots = []
    plan = [("Left Arm", 0.00, 0.40, 8), ("Torso", 0.25, 0.70, 10), ("Right Arm", 0.40, 0.80, 7),
            ("Left Leg", 0.50, 0.85, 5), ("Right Leg", 0.55, 0.90, 5), ("Head", 0.70, 1.00, 6)]
    for part, u0, u1, n in plan:
        ob = rig["parts"].get(part)
        if ob is None:
            continue
        bb = [_V(c) for c in ob.bound_box]
        lo = _V((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb)))
        hi = _V((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
        for k in range(n):
            fz = (k + rng.uniform(0.1, 0.9)) / n                    # bottom -> top, so they "climb"
            if part == "Head":
                fz = 0.25 + 0.5 * fz
            z = lo.z + (hi.z - lo.z) * (0.06 + 0.88 * fz)
            face = rng.choice(("front", "front", "left", "right", "back")) if part != "Head" else rng.choice(("left", "right", "back", "front_side"))
            fx, fy = rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)
            x = lo.x + (hi.x - lo.x) * fx
            y = lo.y + (hi.y - lo.y) * fy
            r = rng.uniform(0.11, 0.2) * (0.8 if part == "Head" else 1.0)
            sc = [r, r, r]
            if face in ("front", "front_side"):
                y, sc[1] = hi.y + 0.01, r * 0.3
                if face == "front_side":
                    x = lo.x + (hi.x - lo.x) * rng.choice((0.12, 0.88))
            elif face == "back":
                y, sc[1] = lo.y - 0.01, r * 0.3
            elif face == "left":
                x, sc[0] = lo.x - 0.01, r * 0.3
            else:
                x, sc[0] = hi.x + 0.01, r * 0.3
            s = bpy.data.objects.new("%s_spot" % aname, me)
            s.data = me
            scene.collection.objects.link(s)
            s.parent = ob
            s.location = (x, y, z)
            s.scale = sc
            if rng.random() < 0.3:                                  # a few darker spots (per-object material)
                s.material_slots[0].link = "OBJECT"
                s.material_slots[0].material = dark_m
            s.hide_render = True
            spots.append((s, u0 + (u1 - u0) * fz))
    head = rig["parts"].get("Head")
    ant = []
    if head is not None:
        bb = [_V(c) for c in head.bound_box]
        top = max(c.z for c in bb)
        cy = (min(c.y for c in bb) + max(c.y for c in bb)) / 2
        stem_m, tip_m = bsets.mat("cootie_ant", "#1f2937", 0.5), bsets.mat("cootie_tip", "#5fd13f", 0.4)
        for sx in (-1, 1):
            piv = bpy.data.objects.new("%s_antpiv" % aname, None)
            scene.collection.objects.link(piv)
            piv.parent = head
            piv.location = (sx * 0.35, cy + 0.1, top - 0.15)
            piv.rotation_euler = (math.radians(-15), math.radians(sx * 22), 0)
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.07, depth=1.5, location=(0, 0, 0.75))
            st = bpy.context.active_object
            st.data.materials.append(stem_m)
            st.parent = piv
            st.location = (0, 0, 0.75)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.2, location=(0, 0, 1.55))
            tp = bpy.context.active_object
            tp.data.materials.append(tip_m)
            tp.parent = piv
            tp.location = (0, 0, 1.55)
            for o in (st, tp):
                o.hide_render = True
            ant.append((piv, [st, tp]))
    tor = rig["parts"].get("Torso")
    wings = []
    if tor is not None:
        bb = [_V(c) for c in tor.bound_box]
        back = min(c.y for c in bb)
        ztop = max(c.z for c in bb)
        wing_m = bsets.emit_mat("cootie_wing", "#d9f7ff", 0.35)
        vein_m = bsets.mat("cootie_vein", "#7dd3fc", 0.4)
        for sx in (-1, 1):
            piv = bpy.data.objects.new("%s_wingpiv" % aname, None)
            scene.collection.objects.link(piv)
            piv.parent = tor
            piv.location = (sx * 0.25, back - 0.15, ztop - 0.35)
            parts = []
            for j, (L, Wd, dz) in enumerate(((2.6, 1.3, 0.35), (1.9, 0.9, -0.75))):   # big upper + small lower wing
                bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.5)   # oval wing
                w = bpy.context.active_object
                bpy.ops.object.shade_smooth()
                w.scale = (L, 0.05, Wd)
                w.location = (sx * (L / 2 + 0.1), 0, dz)
                w.rotation_euler = (0, math.radians(sx * (-18 if j == 0 else 15)), 0)
                w.data.materials.append(wing_m)
                w.parent = piv
                bpy.ops.mesh.primitive_cube_add(size=1.0)
                v = bpy.context.active_object
                v.scale = (L * 0.9, 0.07, 0.07)
                v.location = w.location
                v.rotation_euler = w.rotation_euler
                v.data.materials.append(vein_m)
                v.parent = piv
                parts += [w, v]
            for o in parts:
                o.hide_render = True
            wings.append((piv, parts, sx))
    BUGS[aname] = dict(spots=spots, ant=ant, wings=wings)


for aname, rig in rigs.items():
    if any(fr["actors"].get(aname, {}).get("bug", 0) > 0 for fr in frames):
        _bug_kit(aname, rig)


TENTACLES = {}


def _tentacle_kit(aname, rig):
    """Build 8 smooth sleek continuous pink tentacles on Torso back with royal-blue bow + held card/fry sockets."""
    import proplib
    tor = rig["parts"].get("Torso")
    if tor is None:
        return
    bb = [Vector(c) for c in tor.bound_box]
    back_y = min(c.y for c in bb)
    skin_m = bsets.emit_mat("tent_pink", "#ec4899", 0.22)
    suck_m = bsets.mat("tent_sucker", "#fbcfe8", 0.28)
    bow_m = bsets.mat("tent_bow", "#2563eb", 0.32)
    arms = []
    # (pivot_x, pivot_z, base_yaw_deg, roll_deg, reach_x, reach_z, curve_dir)
    # Tight sleek silhouette so all 8 tentacles fan gracefully inside portrait close/medium shots!
    specs = [
        (0.45, 0.15, -14.0, 10.0, 2.15, 1.55, 1.0),   # 0: sneaky blue-bow front presenter (right chest height)
        (-0.45, 0.35, 22.0, -14.0, 1.95, 2.55, -1.0), # 1: upper-left halo curl
        (0.26, 0.72, -10.0, 6.0, 1.35, 3.05, 0.8),    # 2: crown-right arch
        (-0.26, 0.74, 10.0, -6.0, 1.35, 3.05, -0.8),  # 3: crown-left arch
        (0.56, -0.05, -28.0, 18.0, 2.25, 1.55, 1.1),  # 4: mid-right sweep
        (-0.56, -0.02, 28.0, -18.0, 2.25, 1.55, -1.1),# 5: mid-left sweep
        (0.42, -0.48, -36.0, 26.0, 2.05, 0.65, 1.2),  # 6: lower-right curl
        (-0.42, -0.48, 36.0, -26.0, 2.05, 0.65, -1.2),# 7: lower-left curl
    ]
    n_seg = 24
    for idx, (px, pz, yaw_b, roll_b, rx_span, rz_span, cdir) in enumerate(specs):
        piv = bpy.data.objects.new(f"{aname}_tent_{idx}", None)
        scene.collection.objects.link(piv)
        piv.parent = tor
        piv.location = (px, back_y - 0.06, pz)
        seg_objs = []
        pts = []
        for s_i in range(n_seg):
            u = s_i / max(1, n_seg - 1)
            sx = cdir * (rx_span * math.sin(u * math.pi * 0.78) + 0.25 * math.sin(u * math.pi * 2.0))
            sy = -0.20 - 0.75 * math.sin(u * math.pi * 0.72) + (1.45 * (u ** 1.6) if idx == 0 else -0.15 * u)
            sz = 0.12 + rz_span * (u ** 0.85)
            pts.append((sx, sy, sz))
        for s_i in range(n_seg):
            u = s_i / max(1, n_seg - 1)
            rad = 0.23 * (1.0 - 0.68 * u)
            sx, sy, sz = pts[s_i]
            p_next = pts[min(n_seg - 1, s_i + 1)]
            p_prev = pts[max(0, s_i - 1)]
            tan = Vector((p_next[0] - p_prev[0], p_next[1] - p_prev[1], p_next[2] - p_prev[2]))
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=rad)
            sp = bpy.context.active_object
            bpy.ops.object.shade_smooth()
            # Elongate slightly along tangent so adjacent spheres overlap into a seamless sleek tube
            step_len = max(0.14, tan.length * 0.55)
            sp.scale = (1.0, 1.0, max(1.35, step_len / max(0.05, rad)))
            sp.location = (sx, sy, sz)
            if tan.length > 1e-4:
                sp.rotation_mode = "QUATERNION"
                sp.rotation_quaternion = tan.normalized().to_track_quat("Z", "Y")
            sp.data.materials.append(skin_m)
            sp.parent = piv
            seg_objs.append(sp)
            if 2 <= s_i <= n_seg - 3 and s_i % 3 == 0:
                bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=rad * 0.36)
                su = bpy.context.active_object
                bpy.ops.object.shade_smooth()
                su.scale = (1.0, 0.50, 1.0)
                su.location = (sx, sy + rad * 0.80, sz)
                su.data.materials.append(suck_m)
                su.parent = piv
                seg_objs.append(su)
        last_pt = pts[-1]
        extra_props = {}
        if idx == 0:
            bx, by, bz = pts[-4]
            for side in (-1, 1):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.14)
                lp = bpy.context.active_object
                bpy.ops.object.shade_smooth()
                lp.scale = (1.45, 0.55, 0.85)
                lp.location = (bx + side * 0.16, by + 0.08, bz)
                lp.rotation_euler = (0, math.radians(-side * 18), 0)
                lp.data.materials.append(bow_m)
                lp.parent = piv
                seg_objs.append(lp)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.075)
            kn = bpy.context.active_object
            kn.data.materials.append(bow_m)
            kn.location = (bx, by + 0.10, bz)
            kn.parent = piv
            seg_objs.append(kn)
            for item_nm, off, erot in (
                ("prom_note", (0.28, 0.44, -0.10), (-6.0, 0.0, 14.0)),
                ("marry_note", (0.28, 0.46, -0.10), (-6.0, 0.0, 12.0)),
                ("french_fries", (0.20, 0.36, -0.08), (-16.0, 0.0, 10.0)),
            ):
                pob = proplib.build(item_nm, parent=piv)
                pob.location = (last_pt[0] + off[0], last_pt[1] + off[1], last_pt[2] + off[2])
                pob.rotation_euler = tuple(math.radians(a) for a in erot)
                pob.scale = (0.78, 0.78, 0.78)
                extra_props[item_nm] = [pob] + list(pob.children_recursive)
        for o in seg_objs:
            o.hide_render = True
        for p_list in extra_props.values():
            for o in p_list:
                o.hide_render = True
        arms.append(dict(piv=piv, objs=seg_objs, yaw=yaw_b, roll=roll_b, props=extra_props))
    TENTACLES[aname] = arms


for aname, rig in rigs.items():
    if any(fr["actors"].get(aname, {}).get("tentacles", 0) > 0 for fr in frames):
        _tentacle_kit(aname, rig)


def _tentacle_update(name, st, vis, t_now):
    arms = TENTACLES.get(name)
    if not arms:
        return
    tv = float(st.get("tentacles", 0.0))
    show = vis and tv > 0.05
    for idx, arm in enumerate(arms):
        piv = arm["piv"]
        for o in arm["objs"]:
            o.hide_render = not show
        if not show:
            for p_list in arm["props"].values():
                for o in p_list:
                    o.hide_render = True
            continue
        ph = idx * 0.85
        pitch = 4.5 * math.sin(t_now * 2.6 + ph)
        yaw = arm["yaw"] + 5.5 * math.cos(t_now * 2.1 + ph)
        roll = arm["roll"] + 4.0 * math.sin(t_now * 1.8 + ph)
        if idx == 0 and tv >= 1.5:
            # Sneaky bow tentacle sweeps cleanly forward next to Mia's shoulder so note/fry reads crisp in camera!
            pitch += 34.0
            yaw = -42.0 + 3.5 * math.sin(t_now * 3.2)
            roll = 10.0
        piv.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw))
        if idx == 0:
            active_prop = None
            if 1.6 <= tv < 2.55:
                active_prop = "prom_note"
            elif 2.55 <= tv < 3.55:
                active_prop = "french_fries"
            elif tv >= 3.55:
                active_prop = "marry_note"
            for item_nm, p_list in arm["props"].items():
                on = show and (item_nm == active_prop)
                for o in p_list:
                    o.hide_render = not on


GHOSTS = {}


def _ghost_mat():
    """Translucent shimmering Fresnel edge outline shader for invisible-blush silhouette."""
    m = bpy.data.materials.new("ghost_shell")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.85, 0.96, 1.0)
    em.inputs["Strength"].default_value = 2.6
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.52
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp.outputs["Color"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    return m


def _ghost_kit(aname, rig):
    """Build translucent white ghost-edge copies of R6 body parts + floating neon-pink //// w //// blush."""
    gm = _ghost_mat()
    blush_m = bsets.emit_mat("ghost_blush_pink", "#ff4da6", 3.6)
    mouth_m = bsets.emit_mat("ghost_blush_mouth", "#ffe6f5", 3.0)
    shells, solid_parts = [], []
    for pname in ("Head", "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        ob = rig["parts"].get(pname)
        j = rig["joints"].get(pname)
        if ob is None or j is None:
            continue
        solid_parts.append(ob)
        me = ob.data.copy()
        me.materials.clear()
        me.materials.append(gm)
        sh = bpy.data.objects.new(f"{ob.name}_ghost", me)
        scene.collection.objects.link(sh)
        sh.parent = j
        sh.location = ob.location
        sh.rotation_euler = ob.rotation_euler
        sh.scale = (1.01, 1.01, 1.01)
        sh.visible_shadow = False
        sh.hide_render = True
        shells.append(sh)
    # Floating glowing ////  w  //// anime blush bars directly across invisible Head face plane
    head_ob = rig["parts"].get("Head")
    head_j = rig["joints"].get("Head")
    if head_ob is not None and head_j is not None:
        bb = [Vector(c) for c in head_ob.bound_box]
        fy = max(c.y for c in bb) + 0.05
        cz = 0.5 * (min(c.z for c in bb) + max(c.z for c in bb))
        hp = head_ob.location
        piv = bpy.data.objects.new(f"{aname}_blush_piv", None)
        scene.collection.objects.link(piv)
        piv.parent = head_j
        piv.location = (hp.x, hp.y + fy, hp.z + cz)
        for sx in (-1, 1):
            for k in range(3):
                bpy.ops.mesh.primitive_cube_add(size=1.0)
                b = bpy.context.active_object
                b.scale = (0.045, 0.025, 0.16)
                b.location = (sx * (0.20 + k * 0.085), 0.0, 0.02)
                b.rotation_euler = (0.0, math.radians(24.0), 0.0)
                b.data.materials.append(blush_m)
                b.visible_shadow = False
                b.parent = piv
                b.hide_render = True
                shells.append(b)
        for seg_x, seg_z, rot_y in ((-0.09, -0.02, 28), (-0.03, -0.04, -28), (0.03, -0.04, 28), (0.09, -0.02, -28)):
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            mw = bpy.context.active_object
            mw.scale = (0.042, 0.025, 0.09)
            mw.location = (seg_x, 0.02, seg_z)
            mw.rotation_euler = (0.0, math.radians(rot_y), 0.0)
            mw.data.materials.append(mouth_m)
            mw.visible_shadow = False
            mw.parent = piv
            mw.hide_render = True
            shells.append(mw)
    GHOSTS[aname] = dict(solid=solid_parts, shells=shells)


for aname, rig in rigs.items():
    if any(fr["actors"].get(aname, {}).get("ghost", 0) > 0 for fr in frames):
        _ghost_kit(aname, rig)


def _ghost_update(name, st, vis):
    gk = GHOSTS.get(name)
    if not gk:
        return
    inv = vis and float(st.get("ghost", 0.0)) >= 0.4
    for ob in gk["solid"]:
        ob.hide_render = (not vis) or inv
    for sh in gk["shells"]:
        sh.hide_render = not inv


def _bug_update(name, st, vis, t_now):
    k = BUGS[name]
    g = st.get("bug", 0.0)
    for s, thr in k["spots"]:
        s.hide_render = (not vis) or min(g, 1.0) < thr + 1e-3 or g <= 0.0
    a = max(0.0, min(1.0, (g - 1.4) / 0.5))                          # antennae grow out (with a little overshoot)
    for piv, objs in k["ant"]:
        sc = a * (1.0 + 0.25 * math.sin(math.pi * a)) if a < 1 else 1.0
        piv.scale = (1.0, 1.0, max(0.001, sc))
        for o in objs:
            o.hide_render = (not vis) or a <= 0.02
    w = max(0.0, min(1.0, (g - 2.4) / 0.5))
    for piv, objs, sx in k["wings"]:
        flap = 28.0 * math.sin(t_now * 2 * math.pi * 7.0)              # buzz
        piv.rotation_euler = (0, math.radians(sx * flap), math.radians(sx * 35))
        piv.scale = (max(0.001, w), 1.0, max(0.001, w))
        for o in objs:
            o.hide_render = (not vis) or w <= 0.02


# holes: anyone below the floor stands in a visible pit (dark hole + cracked rim chunks) that follows them
HOLES = {}


def _make_hole(aname):
    import random as _r
    rng = _r.Random(hash(aname) & 0xffff)
    root = bpy.data.objects.new(aname + "_hole", None)
    scene.collection.objects.link(root)
    pit = bpy.data.meshes.new("pit")
    n, R = 20, 1.0
    vs = [(0.0, 0.0, 0.0)] + [(R * math.cos(2 * math.pi * k / n) * rng.uniform(0.9, 1.1),
                                R * math.sin(2 * math.pi * k / n) * rng.uniform(0.9, 1.1), 0.0) for k in range(n)]
    fs = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    pit.from_pydata(vs, [], fs)
    pit.materials.append(bsets.mat("pit", "#1b1512", 0.95))
    po = bpy.data.objects.new("pit", pit)
    scene.collection.objects.link(po)
    po.parent = root
    po.location = (0, 0, 0.03)
    objs = [po]
    rim = [bsets.mat("rim_a", "#8a7f78", 0.85), bsets.mat("rim_b", "#5c534d", 0.85)]
    for k in range(14):                                   # broken floor chunks tilted around the edge
        a = 2 * math.pi * k / 14 + rng.uniform(-0.15, 0.15)
        me = bpy.data.meshes.new("chunk")
        sx, sy, sz = rng.uniform(0.18, 0.32), rng.uniform(0.12, 0.22), rng.uniform(0.06, 0.12)
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(rng.choice(rim))
        c = bpy.data.objects.new("chunk", me)
        scene.collection.objects.link(c)
        c.parent = root
        r = 1.05 + rng.uniform(-0.05, 0.12)
        c.location = (r * math.cos(a), r * math.sin(a), 0.07)
        c.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), a)
        objs.append(c)
    HOLES[aname] = (root, objs)


for aname in rigs:
    if any(fr["actors"].get(aname, {}).get("loc", (0, 0, 0))[2] < -0.08 for fr in frames):
        _make_hole(aname)

GROUND = {}      # (round x, round y) -> top of the floor there (sidewalks and paths sit above z = 0)


def _ground_z(x, y):
    """Height of the walkable surface around (x, y): rays straight down at the hole's rim (outside the body),
    ignoring characters; the highest floor hit below 0.6 wins. Cached per 0.25 stud."""
    key = (round(x * 4), round(y * 4))
    if key in GROUND:
        return GROUND[key]
    dg = bpy.context.evaluated_depsgraph_get()
    rig_objs = {o.name for r in rigs.values() for o in r["collection"].objects}
    best = 0.0
    for dx, dy in ((1.9, 0), (-1.9, 0), (0, 1.9), (0, -1.9)):
        ok, loc, _n, _i, ob, _m = scene.ray_cast(dg, (x + dx, y + dy, 0.6), (0, 0, -1), distance=1.2)
        if ok and ob is not None and ob.name not in rig_objs and not ob.name.startswith(("pit", "chunk")):
            best = max(best, loc[2])
    GROUND[key] = best
    return best

# face swaps: one image node per head material, swapped by a frame handler
face_nodes = {}
for name, rig in rigs.items():
    head = rig["parts"]["Head"]
    for slot in head.material_slots:
        for n in slot.material.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                face_nodes[name] = (n, n.image)
face_imgs = {}


FACE_ALIASES = {
    "grin": "triumph", "laugh": "laughing", "joy": "xd_laugh",
    "blushing": "smug_blep", "love": "puppy_beg", "starstruck": "excited",
    "rizz": "flirty", "smug": "cocky_side", "sus": "incredulous",
    "side_eye": "unimpressed", "deadpan": "bored", "blank": "cold",
    "talk": "confident", "shock": "shocked", "jaw_drop": "wtf",
    "mindblown": "shock_blush", "sweat": "nervous", "teary": "worried_plead",
    "cry": "crying", "sob": "crying_sob", "furious": "rage",
    "evil": "devious", "scream": "excited_yell", "terror": "scared",
    "sleep": "tired", "scowl": "furious_scowl", "smirk": "devious",
    "money": "triumph", "cringe": "pain", "worried": "worried_plead",
    "tongue_out": "chaotic_blep", "freaky": "chaotic_blep", "fang_grin": "devious",
}


def face_image(fname, avatar_name=""):
    if not fname or fname in ("neutral", "idle"):
        return None
    cache_key = f"{avatar_name}:{fname}" if avatar_name else fname
    if cache_key not in face_imgs:
        resolved = fname if os.path.exists(os.path.join(FACES, fname + ".png")) else FACE_ALIASES.get(fname, fname)
        # Prefer character-specific eye-colored variant `<avatar>_<expr>.png` if present
        p_av = os.path.join(FACES, f"{avatar_name}_{resolved}.png") if avatar_name else ""
        p_def = os.path.join(FACES, resolved + ".png")
        p = p_av if (p_av and os.path.exists(p_av)) else p_def
        face_imgs[cache_key] = bpy.data.images.load(p, check_existing=True) if os.path.exists(p) else None
    return face_imgs[cache_key]


# ------------------------------------------------------------------ compositor: bloom + grade


def build_compositor(lk):
    """Exposure -> bloom (glare) -> to sRGB -> saturation, contrast, lift -> back to linear.
    Grading in display space matches Roblox ColorCorrection (contrast pivots on mid grey)."""
    ng = bpy.data.node_groups.new("bounce_comp", "CompositorNodeTree")
    try:
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    except Exception:
        pass
    N, L = ng.nodes, ng.links.new
    rl = N.new("CompositorNodeRLayers")
    cur = rl.outputs["Image"]
    if final and "Normal" in rl.outputs and "Diffuse Color" in rl.outputs:
        try:
            dn = N.new("CompositorNodeDenoise")
            dn.inputs["HDR"].default_value = True
            dn.inputs["Prefilter"].default_value = "Accurate"
            L(cur, dn.inputs["Image"])
            L(rl.outputs["Normal"], dn.inputs["Normal"])
            L(rl.outputs["Diffuse Color"], dn.inputs["Albedo"])
            cur = dn.outputs["Image"]
        except Exception:
            pass
    if lk.get("exposure"):
        ex = N.new("CompositorNodeExposure")
        ex.inputs["Exposure"].default_value = lk["exposure"]
        L(cur, ex.inputs["Image"])
        cur = ex.outputs["Image"]
    if lk.get("bloom"):
        g = N.new("CompositorNodeGlare")
        g.inputs["Type"].default_value = "Bloom"
        try:
            g.inputs["Quality"].default_value = "High" if final else "Medium"
        except Exception:
            pass
        g.inputs["Threshold"].default_value = min(0.86, lk.get("bloom_threshold", 0.9))
        g.inputs["Smoothness"].default_value = 0.42
        g.inputs["Strength"].default_value = max(0.45, lk["bloom"] * 1.15)
        g.inputs["Size"].default_value = max(0.62, lk.get("bloom_size", 0.55))
        L(cur, g.inputs["Image"])
        cur = g.outputs["Image"]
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


# ------------------------------------------------------------------ DOF


def cam_quat(pos, target, roll):
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat("-Z", "Y")
    q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
    return q


def _interp(table, h):
    """table: ((framed_height, px), ...) descending heights."""
    if h >= table[0][0]:
        return table[0][1]
    for (h0, p0), (h1, p1) in zip(table, table[1:]):
        if h >= h1:
            u = (h0 - h) / (h0 - h1)
            return p0 + (p1 - p0) * u
    return table[-1][1]


def auto_fstop(D, fov_deg, px540, behind=12.0):
    """f-stop that blurs a background `behind` studs past the focus plane by px540 px (at 540 wide)."""
    if px540 <= 0.05:
        return 0.0
    f = 12.0 / math.tan(math.radians(fov_deg) / 2)     # mm, 24 mm sensor height
    Dm, Db = D * 1000.0, (D + behind) * 1000.0
    coc_mm = px540 * (RES[0] / 540.0) / RES[1] * 24.0
    N = f * f * (Db - Dm) / (coc_mm * Db * max(Dm - f, 1.0))
    return max(0.02, min(64.0, N))


dof_table = LOOK.get("dof")
use_dof = DOF > 0 or (DOF == 0 and bool(dof_table))
cam.data.dof.use_dof = use_dof
if DOF > 0:
    cam.data.dof.aperture_fstop = DOF

# ------------------------------------------------------------------ keyframes (one per frame for everything)
dof_log = []
for i, fr in enumerate(frames):
    f = i + 1
    c = fr["cam"]
    cam.location = c["pos"]
    cam.rotation_quaternion = cam_quat(c["pos"], c["target"], c["roll"])
    cam.data.angle = math.radians(c["fov"])
    cam.data.shift_x, cam.data.shift_y = c["sx"], c["sy"]
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cam.data.keyframe_insert("lens", frame=f)
    cam.data.keyframe_insert("shift_x", frame=f)
    cam.data.keyframe_insert("shift_y", frame=f)
    if use_dof:
        D = (Vector(c["pos"]) - Vector(c["target"])).length
        cam.data.dof.focus_distance = D
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        if DOF == 0:
            h = 2 * D * math.tan(math.radians(c["fov"]) / 2)
            px = _interp(dof_table, h)
            N = auto_fstop(D, c["fov"], px)
            cam.data.dof.aperture_fstop = N if N > 0 else 64.0
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
            dof_log.append((f, round(h, 1), round(px, 1), round(N, 2)))
    for name, st in fr["actors"].items():
        rig = rigs[name]
        r = rig["root"]
        r.location = st["loc"]
        r.rotation_euler = (0, 0, st["yaw"])
        sc = st.get("scale", 1.0)
        r.scale = (sc, sc, sc)
        r.keyframe_insert("location", frame=f)
        r.keyframe_insert("rotation_euler", frame=f)
        r.keyframe_insert("scale", frame=f)
        r.hide_render = not st.get("vis", True)
        r.keyframe_insert("hide_render", frame=f)
        for part, e in st["joints"].items():
            j = rig["joints"][part]
            j.rotation_mode = JOINT_ORDER.get(part, "XYZ")
            j.rotation_euler = e
            j.keyframe_insert("rotation_euler", frame=f)
if dof_log:
    print("DOF (frame, framed h, px, f-stop):", dof_log[:: max(1, len(dof_log) // 8)])


# visibility of children follows root via a handler (hide_render does not inherit)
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
        if name in HOLES:
            root, objs = HOLES[name]
            depth = -st["loc"][2]
            show = vis and depth > 0.08
            for o in objs:
                o.hide_render = not show
            if show:
                rad = 1.35 + 0.25 * min(1.0, depth / 2.0) + 0.25 * st.get("girth", 0.0)
                root.location = (st["loc"][0], st["loc"][1], HOLE_Z.get((name, scn.frame_current), 0.0))
                root.scale = (rad, rad, 1.0)
        if name in BUGS:
            _bug_update(name, st, vis, t_now)
        if name in TENTACLES:
            _tentacle_update(name, st, vis, t_now)
        if name in GHOSTS:
            _ghost_update(name, st, vis)
        if name in BELLY:
            g = st.get("girth", 0.0)
            BELLY[name].hide_render = (not vis) or g < 0.03
            BELLY[name].scale = (1.0 + 0.22 * g, 1.0 + 1.25 * g, 0.92 - 0.05 * g)   # x wide, y = belly out
        fn = st.get("face")
        if name in face_nodes:
            node, orig = face_nodes[name]
            av_n = data["actors"].get(name, name)
            node.image = (face_image(fn, av_n) if fn else None) or orig   # None = the avatar's own face
        # Dynamic 3D hair physics: secondary velocity-lag sway + wind flutter on hair pivot
        hpiv = rigs[name].get("hair_piv")
        if hpiv is not None and vis:
            prev_fr = frames[max(0, i - 1)]
            pst = prev_fr["actors"].get(name, st)
            fps_v = float(data.get("fps", 24.0))
            dx = (st["loc"][0] - pst["loc"][0]) * fps_v
            dy = (st["loc"][1] - pst["loc"][1]) * fps_v
            dz = (st["loc"][2] - pst["loc"][2]) * fps_v
            yaw_r = math.radians(st.get("yaw", 0.0))
            # Transform horizontal velocity into character local space so moving forward tilts hair back
            fwd_v = -dx * math.sin(yaw_r) + dy * math.cos(yaw_r)
            lat_v = dx * math.cos(yaw_r) + dy * math.sin(yaw_r)
            d_yaw = ((st.get("yaw", 0.0) - pst.get("yaw", 0.0) + 180.0) % 360.0 - 180.0) * fps_v
            phase = sum(ord(c) for c in name) * 0.7
            w_p = 1.6 * math.sin(t_now * 2.7 + phase) + 0.8 * math.cos(t_now * 4.3 + phase)
            w_r = 1.4 * math.cos(t_now * 2.2 + phase)
            rx = max(-14.0, min(14.0, fwd_v * 0.45 - dz * 1.1 + w_p))
            ry = max(-11.0, min(11.0, -lat_v * 0.38 + w_r))
            rz = max(-16.0, min(16.0, -d_yaw * 0.045 + 0.9 * math.sin(t_now * 1.9 + phase)))
            hpiv.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    bsets.update_effects(scn.frame_current, data, fr)
    bsets.update_cutaways(fr["cam"]["pos"], fr["cam"].get("target"))
    bsets.apply_shot_hides(fr.get("cut", 0), (scn.frame_current - 1) / data["fps"])   # per shot, never mid-shot


bsets.build_effects(data, lk=LOOK, set_name=SET_NAME)
bsets.precompute_shot_hides(frames, data["fps"])
HOLE_Z = {}                         # (actor, frame) -> floor height under that actor's hole
for _fi, _fr in enumerate(frames):
    for _n in HOLES:
        _st = _fr["actors"].get(_n)
        if _st and _st["loc"][2] < -0.08:
            HOLE_Z[(_n, _fi + 1)] = _ground_z(_st["loc"][0], _st["loc"][1])
bpy.app.handlers.frame_change_pre.append(_apply_frame)

# linear interpolation between the per-frame keys (motion blur samples between frames)
for ob in list(bpy.data.objects) + [cam.data]:
    ad = getattr(ob, "animation_data", None)
    if ad and ad.action:
        try:
            for fc in ad.action.fcurves:
                if fc.data_path == "hide_render":
                    continue
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        except AttributeError:  # Blender 5 layered actions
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
print("LOOK", LOOK["name"], "quality", QUALITY, "dof", "auto" if DOF == 0 else DOF)
bpy.ops.render.render(animation=True)
print("RENDERED", scene.frame_start, scene.frame_end, "->", outdir)
