"""Sets, looks, props and effects for the bounce renderer (Blender side).

Looks (LOOKS, chosen per set in SET_LOOK, overridable from bake.json "look" or --look):
    day       Roblox Future daylight: warm sun (2 deg penumbra), blue-violet ambient, bloom 0.3, sat 1.1x,
              pale-cyan distance haze from 60 studs, light DOF on mediums/close-ups.
    night     moonlit baseplate: same strong key (the floor stays lime), dark navy ambient, bloom 0.6,
              sat 1.5x + contrast, dark blue haze, heavy DOF.
    interior  pastel high key: +0.7 EV, soft key, sat 0.85, warm-pink lift, bloom on highlights.
Sets
    baseplate        Roblox 2022 baseplate (lime, inset rounded squares) under a cloud sky, voxel pines,
                     stepped grey/lavender pillars, pastel blocks far away.
    baseplate_night  the Forsaken-slap look: same floor, navy sky with grey 4-point stars, lavender stepped
                     pillars, dark voxel pines, a few neon glows.
    driveway         suburban: brick house with a white garage door, concrete driveway, lawn, mulch + bushes,
                     road with double yellow, houses across the street and far rows, low-poly pines, clouds.
Props: dict(kind="box", pos=(x,y,z_bottom), size=(sx,sy,sz), color="#rrggbb", yaw=deg)
Effects (keyed per frame at build time, see build_effects):
    dust     t, pos, n=7, size=0.55, spread=2.0, dur=0.45
    sparkle  t, pos, size=0.8, hold=3 (frames), n=1, area=0 (studs), every=4.5 (frames between stars)
    impact   t, pos, radius=1.6, n=7, style="burst" (radial strokes facing camera) | "ground" (arcs on floor), frames=2
    flash    handled in tools/post.py (t, color="#ffffff", half=3 frames, peak=1.0)
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# ------------------------------------------------------------------ looks

LOOKS = {
    "day": dict(
        exposure=0.0, sat=1.14, contrast=0.08, lift=(0.0, 0.0, 0.0),
        bloom=0.36, bloom_threshold=0.92, bloom_size=0.54,
        hdri="day_puresky.hdr", hdri_strength=0.36, hdri_sat=1.18,
        haze=dict(color="#cfe6f4", start=62.0, scale=165.0, max=0.68),
        dof=((18.0, 1.1), (10.0, 7.0), (5.5, 14.0)),
        sun=dict(energy=2.75, elev=44.0, az=-38.0, color="#fff0d8", angle=2.2),
        ambient=dict(color="#8ca2eb", strength=0.56),
        wind="leaves",
    ),
    "night": dict(
        exposure=0.02, sat=1.16, contrast=0.12, lift=(0.0, 0.0, 0.01),
        bloom=0.56, bloom_threshold=0.90, bloom_size=0.62,
        hdri="night_puresky.hdr", hdri_strength=0.65, hdri_sat=1.18,
        orb=dict(color="#cfeaff", radius=48.0, dist=580.0, elev=14.0, az=18.0, emit=2.6),
        haze=dict(color="#151b42", start=32.0, scale=68.0, max=0.84),
        dof=((18.0, 1.5), (10.0, 9.2), (5.5, 16.8)),
        sun=dict(energy=3.8, elev=45.0, az=35.0, color="#dce8ff", angle=2.2),
        ambient=dict(color="#4f5eb8", strength=0.45),
        wind="fireflies",
    ),
    "interior": dict(
        exposure=0.36, sat=0.98, contrast=0.04, lift=(0.018, 0.008, 0.014),
        bloom=0.46, bloom_threshold=0.84, bloom_size=0.56,
        haze=None,
        dof=((16.0, 1.1), (10.0, 7.2), (5.5, 14.0)),
        sun=dict(energy=1.6, elev=58.0, az=-22.0, color="#fff4ec", angle=6.0),
        ambient=dict(color="#cbbdd6", strength=0.58),
    ),
}
LOOKS["hall"] = dict(
    exposure=0.02, sat=1.10, contrast=0.08, lift=(0.0, 0.0, 0.006),
    bloom=0.42, bloom_threshold=0.88, bloom_size=0.55, haze=None,
    dof=((16.0, 1.1), (10.0, 7.0), (5.5, 13.8)),
    sun=dict(energy=0.0, elev=70.0, az=-30.0, color="#fff6ea", angle=8.0, shadow=False),
    ambient=dict(color="#b9c2f0", strength=0.46), lights=0.72, wind="dust_motes")
LOOKS["hall_night"] = dict(
    exposure=0.0, sat=1.14, contrast=0.12, lift=(0.006, 0.0, 0.014),
    bloom=0.62, bloom_threshold=0.84, bloom_size=0.64, haze=None,
    dof=((16.0, 1.6), (10.0, 9.2), (5.5, 16.8)),
    sun=dict(energy=0.0, elev=40.0, az=40.0, color="#9fb4ff", angle=4.0, shadow=False),
    ambient=dict(color="#4b479e", strength=0.62), lights=0.32, night=True, wind="dust_motes")
LOOKS["room"] = dict(
    exposure=0.14, sat=1.10, contrast=0.08, lift=(0.008, 0.002, 0.008),
    bloom=0.48, bloom_threshold=0.86, bloom_size=0.56, haze=None,
    dof=((16.0, 1.2), (10.0, 7.8), (5.5, 15.0)),
    sun=dict(energy=0.0, elev=40.0, az=-30.0, color="#fff1dc", angle=4.0, shadow=False),
    ambient=dict(color="#bfa8ce", strength=0.44), lights=0.68, wind="dust_motes")
LOOKS["dusk"] = dict(
    exposure=0.0, sat=1.18, contrast=0.10, lift=(0.01, 0.002, 0.006),
    bloom=0.46, bloom_threshold=0.92, bloom_size=0.60,
    hdri="golden_puresky.hdr", hdri_strength=0.34, hdri_sat=1.32,
    orb=dict(color="#ffcf84", radius=40.0, dist=600.0, elev=12.0, az=22.0, emit=2.8),
    haze=dict(color="#f2a37a", start=48.0, scale=135.0, max=0.68),
    dof=((18.0, 1.4), (10.0, 8.2), (5.5, 15.6)),
    sun=dict(energy=3.1, elev=16.0, az=-52.0, color="#ffb270", angle=2.8),
    ambient=dict(color="#9c72d4", strength=0.52),
    sky=[(0.0, "#ffcf8a"), (0.05, "#ff9a62"), (0.2, "#e2607a"), (0.55, "#6a4aa8"), (1.0, "#2d2a6e")],
    clouds=[(0.5, "#d9879a"), (0.75, "#ffd2a8")],
    puddles=True, sunbeams=True, wind="autumn")
LOOKS["golden"] = dict(LOOKS["dusk"])
LOOKS["sakura_dusk"] = dict(
    exposure=0.0, sat=1.18, contrast=0.10, lift=(0.012, 0.0, 0.018),
    bloom=0.48, bloom_threshold=0.92, bloom_size=0.60,
    hdri="twilight_puresky.hdr", hdri_strength=0.32, hdri_sat=1.38,
    orb=dict(color="#ffd4e8", radius=40.0, dist=600.0, elev=13.0, az=-18.0, emit=2.6),
    haze=dict(color="#a974cf", start=44.0, scale=130.0, max=0.70),
    dof=((18.0, 1.4), (10.0, 8.6), (5.5, 16.0)),
    sun=dict(energy=2.75, elev=18.5, az=-44.0, color="#ffd0e4", angle=2.6),
    ambient=dict(color="#8e60d8", strength=0.56),
    puddles=True, sunbeams=True, wind="sakura")
LOOKS["rainy_twilight"] = dict(
    exposure=0.0, sat=1.14, contrast=0.10, lift=(0.0, 0.0, 0.016),
    bloom=0.46, bloom_threshold=0.92, bloom_size=0.60,
    hdri="twilight_puresky.hdr", hdri_strength=0.28, hdri_sat=1.30,
    haze=dict(color="#7e6ca8", start=40.0, scale=120.0, max=0.72),
    dof=((18.0, 1.4), (10.0, 8.4), (5.5, 15.8)),
    sun=dict(energy=2.1, elev=22.0, az=-40.0, color="#ffd1e8", angle=4.2),
    ambient=dict(color="#7c75c4", strength=0.60),
    puddles=True, wind="rain")
LOOKS["moonlit"] = dict(
    exposure=0.0, sat=1.18, contrast=0.14, lift=(0.008, 0.002, 0.018),
    bloom=0.56, bloom_threshold=0.90, bloom_size=0.64,
    hdri="night_puresky.hdr", hdri_strength=0.68, hdri_sat=1.26,
    orb=dict(color="#ebe2ff", radius=56.0, dist=540.0, elev=19.5, az=0.0, emit=2.6),
    haze=dict(color="#251a4e", start=34.0, scale=82.0, max=0.82),
    dof=((18.0, 1.6), (10.0, 9.5), (5.5, 17.5)),
    sun=dict(energy=2.95, elev=22.0, az=145.0, color="#d6caff", angle=2.5),
    ambient=dict(color="#6e56be", strength=0.56),
    puddles=True, wind="sakura", night=True)
LOOKS["aerial"] = dict(LOOKS["day"], haze=None, wind=None,
                       dof=((18.0, 0.0), (10.0, 0.0), (5.5, 0.0)))     # high aerials: no haze wash, no blur
SET_LOOK = {"baseplate": "day", "baseplate_night": "night", "driveway": "day", "interior": "interior",
            "school_hall": "hall", "school_hall_night": "hall_night", "cafeteria": "hall", "bedroom": "room",
            "park": "day", "school_front": "day"}


def look_for(set_name, override=None):
    """Look dict for a set; override: a look name or a dict of keys to replace (from bake.json "look")."""
    base = SET_LOOK.get(set_name, "night" if str(set_name).endswith("night") else "day")
    jp = os.path.join(HERE, "setlib", str(set_name) + ".json")          # saved sets declare their look
    if set_name not in SET_LOOK and os.path.exists(jp):
        import json
        base = json.load(open(jp, encoding="utf8")).get("look", base)
    if isinstance(override, str):
        base, override = override, None
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in LOOKS[base].items()}
    lk["name"] = base
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(lk.get(k), dict):
            lk[k].update(v)
        else:
            lk[k] = v
    return lk


# ------------------------------------------------------------------ basics


def hexcol(h, a=1.0):
    if not isinstance(h, str):
        return tuple(h) if len(h) == 4 else (h[0], h[1], h[2], a)
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    return (c[0], c[1], c[2], a)


def mat(name, color, rough=0.6, emit=0.0, spec=0.35, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(color)
    b.inputs["Roughness"].default_value = rough
    if metal:
        try:
            b.inputs["Metallic"].default_value = float(metal)
        except KeyError:
            pass
    if coat:
        try:
            b.inputs["Coat Weight"].default_value = float(coat)
        except KeyError:
            pass
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if emit:
        b.inputs["Emission Color"].default_value = hexcol(color)
        b.inputs["Emission Strength"].default_value = emit
    return m


def emit_mat(name, color, strength=1.0, alpha=1.0):
    """Pure emission (effects, glows, stars): no shading, no haze, optional alpha."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexcol(color)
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


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, loc, size, material, yaw=0.0, bevel=0.06):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.materials.append(material)
    ob = _link(bpy.data.objects.new(name, me))
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(yaw))
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width = bevel
        md.segments = 2
    return ob


class Batch:
    """Many boxes / prisms merged into one mesh per material (hundreds of set pieces at the cost of a few objects)."""

    def __init__(self, name):
        self.name = name
        self.parts = {}     # material -> (verts, faces)
        self.uv_parts = {}  # material -> (verts, faces, uvs)

    def box(self, center, size, material, yaw=0.0):
        cx, cy, cz = center
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        for (x, y, z) in ((-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                          (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)):
            vs.append((cx + x * c - y * s, cy + x * s + y * c, cz + z))
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            fs.append(tuple(o + i for i in f))

    def cone(self, center, r0, r1, h, material, sides=7, rot=0.0):
        """Frustum (r1=0: cone) standing on center (bottom centre)."""
        cx, cy, cz = center
        vs, fs = self.parts.setdefault(material, ([], []))
        o = len(vs)
        for k in range(sides):
            a = rot + 2 * math.pi * k / sides
            vs.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cz))
        top = []
        if r1 > 1e-4:
            for k in range(sides):
                a = rot + 2 * math.pi * k / sides
                vs.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cz + h))
            for k in range(sides):
                k2 = (k + 1) % sides
                fs.append((o + k, o + k2, o + sides + k2, o + sides + k))
            fs.append(tuple(o + sides + k for k in range(sides)))
        else:
            vs.append((cx, cy, cz + h))
            for k in range(sides):
                fs.append((o + k, o + (k + 1) % sides, o + sides))
        fs.append(tuple(o + k for k in reversed(range(sides))))

    def uv_quad(self, center, width, height, material, rx=90.0, ry=0.0, rz=0.0):
        """Double-sided alpha-mapped UV card inside Batch (for botanical leaf clusters & grass tufts)."""
        cx, cy, cz = center
        hw, hh = width * 0.5, height * 0.5
        vs, fs, uvs = self.uv_parts.setdefault(material, ([], [], []))
        o = len(vs)
        ax, ay, az = math.radians(rx), math.radians(ry), math.radians(rz)
        from mathutils import Euler
        rot = Euler((ax, ay, az), "XYZ").to_matrix()
        corners = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
        for c, uv in zip(corners, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            p = rot @ Vector(c)
            vs.append((cx + p.x, cy + p.y, cz + p.z))
            uvs.append(uv)
        fs.append((o, o + 1, o + 2, o + 3))

    def build(self, shadows=True):
        obs = []
        for m, (vs, fs) in self.parts.items():
            me = bpy.data.meshes.new(self.name)
            me.from_pydata(vs, [], fs)
            me.materials.append(m)
            me.update()
            ob = _link(bpy.data.objects.new(self.name, me))
            if not shadows:
                ob.visible_shadow = False
            obs.append(ob)
        for m, (vs, fs, uvs) in self.uv_parts.items():
            me = bpy.data.meshes.new(self.name + "_uv")
            me.from_pydata(vs, [], fs)
            uv = me.uv_layers.new(name="UVMap")
            for lp in me.loops:
                uv.data[lp.index].uv = uvs[lp.vertex_index]
            me.materials.append(m)
            me.update()
            ob = _link(bpy.data.objects.new(self.name + "_uv", me))
            if not shadows:
                ob.visible_shadow = False
            obs.append(ob)
        return obs


def plane(name, x0, y0, x1, y1, z, material):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(material)
    return _link(bpy.data.objects.new(name, me))


# ------------------------------------------------------------------ baseplate texture

STUD_PITCH = 1.36  # studs between square centres: slap f10 floor rows give pitch/camera-height 0.38 with h 3.6


def _stud_images(px=256):
    """Colour + height for one tile of the Roblox 2022 baseplate: a lime plate with one inset rounded square
    (48 % of the pitch, corner radius 30 % of its half size), a dark-green groove ring around it, the square
    floor a touch lighter. Measured from slap f10/f45: plate (82,184,72), square (90,199,72), groove ~#2e8f2c."""
    import numpy as np
    y, x = np.mgrid[0:px, 0:px].astype(np.float32) / px
    cx, cy = x - 0.5, y - 0.5
    half, rad = 0.235, 0.075
    qx, qy = np.abs(cx) - (half - rad), np.abs(cy) - (half - rad)
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - rad
    plate = np.array(hexcol("#58bb47")[:3], np.float32)
    floor = np.array(hexcol("#5fc44c")[:3], np.float32)
    groove = np.array(hexcol("#17681a")[:3], np.float32)
    inside = np.clip(0.5 - d / 0.006, 0, 1)[..., None]
    col = floor * inside + plate * (1 - inside)
    ring = np.exp(-((d + 0.011) / 0.019) ** 2)[..., None]          # groove just inside the edge
    col = col * (1 - ring) + groove * ring
    halo = (np.exp(-np.maximum(d, 0) / 0.03) * (d > 0))[..., None]  # soft shade on the plate around the edge
    col = col * (1 - 0.12 * halo)
    # height: plate 1, recess 0 with a short rounded wall
    h = np.clip((d + 0.012) / 0.024, 0, 1)
    h = h * h * (3 - 2 * h)
    rgba = np.concatenate([col, np.ones_like(col[..., :1])], -1)
    img = bpy.data.images.new("stud_col", px, px, alpha=False, float_buffer=True)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    himg = bpy.data.images.new("stud_h", px, px, alpha=False, float_buffer=True)
    hh = np.repeat(h[..., None], 3, -1)
    himg.pixels.foreach_set(np.concatenate([hh, np.ones_like(hh[..., :1])], -1).astype(np.float32).ravel())
    try:
        himg.colorspace_settings.name = "Non-Color"
    except Exception:
        pass
    img.update()
    himg.update()
    return img, himg


def baseplate(size=1600.0, pitch=STUD_PITCH):
    ob = plane("baseplate", -size / 2, -size / 2, size / 2, size / 2, 0, bpy.data.materials.new("baseplate"))
    m = ob.data.materials[0]
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.62
    try:
        b.inputs["Specular IOR Level"].default_value = 0.3
    except KeyError:
        pass
    col, hgt = _stud_images()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / pitch, 1 / pitch, 1)
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = col
    tx.interpolation = "Smart"
    th = nt.nodes.new("ShaderNodeTexImage")
    th.image = hgt
    th.interpolation = "Smart"
    for t in (tx, th):
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(th.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    return ob


# ------------------------------------------------------------------ procedural ground materials


def _noise_mat(name, c1, c2, scale=40.0, rough=0.85, speck=None, speck_scale=260.0, bump=0.0, detail=4.0):
    """Two-colour noise material (concrete, asphalt, lawn, mulch); optional dark speckles and bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.25
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale / 100.0
    nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = hexcol(c1)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = hexcol(c2)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    col = ramp.outputs[0]
    if speck:
        vz = nt.nodes.new("ShaderNodeTexNoise")
        vz.inputs["Scale"].default_value = speck_scale / 100.0 * 10
        vz.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], vz.inputs["Vector"])
        r2 = nt.nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.elements[0].position = 0.3
        r2.color_ramp.elements[0].color = (1, 1, 1, 1)
        r2.color_ramp.elements[1].position = 0.36
        r2.color_ramp.elements[1].color = (0, 0, 0, 1)
        nt.links.new(vz.outputs["Fac"], r2.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(r2.outputs[0], mix.inputs[0])
        nt.links.new(col, mix.inputs[6])
        mix.inputs[7].default_value = hexcol(speck)
        col = mix.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


TEX = os.path.join(ROOT, "assets", "textures")


def tex_mat(name, kind, tile=10.0, tint="#ffffff", tint_mix=0.0, bright=1.0, rough=0.85, normal=0.6, box_proj=True):
    """Image-textured material (assets/textures/<kind>_col.jpg + _nrm.jpg, CC0), tiled every `tile` studs in world/object
    space using triplanar BOX projection so vertical walls and sloped roofs never stretch into stripes."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.25
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / tile, 1.0 / tile, 1.0 / tile)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    col = nt.nodes.new("ShaderNodeTexImage")
    col.image = bpy.data.images.load(os.path.join(TEX, kind + "_col.jpg"), check_existing=True)
    if box_proj:
        col.projection = "BOX"
        col.projection_blend = 0.16
    nt.links.new(mp.outputs["Vector"], col.inputs["Vector"])
    out = col.outputs["Color"]
    if tint_mix > 0:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "COLOR"
        mix.inputs[0].default_value = tint_mix
        nt.links.new(out, mix.inputs[6])
        mix.inputs[7].default_value = hexcol(tint)
        out = mix.outputs[2]
    if abs(bright - 1.0) > 1e-3:
        bc = nt.nodes.new("ShaderNodeBrightContrast")
        bc.inputs["Bright"].default_value = bright - 1.0
        nt.links.new(out, bc.inputs["Color"])
        out = bc.outputs["Color"]
    nt.links.new(out, b.inputs["Base Color"])
    np_ = os.path.join(TEX, kind + "_nrm.jpg")
    if normal and os.path.exists(np_):
        nm = nt.nodes.new("ShaderNodeTexImage")
        nm.image = bpy.data.images.load(np_, check_existing=True)
        nm.image.colorspace_settings.name = "Non-Color"
        if box_proj:
            nm.projection = "BOX"
            nm.projection_blend = 0.16
        nt.links.new(mp.outputs["Vector"], nm.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal
        nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def pbr_mat(name, prefix, tile=10.0, tint="#ffffff", tint_mix=0.0, bright=1.0,
            rough_mult=1.0, normal=0.65, spec=0.38, coat=0.0, metallic=0.0, box_proj=True):
    """Full CC0 PBR material (assets/textures/<prefix>_col.jpg + _nrm.jpg + _rgh.jpg) with triplanar BOX support."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    for k, val in (("Specular IOR Level", spec), ("Coat Weight", coat), ("Metallic", metallic)):
        if k in b.inputs:
            b.inputs[k].default_value = val
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / tile, 1.0 / tile, 1.0 / tile)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    col_p = os.path.join(TEX, prefix + "_col.jpg")
    if os.path.exists(col_p):
        col = nt.nodes.new("ShaderNodeTexImage")
        col.image = bpy.data.images.load(col_p, check_existing=True)
        if box_proj:
            col.projection = "BOX"
            col.projection_blend = 0.16
        nt.links.new(mp.outputs["Vector"], col.inputs["Vector"])
        out = col.outputs["Color"]
        if tint_mix > 0:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "COLOR"
            mix.inputs[0].default_value = tint_mix
            nt.links.new(out, mix.inputs[6])
            mix.inputs[7].default_value = hexcol(tint)
            out = mix.outputs[2]
        if abs(bright - 1.0) > 1e-3:
            bc = nt.nodes.new("ShaderNodeBrightContrast")
            bc.inputs["Bright"].default_value = bright - 1.0
            nt.links.new(out, bc.inputs["Color"])
            out = bc.outputs["Color"]
        nt.links.new(out, b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = hexcol(tint)
    rgh_p = os.path.join(TEX, prefix + "_rgh.jpg")
    if os.path.exists(rgh_p):
        rg = nt.nodes.new("ShaderNodeTexImage")
        rg.image = bpy.data.images.load(rgh_p, check_existing=True)
        try:
            rg.image.colorspace_settings.name = "Non-Color"
        except Exception:
            pass
        if box_proj:
            rg.projection = "BOX"
            rg.projection_blend = 0.16
        nt.links.new(mp.outputs["Vector"], rg.inputs["Vector"])
        if abs(rough_mult - 1.0) > 1e-3:
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            mul.use_clamp = True
            nt.links.new(rg.outputs["Color"], mul.inputs[0])
            mul.inputs[1].default_value = rough_mult
            nt.links.new(mul.outputs[0], b.inputs["Roughness"])
        else:
            nt.links.new(rg.outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = min(1.0, 0.75 * rough_mult)
    np_ = os.path.join(TEX, prefix + "_nrm.jpg")
    if normal and os.path.exists(np_):
        nm = nt.nodes.new("ShaderNodeTexImage")
        nm.image = bpy.data.images.load(np_, check_existing=True)
        try:
            nm.image.colorspace_settings.name = "Non-Color"
        except Exception:
            pass
        if box_proj:
            nm.projection = "BOX"
            nm.projection_blend = 0.16
        nt.links.new(mp.outputs["Vector"], nm.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal
        nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def wet_puddle_mat(name="wet_pavement", prefix="stone_tile", tile=8.5, tint="#9b92ad",
                   tint_mix=0.28, puddle_scale=0.075, puddle_thresh=0.53):
    """PBR stone/pavement floor with organic glossy mirror water puddles (vid3 twilight street look)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / tile, 1.0 / tile, 1.0 / tile)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    col = nt.nodes.new("ShaderNodeTexImage")
    col_p = os.path.join(TEX, prefix + "_col.jpg")
    if not os.path.exists(col_p):
        col_p = os.path.join(TEX, "concrete_col.jpg")
    col.image = bpy.data.images.load(col_p, check_existing=True)
    nt.links.new(mp.outputs["Vector"], col.inputs["Vector"])

    dry_col = col.outputs["Color"]
    if tint_mix > 0:
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "COLOR"
        mix_t.inputs[0].default_value = tint_mix
        nt.links.new(dry_col, mix_t.inputs[6])
        mix_t.inputs[7].default_value = hexcol(tint)
        dry_col = mix_t.outputs[2]

    # Smooth puddle island mask in world space
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = puddle_scale
    nz.inputs["Detail"].default_value = 3.5
    nz.inputs["Roughness"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    pmask = nt.nodes.new("ShaderNodeValToRGB")
    pmask.color_ramp.elements[0].position = max(0.05, puddle_thresh - 0.05)
    pmask.color_ramp.elements[0].color = (0, 0, 0, 1)
    pmask.color_ramp.elements[1].position = min(0.95, puddle_thresh + 0.04)
    pmask.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(nz.outputs["Fac"], pmask.inputs[0])

    # Darken wet puddle albedo (wet stone reads deeper & richer)
    wet_tint = nt.nodes.new("ShaderNodeMix")
    wet_tint.data_type = "RGBA"
    wet_tint.blend_type = "MULTIPLY"
    nt.links.new(pmask.outputs["Color"], wet_tint.inputs[0])
    nt.links.new(dry_col, wet_tint.inputs[6])
    wet_tint.inputs[7].default_value = (0.48, 0.46, 0.56, 1.0)
    nt.links.new(wet_tint.outputs[2], b.inputs["Base Color"])

    # Damp surround (0.45) -> mirror water puddle (0.03)
    r_mix = nt.nodes.new("ShaderNodeMix")
    r_mix.data_type = "FLOAT"
    nt.links.new(pmask.outputs["Color"], r_mix.inputs[0])
    r_mix.inputs[2].default_value = 0.48
    r_mix.inputs[3].default_value = 0.03
    nt.links.new(r_mix.outputs[0], b.inputs["Roughness"])

    if "Coat Weight" in b.inputs:
        nt.links.new(pmask.outputs["Color"], b.inputs["Coat Weight"])
        b.inputs["Coat Roughness"].default_value = 0.02
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.65

    np_ = os.path.join(TEX, prefix + "_nrm.jpg")
    if os.path.exists(np_):
        nm = nt.nodes.new("ShaderNodeTexImage")
        nm.image = bpy.data.images.load(np_, check_existing=True)
        try:
            nm.image.colorspace_settings.name = "Non-Color"
        except Exception:
            pass
        nt.links.new(mp.outputs["Vector"], nm.inputs["Vector"])
        # Flatten normal inside puddles so reflections stay calm & glassy!
        inv_p = nt.nodes.new("ShaderNodeMath")
        inv_p.operation = "SUBTRACT"
        inv_p.inputs[0].default_value = 1.0
        nt.links.new(pmask.outputs["Color"], inv_p.inputs[1])
        s_mul = nt.nodes.new("ShaderNodeMath")
        s_mul.operation = "MULTIPLY"
        nt.links.new(inv_p.outputs[0], s_mul.inputs[0])
        s_mul.inputs[1].default_value = 0.65
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(s_mul.outputs[0], nmap.inputs["Strength"])
        nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def wood_floor_mat(name="wood_floor", tile=8.0, tint="#d49c68", tint_mix=0.22, rough_mult=0.55):
    return pbr_mat(name, "wood", tile=tile, tint=tint, tint_mix=tint_mix, bright=1.08,
                   rough_mult=rough_mult, normal=0.55, spec=0.45, coat=0.18)


def plaster_wall_mat(name="plaster_wall", tint="#f2ece4", tint_mix=0.65, tile=8.0):
    return pbr_mat(name, "plaster", tile=tile, tint=tint, tint_mix=tint_mix, bright=1.05,
                   rough_mult=0.90, normal=0.42, spec=0.28)


def roof_shingle_mat(name="roof_shingle", tint="#4b5368", tint_mix=0.45, tile=7.0):
    return pbr_mat(name, "roof", tile=tile, tint=tint, tint_mix=tint_mix, bright=0.95,
                   rough_mult=0.85, normal=0.65, spec=0.35)


def leaf_card_mat(name, tex_name, emit_tint=0.06):
    """Alpha-clipped foliage material for real botanical leaf & pink sakura blossom trees."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.25
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(os.path.join(TEX, tex_name), check_existing=True)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    if emit_tint:
        nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit_tint
    clip = nt.nodes.new("ShaderNodeMath")
    clip.operation = "GREATER_THAN"
    clip.inputs[1].default_value = 0.35
    nt.links.new(tx.outputs["Alpha"], clip.inputs[0])
    nt.links.new(clip.outputs[0], b.inputs["Alpha"])
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    return m


def grass_mat(name="grass"):
    return tex_mat(name, "grass", tile=9.0, tint="#6dc234", tint_mix=0.52, bright=1.22, rough=0.92, normal=0.8)


def dirt_mat(name="dirt", tint="#4b301f"):
    """Layered organic garden soil & mulch PBR material for tree wells, borders, and landscaped beds."""
    return pbr_mat(name, "concrete", tile=5.5, tint=tint, tint_mix=0.82, bright=0.62,
                   rough_mult=1.20, normal=0.95, spec=0.18)


def concrete_mat(name="concrete", tint="#c9c5cf"):
    if os.path.exists(os.path.join(TEX, "stone_tile_col.jpg")):
        return pbr_mat(name, "stone_tile", tile=10.0, tint=tint, tint_mix=0.45, bright=1.08,
                       rough_mult=0.82, normal=0.55, spec=0.35)
    return tex_mat(name, "concrete", tile=12.0, tint=tint, tint_mix=0.25, bright=1.0, rough=0.9, normal=0.5)


def asphalt_mat(name="asphalt"):
    return tex_mat(name, "asphalt", tile=10.0, tint="#3f414a", tint_mix=0.25, bright=0.98, rough=0.72, normal=0.55)


def _brick_mat(name="brick", c1="#a66a5c", c2="#97604f", mortar="#d4c6c0", scale=1.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    # bricks on vertical faces: use (x + y, z) so walls facing either axis get bricks
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(sep.outputs["Y"], add.inputs[1])
    nt.links.new(add.outputs[0], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs[0], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = hexcol(c1)
    br.inputs["Color2"].default_value = hexcol(c2)
    br.inputs["Mortar"].default_value = hexcol(mortar)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.035
    br.inputs["Brick Width"].default_value = 1.1
    br.inputs["Row Height"].default_value = 0.42
    br.offset = 0.5
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    # World-space base weathering (damp stone/moss darkening near ground Z = 0..2.2 so walls feel grounded)
    zw = nt.nodes.new("ShaderNodeTexCoord")
    zsep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(zw.outputs["Object"], zsep.inputs[0])
    zramp = nt.nodes.new("ShaderNodeValToRGB")
    zramp.color_ramp.elements[0].position = 0.0
    zramp.color_ramp.elements[0].color = (0.58, 0.56, 0.62, 1.0)
    zramp.color_ramp.elements[1].position = 2.6
    zramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(zsep.outputs["Z"], zramp.inputs[0])
    bmul = nt.nodes.new("ShaderNodeMix")
    bmul.data_type = "RGBA"
    bmul.blend_type = "MULTIPLY"
    bmul.inputs[0].default_value = 1.0
    nt.links.new(br.outputs["Color"], bmul.inputs[6])
    nt.links.new(zramp.outputs["Color"], bmul.inputs[7])
    nt.links.new(bmul.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.48
    bp.inputs["Distance"].default_value = 0.04
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def distant_mountains(B, night=False, lk=None):
    """Layered distant hazy mountain ridge ring around exterior horizons."""
    lk = lk or {}
    col_near = "#2d2852" if night else ("#7c6c9c" if lk.get("name") in ("sakura_dusk", "rainy_twilight") else "#7286a8")
    col_far = "#1e1a3d" if night else ("#9a89ba" if lk.get("name") in ("sakura_dusk", "rainy_twilight") else "#90a4c4")
    m1 = mat("mtn_near", col_near, 0.98)
    m2 = mat("mtn_far", col_far, 0.98)
    rng_m = random.Random(42)
    for k in range(28):
        a = 2 * math.pi * k / 28.0 + rng_m.uniform(-0.08, 0.08)
        r = rng_m.uniform(255.0, 320.0)
        h = rng_m.uniform(28.0, 62.0)
        B.cone((math.cos(a) * r, math.sin(a) * r, -1.0), rng_m.uniform(34.0, 58.0), 0.0, h, m1, sides=6, rot=rng_m.uniform(0, 2))
    for k in range(24):
        a = 2 * math.pi * (k + 0.5) / 24.0 + rng_m.uniform(-0.08, 0.08)
        r = rng_m.uniform(340.0, 420.0)
        h = rng_m.uniform(44.0, 88.0)
        B.cone((math.cos(a) * r, math.sin(a) * r, -2.0), rng_m.uniform(48.0, 78.0), 0.0, h, m2, sides=6, rot=rng_m.uniform(0, 2))


def lantern_string(B, p0, p1, count=9, sag=1.1, col="#ffd180", emit=4.8, r=0.22):
    """Warm drooping festival/street string of glowing lanterns between two points."""
    lm = emit_mat(f"str_lantern_{col.strip('#')}", col, emit)
    wm = mat("str_wire", "#1e2028", 0.7)
    for i in range(count):
        u = i / max(1, count - 1)
        s = 4.0 * u * (1.0 - u) * sag
        x = p0[0] + (p1[0] - p0[0]) * u
        y = p0[1] + (p1[1] - p0[1]) * u
        z = p0[2] + (p1[2] - p0[2]) * u - s
        B.cone((x, y, z), r, r * 0.85, r * 1.4, lm, sides=10)
        B.box((x, y, z + r * 1.55), (0.06, 0.06, 0.25), wm)


# ------------------------------------------------------------------ sky / lights


def sky(scene, kind, lk):
    """World: use free CC0 HDRI sky dome when configured (natural sky + cloud reflections on wet puddles),
    falling back to procedural sky gradient/stars; mix directional ambient tint for shadows."""
    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputWorld")
    hdri_name = lk.get("hdri")
    hdri_path = os.path.join(ROOT, "assets", "hdri", hdri_name) if hdri_name else ""
    if hdri_name and os.path.exists(hdri_path):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math_rad(float(lk.get("hdri_yaw", 0.0))))
        L(tc.outputs["Generated"], mp.inputs["Vector"])
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_path, check_existing=True)
        L(mp.outputs["Vector"], env.inputs["Vector"])

        # Compress HDR highlights softly (gamma/sat) so sunset/twilight clouds stay colorful in Standard view
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = float(lk.get("hdri_sat", 1.22))
        hs.inputs["Value"].default_value = 0.85
        L(env.outputs["Color"], hs.inputs["Color"])
        gm = nt.nodes.new("ShaderNodeGamma")
        gm.inputs["Gamma"].default_value = 0.82
        L(hs.outputs["Color"], gm.inputs["Color"])

        cam_bg = nt.nodes.new("ShaderNodeBackground")
        cam_bg.inputs["Strength"].default_value = float(lk.get("hdri_strength", 0.36))
        L(gm.outputs["Color"], cam_bg.inputs["Color"])

        # Reflected/diffuse indirect world mixes HDRI sky (0.45) + mood ambient (0.55) so shadows stay rich
        amb = lk["ambient"]
        mix_amb = nt.nodes.new("ShaderNodeMix")
        mix_amb.data_type = "RGBA"
        mix_amb.inputs[0].default_value = 0.55
        L(env.outputs["Color"], mix_amb.inputs[6])
        mix_amb.inputs[7].default_value = hexcol(amb["color"])
        light_bg = nt.nodes.new("ShaderNodeBackground")
        light_bg.inputs["Strength"].default_value = amb["strength"]
        L(mix_amb.outputs[2], light_bg.inputs["Color"])

        lp = nt.nodes.new("ShaderNodeLightPath")
        mix = nt.nodes.new("ShaderNodeMixShader")
        L(lp.outputs["Is Camera Ray"], mix.inputs[0])
        L(light_bg.outputs[0], mix.inputs[1])
        L(cam_bg.outputs[0], mix.inputs[2])
        L(mix.outputs[0], out.inputs["Surface"])

        orb = lk.get("orb")
        if orb:
            _spawn_sky_orb(orb)
        return w
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nrm = nt.nodes.new("ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    L(tc.outputs["Generated"], nrm.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(nrm.outputs[0], sep.inputs[0])

    def math(op, a, b=None, v=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[0]

    def ramp(fac, stops):
        r = nt.nodes.new("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, c) in zip(els, stops):
            e.position = p
            e.color = hexcol(c)
        L(fac, r.inputs[0])
        return r.outputs[0]

    def mixc(fac, a, b, blend="MIX"):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        for i, x in ((0, fac), (6, a), (7, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            elif isinstance(x, tuple):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[2]

    z = sep.outputs["Z"]
    # dome projection for clouds / stars: p = xy / (z + 0.12)
    zc = math("ADD", z, 0.12)
    zc = math("MAXIMUM", zc, 0.02)
    px = math("DIVIDE", sep.outputs["X"], zc)
    py = math("DIVIDE", sep.outputs["Y"], zc)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    L(px, comb.inputs["X"])
    L(py, comb.inputs["Y"])
    dome = comb.outputs[0]
    if kind == "night":
        col = ramp(z, [(0.0, "#0f2029"), (0.06, "#08141f"), (0.3, "#040c16"), (1.0, "#02060c")])
        # big sparse grey 4-point stars + a few small dots
        rot = nt.nodes.new("ShaderNodeVectorRotate")
        rot.rotation_type = "Z_AXIS"
        rot.inputs["Angle"].default_value = math_rad(17)
        L(dome, rot.inputs["Vector"])
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.voronoi_dimensions = "2D"
        vor.inputs["Scale"].default_value = 1.5
        vor.inputs["Randomness"].default_value = 0.7
        L(rot.outputs[0], vor.inputs["Vector"])
        d = nt.nodes.new("ShaderNodeVectorMath")
        d.operation = "SUBTRACT"
        L(rot.outputs[0], d.inputs[0])
        L(vor.outputs["Position"], d.inputs[1])
        ds = nt.nodes.new("ShaderNodeSeparateXYZ")
        L(d.outputs[0], ds.inputs[0])
        ax = math("POWER", math("ABSOLUTE", ds.outputs["X"]), 0.5)
        ay = math("POWER", math("ABSOLUTE", ds.outputs["Y"]), 0.5)
        astro = math("ADD", ax, ay)                     # astroid-like: small along the axes -> 4 points
        star = math("SUBTRACT", 1.0, math("DIVIDE", astro, 0.42))
        star = math("MAXIMUM", star, 0.0)
        star = math("POWER", star, 1.6)
        # keep only ~35 % of cells, random brightness
        cs = nt.nodes.new("ShaderNodeSeparateColor")
        L(vor.outputs["Color"], cs.inputs[0])
        keep = math("GREATER_THAN", cs.outputs[0], 0.78)
        star = math("MULTIPLY", star, keep)
        star = math("MULTIPLY", star, math("ADD", 0.45, math("MULTIPLY", cs.outputs[1], 0.5)))
        above = math("GREATER_THAN", z, 0.06)
        star = math("MULTIPLY", star, above)
        col = mixc(star, col, hexcol("#8a90b8"))
        # tiny dots
        vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor2.voronoi_dimensions = "2D"
        vor2.inputs["Scale"].default_value = 14.0
        L(dome, vor2.inputs["Vector"])
        dot = math("LESS_THAN", vor2.outputs["Distance"], 0.035)
        cs2 = nt.nodes.new("ShaderNodeSeparateColor")
        L(vor2.outputs["Color"], cs2.inputs[0])
        dot = math("MULTIPLY", dot, math("GREATER_THAN", cs2.outputs[0], 0.7))
        dot = math("MULTIPLY", dot, math("MULTIPLY", above, 0.0))
        col = mixc(dot, col, hexcol("#9aa0c8"))
    else:
        col = ramp(z, lk.get("sky") or [(0.0, "#cfe9f6"), (0.06, "#a9d6f6"), (0.25, "#5aa6f2"), (0.7, "#2a78e6")])
        # cumulus: fbm noise on the dome, thresholded, with a slightly grey-blue underside
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "3D"
        nz.inputs["Scale"].default_value = 0.9
        nz.inputs["Detail"].default_value = 7.0
        nz.inputs["Roughness"].default_value = 0.58
        L(dome, nz.inputs["Vector"])
        cov = ramp(nz.outputs["Fac"], [(0.48, "#000000"), (0.62, "#ffffff")])
        cs = nt.nodes.new("ShaderNodeSeparateColor")
        L(cov, cs.inputs[0])
        cloud = cs.outputs[0]
        fade = math("MULTIPLY", math("SUBTRACT", z, 0.015), 9.0)
        fade = math("MINIMUM", math("MAXIMUM", fade, 0.0), 1.0)
        cloud = math("MULTIPLY", cloud, fade)
        shade = ramp(nz.outputs["Fac"], lk.get("clouds") or [(0.5, "#c8d6ea"), (0.75, "#ffffff")])
        col = mixc(math("MULTIPLY", cloud, 0.95), col, shade)
    cam_bg = nt.nodes.new("ShaderNodeBackground")
    cam_bg.inputs["Strength"].default_value = 1.0
    L(col, cam_bg.inputs["Color"])
    amb = lk["ambient"]
    light_bg = nt.nodes.new("ShaderNodeBackground")
    light_bg.inputs["Color"].default_value = hexcol(amb["color"])
    light_bg.inputs["Strength"].default_value = amb["strength"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    L(lp.outputs["Is Camera Ray"], mix.inputs[0])
    L(light_bg.outputs[0], mix.inputs[1])
    L(cam_bg.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    return w


def math_rad(d):
    return math.radians(d)


def sun(energy=2.75, elev=52, az=-38, color="#fff1dc", angle=2.0, shadow=True):
    """az in camera terms: 0 = behind the default camera (+y side), negative = screen-left (+x)."""
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy = energy
    s.data.angle = math.radians(angle)
    s.data.color = hexcol(color)[:3]
    s.data.use_shadow = shadow
    a, e = math.radians(az), math.radians(elev)
    d = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    s.rotation_mode = "QUATERNION"
    s.rotation_quaternion = d.to_track_quat("Z", "Y")
    try:
        s.data.shadow_maximum_resolution = 0.02
    except Exception:
        pass
    _link(s)
    return s


def point(loc, color, energy=300.0, radius=0.5):
    L = bpy.data.lights.new("glow", "POINT")
    L.energy = energy
    L.color = hexcol(color)[:3]
    L.shadow_soft_size = radius
    ob = _link(bpy.data.objects.new("glow", L))
    ob.location = loc
    return ob


# ------------------------------------------------------------------ haze


def apply_haze(lk):
    """Distance haze baked into every set material (not actors, not effects): mix toward the haze colour by
    view distance, f = max * (1 - exp(-(d - start) / scale)). Cheap, anti-aliased, leaves the skybox alone."""
    hz = lk.get("haze")
    if not hz:
        return
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.get("no_haze") or m.get("hazed"):
            continue
        nt = m.node_tree
        outs = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"]
        if not outs or not outs[0].inputs["Surface"].is_linked:
            continue
        o = outs[0]
        src = o.inputs["Surface"].links[0].from_socket
        cam = nt.nodes.new("ShaderNodeCameraData")
        n1 = nt.nodes.new("ShaderNodeMath")
        n1.operation = "SUBTRACT"
        nt.links.new(cam.outputs["View Distance"], n1.inputs[0])
        n1.inputs[1].default_value = hz["start"]
        n2 = nt.nodes.new("ShaderNodeMath")
        n2.operation = "MULTIPLY"
        nt.links.new(n1.outputs[0], n2.inputs[0])
        n2.inputs[1].default_value = -1.0 / hz["scale"]
        n3 = nt.nodes.new("ShaderNodeMath")
        n3.operation = "MINIMUM"
        nt.links.new(n2.outputs[0], n3.inputs[0])
        n3.inputs[1].default_value = 0.0
        n4 = nt.nodes.new("ShaderNodeMath")
        n4.operation = "EXPONENT"
        nt.links.new(n3.outputs[0], n4.inputs[0])
        n5 = nt.nodes.new("ShaderNodeMath")
        n5.operation = "MULTIPLY_ADD"     # (exp * -max) + max
        nt.links.new(n4.outputs[0], n5.inputs[0])
        n5.inputs[1].default_value = -hz["max"]
        n5.inputs[2].default_value = hz["max"]
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = hexcol(hz["color"])
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(n5.outputs[0], mix.inputs[0])
        nt.links.new(src, mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], o.inputs["Surface"])
        m["hazed"] = True


# ------------------------------------------------------------------ dressing


def voxel_pine(B, x, y, s, leaf, trunk, steps=5, rot=0.0):
    """Blocky stepped pine (slap video): a square trunk and 5 stacked square slabs getting narrower."""
    B.box((x, y, 2.0 * s), (1.6 * s, 1.6 * s, 4.0 * s), trunk, rot)
    w0, hstep = 9.0, 2.2
    for i in range(steps):
        w = w0 * (1 - i / (steps + 0.6))
        B.box((x, y, (3.2 + hstep * (i + 0.5)) * s), (w * s, w * s, hstep * s), leaf, rot)
    B.box((x, y, (3.2 + hstep * steps + 0.8) * s), (1.4 * s, 1.4 * s, 1.6 * s), leaf, rot)


def lowpoly_pine(B, x, y, s, leaf, trunk, rot=0.0):
    """Low-poly suburban pine (groceries video): 3 stacked 7-sided cones on a short trunk."""
    B.cone((x, y, 0), 0.45 * s, 0.38 * s, 2.0 * s, trunk, 6, rot)
    for i, (r, z0, h) in enumerate(((2.9, 1.6, 4.2), (2.3, 3.8, 3.8), (1.6, 5.9, 3.6))):
        B.cone((x, y, z0 * s), r * s, 0.0, h * s, leaf, 7, rot + i * 0.4)


def stepped_wall(B, x0, y, length, base_h, material, depth=4.0, yaw=0.0, rng=None, w=(2.5, 4.5)):
    """Row of tall blocks of varying height side by side (the lavender pillars in the slap video)."""
    rng = rng or random.Random(1)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    u = 0.0
    while u < length:
        bw = rng.uniform(*w)
        h = base_h * rng.uniform(0.55, 1.25)
        cx, cy = x0 + c * (u + bw / 2), y + s * (u + bw / 2)
        B.box((cx, cy, h / 2), (bw, depth * rng.uniform(0.8, 1.2), h), material, yaw)
        u += bw


def ring(rng, r0, r1, n, fn, a0=0.0, a1=2 * math.pi):
    for i in range(n):
        a = rng.uniform(a0, a1)
        r = rng.uniform(r0, r1)
        fn(math.cos(a) * r, math.sin(a) * r, i)


def _clear(x, y, r=14.0):
    """Keep the acting area (origin) free."""
    return math.hypot(x, y) > r


def _behind_ok(x, y):
    """Near dressing must not stand between the default camera (+y, up to ~40 studs out) and the actors."""
    return _lane_ok(x, y, 16.0, 22.0)


def _lane_ok(x, y, half=9.0, r0=22.0):
    """Outside the action radius and outside a lane toward the default camera (+y, az 0)."""
    if math.hypot(x, y) < r0:
        return False
    return not (y > 0 and abs(x) < half + 0.15 * y)


def _spawn_sky_orb(orb):
    """Large glowing horizon moon or sun disc behind distant silhouettes (az 0 = behind actors at -Y)."""
    dist = float(orb.get("dist", 580.0))
    az = math.radians(float(orb.get("az", -18.0)))
    el = math.radians(float(orb.get("elev", 13.0)))
    # Actors face +Y (camera side), so behind actors is -Y; az=0 aims straight behind actors (-Y)
    loc = (
        math.sin(az) * math.cos(el) * dist,
        -math.cos(az) * math.cos(el) * dist,
        math.sin(el) * dist,
    )
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=18, radius=float(orb.get("radius", 48.0)), location=loc)
    ob = bpy.context.object
    ob.name = "sky_orb"
    m = emit_mat("sky_orb_mat", orb.get("color", "#d8f9ff"), strength=float(orb.get("emit", 2.8)))
    ob.data.materials.append(m)
    ob.visible_shadow = False
    return ob


def organic_tree(B, x, y, s=1.0, style="green", rng=None):
    """3D sculpted trunk + angled limbs + alpha-clipped botanical foliage clusters (no blocky voxels!)."""
    rng = rng or random.Random(int(abs(x * 37 + y * 19)) + 1)
    leaf_tex = {
        "sakura": "leaf_cluster_sakura.png",
        "autumn": "leaf_cluster_autumn.png",
        "green": "leaf_cluster_green.png",
    }.get(style, "leaf_cluster_green.png")
    bark_mat_name = "org_bark_sakura" if style == "sakura" else "org_bark"
    bark = bpy.data.materials.get(bark_mat_name) or mat(bark_mat_name, "#523a32" if style == "sakura" else "#5c3b28", 0.90)
    lmat_name = f"org_leaf_{style}"
    lmat = bpy.data.materials.get(lmat_name) or leaf_card_mat(lmat_name, leaf_tex, emit_tint=0.14 if style == "sakura" else 0.05)

    # Tapered organic main trunk + crooked upper crown fork
    h_trunk = 4.4 * s
    lean_x = rng.uniform(-0.35, 0.35) * s
    lean_y = rng.uniform(-0.35, 0.35) * s
    B.cone((x, y, 0.0), 0.62 * s, 0.38 * s, h_trunk * 0.55, bark, sides=7, rot=rng.uniform(0, 1))
    B.cone((x + lean_x * 0.5, y + lean_y * 0.5, h_trunk * 0.50), 0.40 * s, 0.20 * s, h_trunk * 0.55, bark, sides=7, rot=rng.uniform(0, 1))

    # Branch clusters with crossed vertical & angled alpha leaf cards for volumetric lush silhouette
    clusters = [
        (0.0, 0.0, h_trunk + 1.4 * s, 5.4 * s),
        (-1.6 * s, 0.8 * s, h_trunk + 0.5 * s, 4.2 * s),
        (1.6 * s, -0.7 * s, h_trunk + 0.6 * s, 4.3 * s),
        (0.5 * s, 1.5 * s, h_trunk + 0.8 * s, 4.0 * s),
        (-0.7 * s, -1.5 * s, h_trunk + 0.7 * s, 4.1 * s),
    ]
    for ox, oy, cz, sz in clusters:
        cx, cy = x + lean_x + ox * 0.85, y + lean_y + oy * 0.85
        for rz in (rng.uniform(0, 50), rng.uniform(60, 110), rng.uniform(120, 175)):
            B.uv_quad((cx, cy, cz), sz, sz, lmat, rx=rng.uniform(76, 104), ry=rng.uniform(-16, 16), rz=rz)
        B.uv_quad((cx, cy, cz + sz * 0.14), sz * 0.92, sz * 0.92, lmat, rx=rng.uniform(-18, 18), ry=rng.uniform(-18, 18), rz=rng.uniform(0, 180))


def _midground(B, rng, night, lk=None):
    """Lush stylized Roblox neighborhood between acting area and horizon: pitched plaster/brick cottages
    with shingle roofs & glowing windows, crates, streetlamps, and park benches."""
    lk = lk or {}
    plaster_cols = ("#7b76a8", "#65618e", "#8e88be") if night else ("#f5efe6", "#f4d58d", "#bde0fe", "#ffd6e0", "#d8e2dc")
    wallc = [plaster_wall_mat(f"mg_wall_{i}", tint=c, tint_mix=0.65) for i, c in enumerate(plaster_cols)]
    roofc = [roof_shingle_mat(f"mg_roof_{i}", tint=c, tint_mix=0.55) for i, c in enumerate(("#3a3552", "#2e3d59") if night else ("#9e3a33", "#364f78", "#5a4236"))]
    crate = wood_floor_mat("mg_crate", tile=3.0, tint="#a6723c" if not night else "#6d4e34")
    stone = concrete_mat("mg_stone", tint="#a3a2a5" if not night else "#60607c")
    lamp = emit_mat("mg_lamp", "#ffe6a6" if not night else "#ffb3e8", 4.6)
    win_m = emit_mat("mg_win", "#ffe29a" if night or lk.get("name") in ("golden", "sakura_dusk", "rainy_twilight", "dusk") else "#cce8ff",
                     2.8 if night else 1.2)
    trim = mat("mg_trim", "#f2efe9", 0.55)
    placed = []

    def spot(r0, r1, pad):
        for _ in range(60):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(r0, r1)
            x, y = math.cos(a) * r, math.sin(a) * r
            if not _lane_ok(x, y):
                continue
            if 0 < x < 50 and -40 < y < -22:
                continue
            if all(math.hypot(x - px, y - py) > pad + pp for px, py, pp in placed):
                placed.append((x, y, pad))
                return x, y
        return None

    for i in range(7):
        p = spot(30, 62, 8)
        if not p:
            continue
        x, y = p
        w, d, h = rng.uniform(9, 13), rng.uniform(9, 11), rng.uniform(6.4, 8.4)
        yaw = rng.choice((0, 15, -15, 30, 90))
        ang = math.radians(yaw)
        ca, sa = math.cos(ang), math.sin(ang)
        # Carved stone base plinth + plaster cottage body + corner pilasters + overhang fascia
        B.box((x, y, 0.55), (w + 0.5, d + 0.5, 1.1), stone, yaw)
        B.box((x, y, h / 2), (w, d, h), rng.choice(wallc), yaw)
        B.box((x, y, h + 0.2), (w + 0.9, d + 0.9, 0.45), trim, yaw)
        B.cone((x, y, h + 0.3), max(w, d) * 0.82, 0.0, rng.uniform(3.6, 5.2), rng.choice(roofc), 4, ang + math.radians(45))
        # Corner vertical trim beams + chimney + framed door + multi-pane windows
        for cx_s in (-w * 0.48, w * 0.48):
            for cy_s in (-d * 0.48, d * 0.48):
                B.box((x + cx_s * ca - cy_s * sa, y + cx_s * sa + cy_s * ca, h / 2), (0.45, 0.45, h), trim, yaw)
        B.box((x - w * 0.25 * ca, y - w * 0.25 * sa, h + 2.4), (1.3, 1.3, 3.6), stone, yaw)
        # Door with porch awning
        B.box((x, y, 1.85), (2.2, d + 0.28, 3.7), trim, yaw)
        B.box((x, y, 1.75), (1.7, d + 0.36, 3.4), crate, yaw)
        B.box((x, y + d * 0.58 * ca, 3.9), (3.4, 1.5, 0.35), rng.choice(roofc), yaw)
        # Framed recessed windows on front & back
        for sgn in (-1, 1):
            wx = x + ca * (sgn * w * 0.28)
            wy = y + sa * (sgn * w * 0.28)
            B.box((wx, wy, h * 0.62), (2.1, d + 0.26, 2.1), trim, yaw)
            B.box((wx, wy, h * 0.62), (1.6, d + 0.34, 1.6), win_m, yaw)
            B.box((wx, wy, h * 0.62), (0.14, d + 0.38, 1.6), trim, yaw)
            B.box((wx, wy, h * 0.62 - 1.15), (2.4, d + 0.55, 0.25), stone, yaw)
    for i in range(6):
        p = spot(24, 52, 3)
        if not p:
            continue
        x, y = p
        for k in range(rng.randint(2, 3)):
            B.box((x + rng.uniform(-1.1, 1.1), y + rng.uniform(-1.1, 1.1), 1.0 + 2.0 * (k // 2)), (2, 2, 2), crate, rng.uniform(0, 90))
    for i in range(7):
        p = spot(24, 56, 2)
        if not p:
            continue
        x, y = p
        B.cone((x, y, 0.0), 0.36, 0.22, 8.2, stone, 8)
        B.box((x, y, 8.5), (1.1, 1.1, 1.1), lamp)
    p = spot(24, 40, 5)
    if p:
        B.box((p[0], p[1], 0.2), (6, 6, 0.4), stone)


def _models():
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    import props as rbx_props   # blender/props.py: converted Roblox models (reused, not modified)
    return rbx_props


# ------------------------------------------------------------------ sets


def _baseplate_set(rng, night, lk=None):
    lk = lk or {}
    if lk.get("puddles"):
        plane("ground_puddle", -800, -800, 800, 800, 0.0, wet_puddle_mat("bp_puddle"))
    elif lk.get("name") in ("moonlit", "golden", "dusk", "sakura_dusk"):
        # Cinematic mossy/textured meadow turf for dramatic mood looks instead of bright neon-lime floor
        turf = tex_mat("mood_turf", "grass", tile=9.0, tint="#244234" if night else "#4f8a36", tint_mix=0.65,
                       bright=0.85 if night else 1.05, rough=0.88, normal=0.75)
        plane("ground_turf", -800, -800, 800, 800, 0.0, turf)
    else:
        bp = baseplate()
        if night:
            bp.data.materials[0]["no_haze"] = True     # slap: the lime floor stays bright to the horizon
    B = Batch("set")
    if night:
        pillar, pillar2 = mat("pillar", "#8e88c4", 0.65), mat("pillar2", "#6d689c", 0.7)
    else:
        pillar, pillar2 = mat("pillar", "#b9b5d9", 0.65), mat("pillar2", "#9e9cb8", 0.7)
    # Keep horizon silhouettes crisp: in moonlit, build gothic castle spires & ruined stone arches (vid2 look!)
    if lk.get("name") == "moonlit":
        spire_m = mat("castle_stone", "#1c2230", 0.82)
        cwin_m = emit_mat("castle_win", "#ffe28a", 3.6)
        # Gothic castle tower cluster framing the left & right horizon around the moon!
        for cx, cy, w, h in ((-30.0, -72.0, 9.0, 26.0), (-21.0, -76.0, 7.0, 34.0), (-38.0, -68.0, 7.5, 21.0),
                             (-12.0, -82.0, 11.0, 17.0), (26.0, -70.0, 8.0, 23.0), (35.0, -74.0, 6.5, 30.0)):
            B.box((cx, cy, h / 2), (w, w, h), spire_m, 12)
            B.cone((cx, cy, h), w * 0.72, 0.0, h * 0.45, spire_m, 6, math.radians(12))
            for wz in (h * 0.45, h * 0.72):
                B.box((cx, cy + w * 0.48, wz), (1.1, 0.3, 2.2), cwin_m, 12)
        # Low stone courtyard wall & iron lanterns
        stepped_wall(B, -58.0, -48.0, 28.0, 9.0, spire_m, depth=3.5, yaw=18, rng=rng, w=(4.0, 7.0))
    else:
        stepped_wall(B, 9.0, -34.0, 34.0, 15.0, pillar, depth=6.0, yaw=0, rng=rng, w=(4.0, 8.0))
        stepped_wall(B, 46.0, -32.0, 40.0, 17.0, pillar2, depth=6.0, yaw=90, rng=rng, w=(4.0, 8.0))
        stepped_wall(B, -42.0, 62.0, 50.0, 17.0, pillar, depth=6.0, yaw=-60, rng=rng, w=(4.0, 8.0))
        stepped_wall(B, -72.0, -52.0, 40.0, 20.0, pillar2, depth=6.0, yaw=20, rng=rng, w=(4.0, 8.0))

    wind_kind = lk.get("wind")
    tree_styles = (
        ("sakura", "green") if wind_kind == "sakura"
        else ("autumn", "green") if wind_kind == "autumn"
        else ("green", "green", "sakura")
    )
    # Lush organic alpha-leaf trees & cherry blossoms instead of cube trees
    for i in range(44):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(25, 62) if i < 28 else rng.uniform(62, 96)
        x, y = math.cos(a) * r, math.sin(a) * r
        if 0 < x < 50 and -40 < y < -6:
            continue
        if not _lane_ok(x, y, 11.0):
            continue
        organic_tree(B, x, y, rng.uniform(1.1, 1.85), rng.choice(tree_styles), rng)
    _midground(B, rng, night, lk)
    for i in range(85):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(98, 220)
        organic_tree(B, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.9, 3.3), rng.choice(tree_styles), rng)
    # Foreground low grass tufts around camera horizon & edges (vid2 foreground depth!)
    tuft_m = leaf_card_mat("fg_grass", "leaf_cluster_green.png", emit_tint=0.04)
    for i in range(28):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(16.0, 28.0)
        gx, gy = math.cos(a) * r, math.sin(a) * r
        if not _lane_ok(gx, gy, 7.0, 14.0):
            continue
        B.uv_quad((gx, gy, 0.9), 2.4, 1.9, tuft_m, rx=84, rz=rng.uniform(0, 180))
    if not night:
        cols = ["#7084a8", "#8b7ca8", "#6588a6", "#9c87a6"]
        cm = [mat("bldg%d" % i, c, 0.72) for i, c in enumerate(cols)]
        for i in range(26):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(145, 265)
            B.box((math.cos(a) * r, math.sin(a) * r, 0), (rng.uniform(12, 26), rng.uniform(12, 26),
                                                          2 * rng.uniform(14, 42)), rng.choice(cm), rng.uniform(0, 90))
    B.build()
    if night:
        gem = emit_mat("gem", "#ff4fd8", 6.0)
        for (x, y) in ((-14.0, -16.0), (18.0, 22.0), (-26.0, 10.0)):
            g = box("gem", (x, y, 1.4), (0.9, 0.9, 1.3), gem, yaw=45, bevel=0)
            g.rotation_euler[0] = math.radians(45)
            g.visible_shadow = False
            point((x, y, 1.6), "#ff5ae0", 900.0, 0.3)


def _driveway_set(rng, lk=None):
    """Suburban driveway. Actors around the origin on the driveway, facing +y (camera side). The house is behind
    them (-y), the street in front (+y)."""
    Bm = Batch("ground")
    lawn = grass_mat("lawn")
    concrete = concrete_mat("concrete", "#bdb6c0")
    asphalt = asphalt_mat("asphalt")
    sidewalk = concrete_mat("sidewalk", "#d0cdd4")
    mulch = _noise_mat("mulch", "#6a3626", "#7d4430", scale=90.0, rough=0.95, bump=0.4)
    yellow = mat("yline", "#f2c230", 0.6)
    white = mat("white", "#f4f4f2", 0.55)
    plane("lawn", -900, -900, 900, 900, 0.0, lawn)
    # driveway: from the garage (y=-26) to the road (y=26), x -8..8
    Bm.box((0.0, 0.0, 0.04), (17.0, 54.0, 0.08), concrete)
    # walk to the front door
    Bm.box((16.0, -18.0, 0.04), (3.0, 12.0, 0.08), concrete)
    # sidewalk, curb, road (double yellow), far sidewalk
    Bm.box((0.0, 24.0, 0.06), (900.0, 5.0, 0.12), sidewalk)
    Bm.box((0.0, 37.0, 0.03), (900.0, 21.0, 0.06), asphalt)
    Bm.box((0.0, 36.75, 0.07), (900.0, 0.25, 0.02), yellow)
    Bm.box((0.0, 37.25, 0.07), (900.0, 0.25, 0.02), yellow)
    Bm.box((0.0, 26.75, 0.07), (900.0, 0.3, 0.02), white)
    Bm.box((0.0, 47.25, 0.07), (900.0, 0.3, 0.02), white)
    Bm.box((0.0, 50.0, 0.06), (900.0, 5.0, 0.12), sidewalk)
    # mulch beds along the house front
    Bm.box((25.5, -27.5, 0.05), (30.0, 3.0, 0.1), mulch)
    Bm.box((-14.0, -30.0, 0.05), (6.0, 8.0, 0.1), mulch)
    Bm.build()
    # ---- the house: a garage block with a front-facing brick gable (groceries f91) + a living wing on screen-left
    brick = _brick_mat()
    trim = mat("trim", "#f2f0ec", 0.6)
    roofm = _noise_mat("roof", "#4f4a52", "#5d5860", scale=120.0, rough=0.9, bump=0.3)
    door = mat("door", "#7a3a2a", 0.6)
    glass = mat("glass", "#9cc8e8", 0.12, emit=0.15, spec=0.8)
    y0 = -26.0
    H = Batch("house")
    gw, gd, gh, pitch = 21.0, 26.0, 11.0, math.radians(32)
    H.box((0.0, y0 - gd / 2, gh / 2), (gw, gd, gh), brick)
    ww, wd, wh = 30.0, 22.0, 10.0                     # wing: x 10.5 .. 40.5, set back 3 studs
    H.box((gw / 2 + ww / 2, y0 - 3 - wd / 2, wh / 2), (ww, wd, wh), brick)
    H.build()
    # garage gable (front + back) and its roof (ridge along y)
    rise = gw / 2 * math.tan(pitch)
    for yy in (y0 + 0.01, y0 - gd - 0.01):
        me = bpy.data.meshes.new("gable")
        me.from_pydata([(gw / 2, yy, gh), (-gw / 2, yy, gh), (0.0, yy, gh + rise)], [], [(0, 1, 2)])
        me.materials.append(brick)
        _link(bpy.data.objects.new("gable", me))
    slab = gw / 2 / math.cos(pitch) + 1.0
    for side in (-1, 1):
        r = box("roof", (side * (gw / 4 + 0.25), y0 - gd / 2, gh + rise / 2 + 0.45), (slab, gd + 1.6, 0.6), roofm, bevel=0)
        r.rotation_euler[1] = side * pitch
    # wing roof (ridge along x, slopes front/back)
    wrise = wd / 2 * math.tan(math.radians(26))
    wslab = wd / 2 / math.cos(math.radians(26)) + 1.0
    for side in (-1, 1):
        r = box("roof", (gw / 2 + ww / 2 + 0.5, y0 - 3 - wd / 2 + side * (wd / 4 + 0.2), wh + wrise / 2 + 0.4),
                (ww + 1.0, wslab, 0.6), roofm, bevel=0)
        r.rotation_euler[0] = -side * math.radians(26)
    for xx in (gw / 2 + ww + 0.01,):
        me = bpy.data.meshes.new("gable")
        me.from_pydata([(xx, y0 - 3, wh), (xx, y0 - 3 - wd, wh), (xx, y0 - 3 - wd / 2, wh + wrise)], [], [(0, 1, 2)])
        me.materials.append(brick)
        _link(bpy.data.objects.new("gable", me))
    # garage door: white panels in a trim frame, warm curtained windows, overhead fairy string, chimney & porch detail
    G = Batch("garage")
    warm_win = emit_mat("dw_warm_glass", "#ffd896", 1.15 if (lk or {}).get("name") in ("sakura_dusk", "moonlit", "night", "golden", "dusk", "rainy_twilight") else 0.45)
    curt_m = mat("dw_curtain", "#8c3b4c", 0.85)
    G.box((0.0, y0 + 0.15, 4.45), (17.2, 0.3, 8.9), trim)
    gdoor = mat("garage_door", "#ececea", 0.45)
    for k in range(4):
        G.box((0.0, y0 + 0.35, 0.95 + k * 2.05), (16.0, 0.25, 1.85), gdoor)
    for k in range(4):
        G.box((-5.7 + k * 3.8, y0 + 0.5, 7.0), (3.0, 0.12, 0.85), warm_win)
    G.box((0.0, y0 + 0.2, gh + 0.2), (gw + 0.4, 0.4, 0.4), trim)
    # Brick chimney + warm porch lantern + hanging light strand along garage eaves
    G.box((28.0, y0 - 10.0, wh + 4.5), (2.4, 2.4, 7.0), brick)
    G.box((28.0, y0 - 10.0, wh + 8.1), (2.8, 2.8, 0.5), concrete)
    G.cone((13.6, y0 - 2.6, 5.2), 0.35, 0.28, 0.65, emit_mat("dw_porch_glow", "#ffcf78", 4.5), sides=10)
    lantern_string(G, (-9.5, y0 + 0.6, gh - 0.3), (9.5, y0 + 0.6, gh - 0.3), count=11, sag=0.65)
    # wing: front door, recessed curtained windows with sills & mullions
    wy = y0 - 3 + 0.01
    G.box((16.0, wy + 0.2, 3.6), (4.2, 0.3, 7.4), trim)
    G.box((16.0, wy + 0.35, 3.4), (3.4, 0.3, 6.8), door)
    for wx in (24.0, 34.0):
        G.box((wx, wy + 0.2, 5.6), (6.4, 0.3, 4.8), trim)
        G.box((wx, wy + 0.4, 5.6), (5.6, 0.25, 4.0), warm_win)
        G.box((wx - 2.1, wy + 0.48, 5.6), (1.1, 0.16, 3.9), curt_m)
        G.box((wx + 2.1, wy + 0.48, 5.6), (1.1, 0.16, 3.9), curt_m)
        G.box((wx, wy + 0.55, 5.6), (0.28, 0.14, 4.0), trim)
        G.box((wx, wy + 0.55, 5.6), (5.6, 0.14, 0.24), trim)
        G.box((wx, wy + 0.3, 3.0), (7.0, 0.8, 0.4), trim)
    G.build()
    point((16.0, wy + 2.2, 5.0), "#ffc978", energy=220.0, radius=0.6)
    # ---- AAA CC0 PBR streetlamps, planters, ferns, island trees & urban horizon facades
    import aaa_world as _aaa
    _aaa.upgrade_driveway_aaa(lk)
    # ---- trees: lush organic sakura cherry-blossom & autumn trees framing yard & background
    T = Batch("pines")
    wind_kind = (lk or {}).get("wind") if isinstance(lk, dict) else None
    tstyles = ("sakura", "sakura", "autumn") if wind_kind in ("sakura", "autumn") else ("sakura", "green", "sakura")
    for (x, y, s) in ((-18.0, -14.0, 1.45), (22.0, -14.0, 1.50), (-30.0, -24.0, 1.60), (32.0, -22.0, 1.55), (12.0, -23.0, 1.25)):
        organic_tree(T, x, y, s, "sakura", rng)
    for (x, y, s) in ((-40.0, -12.0, 1.45), (38.0, -8.0, 1.40), (-52.0, 14.0, 1.25), (46.0, 12.0, 1.35),
                      (-8.0, 64.0, 1.40), (34.0, 62.0, 1.25), (-48.0, 63.0, 1.45), (-20.0, -66.0, 2.0),
                      (24.0, -70.0, 2.1), (60.0, -64.0, 1.9), (-60.0, -70.0, 2.0)):
        organic_tree(T, x, y, s, rng.choice(tstyles), rng)
    for i in range(110):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(110, 270)
        organic_tree(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.85, 3.1), rng.choice(tstyles), rng)
    distant_mountains(T, bool((lk or {}).get("night")), lk)
    T.build()


SCHOOL_SETS = ("school_hall", "cafeteria", "bedroom", "park", "school_front")


def rim(energy=1.35, elev=28.0, az=146.0, color="#ffe8c2"):
    """Subtle silhouette backlight separating blocky R6 avatars from sets without casting distracting extra shadows."""
    r = bpy.data.objects.new("rim", bpy.data.lights.new("rim", "SUN"))
    r.data.energy = energy
    r.data.angle = math.radians(10.0)
    r.data.color = hexcol(color)[:3]
    r.data.use_shadow = False
    a, e = math.radians(az), math.radians(elev)
    d = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    r.rotation_mode = "QUATERNION"
    r.rotation_quaternion = d.to_track_quat("Z", "Y")
    _link(r)
    return r


def build(name, scene, look=None):
    rng = random.Random(7)
    lk = look or look_for(name)
    night = lk["name"] == "night" or bool(lk.get("night"))
    sky(scene, "night" if night else "day", lk)
    s = lk["sun"]
    if s["energy"] > 0:
        sun(s["energy"], s["elev"], s["az"], s["color"], s["angle"], s.get("shadow", True))
    rim_cfg = lk.get("rim")
    if rim_cfg is not False:
        if isinstance(rim_cfg, dict):
            rim(rim_cfg.get("energy", 1.35), rim_cfg.get("elev", 28.0), rim_cfg.get("az", 146.0),
                rim_cfg.get("color", "#7dd3fc" if night else "#ffe8c2"))
        else:
            rim(energy=1.95 if night else 1.65, elev=26.0, az=146.0,
                color="#7dd3fc" if night else "#ffe4b8")
    base = name[:-6] if name.endswith("_night") and name != "baseplate_night" else name
    if base == "driveway":
        _driveway_set(rng, lk)
    elif base in SCHOOL_SETS:
        import sets_school
        sets_school.build(base, rng, lk)
    elif os.path.exists(os.path.join(HERE, "setlib", base + ".py")):
        # saved sets: render/setlib/<name>.py with build(rng, lk) (+ <name>.json metadata for core/setinfo.py)
        import importlib.util
        spec = importlib.util.spec_from_file_location("setlib_" + base, os.path.join(HERE, "setlib", base + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.build(rng, lk)
    else:
        _baseplate_set(rng, night, lk)
    return dict(night=night, look=lk)


def finish(lk):
    """Call after the set and the scene props exist (before actors): haze on everything built so far."""
    apply_haze(lk)


# ------------------------------------------------------------------ cutaways (indoor sets)
# A wall group is hidden on every frame the camera is behind it (outside the room), like a sitcom set, so any
# shot angle works indoors. Register: cutaway(objs, point_on_wall, inward_normal).
CUTAWAYS = []


def cutaway(objs, p, n, margin=0.25):
    CUTAWAYS.append(dict(objs=[o for o in objs if o is not None], p=p, n=n, m=margin))


def _all_children(ob):
    out = [ob]
    for c in ob.children:
        out += _all_children(c)
    return out


OCCLUDERS = []


def occluder(objs, pad=0.15):
    """Free-standing props (tables, benches, lamps, bins): hidden on frames where they stand between the camera
    and the shot's subject (segment camera -> target crosses their box), so a prop never blocks the hero."""
    objs = [o for o in objs if o is not None]
    bpy.context.view_layer.update()
    lo, hi = [1e9] * 3, [-1e9] * 3
    for o in objs:
        for oo in _all_children(o):
            if oo.type != "MESH":
                continue
            for c in oo.bound_box:
                w = oo.matrix_world @ Vector(c)
                for i in range(3):
                    lo[i], hi[i] = min(lo[i], w[i] - pad), max(hi[i], w[i] + pad)
    if lo[0] < hi[0]:
        OCCLUDERS.append(dict(objs=objs, lo=lo, hi=hi))


def _seg_hits_box(a, b, lo, hi):
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-9:
            if a[i] < lo[i] or a[i] > hi[i]:
                return False
            continue
        u0, u1 = (lo[i] - a[i]) / d, (hi[i] - a[i]) / d
        if u0 > u1:
            u0, u1 = u1, u0
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 > t1:
            return False
    return True


MOVERS = []      # animated props (turkeys, vehicles): dict(objs, keys [(t, x, y, z)], half=(hx, hy, hz))


def _mover_pos(keys, t):
    if t <= keys[0][0]:
        return keys[0][1:4]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    return keys[-1][1:4]


def update_movers(t, cam_pos, target):
    if not MOVERS or target is None:
        return
    d = [target[i] - cam_pos[i] for i in range(3)]
    n = max(1e-6, sum(v * v for v in d) ** 0.5)
    end = [target[i] - d[i] / n * 2.4 for i in range(3)]
    for m in MOVERS:
        x, y, z = _mover_pos(m["keys"], t)
        hx, hy, hz = m["half"]
        lo, hi = (x - hx, y - hy, z), (x + hx, y + hy, z + 2 * hz)
        if ((x - target[0]) ** 2 + (y - target[1]) ** 2) ** 0.5 < 3.0:
            m["blocked"] = False                  # it IS the shot's subject: always visible
            continue
        near = sum((cam_pos[i] - (x, y, z + hz)[i]) ** 2 for i in range(3)) ** 0.5 < 5.0
        block = near or _seg_hits_box(cam_pos, end, lo, hi)
        if block:
            for o in m["objs"]:
                o.hide_render = True
        m["blocked"] = block


def occluder_blocks(g, cam_pos, target):
    d = [target[i] - cam_pos[i] for i in range(3)]
    n = max(1e-6, sum(v * v for v in d) ** 0.5)
    end = [target[i] - d[i] / n * 1.2 for i in range(3)]
    return _seg_hits_box(cam_pos, end, g["lo"], g["hi"])


def mover_blocks(m, t, cam_pos, target):
    x, y, z = _mover_pos(m["keys"], t)
    if ((x - target[0]) ** 2 + (y - target[1]) ** 2) ** 0.5 < 3.0:
        return False
    hx, hy, hz = m["half"]
    if sum((cam_pos[i] - (x, y, z + hz)[i]) ** 2 for i in range(3)) ** 0.5 < 5.0:
        return True
    d = [target[i] - cam_pos[i] for i in range(3)]
    n = max(1e-6, sum(v * v for v in d) ** 0.5)
    end = [target[i] - d[i] / n * 2.4 for i in range(3)]
    return _seg_hits_box(cam_pos, end, (x - hx, y - hy, z), (x + hx, y + hy, z + 2 * hz))


SHOT_HIDE = {}   # ("occ"|"mov", index, cut) -> True: precomputed per shot by precompute_shot_hides()


def precompute_shot_hides(frames, fps):
    SHOT_HIDE.clear()
    for i, fr in enumerate(frames):
        cam, cut = fr["cam"], fr.get("cut", 0)
        tg = cam.get("target")
        if tg is None:
            continue
        for gi, g in enumerate(OCCLUDERS):
            if ("occ", gi, cut) not in SHOT_HIDE and occluder_blocks(g, cam["pos"], tg):
                SHOT_HIDE[("occ", gi, cut)] = True
        for mi, m in enumerate(MOVERS):
            if ("mov", mi, cut) not in SHOT_HIDE and mover_blocks(m, i / fps, cam["pos"], tg):
                SHOT_HIDE[("mov", mi, cut)] = True


def apply_shot_hides(cut, t):
    for gi, g in enumerate(OCCLUDERS):
        hide = SHOT_HIDE.get(("occ", gi, cut), False)
        for o in g["objs"]:
            for oo in _all_children(o):
                oo.hide_render = hide
    for mi, m in enumerate(MOVERS):
        vis = True
        for tv, v in (m.get("vis") or []):
            if t + 1e-6 >= tv:
                vis = v
        hide = (not vis) or SHOT_HIDE.get(("mov", mi, cut), False)
        for o in m["objs"]:
            o.hide_render = hide


def update_cutaways(cam_pos, target=None):
    if target is not None and OCCLUDERS and not SHOT_HIDE and False:
        d = [target[i] - cam_pos[i] for i in range(3)]
        n = max(1e-6, sum(v * v for v in d) ** 0.5)
        end = [target[i] - d[i] / n * 1.2 for i in range(3)]       # stop short of the subject itself
        for g in OCCLUDERS:
            hide = _seg_hits_box(cam_pos, end, g["lo"], g["hi"])
            for o in g["objs"]:
                for oo in _all_children(o):
                    oo.hide_render = hide
    for g in CUTAWAYS:
        d = sum((cam_pos[i] - g["p"][i]) * g["n"][i] for i in range(3))
        hide = d < g["m"]
        for o in g["objs"]:
            for oo in _all_children(o):
                oo.hide_render = hide


def _screen_mat(path, strength=1.05):
    m = bpy.data.materials.new("sign_img")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(path, check_existing=True)
    tx.extension = "EXTEND"
    nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def _sign(p, fps):
    """Floating sign (plan "signs"): bold text or image card on a dark rounded panel, facing +y, pops in."""
    import sets_school
    x, y, z = p["pos"]
    sz = p.get("size", 1.0)
    root = bpy.data.objects.new("sign", None)
    bpy.context.scene.collection.objects.link(root)
    img_path = p.get("image")
    if img_path and os.path.exists(img_path):
        mat_img = _screen_mat(img_path, strength=1.05)
        img = next(n.image for n in mat_img.node_tree.nodes if n.type == "TEX_IMAGE")
        iw, ih = max(1, img.size[0]), max(1, img.size[1])
        h = 2.6 * sz
        w = h * iw / ih
        pan = box("sign_panel", (0, 0, 0), (w + 0.25, 0.22, h + 0.25), emit_mat("sign_panel", "#0f172a", 0.7), bevel=0.22)
        pan.parent = root
        rim = box("sign_rim", (0, -0.03, 0), (w + 0.45, 0.16, h + 0.45), emit_mat("sign_rim", p.get("color", "#38bdf8"), 1.3),
                  bevel=0.28)
        rim.parent = root
        me = bpy.data.meshes.new("sign_img_quad")
        hx, hz = w / 2, h / 2
        me.from_pydata([(-hx, 0.13, -hz), (hx, 0.13, -hz), (hx, 0.13, hz), (-hx, 0.13, hz)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new().data
        for k, co in enumerate(((1, 0), (0, 0), (0, 1), (1, 1))):
            uv[k].uv = co
        me.materials.append(mat_img)
        q = _link(bpy.data.objects.new("sign_img_quad", me))
        q.parent = root
    else:
        txt = str(p["text"])
        w = max(2.0, 0.85 * len(txt) * sz + 1.0)
        pan = box("sign_panel", (0, 0, 0), (w, 0.25, 1.7 * sz), emit_mat("sign_panel", "#111827", 1.0), bevel=0.35)
        pan.parent = root
        rim = box("sign_rim", (0, -0.03, 0), (w + 0.3, 0.2, 1.7 * sz + 0.3), emit_mat("sign_rim", p.get("color", "#facc15"), 1.5),
                  bevel=0.4)
        rim.parent = root
        t = sets_school.text(txt, (0, 0.2, 0.0), 1.15 * sz, "#ffffff", emit=2.5)
        t.parent = root
    root.location = (x, y, z)
    root.rotation_euler = (0, 0, math.radians(p.get("yaw", 0)))
    s0 = p.get("show", 0.0)
    for (tt, sc) in ((max(0.0, s0 - 0.01), 0.001), (s0, 0.2), (s0 + 0.12, 1.2), (s0 + 0.22, 1.0)):
        root.scale = (sc, sc, sc)
        root.keyframe_insert("scale", frame=int(round(tt * fps)) + 1)
    return root


def prop(p, fps=24):
    if p.get("kind") == "sign":
        r = _sign(p, fps)
        obs = _all_children(r)
        for o in obs:
            o.hide_render = not p["vis"][0][1]
            o.keyframe_insert("hide_render", frame=0)
            for t, v in p["vis"]:
                o.hide_render = not v
                o.keyframe_insert("hide_render", frame=int(round(t * fps)) + 1)
        return r
    if p.get("kind") in ("model", "bus", "turkey", "lib"):
        x, y, z = p.get("pos", (0, 0, 0))
        if p.get("kind") == "lib":                    # prop library (render/proplib.py, core/propinfo.py)
            import proplib
            r = proplib.build(p["prop"])
            r.location = (x, y, z)
            r.rotation_euler = (0, 0, math.radians(p.get("yaw", 0)))
            sc = p.get("scale", 1.0)
            r.scale = (sc, sc, sc)
        elif p.get("kind") == "bus":
            import sets_school
            r = sets_school.school_bus((x, y, z), p.get("yaw", 0))
        elif p.get("kind") == "turkey":
            import creatures
            if creatures.is_bug(p.get("style", "turkey")):        # cooties bugs (render/creatures.py)
                r = creatures.build(p["style"], (x, y, z), p.get("yaw", 0), p.get("scale", 1.0))
            else:
                import sets_school
                r = sets_school.turkey((x, y, z), p.get("yaw", 0), p.get("scale", 1.0), p.get("style", "turkey"))
        else:
            r = _models().place(p["id"], (x, y, z), yaw=p.get("yaw", 0), scale=p.get("scale", 1.0),
                                shadows=p.get("shadows", True))
        for key in p.get("path", []):         # animated prop: keys (t, x, y, yaw[, z, pitch]), linear between
            t, px, py, pyaw = key[:4]
            pz = key[4] if len(key) > 4 else z
            pitch = key[5] if len(key) > 5 else 0.0
            r.location = (px, py, pz)
            r.rotation_euler = (math.radians(pitch), 0, math.radians(pyaw))
            f = int(round(t * fps)) + 1
            r.keyframe_insert("location", frame=f)
            r.keyframe_insert("rotation_euler", frame=f)
            if len(key) > 6:                  # 7th value: scale (creatures that grow / shrink)
                r.scale = (key[6],) * 3
                r.keyframe_insert("scale", frame=f)
        wings = [o for o in _all_children(r) if o.name.startswith("bugwing")]
        if wings and p.get("path"):           # buzzing wings: flap on every frame of the path
            t_end = p["path"][-1][0]
            rate = p.get("flap", 7.0)
            for i in range(int(t_end * fps) + 2):
                for w in wings:
                    sx = w.get("side", 1)
                    w.rotation_euler = (0, math.radians(-sx * (30 + 25 * math.sin(i / fps * 2 * math.pi * rate))),
                                        math.radians(sx * 10))           # V-shaped, beating around 30 deg up
                    w.keyframe_insert("rotation_euler", frame=i + 1)
        if p.get("kind") == "turkey" and p.get("path"):
            sc = p.get("scale", 1.0) * (p.get("size_mult", 1.0))
            MOVERS.append(dict(objs=_all_children(r), keys=[(k[0], k[1], k[2], k[4] if len(k) > 4 else z)
                                                             for k in p["path"]], half=(1.6 * sc, 1.6 * sc, 1.9 * sc),
                               vis=p.get("vis")))
        if p.get("vis") and p.get("kind") != "turkey":   # timed visibility keys (turkeys: per-frame, see MOVERS)
            obs = _all_children(r)
            for o in obs:
                o.hide_render = not p["vis"][0][1]
                o.keyframe_insert("hide_render", frame=0)
                for t, v in p["vis"]:
                    o.hide_render = not v
                    o.keyframe_insert("hide_render", frame=int(round(t * fps)) + 1)
                pass                           # constant interpolation is set by blender_render's final pass
        return r
    if p.get("kind", "box") == "box":
        sx, sy, sz = p["size"]
        x, y, z = p["pos"]
        return box(p.get("name") or "prop", (x, y, z + sz / 2), (sx, sy, sz), mat("prop", p.get("color", "#a3a2a5")),
                   p.get("yaw", 0), bevel=p.get("bevel", 0.05))


# ------------------------------------------------------------------ effects
# Every effect is keyed on every frame it lives (no interpolation surprises), hidden outside its life.


def _key_life(ob, f0, f1):
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=max(0, f0 - 1))
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=f0)
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=f1 + 1)


def _star_mesh(name, inner=0.16):
    """Flat 4-point star in XY (points at +-1), facing +Z."""
    v = [(0, 0, 0)]
    for k in range(8):
        a = math.pi / 2 * (k / 2)
        r = 1.0 if k % 2 == 0 else inner
        a = math.pi / 4 * k
        v.append((r * math.cos(a), r * math.sin(a), 0))
    f = [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    return me


def _billboard(ob):
    cam = bpy.context.scene.camera
    if cam is None:
        return
    c = ob.constraints.new("TRACK_TO")
    c.target = cam
    c.track_axis = "TRACK_Z"
    c.up_axis = "UP_Y"


def _ease_out(u):
    return 1 - (1 - u) ** 3


def _build_ambient_wind(data, lk, set_name):
    """Continuous drifting 3D wind leaves / sakura petals / fireflies / rain + subtle sunbeams across full clip."""
    lk = lk or {}
    wind_kind = lk.get("wind")
    if lk.get("sunbeams"):
        sun_col = lk.get("sun", {}).get("color", "#ffe6b8")
        beam_mat = emit_mat("sunbeam_mat", sun_col, 1.4, alpha=0.055)
        for bx, by, scx, scz in ((-16.0, -28.0, 7.0, 32.0), (6.0, -34.0, 9.0, 36.0), (22.0, -26.0, 6.5, 28.0)):
            bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=scx, radius2=scx * 0.28, depth=scz, location=(bx, by, scz * 0.48))
            bm = bpy.context.object
            bm.data.materials.append(beam_mat)
            bm.visible_shadow = False
            bm.rotation_euler = (math.radians(16), math.radians(-22), 0.0)
    if not wind_kind:
        return
    fps = int(data.get("fps", 24))
    n_fr = max(1, len(data.get("frames") or [1]))
    dur_s = n_fr / float(fps)
    rng = random.Random(1337 + sum(ord(c) for c in str(set_name or "")))

    if wind_kind in ("sakura", "autumn", "leaves"):
        # Mix lush falling cherry-blossom petals with drifting maple/autumn leaves across foreground & midground
        if wind_kind == "sakura":
            batches = [("particle_petal.png", 0.28, 46, 0.80), ("particle_maple.png", 0.14, 18, 0.95)]
        elif wind_kind == "autumn":
            batches = [("particle_maple.png", 0.16, 36, 1.00), ("particle_petal.png", 0.24, 22, 0.78)]
        else:
            batches = [("particle_maple.png", 0.14, 24, 0.95), ("particle_petal.png", 0.22, 16, 0.75)]
        idx_p = 0
        for tex_f, etint, n_part, sz_mult in batches:
            lmat = leaf_card_mat(f"wind_{wind_kind}_{idx_p}", tex_f, emit_tint=etint)
            lmat["no_haze"] = True
            me = bpy.data.meshes.new(f"wind_{wind_kind}_quad_{idx_p}")
            me.from_pydata([(-0.5, -0.5, 0.0), (0.5, -0.5, 0.0), (0.5, 0.5, 0.0), (-0.5, 0.5, 0.0)], [], [(0, 1, 2, 3)])
            uv = me.uv_layers.new(name="UVMap")
            for lp, (u, v) in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                uv.data[lp.index].uv = (u, v)
            me.materials.append(lmat)
            for i in range(n_part):
                ob = _link(bpy.data.objects.new(f"wind_{wind_kind}_{idx_p}_{i}", me))
                ob.visible_shadow = False
                sz = rng.uniform(0.28, 0.62) * sz_mult
                ob.scale = (sz, sz, sz)
                x0 = rng.uniform(-16.0, 16.0)
                y0 = rng.uniform(-18.0, 14.0)
                z0 = rng.uniform(1.8, 11.5)
                vx = rng.uniform(1.6, 3.6)
                vy = rng.uniform(-0.8, 0.8)
                vz = -rng.uniform(0.7, 1.8)
                ph = rng.uniform(0, 6.28)
                rx0, ry0, rz0 = rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6)
                wx, wy, wz = rng.uniform(1.2, 3.4), rng.uniform(1.0, 2.8), rng.uniform(0.8, 2.4)
                for f in range(1, n_fr + 1, 2):
                    t = (f - 1) / float(fps)
                    px = ((x0 + vx * t + 18.0) % 36.0) - 18.0 + 0.55 * math.sin(t * 2.1 + ph)
                    py = ((y0 + vy * t + 18.0) % 34.0) - 18.0
                    pz = ((z0 + vz * t - 0.3) % 10.5) + 0.3
                    ob.location = (px, py, pz)
                    ob.rotation_euler = (rx0 + wx * t, ry0 + wy * t, rz0 + wz * t)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("rotation_euler", frame=f)
            idx_p += 1
    elif wind_kind == "dust_motes":
        dmat = emit_mat("dust_mote_mat", "#ffe4a8", 3.2, alpha=0.55)
        for i in range(28):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.035, 0.075))
            ob = bpy.context.object
            ob.data.materials.append(dmat)
            ob.visible_shadow = False
            x0, y0, z0 = rng.uniform(-10, 10), rng.uniform(-10, 8), rng.uniform(0.8, 7.5)
            ph = rng.uniform(0, 6.28)
            for f in range(1, n_fr + 1, 3):
                t = (f - 1) / float(fps)
                ob.location = (x0 + 0.45 * math.sin(t * 0.9 + ph), y0 + 0.35 * math.cos(t * 0.7 + ph), z0 + 0.30 * math.sin(t * 1.1 + ph))
                ob.keyframe_insert("location", frame=f)
    elif wind_kind == "snow":
        smat = emit_mat("snow_flake_mat", "#eef6ff", 2.2, alpha=0.75)
        for i in range(72):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.06, 0.14))
            ob = bpy.context.object
            ob.data.materials.append(smat)
            ob.visible_shadow = False
            x0, y0, z0 = rng.uniform(-16, 16), rng.uniform(-18, 14), rng.uniform(0.5, 13.0)
            ph = rng.uniform(0, 6.28)
            sp = rng.uniform(2.2, 4.4)
            for f in range(1, n_fr + 1, 2):
                t = (f - 1) / float(fps)
                ob.location = (x0 + 0.7 * math.sin(t * 1.6 + ph), y0 + 0.5 * math.cos(t * 1.3 + ph), ((z0 - t * sp) % 12.5) + 0.2)
                ob.keyframe_insert("location", frame=f)
    elif wind_kind == "fireflies":
        fmat = emit_mat("firefly_mat", "#ffe082", 6.5)
        for i in range(26):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.06, 0.12))
            ob = bpy.context.object
            ob.data.materials.append(fmat)
            ob.visible_shadow = False
            x0, y0, z0 = rng.uniform(-16, 16), rng.uniform(-18, 14), rng.uniform(0.8, 6.5)
            ph = rng.uniform(0, 6.28)
            for f in range(1, n_fr + 1, 3):
                t = (f - 1) / float(fps)
                ob.location = (x0 + 0.9 * math.sin(t * 1.3 + ph), y0 + 0.7 * math.cos(t * 1.1 + ph), z0 + 0.6 * math.sin(t * 1.8 + ph))
                ob.keyframe_insert("location", frame=f)
    elif wind_kind == "rain":
        rmat = emit_mat("rain_streak_mat", "#dbeafe", 1.8, alpha=0.35)
        me = bpy.data.meshes.new("rain_streak")
        me.from_pydata([(-0.02, 0.0, 0.0), (0.02, 0.0, 0.0), (0.02, 0.0, 1.35), (-0.02, 0.0, 1.35)], [], [(0, 1, 2, 3)])
        me.materials.append(rmat)
        for i in range(44):
            ob = _link(bpy.data.objects.new(f"rain_{i}", me))
            ob.visible_shadow = False
            ob.rotation_euler = (0.0, math.radians(8.0), rng.uniform(0, 3.14))
            x0, y0, z0 = rng.uniform(-16, 16), rng.uniform(-18, 14), rng.uniform(0, 15)
            for f in range(1, n_fr + 1):
                t = (f - 1) / float(fps)
                pz = (z0 - t * 22.0) % 15.0
                px = x0 - (15.0 - pz) * 0.12
                ob.location = (px, y0, pz)
                ob.keyframe_insert("location", frame=f)


def build_effects(data, lk=None, set_name=None):
    _build_ambient_wind(data, lk, set_name)
    fps = data["fps"]
    rng = random.Random(3)
    puff = mat("puff", "#eeeae6", rough=1.0, emit=0.35, spec=0.1)
    puff["no_haze"] = True
    spark = emit_mat("sparkle", "#ffffff", 9.0)
    arcs = emit_mat("impact", "#ffffff", 2.2, alpha=0.85)
    star_me = None
    k = fps / 30.0            # effect timings are in 30-fps frames
    for e in data.get("effects", []):
        kind = e["kind"]
        f0 = int(round(e["t"] * fps)) + 1
        if kind == "dust":
            n, size = e.get("n", 7), e.get("size", 0.55)
            spread = e.get("spread", 2.0)
            dur = max(4, int(round(e.get("dur", 0.45) * fps)))
            for i in range(n):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
                ob = bpy.context.object
                bpy.ops.object.shade_smooth()
                ob.data.materials.append(puff)
                ob.visible_shadow = False
                a = 2 * math.pi * i / n + rng.uniform(-0.35, 0.35)
                dirv = Vector((math.cos(a), math.sin(a), 0))
                p0 = Vector(e["pos"]) + dirv * 0.45 + Vector((0, 0, 0.25))
                p1 = p0 + dirv * spread * rng.uniform(0.75, 1.15) + Vector((0, 0, rng.uniform(0.35, 0.8)))
                sz = size * rng.uniform(0.75, 1.2)
                _key_life(ob, f0, f0 + dur)
                for f in range(f0, f0 + dur + 1):
                    u = (f - f0) / dur
                    ob.location = p0.lerp(p1, _ease_out(u))
                    grow = min(1.0, 0.45 + u / 0.25 * 0.55)
                    shrink = 1.0 if u < 0.45 else max(0.0, 1 - (u - 0.45) / 0.55) ** 1.5
                    s = sz * grow * shrink
                    ob.scale = (s, s, s * 0.8)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "sparkle":
            n = e.get("n", 1)
            area = e.get("area", 0.0)
            hold = max(1, int(round(e.get("hold", 3) * k)))
            every = e.get("every", 4.5) * k
            col_s = e.get("color")
            me = star_me if not col_s else None
            if me is None:
                me = _star_mesh("star_" + str(col_s).strip("#"))
                me.materials.append(emit_mat("sparkle_" + str(col_s).strip("#"), col_s or "#ffffff", 9.0))
                if not col_s:
                    star_me = me
            for i in range(n):
                fs = f0 + int(round(i * every + (rng.uniform(-1, 1) * k if i else 0)))
                ob = _link(bpy.data.objects.new("sparkle", me))
                ob.visible_shadow = False
                _billboard(ob)
                off = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * area if i else Vector()
                ob.location = Vector(e["pos"]) + off
                sz = e.get("size", 0.8) * (rng.uniform(0.6, 1.1) if i else 1.0)
                # pop in at full size, hold, shrink out over 2 frames
                seq = [1.0] * hold + [0.55, 0.22]
                _key_life(ob, fs, fs + len(seq) - 1)
                for j, sc in enumerate(seq):
                    ob.scale = (sz * sc, sz * sc, sz * sc)
                    ob.keyframe_insert("scale", frame=fs + j)
        elif kind == "confetti":
            n = e.get("n", 26)
            spread = e.get("spread", 4.0)
            dur = max(8, int(round(e.get("dur", 1.35) * fps)))
            cols = e.get("colors") or ["#facc15", "#ec4899", "#38bdf8", "#4ade80", "#f97316"]
            cmats = [emit_mat("conf_" + c.strip("#"), c, 1.65) for c in cols]
            for i in range(n):
                me = bpy.data.meshes.new("conf")
                me.from_pydata([(-0.16, -0.09, 0), (0.16, -0.09, 0), (0.16, 0.09, 0), (-0.16, 0.09, 0)], [], [(0, 1, 2, 3)])
                me.materials.append(cmats[i % len(cmats)])
                ob = _link(bpy.data.objects.new("confetti", me))
                ob.visible_shadow = False
                a = rng.uniform(0, 2 * math.pi)
                r0 = rng.uniform(0.2, spread * 0.45)
                r1 = r0 + rng.uniform(0.5, spread)
                p0 = Vector(e["pos"]) + Vector((math.cos(a) * r0, math.sin(a) * r0, rng.uniform(-0.3, 0.5)))
                apex_z = p0.z + rng.uniform(2.5, 6.2)
                end_z = max(0.08, p0.z - rng.uniform(1.5, 4.5))
                rx0, ry0, rz0 = rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6)
                vx, vy, vz = rng.uniform(8, 18), rng.uniform(8, 18), rng.uniform(4, 12)
                _key_life(ob, f0, f0 + dur)
                for f in range(f0, f0 + dur + 1):
                    u = (f - f0) / dur
                    ease_xy = _ease_out(u)
                    x = p0.x + (math.cos(a) * (r1 - r0)) * ease_xy + 0.35 * math.sin(u * 9.0 + i)
                    y = p0.y + (math.sin(a) * (r1 - r0)) * ease_xy + 0.35 * math.cos(u * 8.0 + i)
                    if u < 0.32:
                        k_up = _ease_out(u / 0.32)
                        z = p0.z + (apex_z - p0.z) * k_up
                    else:
                        k_dn = (u - 0.32) / 0.68
                        z = apex_z + (end_z - apex_z) * (k_dn ** 1.35)
                    ob.location = (x, y, z)
                    ob.rotation_euler = (rx0 + vx * u, ry0 + vy * u, rz0 + vz * u)
                    sc = 1.0 if u < 0.78 else max(0.05, (1.0 - u) / 0.22)
                    ob.scale = (sc, sc, sc)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("rotation_euler", frame=f)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "shockwave":
            dur = max(4, int(round(e.get("dur", 0.38) * fps)))
            r_max = e.get("radius", 6.5)
            col_sw = e.get("color", "#38bdf8")
            mat_sw = emit_mat("shockwave_" + col_sw.strip("#"), col_sw, e.get("strength", 3.5), alpha=0.85)
            seg = 36
            vs, fs_ = [], []
            for j in range(seg):
                a0 = 2 * math.pi * j / seg
                for rr in (0.86, 1.0):
                    vs.append((math.cos(a0) * rr, math.sin(a0) * rr, 0.0))
            for j in range(seg):
                j2 = (j + 1) % seg
                fs_.append((2 * j, 2 * j + 1, 2 * j2 + 1, 2 * j2))
            me = bpy.data.meshes.new("shockwave")
            me.from_pydata(vs, [], fs_)
            me.materials.append(mat_sw)
            ob = _link(bpy.data.objects.new("shockwave", me))
            ob.visible_shadow = False
            ob.location = (e["pos"][0], e["pos"][1], e["pos"][2] if len(e["pos"]) > 2 else 0.08)
            _key_life(ob, f0, f0 + dur)
            for f in range(f0, f0 + dur + 1):
                u = (f - f0) / dur
                sc = 0.35 + (r_max - 0.35) * _ease_out(u)
                ob.scale = (sc, sc, 1.0)
                ob.keyframe_insert("scale", frame=f)
        elif kind == "embers":
            n = e.get("n", 18)
            spread = e.get("spread", 2.8)
            dur = max(6, int(round(e.get("dur", 0.9) * fps)))
            col_em = e.get("color", "#7dd3fc")
            mat_em = emit_mat("ember_" + col_em.strip("#"), col_em, e.get("strength", 5.5))
            for i in range(n):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.14)
                ob = bpy.context.object
                ob.data.materials.append(mat_em)
                ob.visible_shadow = False
                a = rng.uniform(0, 2 * math.pi)
                r0 = rng.uniform(0.1, spread * 0.5)
                r1 = r0 + rng.uniform(0.4, spread * 0.8)
                p0 = Vector(e["pos"]) + Vector((math.cos(a) * r0, math.sin(a) * r0, rng.uniform(0.0, 2.2)))
                p1 = Vector(e["pos"]) + Vector((math.cos(a) * r1, math.sin(a) * r1, p0.z + rng.uniform(2.0, 5.2)))
                sz = rng.uniform(0.55, 1.35)
                _key_life(ob, f0, f0 + dur)
                for f in range(f0, f0 + dur + 1):
                    u = (f - f0) / dur
                    ob.location = p0.lerp(p1, _ease_out(u))
                    sc = sz * (min(1.0, u / 0.15) * (1.0 if u < 0.6 else max(0.02, (1.0 - u) / 0.4)))
                    ob.scale = (sc, sc, sc)
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("scale", frame=f)
        elif kind == "impact":
            nlines = e.get("n", 7)
            rad = e.get("radius", 1.6)
            frames = max(1, int(round(e.get("frames", 2) * k)))
            style = e.get("style", "burst")
            pos = Vector(e["pos"])
            for i in range(nlines):
                a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / nlines
                span = math.radians(rng.uniform(18, 30))
                me = bpy.data.meshes.new("impact")
                if style == "ground":
                    # thin curved arc lying on the floor
                    seg = 5
                    vs, fs_ = [], []
                    for j in range(seg + 1):
                        t = a - span / 2 + span * j / seg
                        w = 0.07 * math.sin(math.pi * j / seg) + 0.01
                        for rr in (1 - w / 2, 1 + w / 2):
                            vs.append((math.cos(t) * rr, math.sin(t) * rr, 0.0))
                    for j in range(seg):
                        fs_.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
                    me.from_pydata(vs, [], fs_)
                else:
                    # radial streak in the camera plane (billboarded group)
                    r0, r1, w = 0.75, 1.35, 0.045
                    c, s = math.cos(a), math.sin(a)
                    vs = [(c * r0, s * r0, 0), (c * r1 - s * w, s * r1 + c * w, 0), (c * r1 + s * w, s * r1 - c * w, 0)]
                    me.from_pydata(vs, [], [(0, 1, 2)])
                me.materials.append(arcs)
                ob = _link(bpy.data.objects.new("impact", me))
                ob.visible_shadow = False
                ob.location = pos + Vector((0, 0, 0.06 if style == "ground" else 0))
                if style != "ground":
                    _billboard(ob)
                _key_life(ob, f0, f0 + frames - 1)
                for j in range(frames):
                    sc = rad * (1.0 + 0.45 * j / max(1, frames - 1))
                    ob.scale = (sc, sc, sc)
                    ob.keyframe_insert("scale", frame=f0 + j)


def update_effects(frame, data, fr):
    pass
