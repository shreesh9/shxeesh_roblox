"""Shreesh Town: one connected storybook island (streets, school, castle, shrine, harbour).

Units are studs, a character is about 5 tall. Everything is modelled here from scratch, so nothing needs a licence.
Small parts are collected per material (Batch) and repeated things share one mesh.
"""
import math
from collections.abc import Callable

import bpy
import numpy as np

from cast.kit import Arr, catmull, grid_faces, hexc, lin, noise, smooth

WATER_Z = -1.6
GROUND_Z = 1.0


# ------------------------------------------------------------------ materials
def _nodes(name: str, rough: float) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    return m, m.node_tree, b


def _col(h: str) -> tuple[float, float, float, float]:
    return (*(float(v) for v in lin(hexc(h))), 1.0)


def _mix(nt: bpy.types.NodeTree, fac: bpy.types.NodeSocket, a: str | bpy.types.NodeSocket, b: str) -> bpy.types.NodeSocket:
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    nt.links.new(fac, n.inputs[0])
    if isinstance(a, str):
        n.inputs[6].default_value = _col(a)
    else:
        nt.links.new(a, n.inputs[6])
    n.inputs[7].default_value = _col(b)
    return n.outputs[2]


def _noise(nt: bpy.types.NodeTree, scale: float, lo: float, hi: float, coord: str, stretch: tuple[float, float, float]) -> bpy.types.NodeSocket:
    tc, mp, n, r = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
    mp.inputs["Scale"].default_value = stretch
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 5
    for k, v in ((1, lo), (2, hi), (3, 0.0), (4, 1.0)):
        r.inputs[k].default_value = v
    nt.links.new(tc.outputs[coord], mp.inputs[0])
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    nt.links.new(n.outputs[0], r.inputs[0])
    return r.outputs[0]


def _bump(nt: bpy.types.NodeTree, b: bpy.types.Node, h: bpy.types.NodeSocket, dist: float, strength: float) -> None:
    n = nt.nodes.new("ShaderNodeBump")
    n.inputs["Distance"].default_value, n.inputs["Strength"].default_value = dist, strength
    nt.links.new(h, n.inputs["Height"])
    nt.links.new(n.outputs[0], b.inputs["Normal"])


def painted(name: str, a: str, c: str, scale: float, rough: float, stretch: tuple[float, float, float], bump: float) -> bpy.types.Material:
    """Hand-painted surface: two tones in soft patches, plus a little per-piece variation."""
    m, nt, b = _nodes(name, rough)
    f = _noise(nt, scale, .35, .68, "Object", stretch)
    col = _mix(nt, f, a, c)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "tone"
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    nt.links.new(col, hs.inputs["Color"])
    ad = nt.nodes.new("ShaderNodeMath")
    ad.operation = "ADD"
    ad.inputs[1].default_value = .75
    nt.links.new(at.outputs["Fac"], ad.inputs[0])
    nt.links.new(ad.outputs[0], hs.inputs["Value"])
    nt.links.new(hs.outputs[0], b.inputs["Base Color"])
    _bump(nt, b, f, bump, .6)
    return m


def cobble(name: str, a: str, c: str, gap: str, scale: float) -> bpy.types.Material:
    m, nt, b = _nodes(name, .62)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.feature = "DISTANCE_TO_EDGE"
    v2 = nt.nodes.new("ShaderNodeTexVoronoi")
    for n in (v, v2):
        n.inputs["Scale"].default_value = scale
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(v2.outputs["Color"], sep.inputs[0])
    col = _mix(nt, sep.outputs[0], a, c)
    r = nt.nodes.new("ShaderNodeMapRange")
    for k, q in ((1, .02), (2, .11), (3, 1.0), (4, 0.0)):
        r.inputs[k].default_value = q
    nt.links.new(v.outputs["Distance"], r.inputs[0])
    col = _mix(nt, r.outputs[0], col, gap)
    nt.links.new(col, b.inputs["Base Color"])
    r2 = nt.nodes.new("ShaderNodeMapRange")
    for k, q in ((1, .0), (2, .22), (3, 0.0), (4, 1.0)):
        r2.inputs[k].default_value = q
    nt.links.new(v.outputs["Distance"], r2.inputs[0])
    _bump(nt, b, r2.outputs[0], .12, .8)
    return m


def glow(name: str, c: str, e: float) -> bpy.types.Material:
    m, nt, b = _nodes(name, .25)
    b.inputs["Base Color"].default_value = _col(c)
    b.inputs["Emission Color"].default_value = _col(c)
    b.inputs["Emission Strength"].default_value = e
    return m


def leaf(name: str, a: str, c: str) -> bpy.types.Material:
    m, nt, b = _nodes(name, .6)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "tone"
    nt.links.new(_mix(nt, at.outputs["Fac"], a, c), b.inputs["Base Color"])
    b.inputs["Subsurface Weight"].default_value = .25
    b.inputs["Subsurface Scale"].default_value = .4
    return m


def ground(name: str) -> bpy.types.Material:
    """Grass that turns to sand near the water and rock on steep slopes."""
    m, nt, b = _nodes(name, .9)
    f = _noise(nt, .09, .3, .7, "Object", (1, 1, 1))
    g = _noise(nt, .8, .45, .85, "Object", (1, 1, 1))
    col = _mix(nt, g, _mix(nt, f, "#6d9c42", "#93b352"), "#557f38")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sn, sp = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sn.inputs[0])
    nt.links.new(geo.outputs["Position"], sp.inputs[0])
    for src, lo, hi, c in ((sn.outputs[2], .86, .74, "#8a8078"), (sp.outputs[2], .72, .30, "#ead6a8")):
        r = nt.nodes.new("ShaderNodeMapRange")
        r.inputs[1].default_value, r.inputs[2].default_value = max(lo, hi), min(lo, hi)
        nt.links.new(src, r.inputs[0])
        col = _mix(nt, r.outputs[0], col, c)
    nt.links.new(col, b.inputs["Base Color"])
    _bump(nt, b, g, .15, .5)
    return m


def water(name: str) -> bpy.types.Material:
    m, nt, b = _nodes(name, .10)
    b.inputs["Base Color"].default_value = _col("#3b93a3")
    _bump(nt, b, _noise(nt, .55, .2, .8, "Object", (1, 2.2, 1)), .25, .35)
    return m


def sea(name: str) -> bpy.types.Material:
    """Deep blue offshore, turquoise over the sand, a broken foam line on the beach. Attribute "depth": studs of water."""
    m, nt, b = _nodes(name, .16)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "depth"
    cr = nt.nodes.new("ShaderNodeMapRange")
    cr.inputs[1].default_value, cr.inputs[2].default_value = .2, 5.2
    nt.links.new(at.outputs["Fac"], cr.inputs[0])
    col = _mix(nt, cr.outputs[0], "#7fd6cb", "#23708f")
    wob = nt.nodes.new("ShaderNodeMath")
    wob.operation = "MULTIPLY_ADD"
    wob.inputs[1].default_value = 1.3
    nt.links.new(_noise(nt, .35, .25, .75, "Object", (1, 1, 1)), wob.inputs[0])
    nt.links.new(at.outputs["Fac"], wob.inputs[2])
    foam = nt.nodes.new("ShaderNodeMapRange")
    for k, v in ((1, .75), (2, 1.25), (3, 1.0), (4, 0.0)):
        foam.inputs[k].default_value = v
    nt.links.new(wob.outputs[0], foam.inputs[0])
    nt.links.new(_mix(nt, foam.outputs[0], col, "#f6fbf7"), b.inputs["Base Color"])
    _bump(nt, b, _noise(nt, .40, .2, .8, "Object", (1, 2.2, 1)), .25, .30)
    return m


def palette() -> dict[str, bpy.types.Material]:
    st = (1, 1, 1)
    M = {f"wall{i}": painted(f"wall{i}", a, c, .5, .85, (1, 1, .6), .03) for i, (a, c) in enumerate(
        (("#f0e2c8", "#dcc49e"), ("#e9b9a2", "#d79a82"), ("#a9c3bf", "#88a9a8"), ("#e8cf8e", "#d5b26a"), ("#c9b6d3", "#a998bd"), ("#dedad2", "#bdb9b3")))}
    M |= {f"roof{i}": painted(f"roof{i}", a, c, .8, .7, st, .03) for i, (a, c) in enumerate(
        (("#a8503a", "#7f3529"), ("#3f5f78", "#2c4459"), ("#7c5a86", "#573d62"), ("#55705a", "#3c5344"), ("#4b4652", "#332f3b"), ("#4a4a86", "#33335f")))}
    return M | {
        "wood": painted("wood", "#6b4630", "#4a2e20", 1.3, .7, (1, 1, .2), .04), "woodlight": painted("woodlight", "#b58657", "#946641", 1.3, .7, (1, 1, .2), .04),
        "stone": painted("stone", "#a59c92", "#857c77", .9, .85, st, .08), "stonedark": painted("stonedark", "#8a8296", "#665f76", .9, .85, st, .08),
        "road": cobble("road", "#b3a493", "#8f8379", "#5d534d", 1.35), "plaza": cobble("plaza", "#cdb89c", "#b19a84", "#75675c", .42), "path": cobble("path", "#c8bca8", "#a89a88", "#6d7a4a", .5),
        "glass": glow("glass", "#ffad4f", 1.25), "lamp": glow("lamp", "#ffd596", 9.0), "white": painted("white", "#f7f1e6", "#e2d8c8", .8, .6, st, .01),
        "iron": painted("iron", "#2c2b33", "#1f1e25", 1, .45, st, .0), "red": painted("red", "#b93a35", "#96292a", 1, .6, st, .01), "cream": painted("cream", "#f4ead6", "#e6d5b6", 1, .7, st, .01),
        "teal": painted("teal", "#3d8585", "#2c6668", 1, .6, st, .01), "pinkcloth": painted("pinkcloth", "#e58ba4", "#cd6d8b", 1, .7, st, .01),
        "sakura": leaf("sakura", "#f2a9c0", "#fbd9e2"), "green": leaf("green", "#4b7a35", "#93b552"), "pine": leaf("pine", "#274f3c", "#4b7c55"), 
        "flower": leaf("flower", "#e4587d", "#ffd36b"), "bark": painted("bark", "#5f4334", "#443026", 1.2, .9, (1, 1, .3), .08), "ground": ground("ground"), "water": water("water"), "sea": sea("sea"), "lavender": leaf("lavender", "#7a3fc4", "#b47cf0"),
        "falls": painted("falls", "#eaf8fa", "#8fcfdc", .5, .25, (1, 1, .12), .1), "rock": painted("rock", "#9a8f8c", "#6d6470", .14, .9, (1, 1, 2.5), .3), "sand": painted("sand", "#ecd9ae", "#d9c08f", .3, .95, st, .02),
        "banner": painted("banner", "#8e1a2a", "#6a1020", 1, .8, st, .0)}


# ------------------------------------------------------------------ batching
class Batch:
    """Collects small parts and turns them into one mesh per material."""

    def __init__(self) -> None:
        self.d: dict[str, tuple[list[Arr], list[Arr], list[Arr]]] = {}
        self.n: dict[str, int] = {}
        self.rng = np.random.default_rng(1)

    def raw(self, mat: str, v: Arr, f: list[tuple[int, ...]], tone: float | Arr) -> None:
        vs, fs, ts = self.d.setdefault(mat, ([], [], []))
        k = self.n.get(mat, 0)
        vs.append(np.asarray(v, float))
        fs.extend(tuple(i + k for i in q) for q in f)
        ts.append(np.broadcast_to(tone, len(v)))
        self.n[mat] = k + len(v)

    def box(self, mat: str, c: tuple[float, float, float], s: tuple[float, float, float], rot: tuple[float, float, float], ch: float) -> None:
        """Chamfered box; rot = degrees about x, y, z."""
        h = np.array(s) / 2
        ch = min(ch, .45 * min(s))
        v = np.array([[sx * (h[0] - (k != 0) * ch), sy * (h[1] - (k != 1) * ch), sz * (h[2] - (k != 2) * ch)] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for k in range(3)])
        self.raw(mat, v @ rotm(rot).T + np.array(c), CH_FACES, .25 + self.rng.uniform(-.13, .13))

    def cyl(self, mat: str, prof: list[tuple[float, float]], c: tuple[float, float, float], n: int) -> None:
        """Lathe: (radius, z) profile."""
        a = np.arange(n) / n * 2 * math.pi
        v = np.array([(r * math.cos(t) + c[0], r * math.sin(t) + c[1], z + c[2]) for r, z in prof for t in a])
        self.raw(mat, v, grid_faces(len(prof), n, True) + [tuple(range(n))[::-1], tuple(range((len(prof) - 1) * n, len(prof) * n))], .25)

    def objects(self, name: str, M: dict[str, bpy.types.Material], col: bpy.types.Collection, smooth_mats: tuple[str, ...]) -> list[bpy.types.Object]:
        out = []
        for mat, (vs, fs, ts) in self.d.items():
            me = bpy.data.meshes.new(f"{name}_{mat}")
            me.from_pydata(np.concatenate(vs).tolist(), [], fs)
            me.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(ts).astype(np.float32))
            me.materials.append(M[mat])
            if mat in smooth_mats:
                me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            ob = bpy.data.objects.new(me.name, me)
            col.objects.link(ob)
            out.append(ob)
        return out


def rotm(r: tuple[float, float, float]) -> Arr:
    x, y, z = (math.radians(a) for a in r)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def _ch_faces() -> list[tuple[int, ...]]:
    """Faces of the chamfered box by convex-hull grouping: 6 sides, 12 edges, 8 corners."""
    idx = {(sx, sy, sz, k): i for i, (sx, sy, sz, k) in enumerate((sx, sy, sz, k) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for k in range(3))}
    fs: list[tuple[int, ...]] = []
    for k in range(3):
        a, b = [q for q in range(3) if q != k]
        for s in (-1, 1):
            loop = []
            for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                t = [0, 0, 0]
                t[k], t[a], t[b] = s, p, q
                loop.append(idx[(*t, k)])
            fs.append(tuple(loop) if (s > 0) ^ (k == 1) else tuple(loop[::-1]))
    for k in range(3):                       # edges run along axis k between faces a and b
        a, b = [q for q in range(3) if q != k]
        for sa in (-1, 1):
            for sb in (-1, 1):
                def g(sk: int, f: int, a: int = a, b: int = b, k: int = k, sa: int = sa, sb: int = sb) -> int:
                    t = [0, 0, 0]
                    t[k], t[a], t[b] = sk, sa, sb
                    return idx[(*t, f)]
                q = (g(-1, a), g(1, a), g(1, b), g(-1, b))
                fs.append(q if (sa * sb > 0) ^ (k != 1) else q[::-1])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                q = tuple(idx[(sx, sy, sz, k)] for k in range(3))
                fs.append(q if sx * sy * sz > 0 else q[::-1])
    return fs


CH_FACES = _ch_faces()


# ------------------------------------------------------------------ buildings (front faces +Y, centre at origin)
def window(B: Batch, x: float, y: float, z: float, w: float, h: float, side: float, trim: str, flowers: bool, shutters: str | None) -> None:
    """side = yaw in degrees of the wall it sits on (0 = front)."""
    R = rotm((0, 0, side))

    def bx(m: str, c: tuple[float, float, float], s: tuple[float, float, float], rot: tuple[float, float, float], ch: float) -> None:
        p = R @ np.array(c) + np.array([x, y, z])
        B.box(m, tuple(p), s, (rot[0], rot[1], rot[2] + side), ch)
    bx("glass", (0, .02, 0), (w, .1, h), (0, 0, 0), .01)
    t = .28
    for sx in (-1, 1):
        bx(trim, (sx * (w / 2 + t / 2 - .04), .15, 0), (t, .36, h + 2 * t), (0, 0, 0), .05)
        if shutters is not None:
            bx(shutters, (sx * (w * .76 + t), .14, 0), (w * .46, .16, h + .1), (0, 0, 0), .04)
            for k in range(5):
                bx(shutters, (sx * (w * .76 + t), .24, h * (.38 - .19 * k)), (w * .36, .08, h * .11), (18, 0, 0), .02)
    bx(trim, (0, .17, h / 2 + t / 2), (w + 2.6 * t, .46, t), (0, 0, 0), .05)
    bx(trim, (0, .24, -h / 2 - t / 2), (w + 2.8 * t, .62, t), (0, 0, 0), .05)
    bx(trim, (0, .1, 0), (.13, .16, h), (0, 0, 0), .02)
    bx(trim, (0, .1, h * .14), (w, .16, .13), (0, 0, 0), .02)
    if flowers:
        bx("wood", (0, .62, -h / 2 - .55), (w + .5, .75, .6), (0, 0, 0), .06)
        rng = B.rng
        for mat, n, zz in (("green", 46, -.18), ("flower", 30, .05)):
            p = np.stack([rng.uniform(-w / 2 - .2, w / 2 + .2, n), rng.uniform(.3, 1.05, n), -h / 2 + zz + rng.uniform(-.3, .25, n)], -1) @ R.T + np.array([x, y, z])
            cards(B, mat, p, .26, rng)


def cards(B: Batch, mat: str, p: Arr, size: float, rng: np.random.Generator) -> None:
    """Random little leaf quads at points p."""
    n = len(p)
    a, b = rng.normal(size=(n, 3)), rng.normal(size=(n, 3))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b -= (a * b).sum(1, keepdims=True) * a
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    s = size * rng.uniform(.6, 1.25, (n, 1))
    v = np.stack([p - a * s, p - b * s * .55, p + a * s, p + b * s * .55], 1).reshape(-1, 3)
    B.raw(mat, v, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], np.repeat(rng.uniform(0, 1, n), 4))


def roof(B: Batch, at: tuple[float, float], w: float, d: float, z: float, h: float, mat: str, curve: float, wall: str, along_x: bool) -> None:
    """Steep, slightly swooping gable roof with individual tiles. Ridge along x when along_x."""
    L, S = (w, d) if along_x else (d, w)
    over, eave = .9, 1.1
    rng = B.rng

    def P(s: float) -> tuple[float, float]:         # s: 0 ridge .. 1 eave -> (out, up)
        return s * (S / 2 + eave), h * (1 - s) ** curve - .35 * s

    def put(m: str, t: float, out: float, up: float, size: tuple[float, float, float], tilt: float, yaw: float) -> None:
        sgn = 1 if out >= 0 else -1
        c = (at[0] + t, at[1] + out, z + up) if along_x else (at[0] - out, at[1] + t, z + up)
        B.box(m, c, size, (-sgn * tilt, 0, yaw) if along_x else (-sgn * tilt, 0, yaw + 90), .05)
    rows = max(7, int(math.hypot(S / 2 + eave, h) / .95))
    nt = int((L + 2 * over) / .95)
    for sgn in (-1, 1):
        for r in range(rows):
            s0, s1 = r / rows, (r + 1) / rows
            (o0, u0), (o1, u1) = P(s0), P(s1)
            ln, tilt = math.hypot(o1 - o0, u1 - u0), math.degrees(math.atan2(u0 - u1, o1 - o0))
            for k in range(nt + (r % 2)):
                t = -L / 2 - over + (k + .5 - .5 * (r % 2)) * (L + 2 * over) / nt
                put(mat, float(np.clip(t, -L / 2 - over + .3, L / 2 + over - .3)), sgn * (o0 + o1) / 2, (u0 + u1) / 2 + .10 + rng.uniform(-.03, .03), (.93 * (L + 2 * over) / nt, ln * 1.22, .17), tilt - 5, rng.uniform(-1.5, 1.5))
        # under-deck, hides the inside
        q = [P(s) for s in np.linspace(0, 1, 9)]
        v = [(t, sgn * o, z + u - .03) if along_x else (-sgn * o, t, z + u - .03) for o, u in q for t in (-L / 2 - over + .1, L / 2 + over - .1)]
        B.raw("wood", np.array(v) + [*at, 0], grid_faces(9, 2, False), .25)
        for e in (-1, 1):                            # barge boards
            for (o0, u0), (o1, u1) in zip(q[:-1], q[1:]):
                put("wood", e * (L / 2 + over), sgn * (o0 + o1) / 2, (u0 + u1) / 2 - .12, (.3, math.hypot(o1 - o0, u1 - u0) * 1.12, .55), math.degrees(math.atan2(u0 - u1, o1 - o0)), 0)
    for k in range(int((L + 2 * over) / 1.1)):
        put(mat, -L / 2 - over + .55 + k * 1.1, 0, h + .18, (1.16, .8, .42), 0, 0)
    pts = [P(s) for s in np.linspace(0, .99 * S / 2 / (S / 2 + eave), 8)]
    for e in (-1, 1):                                # gable walls
        ring = [(sg * o, u - .1) for sg, seq in ((-1, pts[::-1]), (1, pts[1:])) for o, u in seq]
        ring = [(-S / 2, -.4), *ring, (S / 2, -.4)]
        v = [(e * (L / 2), o, z + u) if along_x else (-o, e * (L / 2), z + u) for o, u in ring]
        B.raw(wall, np.array(v) + [*at, 0], [tuple(range(len(v)))], .25)


def house(seed: int, w: float, d: float, floors: int, shop: bool, rf: str) -> Batch:
    """Storybook town house: stone plinth, leaning upper floor, timbers, tiled roof, chimney, dormer, shopfront."""
    B = Batch()
    rng = np.random.default_rng(seed)
    B.rng = rng
    wall = f"wall{seed % 6}"
    trim = "white" if seed % 3 else "woodlight"
    fh, jut, z = 7.6, .55, 0.0
    B.box("stone", (0, 0, .5), (w + .7, d + .7, 1.3), (0, 0, 0), .18)
    for f in range(floors):
        j = jut * (f > 0)
        W, D = w + 2 * j, d + 2 * j
        B.box(wall, (0, 0, z + fh / 2), (W, D, fh), (0, 0, 0), .08)
        for sx in (-1, 1):
            for sy in (-1, 1):
                B.box("wood" if f else "stone", (sx * W / 2, sy * D / 2, z + fh / 2), (.75, .75, fh), (0, 0, 0), .09)
        if f:
            B.box("wood", (0, 0, z + .05), (W + .7, D + .7, .55), (0, 0, 0), .09)
            for x in np.arange(-w / 2 + .8, w / 2, 1.7):
                B.box("wood", (x, D / 2 - .1, z - .45), (.4, 1.3, .5), (0, 0, 0), .06)
            if seed % 2 == 0:                       # crossed timbers
                for sx in (-1, 1):
                    B.box("wood", (sx * (W / 2 - 1.3), D / 2 + .05, z + fh / 2), (.38, .3, fh * 1.02), (0, sx * 20, 0), .05)
                    B.box("wood", (sx * W / 2, -D / 4, z + fh / 2), (.3, .38, fh), (20, 0, 0), .05)
        nw = max(2, int(W / 5.2))
        if f or not shop:
            for i in range(nw):
                x = (i - (nw - 1) / 2) * W / nw
                if f == 0 and i == nw // 2:
                    door(B, x, D / 2, trim, ("teal", "red", "wood")[seed % 3])
                else:
                    window(B, x, D / 2, z + fh * .55, 2.0, 3.3, 0, trim, f > 0 and rng.random() < .7, ("teal", "wood", None)[seed % 3])
        for s in (-1, 1):
            for y in (-D / 4, D / 4):
                if rng.random() < .75:
                    window(B, s * W / 2, y, z + fh * .55, 1.8, 3.0, -90 * s, trim, False, None)
        z += fh
    if shop:
        shopfront(B, w, d, seed)
    along = seed % 3 == 0
    h = (w if not along else d) * .62 + 1.5
    roof(B, (0, 0), w + 2 * jut * (floors > 1), d + 2 * jut * (floors > 1), z, h, rf, 1.22, wall, along)
    if not along:
        window(B, 0, (d / 2 + jut * (floors > 1)), z + h * .34, 1.8, 2.6, 0, trim, False, None)
    cx, cy = (w * .28, -d * .2)
    B.box("stone", (cx, cy, z + h * .62), (1.7, 1.7, h * .95), (0, 0, 0), .12)
    B.box("stone", (cx, cy, z + h * 1.10), (2.15, 2.15, .45), (0, 0, 0), .1)
    B.cyl("roof0", [(.42, 0), (.36, 1.0)], (cx, cy, z + h * 1.12), 12)
    return B


def door(B: Batch, x: float, y: float, trim: str, color: str) -> None:
    B.box(color, (x, y + .1, 3.9), (3.0, .3, 6.2), (0, 0, 0), .05)
    for zz in (2.6, 5.0):
        B.box(color, (x, y + .28, zz), (2.1, .14, 1.9), (0, 0, 0), .06)
    for s in (-1, 1):
        B.box(trim, (x + s * 1.75, y + .2, 3.9), (.5, .6, 6.7), (0, 0, 0), .07)
    B.box(trim, (x, y + .25, 7.15), (4.5, .9, .5), (0, 0, 0), .07)
    B.box("lamp", (x + 2.6, y + .6, 5.8), (.45, .45, .75), (0, 0, 0), .06)
    B.box("iron", (x + 2.6, y + .6, 6.3), (.65, .65, .2), (0, 0, 0), .05)
    B.cyl("iron", [(.0, 0), (.14, .05), (.14, .2), (0, .25)], (x - 1.0, y + .42, 3.7), 10)
    for k in range(2):
        B.box("stone", (x, y + .9 + .7 * (1 - k), .25 + .4 * k), (4.6 - .6 * k, 1.5, .5), (0, 0, 0), .08)


def shopfront(B: Batch, w: float, d: float, seed: int) -> None:
    """Big bay windows, striped awning, blank sign board, goods outside."""
    y = d / 2
    col = ("teal", "red", "wood", "pinkcloth")[seed % 4]
    B.box(col, (0, y + .15, 1.5), (w - .8, .5, 2.2), (0, 0, 0), .07)
    door(B, 0, y + .1, "white", col)
    for s in (-1, 1):
        ww = w / 2 - 3.2
        window(B, s * (w / 2 - ww / 2 - .7), y + .1, 4.4, ww, 3.6, 0, "white", False, None)
    n = int(w / 1.05)
    for k in range(n):
        x = -w / 2 + (k + .5) * w / n
        m = col if k % 2 else "cream"
        B.box(m, (x, y + 1.75, 7.55), (w / n * .995, 3.6, .14), (-24, 0, 0), .03)
        B.cyl(m, [(w / n * .49, 0), (w / n * .49, .1)], (x, y + 3.42, 6.72), 14)
        B.box(m, (x, y + 3.42, 6.72), (w / n * .98, .1, .7), (0, 0, 0), .03)
    B.box("wood", (0, y + .45, 9.1), (w * .62, .5, 1.7), (0, 0, 0), .12)
    B.box("cream", (0, y + .68, 9.1), (w * .57, .14, 1.25), (0, 0, 0), .06)
    rng = B.rng
    for s in (-1, 1):
        B.box("woodlight", (s * w * .33, y + 1.9, .95), (2.4, 1.5, 1.1), (0, 0, 0), .06)
        p = np.stack([rng.uniform(-1.1, 1.1, 90) + s * w * .33, rng.uniform(-.65, .65, 90) + y + 1.9, rng.uniform(1.4, 2.5, 90)], -1)
        cards(B, "green", p[:60], .32, rng)
        cards(B, "flower", p[60:] + [0, 0, .25], .28, rng)


def tower(B: Batch, x: float, y: float, r: float, h: float, mat: str, rf: str, windows: int) -> None:
    B.cyl(mat, [(r * 1.18, 0), (r * 1.08, 2), (r, 3), (r * .96, h - 2), (r * 1.18, h), (r * 1.18, h + 1.6)], (x, y, 0), 28)
    for k in range(14):
        a = k / 14 * 2 * math.pi
        B.box(mat, (x + r * 1.12 * math.cos(a), y + r * 1.12 * math.sin(a), h + 2.1), (.7, 1.1, 1.3), (0, 0, math.degrees(a)), .1)
    H = r * 3.4
    for i in range(16):                              # rings of shingles on a flared cone
        s0, s1 = i / 16, (i + 1) / 16
        r0, r1 = r * 1.45 * s0 ** 1.15, r * 1.45 * s1 ** 1.15
        n = max(6, int(r1 * 6.3 / .95))
        for k in range(n):
            a = (k + .5 * (i % 2)) / n * 2 * math.pi
            rm = (r0 + r1) / 2
            B.box(rf, (x + rm * math.cos(a), y + rm * math.sin(a), h + 1.8 + H * (1 - (s0 + s1) / 2)), (6.3 * r1 / n, math.hypot(r1 - r0, H / 16) * 1.25, .2),
                  (-math.degrees(math.atan2(H / 16, r1 - r0)) + 5, 0, math.degrees(a) - 90), .05)
    B.cyl("iron", [(.14, 0), (.05, 4.5)], (x, y, h + 1.6 + H), 8)
    B.box("banner", (x + 1.3, y, h + 1.6 + H + 3.6), (2.5, .08, 1.3), (0, 0, 0), .02)
    for k in range(windows):
        a = math.pi / 2 + (k % 3 - 1) * .8
        zz = h * (.3 + .2 * k) if h * (.3 + .2 * k) < h - 4 else h * .5
        window(B, x + r * .97 * math.cos(a), y + r * .97 * math.sin(a), zz, 1.2, 2.8, math.degrees(a) - 90, "stone", False, None)


def castle() -> Batch:
    """Dark hero castle for aura stories."""
    B = Batch()
    st, rf = "stonedark", "roof5"
    for x, y, r, h in ((-24, 16, 5, 24), (24, 16, 5, 24), (-26, -18, 5.5, 30), (26, -18, 5.5, 30), (-9, -6, 4.5, 44), (11, -12, 6, 56), (-7, 18, 3.6, 20), (7, 18, 3.6, 20)):
        tower(B, x, y, r, h, st, rf, 4)
    for x0, y0, x1, y1 in ((-24, 16, -7, 18), (7, 18, 24, 16), (-24, 16, -26, -18), (24, 16, 26, -18), (-26, -18, 26, -18)):
        L, a = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
        B.box(st, ((x0 + x1) / 2, (y0 + y1) / 2, 7), (L, 3, 14), (0, 0, a), .15)
        for k in range(int(L / 2.4)):
            t = (k + .5) / int(L / 2.4)
            B.box(st, (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 14.6), (1.3, 3.3, 1.6), (0, 0, a), .12)
    B.box(st, (0, -8, 13), (34, 18, 26), (0, 0, 0), .2)
    roof(B, (0, -8), 34, 18, 26, 13, rf, 1.2, st, True)
    for x in (-11, -4, 4, 11):
        window(B, x, 1, 15, 2.2, 8.5, 0, "stone", False, None)
    B.box(st, (0, 18.5, 11), (11, 4, 7), (0, 0, 0), .2)           # gatehouse over an open arch
    for s in (-1, 1):
        B.box("banner", (s * 7, 22, 12), (2.6, .12, 8), (0, 0, 0), .03)
        B.box("banner", (s * 16, 1.3, 15), (2.6, .12, 11), (0, 0, 0), .03)
    for k in range(11):
        B.box("iron", (-3.3 + .66 * k, 18.5, 5.2), (.2, .2, 5.0), (0, 0, 0), .03)
    return B


def school() -> Batch:
    """Three-wing school with a clock tower."""
    B = Batch()
    w0 = "wall0"
    for cx, cy, w, d in ((0, 0, 44, 15), (-27, 6, 15, 27), (27, 6, 15, 27)):
        B.box("stone", (cx, cy, .6), (w + .8, d + .8, 1.5), (0, 0, 0), .15)
        B.box(w0, (cx, cy, 8.2), (w, d, 15.6), (0, 0, 0), .1)
        for z in (1.5, 8.3, 15.9):
            B.box("white", (cx, cy, z), (w + .6, d + .6, .45), (0, 0, 0), .08)
        for f in (4.9, 12.0):
            n = int(w / 4.4)
            for i in range(n):
                x = cx + (i - (n - 1) / 2) * w / n
                if abs(x) > 5.5:
                    window(B, x, cy + d / 2, f, 2.3, 4.0, 0, "white", f > 10 and i % 2 == 0, None)
        if abs(cx) > 1:
            for s in (-1, 1):
                for f in (4.9, 12.0):
                    for y in (-8, -2, 4, 9.5):
                        if s * cx > 0 or cy + y > 9:
                            window(B, cx + s * w / 2, cy + y, f, 2.1, 3.8, -90 * s, "white", False, None)
        roof(B, (cx, cy), w, d, 16, 8, "roof1", 1.15, w0, abs(cx) < 1)
    B.box(w0, (0, 6.5, 15), (11, 8, 29), (0, 0, 0), .12)
    for z in (16, 24, 29.5):
        B.box("white", (0, 6.5, z), (11.7, 8.7, .5), (0, 0, 0), .08)
    roof(B, (0, 6.5), 11, 8, 29.8, 9, "roof1", 1.3, w0, False)
    R = [(3.0, 0), (3.0, .45), (2.7, .5), (2.7, .3)]
    a = np.arange(40) / 40 * 2 * math.pi
    for m, r, y in (("wood", 3.0, 10.72), ("cream", 2.65, 10.86)):
        v = [(r * math.cos(t), yy, 26 + r * math.sin(t)) for yy in (10.4, y) for t in a]
        B.raw(m, np.array(v), grid_faces(2, 40, True) + [tuple(range(40)), tuple(range(40, 80))[::-1]], .25)
    del R
    for k in range(12):
        t = k / 12 * 360
        B.box("iron", (2.2 * math.sin(math.radians(t)), 10.95, 26 + 2.2 * math.cos(math.radians(t))), (.18, .1, .6), (0, t, 0), .02)
    B.box("iron", (.55, 11.0, 26.5), (.24, .1, 1.6), (0, 48, 0), .03)
    B.box("iron", (-.3, 11.02, 26.95), (.17, .1, 2.2), (0, -14, 0), .03)
    for s in (-1, 1):
        door(B, s * 1.6, 10.5, "white", "teal")
        B.cyl("white", [(.75, 0), (.75, .5), (.52, .7), (.48, 8), (.75, 8.4), (.75, 8.9)], (s * 5.2, 14, 0), 20)
    roof(B, (0, 13.0), 12, 5, 9, 3.6, "roof1", 1.1, "white", False)
    for k in range(4):
        B.box("stone", (0, 14.5 + 1.1 * k, .9 - .25 * k), (13 + k, 3, .5), (0, 0, 0), .08)
    return B


def lamp_post() -> Batch:
    B = Batch()
    B.cyl("iron", [(.55, 0), (.5, .5), (.24, .9), (.16, 2), (.13, 8.6), (.3, 8.8), (.12, 9.1)], (0, 0, 0), 14)
    B.cyl("lamp", [(.34, 0), (.55, 1.25)], (0, 0, 9.15), 6)
    B.cyl("iron", [(.75, 0), (.5, .35), (.1, .75), (.0, 1.1)], (0, 0, 10.4), 6)
    for k in range(6):
        a = k / 6 * 2 * math.pi
        B.box("iron", (.46 * math.cos(a), .46 * math.sin(a), 9.78), (.08, .08, 1.35), (0, 0, 60 * k), .01)
    B.box("iron", (0, 0, 7.6), (1.9, .12, .12), (0, 0, 0), .03)
    return B


def tree(seed: int, kind: str) -> Batch:
    """Trunk that forks into branches, leaf cards gathered in cloud-like clumps."""
    B = Batch()
    rng = np.random.default_rng(seed)
    B.rng = rng
    if kind == "pine":
        B.cyl("bark", [(.75, 0), (.45, 2), (.1, 17)], (0, 0, 0), 10)
        for i in range(9):
            z, r = 3.2 + i * 1.75, 5.2 * (1 - i / 9.6)
            n = int(420 * (r / 5.2) ** 1.4) + 30
            a, q = rng.uniform(0, 6.283, n), np.sqrt(rng.uniform(.03, 1, n)) * r
            cards(B, "pine", np.stack([q * np.cos(a), q * np.sin(a), z - q * .42 + rng.uniform(-.2, .25, n)], -1), .55, rng)
        return B
    H = rng.uniform(5.5, 7)
    clumps = [(np.array([0, 0, H + 4.5]), 3.6)]
    limb(B, [(0, 0, -.3), (.2, .1, H * .4), (-.1, .2, H * .8), (0, 0, H + 3)], .85, .3)
    for k in range(7):
        a = k / 7 * 6.283 + rng.uniform(-.3, .3)
        r, z = rng.uniform(3.0, 4.8), H + rng.uniform(1.0, 4.2)
        e = np.array([r * math.cos(a), r * math.sin(a), z])
        limb(B, [(0, 0, H * rng.uniform(.55, .85)), tuple(e * [.45, .45, .8]), tuple(e)], .38, .1)
        clumps.append((e + [0, 0, .5], rng.uniform(2.3, 3.1)))
    for c, r in clumps:
        n = int(300 * r)
        u = rng.normal(size=(n, 3))
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        cards(B, kind, c + u * r * rng.uniform(.78, 1.05, (n, 1)) * [1, 1, .72], .34, rng)
    return B


def limb(B: Batch, pts: list[tuple[float, float, float]], r0: float, r1: float) -> None:
    p = catmull(pts, 12)
    a = np.arange(9) / 9 * 2 * math.pi
    T = np.gradient(p, axis=0)
    S = np.cross(T, [.3, 1, .1])
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    O = np.cross(S, T)
    O /= np.linalg.norm(O, axis=1, keepdims=True)
    r = np.linspace(r0, r1, 12)
    v = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * S[:, None] + np.sin(a)[None, :, None] * O[:, None])
    B.raw("bark", v.reshape(-1, 3), grid_faces(12, 9, True), .25)


def torii() -> Batch:
    B = Batch()
    for s in (-1, 1):
        B.cyl("red", [(.62, 0), (.5, 11)], (s * 4.6, 0, 0), 18)
        B.cyl("stonedark", [(.95, 0), (.85, 1.2), (.65, 1.3)], (s * 4.6, 0, 0), 18)
    B.box("red", (0, 0, 8.6), (11.4, .6, .8), (0, 0, 0), .06)
    for k in range(13):
        x = -7 + k * 14 / 12
        B.box("red", (x, 0, 11.1 + .016 * x * x), (1.25, .9, .8), (0, -math.degrees(.032 * x), 0), .05)
        B.box("iron", (x, 0, 11.75 + .016 * x * x), (1.3, 1.4, .45), (0, -math.degrees(.032 * x), 0), .05)
    return B


def shrine() -> Batch:
    """Two-tier red pagoda hall on a stone terrace."""
    B = Batch()
    for k in range(3):
        B.box("stone", (0, 0, .4 + .7 * k), (30 - 2.4 * k, 26 - 2.4 * k, .9), (0, 0, 0), .1)
    for k in range(5):
        B.box("stone", (0, 13.6 + .9 * (4 - k), .2 + .42 * k), (9, 1.3, .5), (0, 0, 0), .06)
    z = 2.3
    for w, d, h, over in ((18, 14, 8, 4.5), (11, 8.5, 6, 3.6)):
        B.box("cream", (0, 0, z + h / 2), (w - 1, d - 1, h), (0, 0, 0), .05)
        for i in range(5):
            for y in (-d / 2, d / 2):
                B.cyl("red", [(.45, 0), (.42, h)], ((i / 4 - .5) * w, y, z), 14)
        for y in (-d / 4, d / 4):
            for x in (-w / 2, w / 2):
                B.cyl("red", [(.45, 0), (.42, h)], (x, y, z), 14)
        for i in (0, 1, 2, 3):
            B.box("glass", ((i / 4 - .375) * w, d / 2 - .38, z + h * .45), (w / 4 - 1.3, .2, h * .62), (0, 0, 0), .02)
            for t in (-1, 0, 1):
                B.box("wood", ((i / 4 - .375) * w + t * (w / 4 - 1.3) / 3, d / 2 - .24, z + h * .45), (.12, .12, h * .62), (0, 0, 0), .02)
        B.box("red", (0, 0, z + h - .2), (w + 1, d + 1, .8), (0, 0, 0), .08)
        z += h
        rows, H = 9, (w + d) * .14
        for r in range(rows):                       # hipped roof, corners swept up
            t0, t1 = r / rows, (r + 1) / rows
            k0, k1 = 1 - .62 * t0, 1 - .62 * t1
            for W, D, yaw in ((w / 2 + over, d / 2 + over, 0), (d / 2 + over, w / 2 + over, 90)):
                n = max(4, int(2 * W * k0 / 1.05))
                for sg in (-1, 1):
                    for i in range(n):
                        a = (i + .5) / n * 2 - 1
                        out, up = D * (k0 + k1) / 2, H * ((t0 + t1) / 2) ** 1.5 + 1.5 * (1 - t0) * abs(a) ** 4
                        c = rotm((0, 0, yaw)) @ np.array([a * W * (k0 + k1) / 2, sg * out, up])
                        B.box("roof1", (c[0], c[1], z + c[2]), (2 * W * k0 / n * .97, D * (k0 - k1) * 1.35, .28), (-sg * (16 + 26 * t0), -sg * 0, yaw), .06)
        B.box("roof1", (0, 0, z + H * .45), ((w + 2 * over) * .44, (d + 2 * over) * .44, H * 1.0), (0, 0, 0), .3)
        z += H * .80
    for s in (-1, 1):
        B.box("roof1", (s * 2.2, 0, z + .8), (4.6, .9, .9), (0, -s * 10, 0), .15)
    return B


def gazebo() -> Batch:
    B = Batch()
    B.cyl("stone", [(6.2, 0), (6.0, 1.0)], (0, 0, 0), 8)
    for k in range(8):
        a = k / 8 * 2 * math.pi
        B.cyl("white", [(.32, 0), (.26, 7.5)], (5.2 * math.cos(a), 5.2 * math.sin(a), 1), 12)
        if k % 4 != 1:
            b = a + math.pi / 8
            B.box("white", (4.9 * math.cos(b), 4.9 * math.sin(b), 3.2), (.16, 3.9, .25), (0, 0, math.degrees(b)), .04)
            B.box("white", (4.9 * math.cos(b), 4.9 * math.sin(b), 1.9), (.12, 3.9, 1.6), (0, 0, math.degrees(b)), .04)
    B.cyl("roof2", [(6.9, 0), (6.9, .4), (4.2, 2.2), (1.6, 4.4), (.3, 6.0), (.45, 6.4), (0, 7.3)], (0, 0, 8.4), 8)
    return B


def big_wheel() -> Batch:
    """Ferris wheel with twelve little cabins, facing +Y."""
    B = Batch()
    R, hub = 17.0, 20.5
    a = np.arange(48) / 48 * 2 * math.pi
    for y in (-1.6, 1.6):
        for r in (R, R - 1.6):
            for t in a:
                B.box("white", (r * math.cos(t), y, hub + r * math.sin(t)), (.28, .28, 2 * math.pi * r / 48 * 1.05), (0, -math.degrees(t), 0), .05)
        for k in range(12):
            t = k / 12 * 2 * math.pi
            B.box("white", (R / 2 * math.cos(t), y, hub + R / 2 * math.sin(t)), (R, .2, .2), (0, -math.degrees(t), 0), .04)
            B.box("lamp", (R * math.cos(t + .26), y * 1.2, hub + R * math.sin(t + .26)), (.5, .3, .5), (0, 0, 0), .1)
        for s in (-1, 1):
            B.box("teal", (s * 4.6, y * 2, hub / 2), (.8, .8, hub * 1.03), (0, -s * 24, 0), .1)
    B.box("red", (0, 0, hub), (2.4, 7.4, 2.4), (0, 45, 0), .3)
    for k in range(12):
        t = k / 12 * 2 * math.pi
        x, z = R * math.cos(t), hub + R * math.sin(t) - 1.9
        m = ("red", "teal", "pinkcloth", "cream")[k % 4]
        B.cyl(m, [(.9, -1.5), (1.5, -1.0), (1.5, .1)], (x, 0, z), 14)
        B.cyl(m, [(1.75, 1.35), (1.1, 1.9), (0, 2.1)], (x, 0, z), 14)
        for s in (-1, 1):
            B.box("iron", (x + s * 1.3, 0, z + .7), (.12, .12, 1.5), (0, 0, 0), .02)
    B.box("woodlight", (0, 0, .4), (14, 7, .8), (0, 0, 0), .1)
    return B


def tent(color: str) -> Batch:
    """Striped fair tent."""
    B = Batch()
    n = 16
    for k in range(n):
        m = color if k % 2 else "cream"
        a0, a1 = k / n * 2 * math.pi, (k + 1) / n * 2 * math.pi
        prof = [(4.2, 0), (4.2, 4.6), (5.0, 4.4), (5.0, 5.0), (2.4, 7.0), (.9, 9.0), (0, 11)]
        v = [(r * math.cos(t), r * math.sin(t), z) for r, z in prof for t in (a0, a1)]
        B.raw(m, np.array(v), grid_faces(len(prof), 2, False), .25)
    B.cyl("wood", [(.1, 0), (.06, 2.4)], (0, 0, 10.8), 8)
    B.box("banner", (.9, 0, 12.6), (1.7, .08, .9), (0, 0, 0), .02)
    return B


def parasol() -> Batch:
    B = Batch()
    B.cyl("white", [(.12, 0), (.1, 6.5)], (0, 0, 0), 8)
    n = 12
    for k in range(n):
        a0, a1 = k / n * 2 * math.pi, (k + 1) / n * 2 * math.pi
        v = [(0, 0, 6.9), (3.6 * math.cos(a0), 3.6 * math.sin(a0), 5.5), (3.6 * math.cos(a1), 3.6 * math.sin(a1), 5.5)]
        B.raw("red" if k % 2 else "cream", np.array(v), [(0, 1, 2)], .25)
    B.box("teal", (2.6, 1, .35), (1.9, 5, .3), (0, 0, 12), .1)
    B.box("cream", (-2.8, .5, .35), (1.9, 5, .3), (0, 0, -8), .1)
    return B


def bridge(L: float) -> Batch:
    """Little arched plank bridge along +X."""
    B = Batch()
    n = int(L / .95)
    for k in range(n):
        x = (k + .5) / n * 2 - 1
        B.box("woodlight", (x * L / 2, 0, 2.3 * (1 - x * x) + .2), (.9, 7.5, .3), (0, math.degrees(math.atan(9.2 * x / L)), 0), .05)
        if k % 3 == 1:
            for s in (-1, 1):
                B.box("wood", (x * L / 2, s * 3.5, 2.3 * (1 - x * x) + 1.5), (.35, .35, 2.8), (0, 0, 0), .05)
        for s in (-1, 1):
            B.box("wood", (x * L / 2, s * 3.5, 2.3 * (1 - x * x) + 2.8), (1.1, .4, .35), (0, math.degrees(math.atan(9.2 * x / L)), 0), .05)
    return B


def fountain() -> Batch:
    B = Batch()
    B.cyl("stone", [(8.4, 0), (8.4, .6), (7.6, .7), (7.6, 2.1), (8.0, 2.3), (8.0, 2.7), (7.0, 2.7), (7.0, 1.0)], (0, 0, 0), 48)
    B.cyl("water", [(7.05, 2.1), (7.05, 2.15)], (0, 0, 0), 48)
    B.cyl("stone", [(1.6, 0), (1.2, 2.5), (.8, 4.5), (3.9, 5.6), (4.1, 6.1), (3.6, 6.0)], (0, 0, 0), 36)
    B.cyl("water", [(3.65, 5.8), (3.65, 5.85)], (0, 0, 0), 36)
    B.cyl("stone", [(.7, 5.6), (.5, 8), (1.9, 8.9), (2.0, 9.3), (1.7, 9.2), (.3, 9.1), (.5, 10.4), (0, 11.2)], (0, 0, 0), 28)
    return B


def bench() -> Batch:
    B = Batch()
    for k in range(4):
        B.box("woodlight", (0, -.5 + .42 * k, 1.75), (5.4, .36, .18), (0, 0, 0), .04)
        if k < 3:
            B.box("woodlight", (0, -.85 - .06 * k, 2.3 + .5 * k), (5.4, .16, .38), (8, 0, 0), .04)
    for s in (-1, 1):
        B.box("iron", (s * 2.3, 0, .85), (.2, 1.7, 1.7), (0, 0, 0), .05)
        B.box("iron", (s * 2.3, -.95, 2.4), (.2, .2, 2.0), (8, 0, 0), .05)
    return B


def lighthouse() -> Batch:
    B = Batch()
    for k in range(6):
        r0, r1 = 4.2 - .33 * k, 4.2 - .33 * (k + 1)
        B.cyl("red" if k % 2 else "white", [(r0, 0), (r1, 4.4)], (0, 0, 4.4 * k), 32)
    B.cyl("iron", [(3.1, 0), (3.1, .4)], (0, 0, 26.4), 24)
    B.cyl("lamp", [(1.5, 0), (1.5, 2.8)], (0, 0, 26.8), 16)
    B.cyl("roof0", [(2.3, 0), (1.2, 1.4), (0, 2.6)], (0, 0, 29.6), 24)
    return B


def boat() -> Batch:
    B = Batch()
    t = np.linspace(-1, 1, 15)
    for m, k, z in (("white", 1.0, 0), ("red", .9, -.5)):
        w = 1.9 * k * np.clip(1 - np.abs(t) ** 2.6, 0, 1) ** .7 + .03
        prof = [(1.0, 1.1), (.95, .5), (.6, -.1), (0, -.35), (-.6, -.1), (-.95, .5), (-1.0, 1.1)]
        v = [(t[i] * 5, a * w[i], b + z + .7 * t[i] ** 2) for i in range(15) for a, b in prof]
        B.raw(m, np.array(v), grid_faces(15, 7, False), .25)
    B.cyl("wood", [(.14, 0), (.09, 9)], (.4, 0, .3), 8)
    B.raw("cream", np.array([(.5, 0, 1.6), (.5, 0, 8.8), (-3.7, .5, 1.8), (-1.3, .7, 4.6)]), [(0, 2, 3), (0, 3, 1)], .25)
    return B


# ------------------------------------------------------------------ layout
ROADS: dict[str, tuple[list[tuple[float, float]], float]] = {
    "market": ([(0, -22), (4, -50), (-4, -80), (6, -112), (24, -132), (52, -140)], 13), "castle": ([(0, 22), (-4, 44), (4, 66), (22, 88), (16, 106), (0, 116), (0, 126)], 11),
    "school": ([(-22, 0), (-50, 4), (-80, -2), (-103, 0)], 13), "hill": ([(22, 0), (50, -5), (80, 2), (108, -4)], 12),
    "shrine": ([(-50, 4), (-60, 34), (-78, 60), (-92, 80)], 8), "fair": ([(-5, -94), (-16, -102), (-30, -108)], 8), "lake": ([(-8, -66), (-26, -60), (-48, -66)], 8),
    "harbour": ([(50, -5), (62, -36), (66, -70), (80, -104), (52, -140)], 11), "cape": ([(66, -70), (88, -78), (108, -86), (126, -98)], 7), "woods": ([(80, 2), (88, 30), (92, 62), (104, 84)], 7)}
LANES = ("castle", "shrine", "lake", "woods", "fair", "cape")                                      # pale garden paths, no kerbs
ROOFS = {"market": "roof0", "school": "roof1", "hill": "roof2", "harbour": "roof3", "castle": "roof4"}   # one roof colour per district
CASTLE, SHRINE, LAKE, CAPE, SCHOOL = (0.0, 158.0), (-98.0, 100.0), (-78.0, -72.0), (134.0, -104.0), (-122.0, 0.0)
RIVER = [(30, 133), (48, 104), (74, 78), (96, 56), (128, 46), (158, 50), (215, 60)]
LAVENDER = (128.0, -34.0, 30.0)
FAIR = (-42.0, -112.0)


def river_path() -> Arr:
    return catmull([(a, b, 0) for a, b in RIVER], 160)[:, :2]


def terrain(x: Arr, y: Arr) -> Arr:
    """Height of the island: a flat town, a castle on cliffs, a river, a lake, soft hills and wide beaches."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    zero = 0 * x
    r = np.hypot(x, (y - 12) * .93)
    edge = 176 + 13 * noise(x, y, zero, .022, 3) + 6 * noise(x, y, zero, .06, 4)
    edge = np.maximum(edge, 176 - 1.2 * np.hypot(x - CAPE[0], y - CAPE[1]))
    isl = smooth(edge, edge - 34, r)
    k = np.clip(((x - 92) * (CAPE[0] - 92) + (y + 74) * (CAPE[1] + 74)) / ((CAPE[0] - 92) ** 2 + (CAPE[1] + 74) ** 2), 0, 1)     # headland reaching out to the lighthouse
    cape = smooth(36, 12, np.hypot(x - 92 - k * (CAPE[0] - 92), y + 74 - k * (CAPE[1] + 74)) + 3 * noise(x, y, zero, .12, 44))
    z = -7 + (7 + GROUND_Z) * np.maximum(isl, cape)
    roll = smooth(112, 138, np.hypot(x, y)) * smooth(.9, 1, isl) * np.maximum(0, 3.0 + 4.5 * noise(x, y, zero, .035, 8))
    for cx, cy, rad in ((*SCHOOL, 44), (*SHRINE, 30), (*CAPE, 30), (*LAKE, 40), (LAVENDER[0], LAVENDER[1], 34), (52, -140, 26), (*FAIR, 30)):
        roll = roll * smooth(rad * .8, rad * 1.4, np.hypot(x - cx, y - cy))
    z = z + roll
    d = np.hypot(x - CASTLE[0], (y - CASTLE[1]) * 1.08) + 4.5 * noise(x, y, zero, .09, 12) + 2 * noise(x, y, zero, .3, 13)
    ramp = smooth(13, 6, np.abs(x)) * smooth(150, 122, y)                         # gentle way up to the gate
    crag = 11 * smooth(56, 51, d) + 11 * smooth(47, 42, d)
    slope = 22 * smooth(96, 124, y)
    z = z + np.where(d < 75, crag * (1 - ramp) + np.maximum(slope, crag * 0) * ramp, 0)
    lake = np.hypot((x - LAKE[0]) / 1.25, y - LAKE[1]) + 3 * noise(x, y, zero, .07, 21)
    z = np.minimum(z, np.where(lake < 30, -3.2 + 5.2 * smooth(17, 25, lake) + 30 * smooth(25, 30, lake), 99))
    p = river_path()[::2]
    near = (x > 15) & (y > 30) & (y < 150)
    if near.any():
        dr = np.hypot(x[near][..., None] - p[:, 0], y[near][..., None] - p[:, 1]).min(-1) + .8 * noise(x[near], y[near], 0 * x[near], .2, 31)
        z[near] = np.minimum(z[near], -2.9 + 5 * smooth(3, 8.5, dr) + 40 * smooth(8.5, 14, dr))
    return z


def height(x: float, y: float) -> float:
    return float(terrain(np.array([x]), np.array([y]))[0])


def island(M: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    n = 560
    g = np.linspace(-235, 235, n)
    X, Y = np.meshgrid(g, g)
    Z = terrain(X, Y)
    me = bpy.data.meshes.new("island")
    me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], grid_faces(n, n, False))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(M["ground"])
    col.objects.link(bpy.data.objects.new("island", me))
    far = np.array([300, 500, 1000, 2500.0])
    g = np.concatenate([-far[::-1], np.linspace(-235, 235, 300), far])
    X, Y = np.meshgrid(g, g)
    me = bpy.data.meshes.new("sea")
    me.from_pydata(np.stack([X, Y, 0 * X + WATER_Z], -1).reshape(-1, 3).tolist(), [], grid_faces(len(g), len(g), False))
    me.attributes.new("depth", "FLOAT", "POINT").data.foreach_set("value", np.clip(WATER_Z - terrain(X, Y), 0, 9).ravel().astype(np.float32))
    me.materials.append(M["sea"])
    col.objects.link(bpy.data.objects.new("sea", me))


def road_path(name: str) -> tuple[Arr, Arr, float]:
    pts, w = ROADS[name]
    p = catmull([(a, b, 0) for a, b in pts], 40 * (len(pts) - 1))[:, :2]
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    return p, np.stack([-t[:, 1], t[:, 0]], -1), w


def roads(B: Batch) -> None:
    for i, name in enumerate(ROADS):
        p, n, w = road_path(name)
        off = np.linspace(-w / 2, w / 2, 7)
        v = p[:, None] + n[:, None] * off[:, None]
        z = np.maximum(terrain(v[..., 0], v[..., 1]).max(1, keepdims=True), GROUND_Z if name == "woods" else -9) + .10 + .015 * i + .10 * (1 - (off / (w / 2)) ** 2)
        B.raw("path" if name in LANES else "road", np.concatenate([v, z[..., None]], -1).reshape(-1, 3), grid_faces(len(p), 7, False), .25)
        if name in LANES:
            continue
        for s in (-1, 1):                            # kerb stones
            for a, b in zip(p[::3], n[::3]):
                q = a + b * s * (w / 2 + .3)
                if clear(q, name, .2):
                    B.box("stone", (*q, GROUND_Z + .12), (.75, 1.5, .55), (0, 0, math.degrees(math.atan2(b[1], b[0]))), .1)
    a = np.arange(64) / 64 * 2 * math.pi
    B.raw("plaza", np.array([(r * math.cos(t), r * math.sin(t), GROUND_Z + .24) for r in (.1, 24) for t in a]), grid_faces(2, 64, True), .25)


def clear(q: Arr, skip: str, margin: float) -> bool:
    """True when q is off every road (except skip) and off the plaza."""
    if math.hypot(*q) < 24 + margin:
        return False
    return all(np.hypot(*(road_path(n)[0][::4] - q).T).min() > ROADS[n][1] / 2 + margin for n in ROADS if n != skip)


def put(proto: list[bpy.types.Object], at: tuple[float, float, float], yaw: float, s: float, col: bpy.types.Collection) -> None:
    for o in proto:
        d = bpy.data.objects.new(o.name, o.data)
        d.location, d.rotation_euler, d.scale = at, (0, 0, math.radians(yaw)), (s, s, s)
        col.objects.link(d)


def build_world() -> None:
    M = palette()
    sc = bpy.context.scene
    lib = bpy.data.collections.new("prototypes")     # source meshes, never rendered
    col = bpy.data.collections.new("town")
    sc.collection.children.link(col)
    sm = ("bark", "ground", "water", "rock", "falls")

    def proto(name: str, b: Batch) -> list[bpy.types.Object]:
        return b.objects(name, M, lib, sm)
    island(M, col)
    R = Batch()
    roads(R)
    for cx, cy, r in ((-93, 0, 13), (*SHRINE, 23), (52, -140, 10), (*FAIR, 19)):                # paved squares: school yard, shrine court, pier head
        a = np.arange(64) / 64 * 2 * math.pi
        R.raw("plaza", np.array([(cx + q * math.cos(t), cy + q * math.sin(t), GROUND_Z + .2) for q in (.1, r) for t in a]), grid_faces(2, 64, True), .25)
    R.objects("roads", M, col, ("road", "path", "plaza"))
    rng = np.random.default_rng(6)
    sizes = [(13, 12, 2), (16, 13, 2), (12, 12, 3), (18, 14, 2), (14, 12, 3)]
    built = {(nm, shop): [proto(f"{nm}{i}{shop}", house(i * 2 + len(nm) + 10 * shop, *z, shop, rf)) for i, z in enumerate(sizes)]
             for nm, rf in ROOFS.items() for shop in ((True,) if nm in ("market", "harbour") else (False,))}
    trees = {k: [proto(f"{k}{i}", tree(i * 5 + j, k)) for i in range(3)] for j, k in enumerate(("sakura", "green", "pine"))}
    lamp, seat = proto("lamp", lamp_post()), proto("bench", bench())
    taken: list[tuple[float, float, float]] = [(-122, 0, 36), (-93, 0, 15), (*CASTLE, 44), (*SHRINE, 24), (*LAKE, 34), (*CAPE, 12), (*LAVENDER[:2], LAVENDER[2]), (52, -140, 12), (*FAIR, 20)]
    water_way = river_path()

    def free(x: float, y: float, r: float) -> bool:
        return all(math.hypot(x - a, y - b) > r + c for a, b, c in taken) and np.hypot(water_way[:, 0] - x, water_way[:, 1] - y).min() > r + 10
    k = 0
    for name in ("market", "school", "hill", "harbour", "castle"):
        p, n, w = road_path(name)
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        for s in (-1, 1):
            d = 12.0
            while d < arc[-1] - 5:
                sz = sizes[k % 5]
                i = int(np.searchsorted(arc, d + sz[0] / 2))
                if i >= len(p):
                    break
                q = p[i] + n[i] * s * (w / 2 + 3.4 + sz[1] / 2)
                r = sz[0] * .54
                face = -n[i] * s
                if clear(q, name, sz[1] * .62) and free(*q, r) and abs(height(*q) - GROUND_Z) < .25 and 40 < math.hypot(*q) < 128:
                    put(built[name, name in ("market", "harbour")][k % 5], (*q, GROUND_Z - .1), math.degrees(math.atan2(face[1], face[0])) - 90, 1, col)
                    taken.append((*q, r))
                    k += 1
                    d += sz[0] + rng.uniform(1.0, 2.5)
                else:
                    d += 4
    for name in ROADS:                               # lamps and street trees, once every house stands
        p, n, w = road_path(name)
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        for j, dd in enumerate(np.arange(8, arc[-1] - 6, 17)):
            i = int(np.searchsorted(arc, dd))
            s = 1 if j % 2 else -1
            q = p[i] + n[i] * s * (w / 2 + 1.5)
            if clear(q, name, .8) and height(*q) > .8:
                put(lamp, (*q, height(*q)), 0, 1, col)
            q = p[i] - n[i] * s * (w / 2 + 2.0)
            if clear(q, name, 1.0) and name not in ("castle", "woods", "fair", "cape") and free(*q, 1.2) and height(*q) > .8:
                put(trees["green" if name in ("hill", "harbour") else "sakura"][j % 3], (*q, GROUND_Z), 37 * j, .78, col)
                taken.append((*q, 3))
    put(proto("school", school()), (*SCHOOL, GROUND_Z - .1), -90, 1, col)
    put(proto("castle", castle()), (*CASTLE, height(*CASTLE) - 1), 180, .98, col)
    put(proto("wheel", big_wheel()), (FAIR[0] - 6, FAIR[1] + 4, GROUND_Z + .2), 165, 1, col)
    for i, (x, y, c) in enumerate(((10, 10, "red"), (14, -4, "teal"), (-15, -10, "pinkcloth"))):
        put(proto(f"tent{i}", tent(c)), (FAIR[0] + x, FAIR[1] + y, GROUND_Z + .1), 20 * i, .9, col)
    put(proto("fountain", fountain()), (0, 0, GROUND_Z + .2), 0, 1, col)
    face = -148.0
    put(proto("shrine", shrine()), (*SHRINE, GROUND_Z + .1), face, 1, col)
    gate = proto("torii", torii())
    p, n, _ = road_path("shrine")
    for t in np.linspace(.30, .98, 7):
        i = int(t * (len(p) - 1))
        put(gate, (*p[i], GROUND_Z), math.degrees(math.atan2(n[i][1], n[i][0])), .95, col)
    L = Batch()                                      # lake and river surface
    a = np.arange(80) / 80 * 2 * math.pi
    L.raw("water", np.array([(LAKE[0] + q * 1.25 * math.cos(t), LAKE[1] + q * math.sin(t), -.35) for q in (.1, 27) for t in a]), grid_faces(2, 80, True), .25)
    wn = np.gradient(water_way, axis=0)
    wn = np.stack([-wn[:, 1], wn[:, 0]], -1) / np.linalg.norm(wn, axis=1, keepdims=True)
    drop = np.linspace(-.35, WATER_Z + .02, len(water_way))
    f0 = water_way[0] - water_way[6]
    f0 = f0 / np.linalg.norm(f0)
    fall = [(t, 1 - t ** 2.2) for t in np.linspace(0, 1, 12)]
    L.raw("falls", np.array([(*(water_way[0] + f0 * (11 - 8 * t) + wn[0] * e), -.4 + 22.6 * h) for t, h in fall for e in np.linspace(-5, 5, 9)]), grid_faces(12, 9, False), .25)
    keep_w = int(np.argmax(np.hypot(water_way[:, 0], water_way[:, 1] - 12) > 156)) or len(water_way)
    water_way, wn, drop = water_way[:keep_w], wn[:keep_w], drop[:keep_w]
    L.raw("water", np.array([(*(q + m * e), z) for q, m, z in zip(water_way, wn, drop) for e in (-7.5, 7.5)]), grid_faces(len(water_way), 2, False), .25)
    L.objects("fresh", M, col, ("water", "falls"))
    put(proto("gazebo", gazebo()), (LAKE[0] + 31, LAKE[1] + 6, GROUND_Z - .1), 0, 1, col)
    for t in range(0, 360, 24):                      # cherry trees leaning round the lake
        x, y = LAKE[0] + 39 * math.cos(math.radians(t)), LAKE[1] + 32 * math.sin(math.radians(t))
        if height(x, y) > .7 and clear(np.array([x, y]), "", 2) and math.hypot(x - LAKE[0] - 31, y - LAKE[1] - 6) > 10:
            put(trees["sakura"][t // 24 % 3], (x, y, height(x, y) - .2), 50 * t, rng.uniform(.9, 1.2), col)
            taken.append((x, y, 3.5))
    i = int(np.argmin(np.hypot(*(water_way[:, None] - road_path("woods")[0][None]).transpose(2, 0, 1)).min(1)))
    yaw = math.degrees(math.atan2(wn[i][1], wn[i][0]))
    put(proto("bridge", bridge(24)), (*water_way[i], GROUND_Z), yaw, 1, col)
    put(proto("light", lighthouse()), (*CAPE, height(*CAPE) - .3), 0, 1, col)
    rock = Batch()
    rock.rng = rng
    for i in range(70):                              # boulders round the cape and under the castle
        t = rng.uniform(0, 6.28)
        x, y = (CAPE[0] + 24 * math.cos(t), CAPE[1] + 24 * math.sin(t)) if i < 26 else (CASTLE[0] + 55 * math.cos(t), CASTLE[1] + 51 * math.sin(t))
        if abs(x) > 15 or y > 130:
            rock.box("rock", (x, y, height(x, y) + .3), tuple(rng.uniform(2, 6, 3)), tuple(rng.uniform(0, 90, 3)), .7)
    for x, y, s in ((-205, 120, 1.0), (-222, 96, .6), (210, 150, 1.1), (232, -40, .7)):      # sea stacks break up the empty water
        for _ in range(9):
            rock.box("rock", (x + rng.normal() * 6 * s, y + rng.normal() * 6 * s, rng.uniform(-3, 5) * s), tuple(rng.uniform(6, 13, 3) * s), tuple(rng.uniform(0, 90, 3)), 1.2)
    rock.objects("rock", M, col, ())
    bt, pier = proto("boat", boat()), Batch()
    for a in range(38):
        pier.box("woodlight", (52, -146 - 1.9 * a, 1.0), (8, 1.82, .35), (0, 0, 0), .06)
        if a % 6 == 0:
            for s in (-1, 1):
                pier.cyl("wood", [(.4, 0), (.4, 8)], (52 + s * 3.9, -146 - 1.9 * a, -5.0), 10)
    for a in range(9):
        pier.box("woodlight", (57 + 1.9 * a, -208, 1.0), (1.82, 7, .35), (0, 0, 0), .06)
    pier.objects("pier", M, col, ())
    for x, y, a in ((42, -190, 90), (63, -184, 85), (66, -198, 10), (92, -196, 30), (196, -60, 10), (-196, -70, 60), (-150, -170, 130)):
        put(bt, (x, y, WATER_Z + .4), a, 1.25, col)
    sun = proto("parasol", parasol())
    for t in (-112, -104, -96, -88, -61, -54, -47, -150, -158):           # bathing beaches
        for r in np.arange(200, 120, -1.5):
            x, y = r * math.cos(math.radians(t)), 12 + r * math.sin(math.radians(t))
            if .0 < height(x, y) < .6 and math.hypot(x - 52, y + 146) > 14:
                put(sun, (x, y, height(x, y)), 31 * t, 1, col)
                taken.append((x, y, 5))
                break
    for a in range(8):
        t = a / 8 * 2 * math.pi + .39
        if a % 2:
            put(seat, (13 * math.cos(t), 13 * math.sin(t), GROUND_Z + .25), math.degrees(t) + 90, 1, col)
        put(lamp, (21.5 * math.cos(t), 21.5 * math.sin(t), GROUND_Z + .2), 0, 1, col)
    done = 0
    for _ in range(14000):                           # groves with clearings between them; each part of the island keeps its own tree
        x, y = rng.uniform(-175, 175), rng.uniform(-165, 190)
        pine, pink = x > 40 and y > 62 or y > 118 and x < 15, x < -45 and y > 28
        near = math.hypot(x, y) < 100
        dense = noise(np.array([x]), np.array([y]), np.zeros(1), .055, 17)[0]
        if done > 620 or dense < (-.5 if pine or pink else .16 if near else -.02) or not free(x, y, 1.9 if pine else 2.6) or not clear(np.array([x, y]), "", 3.0):
            continue
        z = height(x, y)
        if z < .8 or abs(height(x + 2, y) - z) + abs(height(x, y + 2) - z) > 2.4:
            continue
        kind = "pine" if pine else "sakura" if pink else "green"
        put(trees[kind][done % 3], (x, y, z - .2), rng.uniform(0, 360), rng.uniform(.65, 1.25), col)
        taken.append((x, y, 1.9 if pine else 2.5))
        done += 1
    F = Batch()                                      # lavender rows on Lilac Hill
    lx, ly, lr = LAVENDER
    for row in np.arange(-lr + 3, lr - 2, 3.4):
        half = math.sqrt(lr * lr - row * row)
        t = rng.uniform(-half, half, int(half * 150))
        q = np.stack([lx + t, ly + row + 1.5 * np.sin(t * .09), 0 * t], -1)
        q[:, 2] = terrain(q[:, 0], q[:, 1]) + rng.uniform(.1, 1.3, len(t))
        q[:, 1] += rng.normal(0, .55, len(t))
        cards(F, "green", q[::3] - [0, 0, .5], .45, rng)
        cards(F, "lavender", q[q[:, 2] > 1], .46, rng)
    F.objects("lavender", M, col, ())
    G = Batch()                                      # flowers and tufts
    q = rng.uniform(-170, 170, (34000, 2))
    z = terrain(q[:, 0], q[:, 1])
    keep = (z > .8) & (np.hypot(q[:, 0] - LAVENDER[0], q[:, 1] - LAVENDER[1]) > LAVENDER[2])
    for cx, cy, r in ((-93, 0, 14), (*SHRINE, 24), (52, -140, 11), (*FAIR, 20)):
        keep &= np.hypot(q[:, 0] - cx, q[:, 1] - cy) > r
    for name in ROADS:
        p, _, w = road_path(name)
        keep &= np.hypot(q[:, None, 0] - p[None, ::5, 0], q[:, None, 1] - p[None, ::5, 1]).min(1) > w / 2 + .9
    keep &= np.hypot(q[:, 0], q[:, 1]) > 25
    pts = np.column_stack([q, z + .25])[keep]
    c = noise(pts[:, 0], pts[:, 1], 0 * pts[:, 0], .12, 5) > .55
    cards(G, "flower", pts[c], .33, rng)
    for dz in (0, .12, .05):
        cards(G, "green", pts + rng.normal(0, .25, pts.shape) * [1, 1, 0] + [0, 0, dz - .1], .42, rng)
    G.objects("meadow", M, col, ())


Sky = Callable[[], None]


def sunset(azimuth: float) -> None:
    """Warm low sun, lilac shadow sky."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    tc, sep, cr = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], cr.inputs[0])
    e = cr.color_ramp.elements
    for el, pos, c in ((e[0], 0.0, "#ffc27a"), (e[1], .62, "#3f63c8"), (e.new(.12), .12, "#ff9d8f"), (e.new(.30), .30, "#b07fd6")):
        el.position, el.color = pos, _col(c)
    bg = nt.nodes["Background"]
    nt.links.new(cr.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.color, s.data.angle = 6.0, (1, .74, .50), .035
    s.rotation_euler = (math.radians(62), 0, math.radians(azimuth))
    sc.collection.objects.link(s)
