"""Prop library (Blender side): chunky, bevelled, Roblox-style props built from code. Sizes and hand grips:
core/propinfo.py. Every builder makes its parts around a root empty: base at z = 0, front facing +y, 1 unit = 1 stud.

    root = build("cookie_jar")            # -> empty with the parts parented to it
"""
import math
import random

import bmesh
import bpy

import sets as S

_MATS = {}


def _m(color, rough=0.5, emit=0.0, spec=0.35, metal=0.0):
    key = (color, rough, emit, metal)
    if key not in _MATS:
        _MATS[key] = S.mat("prop_%s" % color.strip("#"), color, rough, emit, spec, metal=metal)
    return _MATS[key]


class Kit:
    def __init__(self, name):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.name = name

    def _ob(self, bm, color, loc, rot, rough, emit, bevel, smooth, metal=0.0):
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        me.materials.append(_m(color, rough, emit, metal=metal))
        ob = bpy.data.objects.new(self.name + "_part", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = self.root
        ob.location = loc
        ob.rotation_euler = tuple(math.radians(a) for a in rot)
        if bevel:
            md = ob.modifiers.new("bevel", "BEVEL")
            md.width = bevel
            md.segments = 2
            md.limit_method = "ANGLE"
        return ob

    def box(self, size, loc, color, rot=(0, 0, 0), rough=0.5, emit=0.0, bevel=0.05, metal=0.0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, min(size) * 0.3), False, metal=metal)

    def cyl(self, r, h, loc, color, rot=(0, 0, 0), r2=None, sides=24, rough=0.5, emit=0.0, bevel=0.03, metal=0.0):
        """Cylinder / frustum centred on loc (axis = local z before rot)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, h * 0.3, r * 0.3), True, metal=metal)

    def torus(self, R, r, loc, color, rot=(0, 0, 0), seg=28, ring=10, rough=0.6, emit=0.0, metal=0.0):
        bm = bmesh.new()
        rows = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            row = []
            for j in range(ring):
                b = 2 * math.pi * j / ring
                x = (R + r * math.cos(b)) * math.cos(a)
                y = (R + r * math.cos(b)) * math.sin(a)
                z = r * math.sin(b)
                row.append(bm.verts.new((x, y, z)))
            rows.append(row)
        for i in range(seg):
            for j in range(ring):
                a, b = rows[i][j], rows[(i + 1) % seg][j]
                c, d = rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]
                bm.faces.new((a, b, c, d))
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, True, metal=metal)

    def sphere(self, r, loc, color, scale=(1, 1, 1), rough=0.5, emit=0.0, metal=0.0):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        return self._ob(bm, color, loc, (0, 0, 0), rough, emit, 0.0, True, metal=metal)


# ------------------------------------------------------------------ hand props

def controller(k):
    k.box((1.1, 0.55, 0.32), (0, 0, 0.16), "#2b2f3a", bevel=0.12)
    for sx in (-1, 1):
        k.box((0.36, 0.5, 0.36), (sx * 0.52, -0.15, 0.16), "#2b2f3a", rot=(0, 0, sx * 18), bevel=0.14)
    k.cyl(0.11, 0.12, (-0.28, 0.08, 0.36), "#111318")                           # sticks
    k.cyl(0.11, 0.12, (0.12, -0.1, 0.36), "#111318")
    for (x, y, c) in ((0.38, 0.14, "#ef4444"), (0.48, 0.04, "#3b82f6"), (0.28, 0.04, "#22c55e"), (0.38, -0.06, "#facc15")):
        k.cyl(0.05, 0.06, (x, y, 0.34), c, bevel=0.01)
    k.box((0.3, 0.12, 0.04), (0, 0.12, 0.33), "#60a5fa", emit=0.8, bevel=0.01)  # light bar


def mug(k):
    k.cyl(0.32, 0.8, (0, 0, 0.4), "#f8fafc", sides=24)
    k.cyl(0.27, 0.05, (0, 0, 0.78), "#5b3a1e", bevel=0.0)                       # coffee
    k.torus(0.2, 0.06, (0.36, 0, 0.42), "#f8fafc", rot=(90, 0, 0))
    k.cyl(0.325, 0.12, (0, 0, 0.5), "#ef4444", bevel=0.01)                      # stripe


def knife(k):
    k.box((0.16, 0.8, 0.12), (0, -0.55, 0.06), "#3a2416", bevel=0.05)            # handle
    k.box((0.2, 0.08, 0.16), (0, -0.13, 0.06), "#9ca3af", bevel=0.02)            # bolster
    k.box((0.22, 1.05, 0.03), (0, 0.45, 0.06), "#e5e7eb", rough=0.2, bevel=0.01)  # blade
    k.box((0.12, 0.25, 0.03), (0.04, 0.95, 0.06), "#e5e7eb", rot=(0, 0, 20), rough=0.2, bevel=0.01)


def soda(k):
    k.cyl(0.26, 0.95, (0, 0, 0.475), "#dc2626", sides=24, rough=0.3)
    k.cyl(0.2, 0.05, (0, 0, 0.97), "#d1d5db", rough=0.25)
    k.cyl(0.265, 0.25, (0, 0, 0.55), "#f8fafc", bevel=0.0)                       # label band


def toothbrush(k):
    k.box((0.12, 1.2, 0.1), (0, 0, 0.05), "#38bdf8", bevel=0.04)
    k.box((0.16, 0.32, 0.12), (0, 0.55, 0.15), "#f8fafc", bevel=0.03)            # bristles
    k.box((0.14, 0.2, 0.05), (0, 0.6, 0.24), "#7dd3fc", bevel=0.02)             # toothpaste


def ticket(k):
    k.box((1.0, 0.03, 0.5), (0, 0, 0.25), "#fbbf24", bevel=0.01)
    k.box((0.04, 0.035, 0.5), (0.3, 0, 0.25), "#b45309", bevel=0.0)
    k.box((0.5, 0.035, 0.12), (-0.15, 0, 0.32), "#7c2d12", bevel=0.0)


def remote(k):
    k.box((0.36, 1.2, 0.16), (0, 0, 0.08), "#1f2937", bevel=0.08)
    k.cyl(0.07, 0.04, (0, 0.42, 0.17), "#ef4444", bevel=0.01)
    for i in range(3):
        for j in range(2):
            k.box((0.08, 0.08, 0.03), (-0.07 + j * 0.14, 0.1 - i * 0.16, 0.17), "#9ca3af", bevel=0.01)


def remote_floor(k):
    remote(k)


def cookie(k):
    k.cyl(0.28, 0.12, (0, 0, 0.06), "#c98a4b", sides=20, bevel=0.04)
    rng = random.Random(3)
    for _ in range(5):
        k.box((0.06, 0.06, 0.04), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.13), "#3b2314", bevel=0.01)


def pizza_slice(k):
    me = bmesh.new()
    v = [me.verts.new(p) for p in ((-0.5, 0.7, 0), (0.5, 0.7, 0), (0, -0.7, 0))]
    me.faces.new(v)
    ret = bmesh.ops.extrude_face_region(me, geom=me.faces[:])
    for vv in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
        vv.co.z = 0.08
    k._ob(me, "#f59e0b", (0, 0, 0), (0, 0, 0), 0.6, 0.0, 0.02, False)
    k.box((1.0, 0.18, 0.14), (0, 0.66, 0.07), "#d97706", bevel=0.06)             # crust
    for (x, y) in ((-0.15, 0.3), (0.15, 0.25), (0.0, -0.05), (0.05, 0.45)):
        k.cyl(0.09, 0.03, (x, y, 0.1), "#b91c1c", bevel=0.0)                     # pepperoni


def homework(k):
    k.box((1.3, 1.7, 0.08), (0, 0, 0.04), "#2563eb", bevel=0.03)                 # notebook cover
    k.box((1.2, 1.6, 0.04), (0.02, 0, 0.09), "#f8fafc", bevel=0.01)
    for i in range(6):
        k.box((1.0, 0.025, 0.005), (0.05, 0.6 - i * 0.22, 0.112), "#93c5fd", bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.3, -0.1, 0.16), "#facc15", rot=(0, 0, 30), bevel=0.02)  # pencil


def homework_desk(k):
    for i, (dx, dy, r) in enumerate(((0, 0, 0), (0.25, 0.1, 12), (-0.3, -0.05, -9))):
        k.box((1.2, 1.55, 0.02), (dx, dy, 0.012 + i * 0.022), "#f8fafc", rot=(0, 0, r), bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.5, 0.2, 0.1), "#facc15", rot=(0, 0, 30), bevel=0.02)


# ------------------------------------------------------------------ table / floor props

def lamp(k):
    k.cyl(0.55, 0.15, (0, 0, 0.075), "#374151", bevel=0.05)
    k.cyl(0.08, 2.2, (0, 0, 1.25), "#9ca3af")
    k.cyl(0.65, 0.8, (0, 0, 2.7), "#fde68a", r2=0.38, rough=0.8, emit=0.6)
    k.sphere(0.2, (0, 0, 2.45), "#fff7d6", emit=2.0)


def lamp_broken(k):
    k.cyl(0.55, 0.15, (-0.6, 0.2, 0.075), "#374151", bevel=0.05)                  # base on its side
    k.cyl(0.08, 2.0, (0.2, -0.1, 0.12), "#9ca3af", rot=(0, 90, 25))               # pole lying down
    k.cyl(0.65, 0.8, (1.2, -0.4, 0.45), "#fde68a", r2=0.38, rot=(80, 0, 40), rough=0.8)   # shade tipped over
    rng = random.Random(7)
    for _ in range(6):                                                             # bulb glass shards
        s = rng.uniform(0.1, 0.22)
        k.box((s, s * 0.7, 0.03), (rng.uniform(-1.2, 1.4), rng.uniform(-1.0, 1.0), 0.02), "#e0f2fe",
              rot=(0, 0, rng.uniform(0, 90)), rough=0.15, bevel=0.0)


def mud(k):
    k.cyl(1.4, 0.04, (0, 0, 0.02), "#5b3a1e", sides=14, rough=0.9, bevel=0.0)
    k.cyl(0.8, 0.045, (1.2, 0.6, 0.022), "#4a2e17", sides=11, rough=0.9, bevel=0.0)
    for i in range(4):                                                              # muddy footprints leading off
        side = 0.35 if i % 2 else -0.35
        k.box((0.45, 0.75, 0.02), (1.6 + i * 0.75, -0.6 + side * 0.3, 0.012), "#5b3a1e", rot=(0, 0, -70), rough=0.9,
              bevel=0.0)


def cookie_jar(k):
    k.cyl(0.6, 1.2, (0, 0, 0.6), "#bfe3f5", rough=0.15, sides=28)                  # glass
    k.cyl(0.66, 0.2, (0, 0, 1.3), "#b45309", sides=28)                             # lid
    k.sphere(0.16, (0, 0, 1.48), "#92400e")
    k.box((0.7, 0.04, 0.35), (0, 0.6, 0.65), "#fef3c7", bevel=0.02)                # label
    k.box((0.5, 0.045, 0.08), (0, 0.61, 0.7), "#b45309", bevel=0.0)


def plates_broken(k):
    rng = random.Random(11)
    for _ in range(9):
        s = rng.uniform(0.3, 0.7)
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-1.1, 1.1)
        k.box((s, s * 0.6, 0.05), (x, y, 0.03), "#f8fafc", rot=(rng.uniform(-8, 8), 0, rng.uniform(0, 180)), rough=0.7,
              bevel=0.01)
        k.box((s * 0.9, 0.04, 0.055), (x, y + s * 0.25, 0.035), "#2563eb", rot=(0, 0, rng.uniform(0, 180)), bevel=0.0)
    k.cyl(0.5, 0.06, (1.0, -0.8, 0.03), "#f8fafc", r2=0.4, rough=0.7)               # one plate still whole


def tray(k):
    k.box((1.8, 1.3, 0.1), (0, 0, 0.05), "#ff7a59", bevel=0.05)
    for sx in (-1, 1):
        k.box((0.08, 1.3, 0.16), (sx * 0.86, 0, 0.12), "#e8663f", bevel=0.03)
    k.cyl(0.35, 0.08, (-0.45, 0.15, 0.14), "#f8fafc", rough=0.6)                     # plate
    k.sphere(0.24, (-0.45, 0.15, 0.24), "#fbbf24", scale=(1, 1, 0.5))               # mac and cheese
    k.box((0.55, 0.4, 0.22), (0.35, 0.25, 0.21), "#7cb342", bevel=0.06)              # salad cup
    k.box((0.3, 0.3, 0.45), (0.45, -0.35, 0.32), "#f8fafc", bevel=0.05)              # milk carton
    k.box((0.31, 0.31, 0.12), (0.45, -0.35, 0.4), "#3b82f6", bevel=0.02)
    k.box((0.5, 0.35, 0.1), (-0.3, -0.35, 0.15), "#c98a4b", bevel=0.04)              # cookie


def plate_stack(k):
    for i in range(5):
        k.cyl(0.75, 0.08, (0, 0, 0.05 + i * 0.1), "#f8fafc", r2=0.65, rough=0.7)
        k.cyl(0.76, 0.02, (0, 0, 0.08 + i * 0.1), "#60a5fa", bevel=0.0)


def pizza_box(k):
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)  # open lid
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    k.cyl(1.05, 0.08, (0, 0, 0.34), "#d97706")
    k.cyl(0.95, 0.06, (0, 0, 0.39), "#f59e0b")
    for a in range(8):
        r = 0.55 if a % 2 else 0.3
        k.cyl(0.13, 0.04, (r * math.cos(a), r * math.sin(a), 0.43), "#b91c1c", bevel=0.0)


def nest(k):
    for i in range(3):
        k.torus(0.7 - i * 0.05, 0.16, (0, 0, 0.18 + i * 0.13), ("#7a5230", "#8b6238", "#6b4423")[i])
    k.cyl(0.62, 0.12, (0, 0, 0.12), "#6b4423")
    for (x, y) in ((-0.18, 0.1), (0.15, 0.12), (0.0, -0.18)):
        k.sphere(0.17, (x, y, 0.32), "#bfdbfe", scale=(1, 1, 1.3))                   # eggs


def night_light(k):
    k.box((0.5, 0.15, 0.5), (0, 0, 0.25), "#f8fafc", bevel=0.06)
    k.sphere(0.2, (0, 0.1, 0.3), "#fff3a0", scale=(1, 0.6, 1), emit=4.0)


def console(k):
    k.box((3.0, 1.4, 1.2), (0, 0, 0.6), "#8b5a2b", rough=0.7)                    # TV stand
    k.box((2.8, 0.25, 1.6), (0, -0.2, 2.0), "#111318", rough=0.3, bevel=0.06)     # TV
    k.box((2.5, 0.05, 1.35), (0, -0.06, 2.0), "#38bdf8", emit=1.2, bevel=0.0)     # game on screen
    k.box((1.6, 0.06, 0.35), (0, -0.04, 2.25), "#22c55e", emit=1.4, bevel=0.0)
    k.box((0.9, 0.8, 0.25), (0.6, 0.1, 1.33), "#f8fafc", bevel=0.06)              # console


def skateboard(k):
    k.box((0.8, 2.6, 0.08), (0, 0, 0.36), "#7c3aed", bevel=0.04)
    k.box((0.78, 2.4, 0.01), (0, 0, 0.405), "#1f2937", bevel=0.0)                 # grip tape
    for y in (-0.85, 0.85):
        k.box((0.6, 0.12, 0.12), (0, y, 0.26), "#9ca3af", bevel=0.02)
        for x in (-0.33, 0.33):
            k.cyl(0.12, 0.12, (x, y, 0.13), "#facc15", rot=(0, 90, 0))


def bike(k):
    for y in (-1.6, 1.6):
        k.torus(0.8, 0.12, (0, y, 0.92), "#111318", rot=(0, 90, 0))
        k.cyl(0.08, 0.2, (0, y, 0.92), "#9ca3af", rot=(0, 90, 0))
        for a in range(0, 180, 45):                                                   # spokes
            k.box((0.03, 1.5, 0.03), (0, y, 0.92), "#d1d5db", rot=(a, 0, 0), bevel=0.0)
    col = "#ef4444"
    k.box((0.14, 2.1, 0.14), (0, 0.1, 1.75), col, rot=(-8, 0, 0), bevel=0.05)        # top tube
    k.box((0.14, 1.8, 0.14), (0, -0.6, 1.25), col, rot=(38, 0, 0), bevel=0.05)        # down tube
    k.box((0.14, 0.14, 1.3), (0, -0.55, 1.55), col, rot=(-15, 0, 0), bevel=0.05)      # seat tube
    k.box((0.14, 0.14, 1.2), (0, 1.35, 1.45), col, rot=(18, 0, 0), bevel=0.05)        # fork
    k.box((0.4, 0.8, 0.14), (0, -0.75, 2.27), "#1f2937", bevel=0.06)                   # seat
    k.box((1.4, 0.12, 0.12), (0, 1.15, 2.2), "#1f2937", bevel=0.04)                    # handlebar
    k.cyl(0.18, 0.2, (0, -0.1, 0.92), "#9ca3af", rot=(0, 90, 0))                        # pedals hub


def swing_set(k):
    wood, rope = "#8b5a2b", "#d6c4a8"
    for x in (-4.8, 4.8):
        for dy in (-1.6, 1.6):
            k.box((0.35, 0.35, 7.3), (x, dy * 0.5, 3.4), wood, rot=(math.degrees(math.atan2(dy, 7.0)) * -1, 0, 0),
                  bevel=0.06)
    k.box((10.0, 0.4, 0.4), (0, 0, 6.9), wood, bevel=0.06)
    for x in (-2.2, 2.2):
        for dx in (-0.55, 0.55):
            k.cyl(0.05, 5.2, (x + dx, 0, 4.25), rope, sides=8)
        k.box((1.4, 0.6, 0.12), (x, 0, 1.6), "#ef4444" if x < 0 else "#3b82f6", bevel=0.04)   # seats


def bleachers(k):
    for i in range(4):
        z = 0.9 + i * 1.0
        y = 2.0 - i * 1.3
        k.box((12.0, 1.0, 0.18), (0, y, z), "#cbd5e1", rough=0.3, bevel=0.03)              # bench plank
        k.box((12.0, 0.12, z - 0.1), (0, y + 0.55, (z - 0.1) / 2), "#64748b", bevel=0.0)      # riser
    for x in (-5.8, -2, 2, 5.8):
        k.box((0.2, 5.4, 0.2), (x, 0.0, 2.2), "#475569", rot=(-37, 0, 0), bevel=0.03)


def stairs(k):
    for i in range(6):
        k.box((5.0, 1.0, 0.5 * (i + 1)), (0, 2.5 - i * 1.0, 0.25 * (i + 1)), "#d6d3d1", rough=0.8, bevel=0.04)
    for x in (-2.6, 2.6):
        k.box((0.15, 6.4, 0.15), (x, 0, 3.4), "#9ca3af", rot=(-26, 0, 0), bevel=0.04)       # rails
        for i in range(4):
            k.box((0.12, 0.12, 1.2), (x, 2.2 - i * 1.6, 0.5 * (2 + i * 1.6) + 0.6), "#9ca3af", bevel=0.03)


# ------------------------------------------------------------------ cooties props (2026-11-19)

def marker(k):
    # chunky cartoon marker (about 1.7x real size, so it reads in a medium shot)
    k.cyl(0.24, 1.9, (0, 0, 0.95), "#f8fafc", sides=16, bevel=0.05)                    # barrel
    k.cyl(0.26, 0.7, (0, 0, 2.15), "#16a34a", sides=16, bevel=0.05)                     # cap
    k.cyl(0.25, 0.3, (0, 0, 0.6), "#16a34a", sides=16, bevel=0.03)                      # colour band
    k.cyl(0.11, 0.24, (0, 0, 2.62), "#16a34a", r2=0.04, sides=12, bevel=0.0)            # nib


def pool_noodle(k):
    k.cyl(0.32, 5.0, (0, 1.9, 0.32), "#f472b6", rot=(90, 0, 0), sides=10, rough=0.7, bevel=0.06)
    k.cyl(0.12, 5.02, (0, 1.9, 0.32), "#be185d", rot=(90, 0, 0), sides=10, bevel=0.0)   # hollow core


def oven_mitt(k):
    k.box((0.75, 0.6, 1.0), (0, 0, 0.5), "#ef4444", rough=0.9, bevel=0.22)
    k.box((0.3, 0.45, 0.55), (0.42, 0.05, 0.62), "#ef4444", rot=(0, 25, 0), rough=0.9, bevel=0.12)  # thumb
    k.box((0.8, 0.65, 0.25), (0, 0, 0.05), "#fde68a", rough=0.9, bevel=0.08)            # cuff


def mailbag(k):
    k.box((1.5, 0.6, 1.2), (0, 0, 0.6), "#1e3a8a", rough=0.8, bevel=0.15)
    k.box((1.52, 0.62, 0.45), (0, 0.02, 1.0), "#1e40af", rough=0.8, bevel=0.1)          # flap
    for i, c in enumerate(("#f8fafc", "#fde68a", "#f8fafc")):                            # letters poking out
        k.box((0.5, 0.06, 0.4), (-0.4 + i * 0.4, -0.1, 1.3), c, rot=(0, 0, 6 - i * 6), bevel=0.01)


def microphone(k):
    k.cyl(0.6, 0.12, (0, 0, 0.06), "#1f2937", sides=20)
    k.cyl(0.07, 4.2, (0, 0, 2.15), "#4b5563", sides=10, bevel=0.0)
    k.cyl(0.12, 0.6, (0, 0.1, 4.35), "#111827", rot=(-25, 0, 0), sides=12)
    k.sphere(0.2, (0, 0.25, 4.65), "#9ca3af", rough=0.3)


def soccer_ball(k):
    k.sphere(0.65, (0, 0, 0.65), "#f8fafc", rough=0.4)
    for i in range(12):                                   # small dark patches spread over the whole ball
        th = math.acos(1 - 2 * (i + 0.5) / 12)
        ph = math.pi * (1 + 5 ** 0.5) * i
        x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
        k.sphere(0.13, (0.6 * x, 0.6 * y, 0.65 + 0.6 * z), "#111827", rough=0.4)


def cereal_bowl(k):
    k.cyl(0.65, 0.5, (0, 0, 0.25), "#60a5fa", r2=0.8, sides=24, bevel=0.04)
    k.cyl(0.72, 0.06, (0, 0, 0.47), "#fef3c7", sides=24, bevel=0.0)                     # milk
    for i in range(9):
        a = i * 0.7
        k.torus(0.1, 0.04, (math.cos(a) * 0.4 * (i % 3) / 2, math.sin(a) * 0.4 * (i % 3) / 2, 0.52),
                ("#f59e0b", "#ef4444", "#22c55e")[i % 3], seg=10, ring=6)
    k.box((0.12, 1.1, 0.06), (0.35, 0.2, 0.62), "#d1d5db", rot=(20, 0, 30), rough=0.25, bevel=0.02)  # spoon


def wedding_arch(k):
    for x in (-3.4, 3.4):
        k.box((0.4, 0.4, 6.0), (x, 0, 3.0), "#f8fafc", bevel=0.08)
    for i in range(9):                                                                   # arched top
        a = math.radians(180 * i / 8)
        k.box((0.5, 0.5, 0.9), (-3.4 * math.cos(a), 0, 6.0 + 1.6 * math.sin(a)), "#f8fafc", rot=(0, -90 + 180 * i / 8, 0), bevel=0.08)
    for i in range(14):                                                                  # flowers
        a = math.radians(180 * i / 13)
        k.sphere(0.32, (-3.4 * math.cos(a), 0.25, 6.0 + 1.6 * math.sin(a)), ("#f9a8d4", "#fde68a", "#f8fafc")[i % 3])
    for x in (-3.4, 3.4):
        for j in range(4):
            k.sphere(0.28, (x, 0.25, 1.2 + j * 1.3), ("#f9a8d4", "#86efac")[j % 2])


def rocking_chair(k):
    wood = "#92400e"
    for x in (-0.9, 0.9):
        k.box((0.2, 2.6, 0.2), (x, 0, 0.15), wood, rot=(0, 0, 0), bevel=0.06)           # rockers
        k.box((0.2, 0.2, 1.4), (x, 0.8, 0.85), wood, bevel=0.05)
        k.box((0.2, 0.2, 3.4), (x, -0.8, 1.9), wood, rot=(-8, 0, 0), bevel=0.05)
        k.box((0.18, 1.6, 0.18), (x, 0.05, 2.3), wood, bevel=0.05)                     # arms
    k.box((2.0, 1.8, 0.25), (0, 0, 1.55), wood, bevel=0.06)                             # seat
    k.box((1.6, 0.18, 2.0), (0, -0.85, 2.9), wood, rot=(-8, 0, 0), bevel=0.06)          # back
    k.box((1.7, 1.5, 0.2), (0, 0.05, 1.75), "#dc2626", rough=0.9, bevel=0.08)           # cushion


def shelf_photo(k):
    k.box((3.0, 0.9, 0.18), (0, 0, 0), "#a16207", bevel=0.04)
    k.box((1.0, 0.12, 1.2), (-0.6, 0.0, 0.7), "#78350f", rot=(-8, 0, 0), bevel=0.04)    # frame
    k.box((0.8, 0.04, 1.0), (-0.6, 0.07, 0.7), "#93c5fd", rot=(-8, 0, 0), bevel=0.0)    # photo
    k.box((0.3, 0.05, 0.45), (-0.6, 0.1, 0.6), "#ef4444", rot=(-8, 0, 0), bevel=0.0)    # kid in the photo
    k.box((0.22, 0.05, 0.22), (-0.6, 0.1, 0.92), "#facc15", rot=(-8, 0, 0), bevel=0.0)


def sandbox(k):
    for (sx, sy, x, y) in ((9.0, 0.6, 0, 3.9), (9.0, 0.6, 0, -3.9), (0.6, 8.4, 4.2, 0), (0.6, 8.4, -4.2, 0)):
        k.box((sx, sy, 0.9), (x, y, 0.45), "#a16207", rough=0.8, bevel=0.08)
    k.box((7.8, 7.2, 0.5), (0, 0, 0.3), "#f2d48a", rough=1.0, bevel=0.0)                # sand
    k.box((1.0, 1.0, 0.8), (-2.5, 1.5, 0.75), "#ef4444", rot=(0, 0, 20), bevel=0.12)    # toy bucket
    k.box((0.4, 1.2, 0.15), (2.0, -1.8, 0.6), "#3b82f6", rot=(10, 0, -30), bevel=0.05)  # spade
    for i in range(5):                                                                   # mounds
        k.sphere(0.9, (-2.6 + i * 1.3, -0.6 + (i % 2) * 1.4, 0.45), "#ebc877", scale=(1, 1, 0.45), rough=1.0)


def slide(k):
    k.box((3.0, 3.0, 0.3), (0, -3.0, 5.0), "#f59e0b", bevel=0.08)                       # deck
    for (x, y) in ((-1.4, -4.4), (1.4, -4.4), (-1.4, -1.6), (1.4, -1.6)):
        k.cyl(0.18, 5.0, (x, y, 2.5), "#2563eb", sides=12)
    for i in range(6):                                                                   # ladder
        k.box((2.0, 0.2, 0.2), (0, -4.6, 0.8 * (i + 1)), "#2563eb", bevel=0.05)
    k.box((2.4, 8.0, 0.25), (0, 2.4, 2.6), "#ef4444", rot=(-35, 0, 0), bevel=0.06)       # chute
    for x in (-1.25, 1.25):
        k.box((0.18, 8.0, 0.6), (x, 2.4, 2.9), "#dc2626", rot=(-35, 0, 0), bevel=0.05)
    for x in (-1.4, 1.4):
        k.box((0.15, 3.0, 0.15), (x, -3.0, 6.2), "#2563eb", bevel=0.04)                 # rails


def jungle_gym(k):
    blue, yel = "#2563eb", "#facc15"
    for x in (-3.0, 0.0, 3.0):
        for y in (-1.5, 1.5):
            k.cyl(0.14, 5.0, (x, y, 2.5), blue, sides=10)
    for z in (1.6, 3.2, 4.8):
        for y in (-1.5, 1.5):
            k.cyl(0.11, 6.0, (0, y, z), yel, rot=(0, 90, 0), sides=10)
        for x in (-3.0, 0.0, 3.0):
            k.cyl(0.11, 3.0, (x, 0, z), yel, rot=(90, 0, 0), sides=10)


def exam_bed(k):
    k.box((2.6, 6.0, 0.5), (0, 0, 2.6), "#93c5fd", rough=0.7, bevel=0.12)                # padded top
    k.box((2.7, 6.1, 0.2), (0, 0, 2.3), "#e5e7eb", bevel=0.05)
    for (x, y) in ((-1.1, -2.6), (1.1, -2.6), (-1.1, 2.6), (1.1, 2.6)):
        k.box((0.25, 0.25, 2.2), (x, y, 1.1), "#9ca3af", bevel=0.04)
    k.box((2.4, 1.6, 0.2), (0, -2.3, 3.1), "#bfdbfe", rot=(-20, 0, 0), bevel=0.08)       # pillow end
    k.box((2.5, 5.8, 0.04), (0, 0.3, 2.87), "#f8fafc", rough=0.9, bevel=0.0)           # paper sheet


def medical_cabinet(k):
    k.box((4.0, 1.6, 3.2), (0, 0, 1.6), "#f8fafc", bevel=0.06)
    k.box((4.1, 1.7, 0.15), (0, 0, 3.25), "#cbd5e1", bevel=0.04)
    for x in (-1.0, 1.0):
        k.box((1.85, 0.06, 2.8), (x, 0.82, 1.6), "#e2e8f0", bevel=0.02)
        k.box((0.12, 0.1, 0.6), (x * 0.2, 0.88, 1.8), "#94a3b8", bevel=0.02)
    k.box((1.2, 0.1, 1.2), (0, 0.85, 4.6), "#f8fafc", bevel=0.04)                       # red cross sign
    k.box((0.8, 0.12, 0.25), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.box((0.25, 0.12, 0.8), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.cyl(0.3, 0.7, (1.3, 0, 3.7), "#fbbf24", sides=12)                                  # jar of lollipops
    for i in range(4):
        k.sphere(0.13, (1.15 + i * 0.1, 0.1 * (i % 2), 4.25), ("#ef4444", "#22c55e", "#3b82f6", "#f472b6")[i])



# ------------------------------------------------------------------ the maze (2026-11-20)

STONE, STONE2, GROOVE, IVY = "#8a8e93", "#9da0a3", "#55595e", "#2f8f3a"


def maze_door(k):
    """One leaf of the great gate: a 36-stud stone slab with iron bands (slides sideways to shut)."""
    k.box((7.4, 2.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((7.5, 2.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    for z in (6.0, 18.0, 30.0):
        k.box((7.6, 2.3, 0.8), (0, 0, z), "#3a3f47", rough=0.45, bevel=0.06)
        for x in (-2.8, 0.0, 2.8):
            k.sphere(0.28, (x, 1.18, z), "#2b2f36", rough=0.4)
    k.box((1.2, 0.3, 14.0), (2.4, 1.05, 22.0), IVY, rough=0.9, bevel=0.05)


def maze_slab(k):
    """A moving maze wall segment, 16 long x 3 thick x 36 tall (slides across a hall at night)."""
    k.box((16.0, 3.0, 36.0), (0, 0, 18.0), STONE, rough=0.9, bevel=0.1)
    for z in range(3, 36, 3):
        k.box((16.1, 3.06, 0.18), (0, 0, z), GROOVE, rough=0.9, bevel=0.0)
    k.box((16.6, 3.6, 0.8), (0, 0, 36.4), "#b9bcbf", rough=0.85, bevel=0.05)
    k.box((16.5, 3.5, 1.2), (0, 0, 0.6), "#3f7d36", rough=0.95, bevel=0.05)
    for (x, L) in ((-5.0, 16.0), (3.5, 11.0)):
        k.box((2.2, 3.4, L), (x, 0, 36 - L / 2), IVY, rough=0.9, bevel=0.05)


def door_leaf(k):
    """The tiny door's wooden leaf, hinged at x = 0 and extending to +x (swing it with path yaw)."""
    k.box((3.5, 0.3, 5.5), (1.8, 0, 2.75), "#7c4a24", rough=0.7, bevel=0.06)
    for z in (1.0, 4.4):
        k.box((3.6, 0.42, 0.35), (1.8, 0, z), "#3a3f47", rough=0.45, bevel=0.04)
    k.sphere(0.2, (3.1, 0.28, 2.7), "#facc15", rough=0.3)


def statue_broken(k):
    """A broken stone statue on a pedestal: legs and half a torso standing, the head on the ground."""
    k.box((4.0, 4.0, 2.4), (0, 0, 1.2), STONE2, rough=0.9, bevel=0.15)
    k.box((4.4, 4.4, 0.4), (0, 0, 2.5), STONE, rough=0.9, bevel=0.1)
    for x in (-0.6, 0.6):
        k.box((1.0, 1.0, 3.0), (x, 0, 4.2), STONE2, rough=0.9, bevel=0.1)
    k.box((2.4, 1.2, 2.0), (0, 0, 6.6), STONE2, rough=0.9, bevel=0.1)
    k.box((1.2, 1.1, 0.8), (-0.4, 0.1, 7.9), STONE2, rot=(0, 25, 10), rough=0.9, bevel=0.1)
    k.box((1.0, 1.0, 1.0), (1.5, 0.2, 3.2), STONE2, rot=(30, 10, 0), rough=0.9, bevel=0.1)
    k.box((1.6, 1.6, 1.6), (2.6, 2.0, 0.8), STONE2, rot=(15, 0, 35), rough=0.9, bevel=0.2)
    for x in (2.3, 2.9):
        k.box((0.3, 0.1, 0.3), (x, 2.75, 1.05), "#3b3f45", rot=(15, 0, 35), rough=0.9, bevel=0.0)
    k.box((1.5, 0.35, 6.0), (-1.4, 2.0, 4.0), IVY, rough=0.9, bevel=0.05)


def puddle(k):
    """A dark, shiny puddle with two ripple rings (the stomps make it ripple)."""
    k.cyl(2.2, 0.05, (0, 0, 0.04), "#1e3a5f", rough=0.05, bevel=0.0, sides=28)
    k.cyl(1.4, 0.06, (0.4, -0.5, 0.045), "#27507d", rough=0.04, bevel=0.0, sides=24)
    k.torus(1.0, 0.05, (0.3, 0.2, 0.08), "#9cc3e6", rough=0.1)
    k.torus(1.6, 0.04, (0.3, 0.2, 0.08), "#7ea7cf", rough=0.1)


def fallen_slab(k):
    """A big wall slab fallen against the wall behind it (-y), leaving a low gap underneath to hide in."""
    k.box((9.0, 1.6, 9.5), (0, -1.8, 3.6), STONE, rot=(-48, 0, 0), rough=0.9, bevel=0.12)
    for (x, y, sz) in ((-4.0, 1.2, 1.2), (4.2, 0.8, 1.0), (3.4, 2.0, 0.7), (-3.0, 2.1, 0.6)):
        k.box((sz, sz, sz), (x, y, sz / 2), STONE2, rot=(0, 0, 25), rough=0.9, bevel=0.1)
    k.box((2.0, 0.4, 5.0), (-2.5, -0.2, 6.0), IVY, rot=(-48, 0, 0), rough=0.9, bevel=0.05)


def _maze_lines(k, w, h, y, z0, color="#3b2f2f", seed=3):
    r = random.Random(seed)
    for i in range(7):
        horiz = r.random() < 0.5
        L = r.uniform(0.25, 0.7) * (w if horiz else h)
        x, z = r.uniform(-w / 2 + 0.1, w / 2 - 0.1), r.uniform(z0 - h / 2 + 0.1, z0 + h / 2 - 0.1)
        sx, sz = (L, 0.05) if horiz else (0.05, L)
        x = max(-w / 2 + sx / 2, min(w / 2 - sx / 2, x))
        z = max(z0 - h / 2 + sz / 2, min(z0 + h / 2 - sz / 2, z))
        k.box((sx, 0.02, sz), (x, y, z), color, rough=0.8, bevel=0.0)


def map_paper(k):
    """A hand-drawn paper map of the maze (held up in the fist, face toward +y)."""
    k.box((1.5, 0.04, 1.15), (0, 0, 0.58), "#f3e3bf", rough=0.85, bevel=0.0)
    _maze_lines(k, 1.4, 1.05, 0.03, 0.58)


def map_stack(k):
    """A tall wobbly stack of paper maps (stack several to reach a ceiling)."""
    r = random.Random(9)
    z = 0.0
    while z < 9.6:
        t = r.uniform(0.25, 0.6)
        k.box((2.4, 1.8, t), (r.uniform(-0.15, 0.15), r.uniform(-0.12, 0.12), z + t / 2),
              r.choice(("#f3e3bf", "#efe0bb", "#f8ecd0", "#e9d6aa")), rot=(0, 0, r.uniform(-6, 6)), rough=0.9, bevel=0.0)
        z += t
    k.box((2.0, 0.02, 1.4), (0.1, 0.92, 9.0), "#f3e3bf", rot=(70, 0, 8), rough=0.9, bevel=0.0)


def map_pile(k):
    """Maps spread on a desk, the same corner circled in red on every one (top at z ~0.3)."""
    r = random.Random(4)
    for i in range(6):
        x, y = r.uniform(-1.1, 1.1), r.uniform(-0.6, 0.6)
        k.box((1.5, 1.15, 0.04), (x, y, 0.05 + i * 0.045), "#f3e3bf", rot=(0, 0, r.uniform(-20, 20)), rough=0.9, bevel=0.0)
        k.torus(0.18, 0.025, (x + 0.45, y - 0.3, 0.09 + i * 0.045), "#dc2626", rough=0.6)


def pizza_box_open(k):
    """An open pizza box, lid up, completely empty except crumbs."""
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.2, 2.2, 0.04), (0, 0, 0.31), "#c08a5a", rough=0.85, bevel=0.0)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    for (x, y) in ((0.3, 0.2), (-0.5, -0.1), (0.1, -0.6)):
        k.box((0.12, 0.12, 0.06), (x, y, 0.35), "#b45309", rough=0.9, bevel=0.0)


def finish_ribbon(k):
    """Two posts with a finish banner on top and a ribbon across (race finish line)."""
    for x in (-4.0, 4.0):
        k.box((0.35, 0.35, 4.6), (x, 0, 2.3), "#f8fafc", rough=0.5, bevel=0.05)
    k.box((8.4, 0.2, 1.0), (0, 0, 4.3), "#16a34a", rough=0.6, bevel=0.05)
    k.box((8.0, 0.06, 0.14), (0, 0, 2.7), "#ef4444", rough=0.6, bevel=0.0)
    for x in range(-3, 4):
        k.box((0.45, 0.22, 0.45), (x * 1.1, 0.02, 4.3), "#111827" if x % 2 else "#ffffff", rough=0.6, bevel=0.0)


def rose(k):
    """Red rose stem (held in the fist)."""
    k.cyl(0.06, 1.4, (0, 0, 0.7), "#16a34a", rough=0.6)
    k.box((0.36, 0.14, 0.05), (0.18, 0, 0.8), "#22c55e", rot=(0, -25, 0), bevel=0.01)
    k.cyl(0.28, 0.42, (0, 0, 1.52), "#e11d48", r2=0.34, rough=0.4)
    k.cyl(0.18, 0.30, (0, 0, 1.65), "#be123c", r2=0.22, rough=0.4)


def sunglasses(k):
    """Cool glossy shades (held in the hand or showcased)."""
    for sx in (-0.28, 0.28):
        k.box((0.44, 0.08, 0.30), (sx, 0.18, 0.2), "#0f172a", rough=0.2, bevel=0.03)
        k.box((0.34, 0.09, 0.22), (sx, 0.19, 0.2), "#38bdf8", rough=0.1, emit=0.35, bevel=0.02)
        k.box((0.06, 0.44, 0.06), (sx * 1.65, -0.04, 0.28), "#0f172a", rough=0.2, bevel=0.01)
    k.box((0.20, 0.08, 0.08), (0, 0.18, 0.26), "#0f172a", rough=0.2, bevel=0.01)


def shoebox(k):
    """Cardboard shoebox house on the lawn: tan box, overhanging lid, tiny door & glowing window."""
    k.box((5.6, 4.0, 2.7), (0, 0, 1.35), "#d4a373", rough=0.85, bevel=0.08)
    k.box((5.9, 4.3, 0.65), (0, 0, 3.02), "#b07d4f", rough=0.85, bevel=0.08)
    k.box((1.2, 0.14, 1.9), (-1.1, 2.02, 0.95), "#78350f", rough=0.7, bevel=0.04)     # door
    k.sphere(0.08, (-0.7, 2.11, 0.95), "#facc15", rough=0.3)                           # knob
    k.box((1.2, 0.12, 1.0), (1.3, 2.01, 1.55), "#fef08a", emit=1.6, bevel=0.03)        # lit window
    k.box((1.8, 0.08, 0.9), (0, 2.16, 3.02), "#f8fafc", rough=0.6, bevel=0.02)         # box label


def matchbox(k):
    """Tiny red & yellow matchbox house with mini tray + painted door."""
    k.box((1.55, 1.0, 0.62), (0, 0, 0.31), "#ef4444", rough=0.6, bevel=0.04)
    k.box((1.35, 1.08, 0.50), (0.06, 0, 0.28), "#f8fafc", rough=0.7, bevel=0.03)
    k.box((0.95, 0.10, 0.36), (0, 0.51, 0.36), "#facc15", rough=0.5, bevel=0.02)
    k.box((0.36, 0.12, 0.44), (-0.35, 0.53, 0.22), "#1e293b", bevel=0.01)


def castle(k):
    """Royal stone castle with blue spires, gold flags, battlements & oak gate."""
    st, st2, roof, gold, oak = "#cbd5e1", "#94a3b8", "#2563eb", "#facc15", "#78350f"
    k.box((8.6, 5.4, 5.6), (0, 0, 2.8), st, rough=0.8, bevel=0.12)                     # main keep
    k.box((4.4, 3.8, 3.2), (0, -0.3, 7.2), st2, rough=0.8, bevel=0.1)                  # upper keep
    k.cyl(1.4, 2.8, (0, -0.3, 10.1), roof, r2=0.05, sides=16, rough=0.45)              # center spire
    k.box((0.12, 0.12, 1.2), (0, -0.3, 11.7), gold, rough=0.3)                         # center flagpole
    for sx in (-4.4, 4.4):                                                             # twin front towers
        k.cyl(1.5, 6.8, (sx, 1.8, 3.4), st2, sides=16, rough=0.8)
        k.cyl(1.85, 2.8, (sx, 1.8, 8.1), roof, r2=0.05, sides=16, rough=0.45)
        k.box((0.8, 0.1, 0.55), (sx + 0.4, 1.8, 9.7), gold, rough=0.4, bevel=0.02)
    for x in range(-3, 4, 2):                                                          # battlements
        k.box((0.85, 0.6, 0.7), (x * 1.0, 2.4, 5.9), st2, rough=0.8, bevel=0.04)
    k.box((2.4, 0.28, 3.4), (0, 2.7, 1.7), oak, rough=0.75, bevel=0.08)                # castle gate
    for x in (-2.0, 2.0):
        k.box((0.9, 0.16, 1.3), (x, 2.72, 4.0), "#fef08a", emit=1.8, bevel=0.04)       # lit windows


def heart_icon(k):
    """Chunky glossy blocky 3D heart icon."""
    c = "#fb7185"
    k.box((0.36, 0.30, 0.36), (-0.22, 0, 0.55), c, emit=0.5, bevel=0.05)
    k.box((0.36, 0.30, 0.36), (0.22, 0, 0.55), c, emit=0.5, bevel=0.05)
    k.box((0.82, 0.30, 0.34), (0, 0, 0.34), c, emit=0.5, bevel=0.05)
    k.box((0.50, 0.30, 0.24), (0, 0, 0.16), c, emit=0.5, bevel=0.04)
    k.box((0.24, 0.30, 0.20), (0, 0, 0.04), c, emit=0.5, bevel=0.04)


def bang_icon(k):
    """Bold glowing yellow exclamation mark (!) reaction icon."""
    c = "#facc15"
    k.box((0.34, 0.30, 0.72), (0, 0, 0.76), c, emit=0.7, bevel=0.05)
    k.sphere(0.18, (0, 0, 0.18), c, emit=0.7)


def question_icon(k):
    """Sky-blue glowing question mark (?) reaction icon."""
    c = "#38bdf8"
    k.box((0.62, 0.28, 0.22), (0, 0, 0.96), c, emit=0.65, bevel=0.04)
    k.box((0.22, 0.28, 0.36), (0.20, 0, 0.78), c, emit=0.65, bevel=0.04)
    k.box((0.40, 0.28, 0.22), (0.10, 0, 0.56), c, emit=0.65, bevel=0.04)
    k.box((0.22, 0.28, 0.24), (0, 0, 0.42), c, emit=0.65, bevel=0.04)
    k.sphere(0.15, (0, 0, 0.14), c, emit=0.65)


def sweat_icon(k):
    """Anime cyan sweat drop reaction icon."""
    c = "#38bdf8"
    k.sphere(0.28, (0, 0, 0.28), c, emit=0.45)
    k.cyl(0.24, 0.52, (0, 0, 0.62), c, r2=0.03, sides=14, emit=0.45)
    k.sphere(0.08, (-0.08, 0.22, 0.34), "#ffffff", emit=1.2)


def dollar_icon(k):
    """Bright emerald dollar ($) reaction icon."""
    c = "#22c55e"
    k.box((0.18, 0.28, 1.05), (0, 0, 0.55), c, emit=0.65, bevel=0.03)
    for z in (0.90, 0.55, 0.20):
        k.box((0.58, 0.28, 0.18), (0, 0, z), c, emit=0.65, bevel=0.03)
    k.box((0.18, 0.28, 0.35), (-0.20, 0, 0.72), c, emit=0.65, bevel=0.03)
    k.box((0.18, 0.28, 0.35), (0.20, 0, 0.38), c, emit=0.65, bevel=0.03)


def lightning_icon(k):
    """Electric yellow lightning bolt reaction icon."""
    c = "#fde047"
    k.box((0.36, 0.26, 0.60), (0.08, 0, 0.88), c, rot=(0, -20, 0), emit=0.9, bevel=0.03)
    k.box((0.48, 0.26, 0.22), (0.0, 0, 0.58), c, emit=0.9, bevel=0.03)
    k.box((0.32, 0.26, 0.58), (-0.08, 0, 0.30), c, rot=(0, -20, 0), emit=0.9, bevel=0.03)


def power_bank(k):
    """Chunky dark-slate power bank with glowing green charge bars."""
    k.box((0.78, 0.34, 1.18), (0, 0, 0.60), "#1f2937", rough=0.35, bevel=0.08)
    k.box((0.82, 0.36, 0.14), (0, 0, 1.12), "#38bdf8", emit=0.35, bevel=0.02)
    for i in range(4):
        k.box((0.48, 0.04, 0.12), (0, 0.18, 0.30 + i * 0.18), "#22c55e", emit=1.1, bevel=0.01)
    k.box((0.24, 0.12, 0.08), (0, 0, 1.24), "#9ca3af", rough=0.25, bevel=0.01)


def gold_bank(k):
    """Massive golden power bank brick with glowing yellow-green charge gauge."""
    k.box((1.05, 0.48, 1.45), (0, 0, 0.72), "#eab308", rough=0.22, bevel=0.10)
    k.box((0.86, 0.05, 0.92), (0, 0.24, 0.68), "#111827", bevel=0.03)
    for i in range(4):
        k.box((0.62, 0.04, 0.14), (0, 0.27, 0.38 + i * 0.20), "#fde047", emit=1.3, bevel=0.01)
    k.box((0.32, 0.18, 0.12), (0, 0, 1.50), "#e5e7eb", rough=0.2, bevel=0.01)


def phone(k):
    """Chunky Roblox smartphone with glowing cyan/red lock screen."""
    k.box((0.55, 0.12, 0.95), (0, 0, 0.475), "#111827", rough=0.28, bevel=0.03)
    k.box((0.45, 0.03, 0.78), (0, 0.06, 0.48), "#38bdf8", emit=0.85, bevel=0.01)
    k.box((0.18, 0.04, 0.18), (0.14, -0.06, 0.78), "#1f2937", bevel=0.02)


def cable(k):
    """Black siphon charging cable with glowing cyan plug tips."""
    k.cyl(0.06, 1.35, (0, 0, 0.68), "#111827", rot=(90, 0, 0), sides=14)
    k.box((0.18, 0.22, 0.18), (0, 0.72, 0.68), "#38bdf8", emit=0.5, bevel=0.02)
    k.box((0.14, 0.22, 0.14), (0, -0.72, 0.68), "#9ca3af", bevel=0.02)


def outlet(k):
    """Roblox charging post / wall outlet station."""
    k.box((1.50, 0.75, 2.50), (0, 0, 1.25), "#f1f5f9", rough=0.35, bevel=0.08)
    k.box((1.12, 0.10, 1.50), (0, 0.36, 1.35), "#e2e8f0", bevel=0.04)
    for sx in (-0.28, 0.28):
        k.box((0.32, 0.06, 0.42), (sx, 0.40, 1.55), "#1e293b", bevel=0.02)
    k.box((0.70, 0.06, 0.16), (0, 0.40, 0.90), "#ef4444", emit=1.2, bevel=0.02)


def phone_dead(k):
    """Smartphone with cracked dark screen and glowing red empty-battery alert."""
    k.box((0.55, 0.12, 0.95), (0, 0, 0.475), "#111827", rough=0.28, bevel=0.03)
    k.box((0.46, 0.03, 0.80), (0, 0.06, 0.48), "#090d16", rough=0.15, bevel=0.01)
    # empty battery outline + red low sliver
    k.box((0.22, 0.02, 0.38), (0, 0.075, 0.48), "#334155", bevel=0.005)
    k.box((0.16, 0.025, 0.07), (0, 0.082, 0.34), "#ef4444", emit=2.2, bevel=0.005)
    k.box((0.08, 0.02, 0.04), (0, 0.075, 0.69), "#ef4444", emit=1.6, bevel=0.005)
    # subtle screen crack diagonal
    k.box((0.02, 0.02, 0.45), (0.04, 0.08, 0.50), "#94a3b8", rot=(0, 32, 0), emit=0.25, bevel=0.0)


def party_popper(k):
    """Striped New Year party popper cone held in hand."""
    k.cyl(0.06, 0.95, (0, 0, 0.48), "#facc15", r2=0.24, sides=18, rough=0.35, bevel=0.02)
    k.cyl(0.18, 0.14, (0, 0, 0.72), "#ec4899", r2=0.21, sides=18, bevel=0.01)
    k.cyl(0.11, 0.12, (0, 0, 0.36), "#38bdf8", r2=0.14, sides=18, bevel=0.01)
    k.sphere(0.10, (0, 0, 1.00), "#f43f5e", emit=1.1)


def countdown_board(k):
    """Freestanding New Year's Eve town countdown tower with glowing 11:59 red/gold header."""
    for sx in (-2.7, 2.7):
        k.box((0.55, 0.55, 7.8), (sx, 0, 3.9), "#1e293b", rough=0.4, bevel=0.06)
        k.box((0.85, 0.85, 0.45), (sx, 0, 0.22), "#475569", bevel=0.06)
    k.box((6.4, 0.72, 3.2), (0, 0, 6.6), "#0f172a", rough=0.35, bevel=0.12)      # main display housing
    k.box((6.7, 0.54, 3.5), (0, -0.04, 6.6), "#facc15", emit=1.2, bevel=0.12)   # gold neon bezel
    k.box((5.7, 0.08, 2.5), (0, 0.38, 6.6), "#020617", bevel=0.04)              # dark screen face
    # glowing 11:59 LED blocks on +y face (seen from +y camera, screen-left is +x, screen-right is -x)
    col_on = "#ef4444"
    for cx in (1.9, 1.2):                                                         # "1 1"
        k.box((0.20, 0.08, 1.45), (cx, 0.42, 6.55), col_on, emit=2.6, bevel=0.02)
    for cz in (6.85, 6.25):                                                       # ":"
        k.box((0.18, 0.08, 0.20), (0.45, 0.42, cz), "#fde047", emit=2.8, bevel=0.02)
    # "5"
    k.box((0.82, 0.08, 0.20), (-0.45, 0.42, 7.18), col_on, emit=2.6, bevel=0.02)
    k.box((0.20, 0.08, 0.60), (-0.14, 0.42, 6.88), col_on, emit=2.6, bevel=0.02)
    k.box((0.82, 0.08, 0.20), (-0.45, 0.42, 6.55), col_on, emit=2.6, bevel=0.02)
    k.box((0.20, 0.08, 0.62), (-0.76, 0.42, 6.24), col_on, emit=2.6, bevel=0.02)
    k.box((0.82, 0.08, 0.20), (-0.45, 0.42, 5.93), col_on, emit=2.6, bevel=0.02)
    # "9"
    k.box((0.82, 0.08, 0.20), (-1.75, 0.42, 7.18), col_on, emit=2.6, bevel=0.02)
    k.box((0.20, 0.08, 0.62), (-1.44, 0.42, 6.87), col_on, emit=2.6, bevel=0.02)
    k.box((0.20, 0.08, 1.45), (-2.06, 0.42, 6.55), col_on, emit=2.6, bevel=0.02)
    k.box((0.82, 0.08, 0.20), (-1.75, 0.42, 6.55), col_on, emit=2.6, bevel=0.02)
    k.box((0.82, 0.08, 0.20), (-1.75, 0.42, 5.93), col_on, emit=2.6, bevel=0.02)


def ny_arch(k):
    """Festive New Year's Eve town arch with glowing gold/cyan string bulbs."""
    for sx in (-4.4, 4.4):
        k.box((0.75, 0.75, 7.6), (sx, 0, 3.8), "#1e293b", rough=0.4, bevel=0.08)
        k.box((1.0, 1.0, 0.5), (sx, 0, 0.25), "#facc15", emit=0.5, bevel=0.06)
    k.box((9.8, 0.85, 1.5), (0, 0, 8.1), "#0f172a", rough=0.35, bevel=0.14)
    k.box((10.1, 0.62, 1.75), (0, -0.04, 8.1), "#38bdf8", emit=1.15, bevel=0.14)
    bulb_cols = ("#facc15", "#ec4899", "#38bdf8", "#4ade80")
    for i in range(9):
        bx = -4.0 + i * 1.0
        k.sphere(0.18, (bx, 0.48, 8.1 + 0.12 * math.sin(i * 1.2)), bulb_cols[i % len(bulb_cols)], emit=2.6)


def lantern_post(k):
    """Warm glowing town street lantern illuminating evening/night character reveals."""
    k.cyl(0.38, 0.45, (0, 0, 0.225), "#1f2937", sides=16, bevel=0.04)
    k.cyl(0.16, 6.2, (0, 0, 3.35), "#334155", sides=16, bevel=0.02)
    k.box((0.95, 0.95, 0.18), (0, 0, 6.52), "#1f2937", bevel=0.04)
    k.box((0.72, 0.72, 0.92), (0, 0, 7.05), "#fef08a", emit=2.6, bevel=0.04)
    k.box((1.05, 1.05, 0.22), (0, 0, 7.58), "#1f2937", bevel=0.05)


def paint_easel(k):
    """Wooden artist easel with bright canvas and a 3D painted bird popping forward."""
    wood, canvas = "#92400e", "#fefce8"
    for sx, rot_y in ((-0.85, -10), (0.85, 10)):
        k.box((0.18, 0.18, 5.1), (sx, 0.2, 2.5), wood, rot=(-8, rot_y, 0), rough=0.7, bevel=0.03)
    k.box((0.18, 0.18, 5.0), (0, -0.75, 2.4), wood, rot=(18, 0, 0), rough=0.7, bevel=0.03)
    k.box((2.3, 0.35, 0.22), (0, 0.35, 2.15), wood, rough=0.7, bevel=0.03)
    k.box((2.4, 0.16, 2.8), (0, 0.26, 3.6), "#d97706", rot=(-8, 0, 0), rough=0.6, bevel=0.05)
    k.box((2.15, 0.18, 2.5), (0, 0.29, 3.6), canvas, rot=(-8, 0, 0), rough=0.85, bevel=0.02)
    k.box((1.3, 0.08, 0.7), (0, 0.39, 3.0), "#22c55e", rot=(-8, 0, 0), rough=0.6)
    k.sphere(0.38, (0, 0.45, 3.85), "#38bdf8", rough=0.3, emit=0.25)
    k.box((0.55, 0.10, 0.28), (-0.42, 0.44, 3.92), "#facc15", rot=(-8, 18, 0), rough=0.35, emit=0.2)
    k.box((0.55, 0.10, 0.28), (0.42, 0.44, 3.92), "#f43f5e", rot=(-8, -18, 0), rough=0.35, emit=0.2)


def paintbrush(k):
    """Wooden artist brush with metal ferrule and blue paint-dipped tip."""
    k.cyl(0.06, 1.25, (0, 0, 0.65), "#b45309", rough=0.6)
    k.cyl(0.08, 0.22, (0, 0, 1.38), "#cbd5e1", rough=0.25)
    k.cyl(0.11, 0.34, (0, 0, 1.65), "#38bdf8", r2=0.02, rough=0.4, emit=0.2)


def memory_jar(k):
    """Teal swirling memory mason jar with cork stopper and glowing mist orb."""
    k.cyl(0.48, 1.18, (0, 0, 0.59), "#bae6fd", rough=0.15, sides=16)
    k.sphere(0.33, (0, 0, 0.58), "#38bdf8", emit=0.75)
    k.cyl(0.42, 0.18, (0, 0, 1.22), "#facc15", rough=0.3, sides=16)
    k.cyl(0.30, 0.24, (0, 0, 1.40), "#b45309", rough=0.85, sides=12)


def empty_jar(k):
    """Clear depleted jar with open lid rim."""
    k.cyl(0.48, 1.18, (0, 0, 0.59), "#e2e8f0", rough=0.2, sides=16)
    k.cyl(0.42, 0.14, (0, 0, 1.22), "#94a3b8", rough=0.35, sides=16)


def glow_jar(k):
    """Radiant golden memory jar containing Dad's prized glowing golden memory core."""
    k.cyl(0.48, 1.20, (0, 0, 0.60), "#fef9c3", rough=0.12, sides=16, emit=0.3)
    k.sphere(0.36, (0, 0, 0.62), "#facc15", emit=2.4)
    k.sphere(0.18, (0, 0.22, 0.72), "#ffffff", emit=2.8)
    k.cyl(0.44, 0.20, (0, 0, 1.28), "#f59e0b", rough=0.25, sides=16)
    k.cyl(0.30, 0.22, (0, 0, 1.46), "#b45309", rough=0.75, sides=12)


def bank_counter(k):
    """Walnut wood bank teller counter with marble top and brass teller bars."""
    k.box((7.2, 1.9, 3.0), (0, 0, 1.5), "#5c3a21", rough=0.7, bevel=0.06)
    k.box((7.5, 2.15, 0.24), (0, 0, 3.05), "#f1f5f9", rough=0.25, bevel=0.04)
    for x in range(-3, 4):
        k.cyl(0.06, 1.05, (x * 1.0, 0.75, 3.65), "#facc15", rough=0.25, sides=10)
    k.box((6.6, 0.12, 0.14), (0, 0.75, 4.12), "#facc15", rough=0.25, bevel=0.02)
    k.box((2.2, 0.14, 0.8), (0, 0.96, 1.6), "#facc15", rough=0.3, bevel=0.03)


def vomit_puddle(k):
    """Chunky cartoon green splat puddle with glossy slime bubbles."""
    k.cyl(1.55, 0.10, (0, 0, 0.05), "#84cc16", rough=0.2, sides=18)
    k.cyl(0.85, 0.11, (0.95, 0.55, 0.055), "#a3e635", rough=0.2, sides=14)
    k.cyl(0.65, 0.11, (-0.95, -0.45, 0.055), "#65a30d", rough=0.2, sides=14)
    k.sphere(0.22, (0.35, 0.25, 0.14), "#bef264", rough=0.15)
    k.sphere(0.15, (-0.4, 0.55, 0.12), "#bef264", rough=0.15)


def heavy_boots(k):
    """Pair of chunky iron floor boots with silver rivets and heavy sole plates."""
    steel, rim = "#334155", "#94a3b8"
    for sx in (-0.58, 0.58):
        k.box((0.92, 1.45, 0.42), (sx, 0.15, 0.21), "#1e293b", rough=0.5, bevel=0.05)
        k.box((0.86, 0.92, 0.72), (sx, -0.05, 0.76), steel, rough=0.45, bevel=0.05)
        k.box((0.94, 0.98, 0.18), (sx, -0.05, 1.04), rim, rough=0.3, bevel=0.03)


def cake(k):
    """Two-tier celebration cake with cream frosting, cherries, and lit candles."""
    k.cyl(1.0, 0.65, (0, 0, 0.33), "#78350f", rough=0.65, sides=18)
    k.cyl(1.04, 0.16, (0, 0, 0.64), "#fef2f2", rough=0.4, sides=18)
    k.cyl(0.68, 0.52, (0, 0, 0.92), "#f43f5e", rough=0.5, sides=18)
    for cx, cy in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)):
        k.sphere(0.12, (cx, cy, 1.22), "#dc2626", rough=0.25)
    k.cyl(0.06, 0.38, (0, 0, 1.32), "#facc15", rough=0.4)
    k.sphere(0.10, (0, 0, 1.54), "#fb923c", emit=2.2)


def umbrella_prop(k):
    """Classic J-handle umbrella with bright cobalt and yellow canopy segments."""
    k.cyl(0.06, 2.35, (0, 0, 1.18), "#1e293b", rough=0.3)
    k.cyl(0.95, 0.55, (0, 0, 2.38), "#2563eb", r2=0.14, sides=12, rough=0.45)
    k.cyl(0.98, 0.18, (0, 0, 2.15), "#facc15", r2=0.88, sides=12, rough=0.45)
    k.cyl(0.08, 0.25, (0, 0, 2.72), "#cbd5e1", r2=0.02, rough=0.25)


def bandage_box(k):
    """Crisp white first-aid kit with glowing red medical cross emblem."""
    k.box((1.15, 0.78, 0.62), (0, 0, 0.31), "#f8fafc", rough=0.35, bevel=0.04)
    k.box((0.46, 0.16, 0.12), (0, 0, 0.66), "#475569", rough=0.4, bevel=0.02)
    k.box((0.48, 0.08, 0.16), (0, 0.41, 0.31), "#ef4444", rough=0.35)
    k.box((0.16, 0.08, 0.44), (0, 0.41, 0.31), "#ef4444", rough=0.35)


def delivery_box(k):
    """Giant taped brown cardboard crate big enough to hide inside."""
    k.box((3.6, 3.6, 3.8), (0, 0, 1.9), "#c89b6e", rough=0.85, bevel=0.08)
    k.box((3.68, 0.42, 3.84), (0, 0, 1.92), "#e7d3b5", rough=0.5, bevel=0.02)
    k.box((0.42, 3.68, 3.84), (0, 0, 1.92), "#e7d3b5", rough=0.5, bevel=0.02)
    k.box((1.05, 0.08, 0.75), (0.85, 1.82, 2.65), "#ffffff", rough=0.55)
    k.box((0.85, 0.10, 0.14), (0.85, 1.84, 2.75), "#ef4444", rough=0.5)


def dad_photo(k):
    """Framed portrait photo of Dad with brass frame and sky backdrop."""
    k.box((0.96, 0.14, 1.20), (0, 0, 0.60), "#92400e", rough=0.45, bevel=0.03)
    k.box((0.76, 0.16, 0.98), (0, 0, 0.60), "#bae6fd", rough=0.6)
    k.box((0.36, 0.18, 0.40), (0, 0, 0.42), "#1e3a8a", rough=0.7)
    k.sphere(0.18, (0, 0.02, 0.74), "#fcd34d", rough=0.5)


def lollipop(k):
    """Rainbow candy swirl lollipop on a clean white stick."""
    k.cyl(0.05, 1.15, (0, 0, 0.58), "#f8fafc", rough=0.35)
    k.cyl(0.42, 0.18, (0, 0, 1.38), "#f43f5e", rot=(90, 0, 0), sides=16, rough=0.2)
    k.cyl(0.28, 0.20, (0, 0, 1.38), "#facc15", rot=(90, 0, 0), sides=16, rough=0.2)
    k.cyl(0.14, 0.22, (0, 0, 1.38), "#ffffff", rot=(90, 0, 0), sides=16, rough=0.2)


def walking_cane(k):
    """Wooden crook walking cane with brass tip."""
    k.cyl(0.07, 2.45, (0, 0, 1.25), "#78350f", rough=0.45)
    k.cyl(0.08, 0.16, (0, 0, 0.08), "#facc15", rough=0.25)
    k.box((0.14, 0.45, 0.14), (0, 0.18, 2.52), "#78350f", rough=0.45, bevel=0.04)
    k.cyl(0.07, 0.24, (0, 0.36, 2.38), "#78350f", rough=0.45)


def baby_crib(k):
    """Warm pine wooden baby crib with cozy blanket and pastel star mobile."""
    wood = "#e7c391"
    k.box((4.4, 2.8, 0.35), (0, 0, 0.75), wood, rough=0.65, bevel=0.04)
    k.box((4.1, 2.5, 0.45), (0, 0, 1.15), "#bae6fd", rough=0.85, bevel=0.06)
    for sx in (-2.1, 2.1):
        for sy in (-1.3, 1.3):
            k.box((0.20, 0.20, 2.35), (sx, sy, 1.18), wood, rough=0.65, bevel=0.03)
    for x in range(-4, 5):
        k.box((0.10, 0.10, 1.4), (x * 0.46, 1.3, 1.6), wood, rough=0.65)
        k.box((0.10, 0.10, 1.4), (x * 0.46, -1.3, 1.6), wood, rough=0.65)
    k.box((4.4, 0.16, 0.20), (0, 1.3, 2.35), wood, rough=0.65, bevel=0.03)
    k.box((4.4, 0.16, 0.20), (0, -1.3, 2.35), wood, rough=0.65, bevel=0.03)
    k.cyl(0.06, 1.2, (0, 1.25, 2.85), "#ffffff", rough=0.4)
    k.sphere(0.24, (0, 0.65, 3.1), "#facc15", emit=0.9)


def heart_monitor(k):
    """Hospital bedside vital monitor on a wheeled stand with glowing green ECG screen."""
    k.box((1.5, 1.2, 0.20), (0, 0, 0.10), "#cbd5e1", rough=0.35, bevel=0.04)
    k.cyl(0.12, 3.1, (0, 0, 1.65), "#94a3b8", rough=0.3)
    k.box((1.65, 0.85, 1.25), (0, 0, 3.6), "#f8fafc", rough=0.35, bevel=0.05)
    k.box((1.35, 0.10, 0.95), (0, 0.42, 3.62), "#0f172a", rough=0.2)
    k.box((1.10, 0.12, 0.08), (0, 0.44, 3.62), "#22c55e", emit=1.8)
    k.box((0.20, 0.12, 0.42), (-0.1, 0.44, 3.76), "#22c55e", emit=1.8)
    k.sphere(0.12, (0.45, 0.46, 3.62), "#4ade80", emit=2.2)


def gold_coin(k):
    """Shiny embossed gold dollar coin."""
    k.cyl(0.45, 0.14, (0, 0, 0.48), "#facc15", rot=(90, 0, 0), sides=18, rough=0.18, emit=0.35)
    k.cyl(0.32, 0.16, (0, 0, 0.48), "#eab308", rot=(90, 0, 0), sides=18, rough=0.22, emit=0.2)
    k.box((0.12, 0.18, 0.42), (0, 0, 0.48), "#fef08a", rough=0.15, emit=0.5)


def sponge_bucket(k):
    """Yellow wash pail with soapy white suds bubbles and bright pink sponge."""
    k.cyl(0.75, 1.35, (0, 0, 0.68), "#facc15", r2=0.92, sides=16, rough=0.45)
    k.cyl(0.84, 0.15, (0, 0, 1.25), "#e0f2fe", sides=16, rough=0.2)
    for ox, oy, oz, r in ((-0.3, 0.2, 1.38, 0.28), (0.35, -0.1, 1.42, 0.24), (0.0, -0.35, 1.36, 0.26)):
        k.sphere(r, (ox, oy, oz), "#ffffff", rough=0.2)
    k.box((0.72, 0.48, 0.28), (0.45, 0.52, 1.42), "#fb7185", rot=(15, 0, -25), rough=0.85, bevel=0.05)


def duffel_bag(k):
    """Crimson and charcoal travel duffel bag with silver handles."""
    k.box((1.7, 0.9, 0.95), (0, 0, 0.48), "#dc2626", rough=0.65, bevel=0.10)
    k.box((1.74, 0.94, 0.22), (0, 0, 0.15), "#1e293b", rough=0.75, bevel=0.04)
    k.box((0.65, 0.25, 0.22), (0, 0, 1.02), "#1e293b", rough=0.7, bevel=0.03)
    k.box((1.10, 0.96, 0.08), (0, 0, 0.68), "#cbd5e1", rough=0.25)


def sedan_car(k):
    """Chunky glossy red Roblox-style sedan car for the driveway."""
    body, cab, dark, glass = "#ef4444", "#dc2626", "#0f172a", "#38bdf8"
    k.box((6.2, 12.2, 1.85), (0, 0, 1.45), body, rough=0.25, bevel=0.14)
    k.box((5.2, 5.8, 1.65), (0, -0.5, 3.15), cab, rough=0.25, bevel=0.12)
    k.box((4.8, 5.9, 1.15), (0, -0.5, 3.15), glass, rough=0.12, bevel=0.06)
    for x in (-3.0, 3.0):
        for y in (-3.8, 3.8):
            k.cyl(1.15, 0.75, (x, y, 1.15), dark, rot=(0, 90, 0), sides=16, rough=0.8)
            k.cyl(0.62, 0.80, (x, y, 1.15), "#cbd5e1", rot=(0, 90, 0), sides=12, rough=0.25)
    for sx in (-2.0, 2.0):
        k.box((1.1, 0.15, 0.55), (sx, 6.12, 1.75), "#fef08a", emit=1.5, bevel=0.02)


def moving_truck(k):
    """Box moving truck with white cargo box, bright orange cab, and 4 tires."""
    k.box((5.4, 9.2, 5.0), (0, -1.8, 3.35), "#f8fafc", rough=0.5, bevel=0.12)
    k.box((5.5, 9.3, 0.55), (0, -1.8, 5.55), "#f97316", rough=0.4)
    k.box((5.2, 3.6, 3.8), (0, 4.4, 2.75), "#f97316", rough=0.35, bevel=0.14)
    k.box((4.8, 0.2, 1.6), (0, 6.18, 3.55), "#38bdf8", rough=0.12, bevel=0.04)
    for x in (-2.6, 2.6):
        for y in (-4.2, 4.4):
            k.cyl(1.25, 0.85, (x, y, 1.25), "#0f172a", rot=(0, 90, 0), sides=16, rough=0.8)
            k.cyl(0.65, 0.90, (x, y, 1.25), "#cbd5e1", rot=(0, 90, 0), sides=12, rough=0.25)
    for sx in (-1.8, 1.8):
        k.box((0.9, 0.15, 0.5), (sx, 6.22, 1.7), "#fef08a", emit=1.6)


def car_keys(k):
    """Gold split keyring with two shiny silver keys."""
    k.torus(0.24, 0.05, (0, -0.15, 0.16), "#facc15", rough=0.2)
    for ang, ox in ((-18, -0.12), (22, 0.14)):
        k.box((0.18, 0.62, 0.07), (ox, 0.20, 0.16), "#e2e8f0", rot=(0, 0, ang), rough=0.2, bevel=0.01)


def anger_creature(k):
    """Spiky crimson anger spirit blob with glowing yellow furious eyes."""
    k.sphere(0.58, (0, 0, 0.65), "#ef4444", emit=0.55)
    for ox, oy, ang in ((-0.38, 0, 28), (0.38, 0, -28)):
        k.cyl(0.20, 0.65, (ox, oy, 1.22), "#b91c1c", r2=0.02, rot=(0, ang, 0), emit=0.4)
    for sx in (-0.22, 0.22):
        k.sphere(0.13, (sx, 0.50, 0.78), "#fef08a", emit=2.0)
    k.box((0.50, 0.15, 0.16), (0, 0.52, 0.45), "#0f172a", bevel=0.02)


def burnt_noodles(k):
    """Porcelain dinner plate piled with tangled golden-and-charred noodles and bamboo chopsticks."""
    k.cyl(0.68, 0.10, (0, 0, 0.05), "#f8fafc", r2=0.78, sides=24, rough=0.18)
    k.cyl(0.56, 0.04, (0, 0, 0.10), "#e2e8f0", sides=20, rough=0.25)
    for i in range(7):
        ang = i * 0.9
        rx, ry = math.cos(ang) * 0.20, math.sin(ang) * 0.20
        col = "#18181b" if i in (1, 4, 6) else "#eab308" if i % 2 == 0 else "#d97706"
        k.torus(0.24 - 0.015 * (i % 3), 0.065, (rx, ry, 0.16 + 0.04 * (i % 3)), col, seg=14, ring=8, rough=0.55)
    for ox, oy, oz, r in ((0.22, -0.15, 0.28, 0.09), (-0.18, 0.20, 0.30, 0.08), (0.04, 0.02, 0.34, 0.10)):
        k.sphere(r, (ox, oy, oz), "#27272a", rough=0.85)  # charred crispy bits
    k.box((1.35, 0.07, 0.07), (0.12, -0.18, 0.36), "#92400e", rot=(0, 6, 18), rough=0.5, bevel=0.01)
    k.box((1.35, 0.07, 0.07), (0.10, 0.04, 0.38), "#78350f", rot=(0, 4, -8), rough=0.5, bevel=0.01)


def sunday_plate(k):
    """Warm golden breakfast platter (pancakes, butter, berries) glowing like Sunday mornings."""
    k.cyl(0.72, 0.10, (0, 0, 0.05), "#fffbeb", r2=0.82, sides=24, rough=0.18)
    for lvl, rad in enumerate((0.46, 0.44, 0.42)):
        k.cyl(rad, 0.09, (0, 0, 0.14 + lvl * 0.09), "#f59e0b", sides=20, rough=0.45, emit=0.18)
    k.box((0.20, 0.20, 0.08), (0, 0, 0.42), "#fef08a", rough=0.25, emit=0.3, bevel=0.02)
    for sx, sy in ((-0.22, 0.14), (0.20, -0.18), (-0.12, -0.24)):
        k.sphere(0.08, (sx, sy, 0.38), "#ef4444", rough=0.3)


def exam_fail(k):
    """Graded exam paper with typed quiz lines and bold red stamped F mark."""
    k.box((1.02, 0.04, 1.32), (0, 0, 0.66), "#f8fafc", rough=0.65, bevel=0.01)
    for rz in (0.98, 0.80, 0.62, 0.44, 0.26):
        k.box((0.72, 0.05, 0.05), (0, 0.01, rz), "#94a3b8", rough=0.7)
    # Bold red F grade on top right (oriented for +Y camera where +X is screen-left and -X is screen-right)
    k.box((0.06, 0.06, 0.26), (0.28, 0.02, 1.04), "#dc2626", emit=0.4)
    k.box((0.16, 0.06, 0.055), (0.20, 0.02, 1.15), "#dc2626", emit=0.4)
    k.box((0.12, 0.06, 0.05), (0.22, 0.02, 1.04), "#dc2626", emit=0.4)


def flour_pile(k):
    """Tipped open paper flour bag surrounded by dusty white flour mounds & scatter puffs."""
    k.box((1.35, 0.85, 1.10), (-0.45, 0.0, 0.48), "#f5f5f4", rot=(14, -22, 18), rough=0.88, bevel=0.08)
    k.box((1.38, 0.88, 0.22), (-0.45, 0.0, 0.50), "#dc2626", rot=(14, -22, 18), rough=0.7)
    for px, py, pz, r in ((0.45, 0.15, 0.12, 0.55), (0.95, -0.25, 0.08, 0.42), (-0.15, 0.65, 0.09, 0.44),
                          (0.60, 0.62, 0.06, 0.30), (-0.75, -0.45, 0.08, 0.35), (1.18, 0.35, 0.05, 0.24)):
        k.sphere(r, (px, py, pz), "#ffffff", rough=0.95)


def burnt_toast(k):
    """Porcelain breakfast plate holding two blackened smoking slices of burnt toast."""
    k.cyl(0.60, 0.08, (0, 0, 0.04), "#f8fafc", r2=0.68, sides=20, rough=0.2)
    for ox, oy, rz in ((-0.12, -0.05, -14), (0.14, 0.08, 18)):
        k.box((0.55, 0.58, 0.10), (ox, oy, 0.14), "#1f2937", rot=(4, 0, rz), rough=0.9, bevel=0.02)
        k.box((0.40, 0.42, 0.12), (ox, oy, 0.15), "#374151", rot=(4, 0, rz), rough=0.95)


def laundry_basket(k):
    """Woven laundry hamper overflowing with pastel shirts and socks."""
    k.cyl(0.85, 1.15, (0, 0, 0.58), "#e5e7eb", r2=1.02, sides=18, rough=0.7)
    k.torus(0.98, 0.08, (0, 0, 1.15), "#9ca3af", seg=18, ring=8, rough=0.5)
    for ox, oy, oz, c in ((-0.3, 0.15, 1.18, "#60a5fa"), (0.32, -0.1, 1.22, "#f472b6"),
                          (0.0, 0.30, 1.24, "#fde047"), (-0.1, -0.28, 1.16, "#34d399")):
        k.sphere(0.32, (ox, oy, oz), c, rough=0.9)


def helping_hands(k):
    """Pair of luminous sculpted open palms with five fingers, thumbs, sleeves, and golden aura rings."""
    skin, sleeve, aura = "#fde8d7", "#f8fafc", "#fde047"
    for sx in (-0.46, 0.46):
        side = 1 if sx > 0 else -1
        # Soft sleeve cuff + wrist + rounded palm heel
        k.cyl(0.20, 0.24, (sx, -0.34, 0.24), sleeve, rot=(90, 0, 0), sides=16, emit=0.35)
        k.cyl(0.15, 0.16, (sx, -0.16, 0.24), skin, rot=(90, 0, 0), sides=16, emit=0.45)
        k.box((0.40, 0.46, 0.18), (sx, 0.12, 0.24), skin, emit=0.50, bevel=0.07)
        # Four articulated fingers + angled opposable thumb
        for fi, flen in enumerate((0.26, 0.31, 0.29, 0.24)):
            fx = sx + (-0.135 + fi * 0.09)
            k.cyl(0.036, flen, (fx, 0.35 + flen * 0.45, 0.24), skin, rot=(86, 0, (fi - 1.5) * 4), sides=10, emit=0.55)
            k.sphere(0.036, (fx, 0.35 + flen * 0.9, 0.24), skin, emit=0.60)
        k.cyl(0.040, 0.22, (sx - side * 0.22, 0.10, 0.25), skin, rot=(78, 0, -side * 38), sides=10, emit=0.55)
    k.torus(0.75, 0.028, (0.0, 0.10, 0.26), aura, seg=28, ring=8, emit=1.4)


def spicy_noodles(k):
    """Crimson ceramic ramen bowl piled with fiery noodles, chili peppers, and glowing red steam."""
    k.cyl(0.46, 0.52, (0, 0, 0.26), "#991b1b", r2=0.74, sides=22, rough=0.22)
    k.cyl(0.68, 0.06, (0, 0, 0.48), "#ef4444", sides=20, emit=0.45)
    for i in range(6):
        a = i * 1.05
        k.torus(0.20, 0.06, (math.cos(a) * 0.16, math.sin(a) * 0.16, 0.54), "#f59e0b", seg=12, ring=6, rough=0.4)
    for ox, oy, rz in ((0.2, 0.15, 25), (-0.22, -0.1, -35)):
        k.cyl(0.07, 0.34, (ox, oy, 0.62), "#dc2626", rot=(65, 0, rz), emit=0.5)
    k.sphere(0.11, (0.0, 0.0, 0.78), "#fca5a5", emit=0.8)


def pencil(k):
    """Classic yellow hexagonal No. 2 pencil with pink eraser, silver band, and graphite tip."""
    k.cyl(0.09, 1.30, (0, 0, 0.75), "#facc15", sides=6, rough=0.35)
    k.cyl(0.095, 0.16, (0, 0, 0.12), "#cbd5e1", sides=10, rough=0.25)
    k.cyl(0.09, 0.16, (0, 0, -0.02), "#f472b6", sides=10, rough=0.8)
    k.cyl(0.09, 0.26, (0, 0, 1.52), "#fde68a", r2=0.01, sides=8, rough=0.6)
    k.cyl(0.025, 0.08, (0, 0, 1.66), "#111827", r2=0.005, sides=6)


def potted_plant(k):
    """Terracotta planter with lush layered green botanical leaves."""
    k.cyl(0.50, 0.90, (0, 0, 0.45), "#c26a4a", r2=0.68, sides=16, rough=0.7)
    k.cyl(0.62, 0.10, (0, 0, 0.88), "#451a03", sides=16, rough=0.95)
    for i in range(7):
        a = 2 * math.pi * i / 7
        k.box((0.28, 0.75, 0.06), (math.cos(a) * 0.35, math.sin(a) * 0.35, 1.35 + 0.18 * (i % 2)),
              "#22c55e" if i % 2 == 0 else "#15803d", rot=(-28, 0, math.degrees(a) - 90), rough=0.55, bevel=0.02)


def old_photo(k):
    """Vintage scalloped-border polaroid with gilt corner clasps, twilight sky, clouds, girl portrait, and plane."""
    k.box((1.02, 0.04, 1.24), (0, 0, 0.62), "#fef3c7", rough=0.72, bevel=0.02)
    k.box((0.84, 0.05, 0.84), (0, 0.01, 0.72), "#b45309", rough=0.55)
    k.box((0.80, 0.055, 0.42), (0, 0.015, 0.92), "#f59e0b", rough=0.5)
    # Corner photo-album brass tabs
    for cx, cz in ((-0.42, 1.12), (0.42, 1.12), (-0.42, 0.32), (0.42, 0.32)):
        k.box((0.12, 0.065, 0.12), (cx, 0.015, cz), "#d97706", rot=(0, 45, 0), rough=0.3)
    # Smiling teen portrait + tiny biplane silhouette overhead
    k.box((0.28, 0.07, 0.38), (0, 0.02, 0.52), "#7c3aed", rough=0.6, bevel=0.02)
    k.sphere(0.13, (0, 0.025, 0.80), "#fde68a", rough=0.5)
    k.cyl(0.135, 0.08, (0, 0.022, 0.87), "#9333ea", sides=14)
    k.box((0.24, 0.065, 0.05), (0.20, 0.02, 1.00), "#f8fafc", rot=(0, 12, 0), emit=0.25)


def model_plane(k):
    """Sleek silver-and-crimson twin-wing vintage toy airplane with spinning front propeller."""
    k.cyl(0.18, 1.35, (0, 0, 0.35), "#e2e8f0", rot=(90, 0, 0), sides=12, rough=0.25)
    k.box((1.55, 0.36, 0.08), (0, 0.12, 0.42), "#dc2626", rough=0.3, bevel=0.02)
    k.box((0.65, 0.24, 0.06), (0, -0.52, 0.40), "#dc2626", rough=0.3)
    k.box((0.06, 0.24, 0.30), (0, -0.54, 0.56), "#dc2626", rough=0.3)
    k.box((0.52, 0.06, 0.08), (0, 0.72, 0.35), "#1e293b", rot=(0, 28, 0), rough=0.3)


def french_fries(k):
    """Classic red-and-gold fast-food fry sleeve packed with crispy golden french fries."""
    k.box((0.72, 0.38, 0.75), (0, 0, 0.38), "#dc2626", rough=0.45, bevel=0.04)
    k.box((0.74, 0.40, 0.16), (0, 0, 0.50), "#facc15", rough=0.35)
    for k_ in range(8):
        ox = -0.26 + k_ * 0.075
        oy = (k_ % 2 - 0.5) * 0.12
        k.box((0.09, 0.09, 0.65 + 0.12 * (k_ % 3)), (ox, oy, 0.85), "#fbbf24", rot=((k_ % 3 - 1) * 6, (k_ - 3.5) * 3, 0), rough=0.5)


def folded_note(k):
    """Handwritten cream paper note with crisp ink scribbles and red warning underline."""
    k.box((0.96, 0.04, 0.88), (0, 0, 0.44), "#fffbeb", rough=0.75, bevel=0.01)
    for rz in (0.64, 0.50, 0.36):
        k.box((0.68, 0.05, 0.05), (0, 0.01, rz), "#475569")
    k.box((0.68, 0.05, 0.06), (0, 0.01, 0.22), "#ef4444", emit=0.3)


def wedding_ring(k):
    """Open velvet ring box with sparkling gold band and luminous cyan diamond solitaire."""
    k.box((0.55, 0.55, 0.35), (0, 0, 0.18), "#991b1b", rough=0.8, bevel=0.04)
    k.torus(0.18, 0.045, (0, 0, 0.42), "#facc15", rough=0.15, emit=0.25)
    k.sphere(0.12, (0, 0, 0.62), "#bae6fd", emit=1.8)


def bed_monster(k):
    """Detailed furry indigo monster with tufted crest, ridged curved horns, glowing slit eyes, fang grin, and clawed paws."""
    fur, dark, horn, glow = "#312e81", "#1e1b4b", "#f59e0b", "#fef08a"
    k.sphere(1.02, (0, 0, 0.96), fur, rough=0.92, scale=(1.06, 0.94, 0.98))
    k.sphere(0.76, (0, 0.25, 0.90), "#4338ca", rough=0.95)
    # Layered brow tufts & curled cream horns
    for sx in (-1, 1):
        k.box((0.44, 0.22, 0.16), (sx * 0.36, 0.84, 1.40), dark, rot=(10, sx * 16, 0), bevel=0.05)
        k.sphere(0.21, (sx * 0.36, 0.88, 1.18), glow, emit=3.4)
        k.box((0.06, 0.08, 0.24), (sx * 0.36, 1.07, 1.18), "#0f172a")
        k.cyl(0.16, 0.44, (sx * 0.56, 0.08, 1.92), horn, r2=0.08, sides=14, rot=(0, -sx * 36, 0))
        k.cyl(0.08, 0.32, (sx * 0.78, 0.12, 2.24), "#fde68a", r2=0.015, sides=12, rot=(0, -sx * 14, 0))
        # Furry foreground paws with ivory claws
        k.sphere(0.26, (sx * 0.72, 0.68, 0.26), dark, rough=0.85, scale=(1.1, 1.3, 0.7))
        for cl in (-0.10, 0.0, 0.10):
            k.cyl(0.04, 0.16, (sx * 0.72 + cl, 0.98, 0.22), "#f8fafc", r2=0.005, rot=(80, 0, 0))
    # Wide grin with crisp upper/lower ivory fangs
    k.box((0.86, 0.16, 0.22), (0, 0.94, 0.72), "#0f172a", bevel=0.04)
    for tx in (-0.30, -0.15, 0.0, 0.15, 0.30):
        k.cyl(0.055, 0.11, (tx, 1.00, 0.78), "#f8fafc", r2=0.005, rot=(180, 0, 0))
        k.cyl(0.045, 0.09, (tx * 0.85, 1.00, 0.65), "#f8fafc", r2=0.005)


def resignation_letter(k):
    """Layered parchment letter sheet with crimson stamp, gold wax seal ribbon, neat ink lines, and frame border."""
    k.box((1.06, 0.045, 1.36), (0, 0, 0.68), "#f8fafc", rough=0.62, bevel=0.02)
    k.box((0.94, 0.050, 1.24), (0, 0.005, 0.68), "#e2e8f0", rough=0.7)
    k.box((0.76, 0.062, 0.18), (0, 0.015, 1.08), "#dc2626", emit=0.50, bevel=0.02)
    for rz, w in ((0.84, 0.74), (0.70, 0.68), (0.56, 0.74), (0.42, 0.56)):
        k.box((w, 0.056, 0.042), (-0.37 + w * 0.5, 0.012, rz), "#475569")
    # Crimson wax seal & signature scribble
    k.cyl(0.11, 0.03, (0.24, 0.025, 0.24), "#991b1b", rot=(90, 0, 0), sides=16, emit=0.25)
    k.torus(0.075, 0.018, (0.24, 0.035, 0.24), "#facc15", rot=(90, 0, 0), rough=0.2)
    k.box((0.36, 0.056, 0.045), (-0.18, 0.012, 0.24), "#1e293b", rot=(0, 8, 0))


def marble_statue(k):
    """Fluted classical stone pedestal with brass plaque + sculpted slipping marble figure & flying noodle bowl."""
    stone, trim, marble, brass = "#94a3b8", "#cbd5e1", "#f8fafc", "#f59e0b"
    # Stepped molded stone pedestal + bronze dedication plaque
    k.box((2.75, 2.75, 0.34), (0, 0, 0.17), "#64748b", rough=0.7, bevel=0.06)
    k.box((2.35, 2.35, 1.75), (0, 0, 1.20), stone, rough=0.6, bevel=0.06)
    k.box((2.65, 2.65, 0.30), (0, 0, 2.22), trim, rough=0.45, bevel=0.05)
    for px in (-0.75, 0.0, 0.75):
        k.box((0.26, 2.42, 1.45), (px, 0, 1.20), trim, rough=0.55)
    k.box((1.35, 0.10, 0.56), (0, 1.18, 1.25), brass, rough=0.28, bevel=0.02)
    # Carved slipping marble character + hair spikes + spilled ramen bowl
    k.box((0.55, 0.55, 1.15), (-0.38, 0.15, 2.85), marble, rot=(-28, 14, 10), rough=0.32, bevel=0.06)
    k.box((0.55, 0.55, 1.15), (0.38, -0.25, 2.95), marble, rot=(38, -10, -14), rough=0.32, bevel=0.06)
    k.box((1.32, 0.72, 1.38), (0.0, 0.0, 3.85), marble, rot=(26, 8, 14), rough=0.30, bevel=0.06)
    k.sphere(0.56, (0.10, -0.42, 4.92), marble, rough=0.30, scale=(1.05, 1.0, 1.02))
    for hx, hz, rz in ((-0.28, 5.45, 25), (0.0, 5.52, 0), (0.28, 5.44, -22)):
        k.cyl(0.18, 0.42, (hx, -0.42, hz), marble, r2=0.02, rot=(18, 0, rz), rough=0.32)
    for sx in (-0.98, 0.98):
        k.box((0.46, 0.46, 1.24), (sx, 0.36, 4.10), marble, rot=(-46, sx * 24, 0), rough=0.30, bevel=0.06)
    k.cyl(0.38, 0.34, (0.85, 0.75, 4.65), trim, r2=0.52, sides=16, rot=(42, -25, 0), rough=0.35)


def kitty_cat(k):
    """Detailed plump orange tabby kitty with rounded cheeks, pink inner ears, collar bell, paws, and curled tail."""
    fur, stripe, belly, pink = "#f97316", "#c2410c", "#ffedd5", "#fda4af"
    k.sphere(0.62, (0, -0.05, 0.56), fur, rough=0.82, scale=(0.82, 1.22, 0.72))
    k.sphere(0.44, (0, 0.05, 0.48), belly, rough=0.85, scale=(0.74, 0.95, 0.62))
    k.sphere(0.46, (0, 0.68, 1.02), fur, rough=0.80, scale=(1.05, 0.94, 0.92))
    # Plush muzzle & pink nose & whiskers
    k.sphere(0.18, (0, 1.04, 0.95), belly, rough=0.8, scale=(1.2, 0.7, 0.75))
    k.sphere(0.065, (0, 1.15, 1.00), pink, rough=0.4)
    # Glossy red collar + gold bell + front paws
    k.torus(0.34, 0.055, (0, 0.45, 0.78), "#dc2626", rot=(48, 0, 0), rough=0.45)
    k.sphere(0.095, (0, 0.75, 0.68), "#facc15", rough=0.20, emit=0.25)
    for sx in (-1, 1):
        k.cyl(0.16, 0.36, (sx * 0.28, 0.66, 1.44), fur, r2=0.02, sides=12)
        k.cyl(0.09, 0.22, (sx * 0.28, 0.72, 1.41), pink, r2=0.015, sides=10)
        k.sphere(0.085, (sx * 0.19, 1.05, 1.08), "#22c55e", emit=0.45)
        k.sphere(0.040, (sx * 0.19, 1.12, 1.08), "#0f172a")
        k.cyl(0.12, 0.38, (sx * 0.24, 0.42, 0.19), fur, sides=12)
        k.sphere(0.13, (sx * 0.24, 0.46, 0.08), belly)
        k.cyl(0.13, 0.34, (sx * 0.28, -0.42, 0.17), fur, sides=12)
        k.box((0.28, 0.02, 0.02), (sx * 0.30, 1.08, 0.96), "#f8fafc", rot=(0, sx * 8, 0))
    # Curled striped tail
    for ti, (ty, tz, rx) in enumerate(((-0.74, 0.64, -35), (-0.90, 0.92, -62), (-0.84, 1.18, -88))):
        k.cyl(0.085, 0.34, (0, ty, tz), fur if ti % 2 == 0 else stripe, rot=(rx, 0, 0), sides=12)


def frying_pan(k):
    """Cast-iron skillet with long handle and sizzling fried egg inside."""
    k.cyl(0.55, 0.18, (0, 0.45, 0.10), "#1f2937", sides=18, rough=0.35)
    k.box((0.18, 0.85, 0.10), (0, -0.35, 0.18), "#374151", rot=(-12, 0, 0), bevel=0.02)
    k.cyl(0.32, 0.04, (0, 0.45, 0.18), "#f8fafc", sides=14)
    k.sphere(0.14, (0, 0.45, 0.22), "#facc15", rough=0.2)


def rupee_note(k):
    """Crisp mint-emerald Indian banknote with embossed portrait seal."""
    k.box((1.10, 0.04, 0.56), (0, 0, 0.28), "#6ee7b7", rough=0.65, bevel=0.01)
    k.box((0.92, 0.05, 0.42), (0, 0, 0.28), "#10b981", rough=0.6)
    k.sphere(0.12, (-0.24, 0.01, 0.28), "#fef3c7", rough=0.5)


def engraved_box(k):
    """Mahogany keepsake chest with brass corner bands, hinged lid, nameplate, and glowing core inside."""
    wood, brass, core = "#4a2518", "#eab308", "#fde68a"
    k.box((1.24, 0.92, 0.52), (0, 0, 0.26), wood, rough=0.45, bevel=0.04)
    for sx in (-0.56, 0.56):
        k.box((0.10, 0.96, 0.54), (sx, 0, 0.27), brass, rough=0.25, bevel=0.01)
    k.box((0.68, 0.08, 0.22), (0, 0.47, 0.28), brass, rough=0.22, bevel=0.01)
    k.box((1.26, 0.94, 0.14), (0, -0.18, 0.68), "#5c2e1e", rot=(-32, 0, 0), rough=0.42, bevel=0.03)
    k.sphere(0.18, (0, 0.02, 0.54), core, emit=3.6)


def coin_pouch(k):
    """Stitched suede drawstring money bag tied with gold cord and embossed crown coins spilling out."""
    suede, cord, gold = "#78350f", "#facc15", "#fbbf24"
    k.sphere(0.42, (0, 0, 0.36), suede, rough=0.82, scale=(1.05, 1.0, 0.95))
    k.cyl(0.22, 0.26, (0, 0, 0.72), suede, r2=0.34, sides=16, rough=0.82)
    k.torus(0.23, 0.04, (0, 0, 0.64), cord, rough=0.35)
    for ox, oy, oz, rz in ((-0.12, 0.10, 0.84, 15), (0.12, 0.06, 0.86, -22), (0.0, -0.06, 0.90, 8)):
        k.cyl(0.16, 0.04, (ox, oy, oz), gold, rot=(72, 0, rz), sides=16, rough=0.2, emit=0.25)


def lantern_glass(k):
    """Wrought-iron hanging lantern with top ring, stepped cap, warm glass panes, and glowing candle."""
    iron, glass, flame = "#1e293b", "#fef3c7", "#ffb347"
    k.cyl(0.38, 0.12, (0, 0, 0.06), iron, r2=0.32, sides=12, rough=0.35)
    k.cyl(0.28, 0.72, (0, 0, 0.48), glass, sides=12, emit=1.15)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        k.box((0.06, 0.06, 0.76), (math.cos(a) * 0.32, math.sin(a) * 0.32, 0.48), iron, bevel=0.01)
    k.cyl(0.10, 0.34, (0, 0, 0.30), "#fffbeb", sides=12)
    k.sphere(0.10, (0, 0, 0.54), flame, emit=5.5)
    k.cyl(0.36, 0.24, (0, 0, 0.96), iron, r2=0.14, sides=12, rough=0.35)
    k.torus(0.14, 0.03, (0, 0, 1.22), iron, rot=(90, 0, 0), rough=0.3)


def worn_shoe(k):
    """Detailed scuffed leather/canvas sneaker with sole tread, eyelets, and torn patch."""
    upper, sole, patch = "#475569", "#cbd5e1", "#e2e8f0"
    k.box((0.58, 1.18, 0.14), (0, 0.06, 0.07), sole, rough=0.75, bevel=0.03)
    k.box((0.52, 0.98, 0.34), (0, -0.02, 0.28), upper, rough=0.82, bevel=0.06)
    k.sphere(0.26, (0, 0.42, 0.25), upper, rough=0.82, scale=(1.0, 1.15, 0.75))
    k.box((0.30, 0.32, 0.05), (0, 0.18, 0.46), patch, rot=(-12, 0, 0), rough=0.9)
    k.box((0.36, 0.18, 0.04), (0, 0.10, 0.02), "#1e293b", rough=0.95)  # worn sole hole


def candle_drip(k):
    """Brass candle saucer holding melted dripping wax pillar and glowing amber flame."""
    brass, wax, flame = "#d97706", "#fffbeb", "#ffb347"
    k.cyl(0.38, 0.08, (0, 0, 0.04), brass, r2=0.44, sides=18, rough=0.25)
    k.cyl(0.18, 0.68, (0, 0, 0.42), wax, sides=16, rough=0.55)
    for dx, dy, h in ((0.16, 0.04, 0.38), (-0.14, 0.08, 0.28), (0.04, -0.16, 0.44)):
        k.cyl(0.035, h, (dx, dy, 0.74 - h * 0.5), wax, sides=8, rough=0.5)
    k.cyl(0.02, 0.10, (0, 0, 0.80), "#1f2937", sides=6)
    k.sphere(0.09, (0, 0, 0.90), flame, emit=6.5, scale=(0.8, 0.8, 1.6))


def prescription_slip(k):
    """Stamped pharmacy prescription paper pinned beside an amber glass medicine bottle."""
    k.box((0.88, 0.04, 1.16), (-0.08, 0, 0.58), "#f8fafc", rough=0.68, bevel=0.01)
    k.box((0.68, 0.05, 0.14), (-0.08, 0.01, 0.96), "#dc2626", emit=0.35)
    for rz in (0.74, 0.58, 0.42):
        k.box((0.62, 0.05, 0.04), (-0.08, 0.01, rz), "#475569")
    # Small amber medicine vial clipped alongside
    k.cyl(0.13, 0.44, (0.34, 0.12, 0.24), "#b45309", sides=14, rough=0.18)
    k.cyl(0.14, 0.12, (0.34, 0.12, 0.50), "#f8fafc", sides=14, rough=0.4)


def knight_shield(k):
    """Towering carved bronze & oak bastion shield with brushed metallic rim & golden hand-gauntlet crest."""
    oak, bronze, gold = "#5c3a21", "#2b231d", "#e5b84b"
    k.box((4.4, 0.52, 6.0), (0, 0, 3.0), oak, rough=0.68, bevel=0.12)
    for sx in (-2.05, 2.05):
        k.box((0.44, 0.64, 6.2), (sx, 0, 3.0), bronze, rough=0.28, bevel=0.06, metal=0.88)
    for sz in (0.22, 5.78):
        k.box((4.6, 0.64, 0.46), (0, 0, sz), bronze, rough=0.28, bevel=0.06, metal=0.88)
    k.cyl(1.45, 0.22, (0, 0.28, 3.15), bronze, rot=(90, 0, 0), sides=28, rough=0.24, metal=0.90)
    k.cyl(1.22, 0.26, (0, 0.30, 3.15), gold, rot=(90, 0, 0), sides=28, rough=0.18, metal=0.94)
    k.box((0.88, 0.22, 0.92), (0, 0.38, 2.88), bronze, bevel=0.05, metal=0.88)
    for fx, fz, fh in ((-0.36, 3.55, 0.72), (-0.12, 3.68, 0.85), (0.14, 3.66, 0.82), (0.38, 3.50, 0.66), (-0.56, 3.02, 0.52)):
        k.box((0.18, 0.20, fh), (fx, 0.42, fz), gold, bevel=0.03, rough=0.18, metal=0.94)
    for rx in (-1.95, 1.95):
        for rz in (0.45, 1.8, 4.2, 5.55):
            k.sphere(0.11, (rx, 0.34, rz), gold, rough=0.18, metal=0.94)


def imperial_sword(k):
    """Damascus dark-forged steel & 24k brushed-gold broadsword with sculpted dragon crossguard & ruby jewel."""
    steel, fuller, gold, leather, ruby = "#d8e0eb", "#2f3846", "#d4af37", "#5c1118", "#991b1b"
    # Pommel, braided crimson silk/leather grip & gilded collar rings (local Z axis upright; held forward via hold_rot)
    k.cyl(0.22, 0.26, (0, 0, 0.14), gold, r2=0.16, sides=8, rough=0.18, metal=0.92)
    k.sphere(0.12, (0, 0, 0.04), ruby, rough=0.14, metal=0.25)
    k.cyl(0.11, 1.08, (0, 0, 0.80), leather, sides=16, rough=0.72)
    for gz in (0.46, 0.72, 0.98, 1.24):
        k.torus(0.115, 0.022, (0, 0, gz), gold, seg=18, ring=8, rough=0.18, metal=0.92)
    # Ornate winged golden crossguard & center ruby cabochon
    k.box((1.28, 0.28, 0.18), (0, 0, 1.40), gold, rough=0.18, bevel=0.04, metal=0.92)
    for sx in (-1, 1):
        k.box((0.46, 0.22, 0.16), (sx * 0.72, 0, 1.50), gold, rot=(0, -sx * 24, 0), rough=0.18, bevel=0.04, metal=0.92)
    k.box((0.42, 0.32, 0.26), (0, 0, 1.46), gold, rough=0.16, bevel=0.04, metal=0.94)
    k.sphere(0.11, (0, 0.14, 1.46), ruby, scale=(1.0, 0.45, 1.25), rough=0.12)
    # Forged tapered double-edged Damascus steel blade, central blood fuller & razor spearpoint tip
    k.box((0.42, 0.09, 2.75), (0, 0, 2.94), steel, rough=0.13, bevel=0.025, metal=0.95)
    k.box((0.14, 0.105, 2.45), (0, 0, 2.86), fuller, rough=0.28, bevel=0.015, metal=0.88)
    for sx in (-1, 1):
        k.box((0.09, 0.06, 2.72), (sx * 0.21, 0, 2.94), "#f1f5f9", rot=(0, 0, sx * 12), rough=0.10, bevel=0.01, metal=0.97)
    k.cyl(0.24, 0.78, (0, 0, 4.68), steel, r2=0.015, sides=4, rough=0.12, bevel=0.01, metal=0.96, rot=(0, 0, 45))


def aura_bolt(k):
    """Brushed-titanium & bronze supersonic kinetic lance/missile (metallic shaders, zero chunky neon)."""
    body, chrome, brass, fin_c, core = "#334155", "#e2e8f0", "#d97706", "#1e293b", "#f97316"
    # Sleek tapered fuselage & polished chrome warhead nose cone pointing +Y
    k.cyl(0.20, 2.45, (0, 0, 1.25), body, rot=(90, 0, 0), r2=0.22, sides=20, rough=0.22, metal=0.90)
    k.cyl(0.22, 1.05, (0, 1.72, 1.25), chrome, rot=(90, 0, 0), r2=0.02, sides=20, rough=0.12, metal=0.96)
    for ry in (-0.75, 0.15, 0.95):
        k.cyl(0.24, 0.11, (0, ry, 1.25), brass, rot=(90, 0, 0), sides=20, rough=0.20, metal=0.92)
    # Four swept precision carbon-steel tail fins & recessed rear thruster bell
    for ang in (0, 90):
        k.box((0.06, 0.95, 0.92), (0, -0.78, 1.25), fin_c, rot=(0, ang + 45, 0), rough=0.28, bevel=0.015, metal=0.86)
    k.cyl(0.18, 0.24, (0, -1.32, 1.25), brass, rot=(90, 0, 0), r2=0.13, sides=16, rough=0.24, metal=0.90)
    k.sphere(0.11, (0, -1.42, 1.25), core, emit=1.15)


def bastion_spear(k):
    """Gilded knight halberd / spear held upright in guard fist."""
    k.cyl(0.08, 6.2, (0, 0, 3.1), "#3b2718", sides=14, rough=0.55)
    k.cyl(0.11, 0.32, (0, 0, 5.45), "#e5b84b", sides=14, rough=0.20, metal=0.92)
    k.box((0.68, 0.12, 0.18), (0, 0, 5.55), "#e5b84b", bevel=0.03, rough=0.20, metal=0.92)
    k.cyl(0.18, 1.25, (0, 0, 6.20), "#cbd5e1", r2=0.02, sides=8, rough=0.14, metal=0.95)


def boxing_glove(k):
    """Quilted crimson-leather pro boxing glove with stitched white wrist cuff and rounded thumb."""
    red, cuff, lace = "#991b1b", "#e2e8f0", "#f8fafc"
    k.cyl(0.32, 0.56, (0, 0, 0.28), cuff, sides=18, rough=0.65)
    k.sphere(0.46, (0, 0.06, 0.86), red, scale=(1.05, 1.25, 1.05), rough=0.42)
    k.sphere(0.24, (0.34, 0.14, 0.68), red, scale=(0.95, 1.15, 0.90), rough=0.44)
    k.box((0.28, 0.08, 0.42), (0, -0.30, 0.28), lace, rough=0.5, bevel=0.01)


def iron_glove(k):
    """Cheating dark-crimson glove weighted with solid forged iron knuckles & gunmetal bar."""
    dark_red, iron, steel, cuff = "#450a0a", "#334155", "#cbd5e1", "#94a3b8"
    k.cyl(0.33, 0.56, (0, 0, 0.28), cuff, sides=18, rough=0.55)
    k.sphere(0.48, (0, 0.06, 0.86), dark_red, scale=(1.08, 1.28, 1.05), rough=0.45)
    k.sphere(0.24, (0.34, 0.14, 0.68), dark_red, scale=(0.95, 1.15, 0.90), rough=0.45)
    # Forged metallic iron bar & 4 protruding knuckle studs along striking face
    k.box((0.68, 0.24, 0.24), (0, 0.54, 0.96), iron, rough=0.18, bevel=0.04, metal=0.94)
    for kx in (-0.21, -0.07, 0.07, 0.21):
        k.cyl(0.065, 0.16, (kx, 0.68, 0.96), steel, rot=(90, 0, 0), sides=12, rough=0.14, metal=0.96)


def eviction_notice(k):
    """Stiff aged parchment eviction notice with crimson stamp bar and ruled ink lines."""
    k.box((0.92, 0.04, 1.22), (0, 0, 0.61), "#fef3c7", rough=0.72, bevel=0.01)
    k.box((0.74, 0.05, 0.18), (0, 0.01, 0.98), "#b91c1c", rough=0.5)
    for rz in (0.76, 0.60, 0.44, 0.28):
        k.box((0.66, 0.05, 0.04), (0, 0.01, rz), "#334155")


def championship_belt(k):
    """Heavyweight black leather & forged 24k gold trophy belt with ruby centerpiece."""
    leather, gold, ruby = "#18181b", "#e5b84b", "#dc2626"
    k.torus(0.56, 0.09, (0, 0, 0.42), leather, seg=24, ring=10, rough=0.55)
    k.box((0.62, 0.14, 0.46), (0, 0.58, 0.42), gold, rough=0.16, bevel=0.04, metal=0.95)
    k.sphere(0.11, (0, 0.65, 0.42), ruby, scale=(1.0, 0.45, 1.2), rough=0.12)
    for sx in (-0.42, 0.42):
        k.box((0.28, 0.12, 0.34), (sx, 0.42, 0.42), gold, rot=(0, 0, -sx * 45), rough=0.18, bevel=0.03, metal=0.93)


def ice_pack(k):
    """Folded cloth medical ice compress with brushed brass screw cap."""
    k.sphere(0.36, (0, 0, 0.34), "#60a5fa", scale=(1.25, 0.95, 0.72), rough=0.72)
    k.cyl(0.12, 0.14, (0, 0, 0.60), "#d4af37", sides=14, rough=0.20, metal=0.92)


def _heart_card_note(k, border_col="#f43f5e", gold_rim=False):
    """Crisp cream folded crush card with sculpted crimson 3D heart seal and ruled ink text bars."""
    cream, pink_heart, ink, trim = "#fffaf0", "#e11d48", "#1e293b", "#d4af37"
    k.box((1.42, 0.06, 1.02), (0, 0, 0.51), cream, rough=0.58, bevel=0.015)
    # Crisp stitched crimson/gold border frame
    k.box((1.32, 0.072, 0.045), (0, 0, 0.95), trim if gold_rim else border_col, rough=0.35 if gold_rim else 0.45, metal=0.75 if gold_rim else 0.0)
    k.box((1.32, 0.072, 0.045), (0, 0, 0.07), trim if gold_rim else border_col, rough=0.35 if gold_rim else 0.45, metal=0.75 if gold_rim else 0.0)
    k.box((0.045, 0.072, 0.92), (-0.64, 0, 0.51), border_col, rough=0.45)
    k.box((0.045, 0.072, 0.92), (0.64, 0, 0.51), border_col, rough=0.45)
    # Bold headline strokes + glowing sculpted 3D heart emblem on both card faces
    for fy in (-0.036, 0.036):
        k.box((0.92, 0.025, 0.13), (0, fy, 0.72), ink, rough=0.35)
        k.box((0.46, 0.025, 0.055), (0, fy, 0.52), border_col, rough=0.4)
        k.sphere(0.11, (-0.085, fy, 0.30), pink_heart, scale=(1.0, 0.45, 1.0), rough=0.22)
        k.sphere(0.11, (0.085, fy, 0.30), pink_heart, scale=(1.0, 0.45, 1.0), rough=0.22)
        k.cyl(0.16, 0.24, (0, fy, 0.19), pink_heart, r2=0.01, rot=(180, 0, 0), sides=12, rough=0.22)


def prom_note(k):
    """Crisp cream PROM? confession card with crimson heart badge."""
    _heart_card_note(k, border_col="#f43f5e", gold_rim=False)


def marry_note(k):
    """Gold-trimmed escalating MARRY ME? confession card."""
    _heart_card_note(k, border_col="#e11d48", gold_rim=True)


def heart_lunchbox(k):
    """Retro crimson bento lunchbox with latched lid, handle, and sculpted gold heart crest."""
    red, dark_red, gold = "#dc2626", "#991b1b", "#facc15"
    k.box((1.30, 0.96, 0.82), (0, 0, 0.41), red, rough=0.36, bevel=0.04)
    k.box((1.36, 1.02, 0.18), (0, 0, 0.88), dark_red, rough=0.32, bevel=0.03)
    # Brushed gold heart crest on front + metallic top handle arch
    k.sphere(0.13, (-0.09, -0.50, 0.46), gold, scale=(1.0, 0.4, 1.0), rough=0.18, metal=0.90)
    k.sphere(0.13, (0.09, -0.50, 0.46), gold, scale=(1.0, 0.4, 1.0), rough=0.18, metal=0.90)
    k.cyl(0.18, 0.26, (0, -0.50, 0.34), gold, r2=0.01, rot=(180, 0, 0), sides=12, rough=0.18, metal=0.90)
    k.torus(0.22, 0.045, (0, 0, 1.02), gold, rot=(90, 0, 0), seg=18, ring=8, rough=0.22, metal=0.92)


def caf_booth_table(k):
    """PBR oak-laminate cafeteria booth table on brushed charcoal-steel T-pedestal legs (top z=2.55)."""
    oak, steel = "#d8a36a", "#334155"
    k.box((5.2, 2.6, 0.22), (0, 0, 2.44), oak, rough=0.38, bevel=0.04)
    for sx in (-1.85, 1.85):
        k.cyl(0.16, 2.30, (sx, 0, 1.15), steel, sides=14, rough=0.30, metal=0.82)
        k.box((0.45, 2.1, 0.12), (sx, 0, 0.06), steel, rough=0.32, metal=0.82, bevel=0.02)


BUILDERS = {name: fn for name, fn in globals().items() if callable(fn) and name in (
    "controller mug knife soda toothbrush ticket remote remote_floor cookie pizza_slice homework homework_desk lamp "
    "lamp_broken mud cookie_jar plates_broken plate_stack tray pizza_box nest night_light console skateboard bike "
    "swing_set bleachers stairs marker pool_noodle oven_mitt mailbag microphone soccer_ball cereal_bowl wedding_arch "
    "rocking_chair shelf_photo sandbox slide jungle_gym exam_bed medical_cabinet maze_door maze_slab door_leaf "
    "statue_broken puddle fallen_slab map_paper map_stack map_pile pizza_box_open finish_ribbon "
    "rose sunglasses shoebox matchbox castle "
    "heart_icon bang_icon question_icon sweat_icon dollar_icon lightning_icon "
    "power_bank gold_bank cable outlet phone phone_dead party_popper countdown_board ny_arch lantern_post "
    "paint_easel paintbrush memory_jar empty_jar glow_jar bank_counter vomit_puddle heavy_boots cake "
    "umbrella_prop bandage_box delivery_box dad_photo lollipop walking_cane baby_crib heart_monitor "
    "gold_coin sponge_bucket duffel_bag sedan_car moving_truck car_keys anger_creature "
    "burnt_noodles sunday_plate exam_fail flour_pile "
    "burnt_toast laundry_basket helping_hands spicy_noodles pencil potted_plant old_photo model_plane "
    "french_fries folded_note wedding_ring bed_monster resignation_letter marble_statue kitty_cat frying_pan rupee_note "
    "engraved_box coin_pouch lantern_glass worn_shoe candle_drip prescription_slip "
    "knight_shield imperial_sword aura_bolt bastion_spear "
    "boxing_glove iron_glove eviction_notice championship_belt ice_pack "
    "prom_note marry_note heart_lunchbox caf_booth_table").split()}


def build(name, parent=None):
    k = Kit("prop_" + name)
    BUILDERS[name](k)
    if parent is not None:
        k.root.parent = parent
    return k.root
