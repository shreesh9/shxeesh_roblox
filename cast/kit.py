"""Geometry and material kit for the sculpted cast (runs inside Blender / bpy).

Units are studs. A character stands on z=0 and faces +Y, so its right side is +X.
Cloth is lofted: rounded-rectangle rings stacked along z, pushed out by a fold function and painted
by a function of (u, z). u runs round the body: 0 back, .25 right, .5 front, .75 left.
"""
import math
from typing import Callable

import bpy
import numpy as np
from mathutils import Matrix, Vector

Arr = np.ndarray
Paint = Callable[[Arr, Arr], tuple[Arr, Arr]]      # (u, z) -> (rgb 0..1 sRGB, height 0..1)
Ring = tuple[float, float, float, float, float, float]   # z, half width, half depth, corner radius, cx, cy


def hexc(h: str) -> Arr:
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def lin(c: Arr) -> Arr:
    c = np.asarray(c, float)
    return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)


def smooth(a: float, b: float, x: Arr) -> Arr:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x: Arr, y: Arr, z: Arr, freq: float, seed: int) -> Arr:
    """Smooth pseudo-noise, about -1..1."""
    rng = np.random.default_rng(seed)
    out = 0.0
    for _ in range(9):
        k = rng.normal(size=3)
        k *= freq * rng.uniform(0.6, 1.5) / np.linalg.norm(k)
        out = out + np.sin(k[0] * x + k[1] * y + k[2] * z + rng.uniform(0, 6.283))
    return out / 3.6


def unoise(u: Arr, z: Arr, freq: float, seed: int) -> Arr:
    """Noise that wraps cleanly round a limb."""
    a = 2 * math.pi * u
    return noise(np.cos(a) * 0.45, np.sin(a) * 0.45, z, freq, seed)


def ridge(x: Arr) -> Arr:
    """0..1 with soft tops and thin creases."""
    return (1 - np.exp(-3.2 * x * x)) ** .62


def folds(u: Arr, z: Arr, freq: float, slant: float, seed: int) -> Arr:
    """Stacked baggy cloth, 0..1: irregular bulges, broad diagonal planes, thin creases that fade out."""
    a = 2 * math.pi * u
    warp = unoise(u, z, 2.6, seed)
    ph = freq * z * math.pi + slant * np.sin(a + seed) + .9 * slant * np.sin(2 * a + 2 * seed) + 1.7 * warp
    stack = ridge(np.sin(ph) * .6)
    x, y = np.cos(a) * .45, np.sin(a) * .45
    s = 1 if seed % 2 else -1
    diag = ridge(noise(x + s * .55 * z, y - .5 * z, z * 1.5, 3.3, seed + 3))
    fine = ridge(noise(x - s * .8 * z, y + .7 * z, z * 2.2, 8.0, seed + 5))
    fade = smooth(-.75, .5, unoise(u, z, 3.4, seed + 7))
    return .58 * (1 - fade + fade * stack) + .36 * diag + .06 * fine


# ------------------------------------------------------------------ meshes
def mesh(name: str, v: Arr, f: list[tuple[int, ...]], uv: Arr | None, mat: bpy.types.Material) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in np.asarray(v, float)], [], f)
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        idx = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", idx)
        co = np.asarray(uv, float)[idx]
        for p in me.polygons:                       # keep the seam from smearing the whole texture
            s = slice(p.loop_start, p.loop_start + p.loop_total)
            if np.ptp(co[s, 0]) > 0.5:
                co[s, 0] = np.where(co[s, 0] < 0.5, co[s, 0] + 1, co[s, 0])
        lay.data.foreach_set("uv", co.ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid_faces(nz: int, nu: int, wrap: bool) -> list[tuple[int, ...]]:
    f = []
    for i in range(nz - 1):
        for j in range(nu if wrap else nu - 1):
            k = (j + 1) % nu
            f.append((i * nu + j, i * nu + k, (i + 1) * nu + k, (i + 1) * nu + j))
    return f


def rrect(u: Arr, w: float, d: float, r: float) -> tuple[Arr, Arr, Arr, Arr]:
    """Point and outward normal on a rounded rectangle, by arc length from the middle of the back."""
    r = min(r, w * 0.999, d * 0.999)
    a, b, q = 2 * (w - r), 2 * (d - r), math.pi * r / 2
    L = 2 * a + 2 * b + 4 * q
    s = (np.asarray(u) % 1.0) * L
    x, y, nx, ny = (np.zeros_like(s) for _ in range(4))
    pos = 0.0
    segs = [("l", (0, -d), (1, 0), a / 2), ("c", (w - r, -d + r), -90, q), ("l", (w, -d + r), (0, 1), b),
            ("c", (w - r, d - r), 0, q), ("l", (w - r, d), (-1, 0), a), ("c", (-w + r, d - r), 90, q),
            ("l", (-w, d - r), (0, -1), b), ("c", (-w + r, -d + r), 180, q), ("l", (-w + r, -d), (1, 0), a / 2)]
    for kind, p, e, ln in segs:
        m = (s >= pos - 1e-9) & (s <= pos + ln + 1e-9)
        t = s[m] - pos
        if kind == "l":
            x[m], y[m], nx[m], ny[m] = p[0] + e[0] * t, p[1] + e[1] * t, e[1], -e[0]
        else:
            an = math.radians(e) + t / r
            nx[m], ny[m] = np.cos(an), np.sin(an)
            x[m], y[m] = p[0] + r * nx[m], p[1] + r * ny[m]
        pos += ln
    return x, y, nx, ny


class Loft:
    """Rings interpolated along z plus a displacement; also answers 'where is the surface at (u, z)'."""

    def __init__(self, rings: list[Ring], disp: Callable[[Arr, Arr], Arr]) -> None:
        self.r = np.array(sorted(rings), float)
        self.disp = disp

    def at(self, u: Arr, z: float) -> tuple[Arr, Arr]:
        q = [np.interp(z, self.r[:, 0], self.r[:, k]) for k in range(1, 6)]
        x, y, nx, ny = rrect(u, q[0], q[1], q[2])
        h = self.disp(np.asarray(u, float), np.full(np.shape(u), z))
        return (np.stack([x + q[3] + nx * h, y + q[4] + ny * h, np.full(np.shape(u), z)], -1),
                np.stack([nx, ny, np.zeros_like(nx)], -1))

    def build(self, name: str, mat: bpy.types.Material, nz: int, nu: int, cap: float) -> bpy.types.Object:
        """Closed tube, its two ends rounded over by `cap`."""
        z0, z1 = self.r[0, 0], self.r[-1, 0]
        u = np.arange(nu) / nu
        rows, uvs = [], []
        ca = np.linspace(0, math.pi / 2, 6)
        zs = ([(z0 + cap * (1 - math.cos(a)), 1 - math.sin(a)) for a in ca[::-1]][::-1])[::-1]
        mid = [(z, 0.0) for z in np.linspace(z0 + cap, z1 - cap, nz)]
        top = [(z1 - cap * (1 - math.sin(a)), 1 - math.cos(a)) for a in ca[1:]]
        bot = [(z0 + cap * (1 - math.sin(a)), 1 - math.cos(a)) for a in ca[:0:-1]]
        del zs
        for z, inset in bot + mid + top:
            p, n = self.at(u, float(np.clip(z, z0, z1)))
            p = p - n * inset * cap
            p[:, 2] = z
            rows.append(p)
            uvs.append(np.stack([u, np.full(nu, (z - z0) / (z1 - z0))], -1))
        n = len(rows)
        v = np.concatenate(rows)
        f = grid_faces(n, nu, True)
        c0, c1 = rows[0].mean(0), rows[-1].mean(0)
        v = np.concatenate([v, [c0, c1]])
        uv = np.concatenate([np.concatenate(uvs), [[0.5, 0], [0.5, 1]]])
        k = n * nu
        f += [(k, (j + 1) % nu, j) for j in range(nu)]
        f += [(k + 1, (n - 1) * nu + j, (n - 1) * nu + (j + 1) % nu) for j in range(nu)]
        return mesh(name, v, f, uv, mat)

    def open_front(self, name: str, mat: bpy.types.Material, gap: Callable[[float], float], nz: int, nu: int,
                   thick: float) -> bpy.types.Object:
        """Jacket: same tube but split down the front, gap(z) = half opening in u."""
        z0, z1 = self.r[0, 0], self.r[-1, 0]
        rows, uvs = [], []
        for z in np.linspace(z0, z1, nz):
            g = gap(z)
            u = np.linspace(0.5 + g, 1.5 - g, nu)
            p, _ = self.at(u, z)
            rows.append(p)
            uvs.append(np.stack([u % 1.0, np.full(nu, (z - z0) / (z1 - z0))], -1))
        ob = mesh(name, np.concatenate(rows), grid_faces(nz, nu, False), np.concatenate(uvs), mat)
        m = ob.modifiers.new("t", "SOLIDIFY")
        m.thickness, m.offset = thick, -1
        b = ob.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = thick * 0.45, 3, "ANGLE", 1.0
        return ob


def catmull(pts: list[Vector] | Arr, n: int) -> Arr:
    p = np.asarray([tuple(q) for q in pts], float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    m = len(p) - 3
    for t in np.linspace(0, m - 1e-6, n):
        i = int(t)
        f = t - i
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out)


def sweep(path: Arr, half_w: Arr, half_t: Arr, out: Arr, nu: int, pinch: float) -> tuple[Arr, list[tuple[int, ...]], Arr]:
    """Tube along path with a lens cross-section; `out` is the outward direction per point."""
    n = len(path)
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    S = np.cross(T, out)
    S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9
    O = np.cross(S, T)
    a = np.linspace(0, 2 * math.pi, nu, endpoint=False)
    cx, cy = np.cos(a), np.sin(a)
    cy = np.sign(cy) * np.abs(cy) ** pinch
    v = path[:, None] + S[:, None] * (half_w[:, None] * cx)[..., None] + O[:, None] * (half_t[:, None] * cy)[..., None]
    uv = np.stack(np.broadcast_arrays(np.arange(nu) / nu, np.linspace(0, 1, n)[:, None]), -1)
    return v.reshape(-1, 3), grid_faces(n, nu, True), uv.reshape(-1, 2)


def tube(name: str, pts: list[tuple[float, float, float]], radius: float, mat: bpy.types.Material, n: int) -> bpy.types.Object:
    p = catmull(pts, n)
    out = np.tile([0.013, 0.021, 1.0], (n, 1))
    w = np.full(n, radius)
    w[0] = w[-1] = radius * 0.3
    v, f, uv = sweep(p, w, w, out, 12, 1.0)
    return mesh(name, v, f, uv, mat)


def rbox(name: str, size: tuple[float, float, float], r: float, mat: bpy.types.Material) -> bpy.types.Object:
    """Rounded box centred on the origin; uv = front projection."""
    x, y, z = (s / 2 for s in size)
    v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh(name, np.array(v), f, None, mat)
    m = ob.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method = min(r, 0.98 * min(x, y, z)), 5, "NONE"
    return ob


def place(ob: bpy.types.Object, p: Arr, n: Arr, roll: float) -> bpy.types.Object:
    """Stand a part on a surface: its local +Y looks along n, +Z stays up."""
    y = Vector(n).normalized()
    x = y.cross(Vector((0, 0, 1))).normalized()
    z = x.cross(y)
    ob.matrix_world = Matrix.Translation(Vector(p)) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Rotation(roll, 4, "Y")
    return ob


def frame_ring(name: str, w: float, h: float, r: float, wire: float, mat: bpy.types.Material) -> bpy.types.Object:
    """Rounded-rectangle wire (buckles, chain links), lying in local XZ."""
    n = 32
    x, z, nx, nz = rrect(np.arange(n) / n, w / 2, h / 2, r)
    a = np.arange(8) / 8 * 2 * math.pi
    v = [(x[i] + nx[i] * wire * math.cos(t), wire * math.sin(t), z[i] + nz[i] * wire * math.cos(t)) for i in range(n) for t in a]
    f = [(i * 8 + j, i * 8 + (j + 1) % 8, ((i + 1) % n) * 8 + (j + 1) % 8, ((i + 1) % n) * 8 + j) for i in range(n) for j in range(8)]
    return mesh(name, np.array(v), f, None, mat)


def chain(name: str, pts: list[tuple[float, float, float]], link: float, mat: bpy.types.Material) -> bpy.types.Object:
    """Real interlocking links along a curve."""
    p = catmull(pts, 200)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    cnt = max(3, int(s[-1] / (link * 0.72)))
    src = frame_ring("lk", link * 0.56, link, link * 0.27, link * 0.095, mat)
    base = np.array([v.co[:] for v in src.data.vertices])
    fs = [tuple(q.vertices) for q in src.data.polygons]
    bpy.data.objects.remove(src)
    V, F = [], []
    for i in range(cnt):
        d = s[-1] * (i + 0.5) / cnt
        c = Vector([np.interp(d, s, p[:, k]) for k in range(3)])
        e = Vector([np.interp(min(d + 0.01, s[-1]), s, p[:, k]) - np.interp(max(d - 0.01, 0), s, p[:, k]) for k in range(3)]).normalized()
        q = e.to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(20 + 75 * (i % 2)), 3, "Z")
        F += [tuple(a + len(V) * len(base) for a in t) for t in fs]
        V.append(base @ np.array(q).T + np.array(c))
    return mesh(name, np.concatenate(V), F, None, mat)


# ------------------------------------------------------------------ materials
def _img(name: str, rgb: Arr, srgb: bool) -> bpy.types.Image:
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def principled(name: str, rough: float, spec: float, metal: float, sheen: float) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for k, v in (("Roughness", rough), ("Specular IOR Level", spec), ("Metallic", metal), ("Sheen Weight", sheen), ("Sheen Roughness", 0.4)):
        b.inputs[k].default_value = v
    return m, nt, b


def plain(name: str, color: str, rough: float, metal: float) -> bpy.types.Material:
    m, _, b = principled(name, rough, 0.5, metal, 0.0)
    b.inputs["Base Color"].default_value = (*lin(hexc(color)), 1)
    return m


def skin_mat(name: str, color: str) -> bpy.types.Material:
    m, _, b = principled(name, 0.5, 0.35, 0.0, 0.0)
    b.inputs["Base Color"].default_value = (*lin(hexc(color)), 1)
    b.inputs["Subsurface Weight"].default_value = 0.15
    b.inputs["Subsurface Scale"].default_value = 0.05
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.25)
    return m


def cloth_mat(name: str, paint: Paint, z0: float, z1: float, size: int) -> bpy.types.Material:
    """Painted cloth: colour + stitched height map, plus a fine weave bump."""
    U, Z = np.meshgrid((np.arange(size) + 0.5) / size, z0 + (z1 - z0) * (np.arange(size) + 0.5) / size)
    rgb, h = paint(U, Z)
    m, nt, b = principled(name, 0.72, 0.12, 0.0, 0.0)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = _img(name + "_col", rgb, True)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    g = nt.nodes.new("ShaderNodeTexImage")
    g.image = _img(name + "_h", np.repeat(h[..., None], 3, 2), False)
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Distance"].default_value = 0.02
    b1.inputs["Strength"].default_value = 0.9
    nt.links.new(g.outputs["Color"], b1.inputs["Height"])
    weave(nt, b, b1)
    return m


def rim(nt: bpy.types.NodeTree, b: bpy.types.Node) -> None:
    """Soft lilac-grey lift where cloth turns away from the camera, so black folds still read."""
    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.0
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "ADD"
    nt.links.new(pw.outputs[0], mx.inputs[0])
    mx.inputs[7].default_value = (0.085, 0.07, 0.095, 1)
    if src is not None:
        nt.links.new(src, mx.inputs[6])
    else:
        mx.inputs[6].default_value = b.inputs["Base Color"].default_value
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])


def weave(nt: bpy.types.NodeTree, b: bpy.types.Node, prev: bpy.types.Node | None) -> None:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 90.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.12
    bp.inputs["Distance"].default_value = 0.01
    nt.links.new(nz.outputs[0], bp.inputs["Height"])
    if prev is not None:
        nt.links.new(prev.outputs["Normal"], bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    rim(nt, b)


def fabric(name: str, color: str) -> bpy.types.Material:
    m, nt, b = principled(name, 0.72, 0.12, 0.0, 0.0)
    b.inputs["Base Color"].default_value = (*lin(hexc(color)), 1)
    weave(nt, b, None)
    return m


def worn(name: str, color: str, edge: str, amount: float) -> bpy.types.Material:
    """Cloth whose raised edges are rubbed lighter, like the pockets on the sheet."""
    m, nt, b = principled(name, 0.7, 0.14, 0.0, 0.0)
    bv = nt.nodes.new("ShaderNodeBevel")
    bv.inputs["Radius"].default_value = 0.018
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(bv.outputs[0], dot.inputs[0])
    nt.links.new(geo.outputs["Normal"], dot.inputs[1])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    for k, v in ((1, 0.995), (2, 0.9), (3, 0.0), (4, 1.0)):
        mr.inputs[k].default_value = v
    nt.links.new(dot.outputs["Value"], mr.inputs[0])
    mu = nt.nodes.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    nr = nt.nodes.new("ShaderNodeMapRange")
    for k, v in ((1, 0.42), (2, 0.62), (3, 0.0), (4, amount)):
        nr.inputs[k].default_value = v
    nt.links.new(nz.outputs[0], nr.inputs[0])
    nt.links.new(mr.outputs[0], mu.inputs[0])
    nt.links.new(nr.outputs[0], mu.inputs[1])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*lin(hexc(color)), 1)
    mx.inputs[7].default_value = (*lin(hexc(edge)), 1)
    nt.links.new(mu.outputs[0], mx.inputs[0])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    weave(nt, b, None)
    return m


def hair_mat(name: str, dark: str, light: str) -> bpy.types.Material:
    """Stylised clump hair: root-to-tip gradient, fine strand grooves, soft sheen."""
    m, nt, b = principled(name, 0.55, 0.22, 0.0, 0.0)
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs[0], sep.inputs[0])
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (26.0, 0.9, 1.0)
    nt.links.new(uv.outputs[0], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*lin(hexc(dark)), 1)
    mix.inputs[7].default_value = (*lin(hexc(light)), 1)
    mr = nt.nodes.new("ShaderNodeMapRange")
    for k, v in ((1, 0.35), (2, 0.72), (3, 0.0), (4, 1.0)):
        mr.inputs[k].default_value = v
    nt.links.new(nz.outputs[0], mr.inputs[0])
    nt.links.new(mr.outputs[0], mix.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.012
    nt.links.new(nz.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
