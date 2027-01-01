"""Body, clothes, hair and faces of the sculpted cast, built from cast/kit.py."""
import math
import os
from collections.abc import Callable
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Vector

from cast import kit
from cast.kit import Arr, Loft, folds, hexc, noise, smooth, unoise

SHOULDER, BELT, HIP = 4.0, 2.33, 2.0        # heights in studs
ARM_X, LEG_X = 0.865, 0.33
INK_TROUSER = "#0c0b0e"
HEAD_Z = 4.40                               # centre of the head


@dataclass
class Rig:
    """Objects grouped by the body part they move with."""
    parts: dict[str, list[bpy.types.Object]]

    def add(self, part: str, *obs: bpy.types.Object) -> None:
        self.parts.setdefault(part, []).extend(obs)


def flat(c: str) -> kit.Paint:
    return lambda U, Z: (np.broadcast_to(hexc(c), (*U.shape, 3)).copy(), np.full(U.shape, 0.5))


def mix(a: Arr, b: Arr | str, m: Arr) -> Arr:
    b = hexc(b) if isinstance(b, str) else b
    return a * (1 - m[..., None]) + b * m[..., None]


def line(d: Arr, w: float) -> Arr:
    """1 on a stroke of half width w, soft edge."""
    return 1 - smooth(w * 0.6, w * 1.4, np.abs(d))


def star(x: Arr, y: Arr, r: float, rot: float) -> Arr:
    """Signed distance-ish of a five-point star (negative inside)."""
    a = np.arctan2(x, y) + rot
    k = 2 * math.pi / 5
    a = np.abs((a + k / 2) % k - k / 2)
    d = np.hypot(x, y)
    px, py = d * np.sin(a), d * np.cos(a)
    ri = r * 0.45
    qx, qy = ri * math.sin(k / 2), ri * math.cos(k / 2)
    ex, ey = qx, qy - r
    return ((py - r) * ex - px * ey) / math.hypot(ex, ey)


def decal(U: Arr, Z: Arr, name: str, u: tuple[float, float], z: tuple[float, float]) -> Arr:
    """0..1 mask traced from the cast sheet, stretched over the given (u, z) window."""
    from PIL import Image
    a = np.asarray(Image.open(os.path.join(os.path.dirname(__file__), "decals", name + ".png")).convert("L"), float) / 255
    x, y = (U - u[0]) / (u[1] - u[0]), (z[1] - Z) / (z[1] - z[0])
    h, w = a.shape
    inside = (x >= 0) & (x < 1) & (y >= 0) & (y < 1)
    return np.where(inside, a[np.clip((y * h).astype(int), 0, h - 1), np.clip((x * w).astype(int), 0, w - 1)], 0.0)


def ribs(U: Arr, n: float) -> Arr:
    return 0.5 + 0.5 * np.sin(U * 2 * math.pi * n)


def shade(rgb: Arr, U: Arr, Z: Arr, seed: int, amt: float) -> Arr:
    """Faded, slightly uneven dye."""
    return rgb * (1 + amt * unoise(U, Z, 5.0, seed)[..., None])


# ------------------------------------------------------------------ body
def skin_body(rig: Rig, skin: bpy.types.Material, crop: bool) -> None:
    neck = Loft([(3.9, .17, .16, .15, 0, -.02), (4.15, .17, .16, .15, 0, -.02)], lambda u, z: 0 * u)
    rig.add("Torso", neck.build("neck", skin, 6, 40, .01))
    if crop:
        def navel(u: Arr, z: Arr) -> Arr:
            return -0.03 * np.exp(-((u - .5) / .006) ** 2 - ((z - 2.62) / .035) ** 2)
        body = Loft([(2.2, .50, .27, .12, 0, 0), (2.7, .49, .26, .12, 0, 0), (3.2, .55, .28, .11, 0, 0),
                     (3.9, .60, .29, .10, 0, 0), (SHOULDER, .58, .27, .10, 0, 0)], navel)
        rig.add("Torso", body.build("body", skin, 90, 240, .08))
    for s, part in ((1, "Right Arm"), (-1, "Left Arm")):
        arm = Loft([(2.0, .17, .19, .07, s * ARM_X, 0), (3.0, .2, .24, .08, s * ARM_X, 0), (SHOULDER - .02, .225, .27, .09, s * ARM_X, 0)], lambda u, z: 0 * u)
        rig.add(part, arm.build("arm", skin, 20, 60, .06))
        hand = Loft([(1.90, .14, .17, .07, s * ARM_X, .03), (1.98, .17, .2, .08, s * ARM_X, .02), (2.2, .17, .19, .07, s * ARM_X, 0)], lambda u, z: 0 * u)
        rig.add(part, hand.build("hand", skin, 12, 60, .05))
        th = kit.rbox("thumb", (.11, .13, .24), .05, skin)
        th.location = (s * (ARM_X - .15), .17, 2.02)
        th.rotation_euler = (0.25, 0, 0)
        rig.add(part, th)


def head(rig: Rig, skin: str, face: str | None, boxy: bool) -> None:
    """Rounded box; the face is a decal projected straight on from the front."""
    w, d, r = (.37, .35, .13) if boxy else (.415, .37, .24)
    z0, z1 = HEAD_Z - .35, HEAD_Z + (.37 if boxy else .36)
    lf = Loft([(z0, w - .012, d - .01, r, 0, 0), (z0 + .25, w, d, r, 0, 0), (z1, w - .012, d - .01, r, 0, 0)], lambda u, z: 0 * u)
    m = kit.skin_mat("head_skin", skin)
    ob = lf.build("Head", m, 60, 120, .1 if boxy else .17)
    me = ob.data
    lay = me.uv_layers[0].data
    for p in me.polygons:
        front = p.normal.y > 0.25
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            lay[li].uv = ((.5 - co.x / .9), (co.z - HEAD_Z) / .9 + .5) if front else (-1, -1)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.name = "FACE"
    t.image = bpy.data.images.load(face)
    t.extension, t.interpolation = "CLIP", "Cubic"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = b.inputs["Base Color"].default_value
    nt.links.new(t.outputs["Color"], mx.inputs[7])
    nt.links.new(t.outputs["Alpha"], mx.inputs[0])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Subsurface Weight"].default_value = 0.06
    rig.add("Head", ob)


# ------------------------------------------------------------------ clothes
def creased(paint: kit.Paint, fold: Callable[[Arr, Arr], Arr]) -> kit.Paint:
    """Darken the valleys and lift the tops, the way the sheet is shaded."""
    def f(U: Arr, Z: Arr) -> tuple[Arr, Arr]:
        c, h = paint(U, Z)
        return c * (.50 + .62 * smooth(.12, .80, fold(U, Z)))[..., None], h
    return f


def sleeve(rig: Rig, name: str, side: int, z0: float, z1: float, w: float, d: float, puff: float, fold: float, freq: float,
           paint: kit.Paint, seed: int) -> Loft:
    """Lower sleeve: bag of stacked folds gathered into a cuff."""
    L = z1 - z0

    def amp(z: Arr) -> Arr:
        t = (z - z0) / L
        return smooth(0, .10, t) * (1 - .55 * smooth(.6, 1, t))

    def disp(u: Arr, z: Arr) -> Arr:
        u2 = u if side > 0 else 1 - u
        return amp(z) * fold * (folds(u2, z, freq, 1.1, seed) - .5)
    x = side * ARM_X
    rings = [(z0, w * .80, d * .80, .09, x - side * .0, 0), (z0 + .07 * L, w * .93, d * .93, .1, x, 0),
             (z0 + .25 * L, w + puff, d + puff, .15, x + side * .02, .0), (z0 + .6 * L, w + puff * .5, d + puff * .5, .11, x + side * .01, 0),
             (z1, w, d, .08, x, 0)]
    lf = Loft(rings, disp)
    part = "Right Arm" if side > 0 else "Left Arm"
    mat = kit.cloth_mat(f"{name}{side}", creased(lambda U, Z: paint(U if side > 0 else 1 - U, Z), lambda U, Z: folds(U if side > 0 else 1 - U, Z, freq, 1.1, seed)), z0, z1, 1024)
    rig.add(part, lf.build(name, mat, 170, 260, .04))
    return lf


def cuff(rig: Rig, side: int, z0: float, z1: float, w: float, d: float, color: str, n: float) -> None:
    """Ribbed band."""
    lf = Loft([(z0, w * .95, d * .95, .09, side * ARM_X, 0), ((z0 + z1) / 2, w * 1.03, d * 1.03, .1, side * ARM_X, 0), (z1, w * .97, d * .97, .09, side * ARM_X, 0)],
              lambda u, z: .008 * np.sin(u * 2 * math.pi * n))
    rig.add("Right Arm" if side > 0 else "Left Arm", lf.build("cuff", kit.fabric("cuff", color), 14, 420, .03))


def cap_sleeve(rig: Rig, side: int, z0: float, w: float, d: float, paint: kit.Paint, seed: int) -> None:
    """Boxy upper sleeve that overhangs the lower one: the classic blocky shoulder."""
    x = side * ARM_X
    lf = Loft([(z0, w + .035, d + .035, .05, x, 0), (z0 + .10, w + .03, d + .03, .05, x, 0), (z0 + .35, w + .005, d + .005, .05, x, 0), (SHOULDER + .03, w - .005, d - .005, .06, x, 0)],
              lambda u, z: .010 * unoise(u, z, 5.0, seed) - .010 * np.exp(-((z - z0 - .085) / .010) ** 2))
    mat = kit.cloth_mat(f"cap{side}", (lambda U, Z: paint(U if side > 0 else 1 - U, Z)), z0, SHOULDER + .03, 1024)
    rig.add("Right Arm" if side > 0 else "Left Arm", lf.build("cap", mat, 90, 240, .05))


def torso_shell(rig: Rig, name: str, z0: float, z1: float, grow: float, paint: kit.Paint, fold: float, seed: int, chest: float) -> Loft:
    def disp(u: Arr, z: Arr) -> Arr:
        c = chest * np.exp(-((u - .5) / .13) ** 2 - ((z - 3.32) / .22) ** 2)
        return c + fold * (folds(u, z, 3.4, .8, seed) - .5) * smooth(z1, z1 - .8, z)
    lf = Loft([(z0, .51 + grow, .275 + grow, .11, 0, 0), (2.8, .52 + grow, .275 + grow, .11, 0, 0), (3.3, .57 + grow, .285 + grow, .11, 0, 0),
               (SHOULDER, .60 + grow, .285 + grow, .10, 0, 0)], disp)
    top = [r for r in lf.r.tolist() if r[0] < z1] + [[z1, *(float(np.interp(z1, lf.r[:, 0], lf.r[:, k])) for k in range(1, 6))]]
    lf = Loft(top, disp)
    rig.add("Torso", lf.build(name, kit.cloth_mat(name, paint, z0, z1, 1024), 140, 300, .05 if z1 >= SHOULDER else .018))
    return lf


def jacket(rig: Rig, z0: float, paint: kit.Paint, lining: str, gap0: float, gap1: float, seed: int) -> None:
    """Open jacket with a hanging hem, zip edges and a hood lying on the shoulders."""
    def disp(u: Arr, z: Arr) -> Arr:
        return .045 * (folds(u, z, 2.2, 1.4, seed) - .5) * smooth(3.9, 3.0, z) + .012 * unoise(u, z, 6, seed)
    lf = Loft([(z0, .60, .36, .13, 0, 0), (z0 + .12, .64, .40, .13, 0, 0), (3.0, .635, .37, .12, 0, 0), (3.7, .63, .345, .12, 0, 0), (3.93, .60, .32, .13, 0, 0), (SHOULDER + .04, .47, .25, .13, 0, 0)], disp)

    def gap(z: float) -> float:
        t = (z - z0) / (SHOULDER - z0)
        return gap0 + (gap1 - gap0) * t + .006 * math.sin(z * 5) + .05 * max(0, (t - .72) / .28) ** 1.5
    rig.add("Torso", lf.open_front("jacket", kit.cloth_mat("jacket", paint, z0, SHOULDER + .04, 1024), gap, 130, 260, .05))
    zipm = kit.plain("zip", "#8d8f99", .35, .9)
    for s in (1, -1):
        pts = [tuple(lf.at(np.array([.5 - s * (gap(z) + .004)]), z)[0][0] + np.array([0, .012, 0])) for z in np.linspace(z0 + .05, 3.75, 9)]
        rig.add("Torso", kit.tube("zip", pts, .009, zipm, 60))
    hood(rig, lining, gap1 * 2.6)


def hood(rig: Rig, color: str, spread: float) -> None:
    """Thick folded hood: stands behind the neck, lies over the shoulders and tapers down into a V. spread: half gap at the bottom."""
    m = kit.fabric("hood", color)
    n = 120
    for half, th, pts in ((.150, .050, [(0, -.40, 4.13), (.34, -.34, 4.13), (.50, -.05, 4.11), (.44, .24, 4.03), (.31, .385, 3.84), (spread + .09, .405, 3.60), (spread + .03, .40, 3.40)]),
                          (.085, .045, [(0, -.30, 4.24), (.27, -.25, 4.23), (.385, -.02, 4.18), (.32, .22, 4.07), (.21, .36, 3.90), (spread + .03, .41, 3.66), (spread, .41, 3.48)])):
        path = kit.catmull([(-x, y, z) for x, y, z in pts[:0:-1]] + pts, n)
        t = np.abs(np.linspace(-1, 1, n))
        out = np.stack([path[:, 0] * .9, path[:, 1], np.full(n, .55)], -1)
        taper = 1 - .72 * smooth(.45, 1.0, t)
        wob = 1 + .10 * np.sin(t * 17 + half * 30) + .05 * np.sin(t * 41)
        v, f, uv = kit.sweep(path, half * taper * wob, th * (1 - .55 * smooth(.5, 1, t)), out, 32, .8)
        rig.add("Torso", kit.mesh("hood_roll", v, f, uv, m))
    bag = Loft([(3.25, .16, .05, .05, 0, -.42), (3.5, .34, .11, .1, 0, -.44), (3.85, .42, .15, .14, 0, -.42), (4.12, .40, .12, .11, 0, -.37)],
               lambda u, z: .03 * (folds(u, z, 3, 1.5, 5) - .5))
    rig.add("Torso", bag.build("hood_bag", m, 50, 120, .08))


def choker(rig: Rig) -> None:
    lf = Loft([(3.99, .20, .19, .17, 0, -.02), (4.07, .195, .185, .17, 0, -.02)], lambda u, z: 0 * u)
    rig.add("Torso", lf.build("choker", kit.plain("choker", "#0b0a0c", .35, 0), 6, 60, .012))
    b = kit.frame_ring("choker_bk", .07, .06, .01, .008, kit.plain("steel", "#c9ccd4", .22, 1))
    b.location = (0, .178, 4.03)
    rig.add("Torso", b)


def necklace(rig: Rig, y: float, drops: list[tuple[float, float]], pendant: bool) -> None:
    st = kit.plain("steel", "#d2d5dd", .2, 1)
    for hw, low in drops:
        rig.add("Torso", kit.chain("neck_chain", [(.17, .10, 4.04), (hw * .95, y - .02, 3.93), (hw * .62, y, (3.90 + 1.6 * low) / 2.6), (0, y + .01, low), (-hw * .62, y, (3.90 + 1.6 * low) / 2.6), (-hw * .95, y - .02, 3.93), (-.17, .10, 4.04)], .042, st))
    if pendant:
        low = drops[-1][1]
        p = kit.mesh("pend", np.array([(0, .012, .05), (.028, 0, 0), (0, .02, 0), (-.028, 0, 0), (0, .01, -.12), (0, -.01, 0)]),
                     [(0, 2, 1), (0, 3, 2), (4, 1, 2), (4, 2, 3), (0, 1, 5), (0, 5, 3), (4, 5, 1), (4, 3, 5)], None, st)
        p.location = (0, y + .02, low - .08)
        rig.add("Torso", p)


def belt(rig: Rig, color: str, worn_edge: str) -> None:
    lf = Loft([(BELT - .075, .548, .318, .13, 0, 0), (BELT + .075, .545, .315, .13, 0, 0)], lambda u, z: 0 * u)

    def paint(U: Arr, Z: Arr) -> tuple[Arr, Arr]:
        c = shade(np.broadcast_to(hexc(color), (*U.shape, 3)), U, Z, 3, .25)
        st = line(np.abs(Z - BELT) - .055, .004)
        c = mix(c, worn_edge, .35 * st + .35 * smooth(.35, .9, unoise(U, Z, 14, 9)))
        return c, .5 + .3 * st
    rig.add("Torso", lf.build("belt", kit.cloth_mat("belt", paint, BELT - .075, BELT + .075, 1024), 8, 160, .02))
    steel = kit.plain("steel", "#ced1d8", .25, 1)
    bk = kit.frame_ring("buckle", .25, .21, .035, .02, steel)
    bk.location = (0, .345, BELT)
    pr = kit.rbox("prong", (.13, .025, .022), .008, steel)
    pr.location = (.04, .358, BELT)
    rig.add("Torso", bk, pr)
    lp = kit.fabric("loop", "#141217")
    for u in (.5 - .115, .5 + .115, .30, .70, .05, .95):
        p, n = lf.at(np.array([u]), BELT)
        b = kit.rbox("loop", (.07, .035, .23), .014, lp)
        rig.add("Torso", kit.place(b, p[0] + n[0] * .008, n[0], 0))


def hip_chains(rig: Rig, right: bool, left: bool) -> None:
    st = kit.plain("steel", "#c6c9d1", .22, 1)
    if right:
        rig.add("Torso", kit.chain("chain", [(.27, .36, 2.25), (.36, .43, 1.98), (.54, .44, 1.70), (.70, .28, 1.64), (.70, .05, 1.74), (.52, -.08, 1.90)], .088, st),
                kit.chain("chain", [(.27, .36, 2.22), (.40, .42, 2.02), (.56, .40, 1.88), (.67, .20, 1.86), (.54, -.02, 1.98)], .072, st))
    if left:
        rig.add("Torso", kit.chain("chain", [(-.27, .36, 2.25), (-.34, .42, 2.0), (-.46, .45, 1.80), (-.60, .40, 1.68), (-.70, .18, 1.72), (-.53, -.04, 1.90)], .08, st))


@dataclass
class Pants:
    paint: Callable[[int], kit.Paint]
    pocket: str
    edge: str
    pockets: list[tuple[int, float, float, float, float]]   # side, u(outer=.25, front=.5), z, w, h
    fold: float
    seed: int


def patch(surface: Loft, side: int, u: float, z: float, w: float, h: float, lift: float, puff: float, tilt: float, paint: kit.Paint, drape: float, seed_phase: float) -> bpy.types.Object:
    """Cloth panel sewn onto a loft and following its shape. lift: height of the edge, puff: extra height in the middle."""
    n, m = 30, 26
    a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    a2, b2 = a * np.sqrt(1 - .10 * b * b), b * np.sqrt(1 - .10 * a * a)          # softened corners
    per = 2 * math.pi * .40
    dx, dz = a2 * w / 2, b2 * h / 2
    X, Zz = dx * math.cos(tilt) - dz * math.sin(tilt), dx * math.sin(tilt) + dz * math.cos(tilt)
    edge = smooth(1.0, .90, np.maximum(np.abs(a), np.abs(b)))
    H = -.03 + edge * (lift + .03) + puff * (1 - a ** 4) * (1 - b ** 4) * (.55 + .75 * kit.ridge(np.sin(4.2 * a + 2.1 * b + seed_phase) * .7))
    V = np.empty((m, n, 3))
    for i in range(m):
        for j in range(n):
            zz = z + Zz[i, j] - drape * (1 - a[i, j] ** 2) * (.5 - .5 * b[i, j])
            uu = u + X[i, j] / per
            # smooth carrier: average of nearby surface points, so the panel bridges small folds
            p, nn = surface.at(np.array([uu if side > 0 else 1 - uu] * 3), max(.06, zz))
            V[i, j] = p[0] + nn[0] * H[i, j]
    K = np.pad(V, ((2, 2), (2, 2), (0, 0)), "edge")
    V = sum(K[i:i + m, j:j + n] for i in range(5) for j in range(5)) / 25 * .6 + V * .4
    uv = np.stack([(a + 1) / 2, (b + 1) / 2], -1).reshape(-1, 2)
    f = kit.grid_faces(m, n, False)
    return kit.mesh("patch", V.reshape(-1, 3), f if side < 0 else [q[::-1] for q in f], uv, kit.cloth_mat("patch", paint, 0, 1, 256))


def panel(color: str, edge: str, wear: float, seed: int) -> kit.Paint:
    """Hand-painted panel: rubbed light rim, a stitched line inside it, soft dirt and scratches."""
    def f(U: Arr, Z: Arr) -> tuple[Arr, Arr]:
        d = np.minimum(np.minimum(U, 1 - U), np.minimum(Z, 1 - Z))
        c = np.broadcast_to(hexc(color), (*U.shape, 3)) * (.80 + .55 * Z + .25 * noise(U, Z, 0 * U, 9, seed))[..., None]
        rub = smooth(-.35, .5, noise(U, Z, 0 * U, 14, seed + 1))
        rim = smooth(.10, .055, d) * (.35 + .65 * rub)
        stitch = line(d - .125, .008) * (np.sin((U + Z) * 120) > -.3)
        scr = smooth(.35, .8, noise(U * 2.5, Z * .7, 0 * U, 26, seed + 2)) * smooth(.1, .7, noise(U, Z, 0 * U, 7, seed + 3))
        return mix(c, edge, np.clip(wear * (rim + .45 * stitch + .8 * scr), 0, .95)), .5 + .3 * rim - .4 * stitch
    return f


def pocket(surface: Loft, side: int, u: float, z: float, w: float, h: float, color: str, edge: str, seed: int) -> list[bpy.types.Object]:
    """Cargo pocket: long backing panel, puffed bag, flap with a pointed droop and a snap."""
    outer = u < .32
    big, tilt, wear = (1.50, .10, 1.0) if outer else (1.12, 0, .85)
    w, h = w * big, h * big
    obs = [patch(surface, side, u + .01, z - h * .22, w * .98, h * 1.65, .022, .01, tilt, panel(color, edge, .45 * wear, seed), 0, 1.0),
           patch(surface, side, u, z, w, h, .07, .035 if outer else .02, tilt, panel(color, edge, .75 * wear, seed + 1), 0, 2.0),
           patch(surface, side, u, z + h * .33, w * 1.08, h * .42, .105, .035 if outer else .02, tilt, panel(color, edge, wear, seed + 2), .05, 3.0)]
    p, n = surface.at(np.array([u if side > 0 else 1 - u]), z + h * .18)
    btn = kit.place(kit.rbox("btn", (.04, .02, .04), .009, kit.plain("steel", "#9b9ea8", .3, 1)), p[0] + n[0] * .135, n[0], 0)
    return [*obs, btn]


def torn(red: str, dark: str, seed: int) -> kit.Paint:
    """Red cloth slashed with black, shadowed towards its edges."""
    def f(U: Arr, Z: Arr) -> tuple[Arr, Arr]:
        d = np.minimum(np.minimum(U, 1 - U), np.minimum(Z, 1 - Z))
        c = np.broadcast_to(hexc(red), (*U.shape, 3)) * (.55 + .55 * smooth(0, .25, d) + .25 * noise(U, Z, 0 * U, 8, seed))[..., None]
        gash = smooth(.15, .35, noise(U * 1.2 + Z * .6, Z * 1.5, 0 * U, 11, seed + 1))
        rub = smooth(.07, .03, d) * smooth(0, .5, noise(U, Z, 0 * U, 15, seed + 2))
        return mix(mix(c, dark, gash), "#a86a72", .5 * rub), .5 - .3 * gash
    return f


def ruffles(rig: Rig, legs: dict[int, Loft], red: str, dark: str, seed: int) -> None:
    """Loose torn layers bunched down the outside of each leg."""
    rng = np.random.default_rng(seed)
    for s, lf in legs.items():
        for i in range(13):
            ob = patch(lf, s, .16 + .07 * (i % 2) + rng.uniform(-.03, .03), 1.74 - i * .125, rng.uniform(.38, .66), rng.uniform(.24, .36), .05 + .03 * (i % 3), .09 * rng.uniform(.6, 1.4), rng.uniform(-.38, .38),
                       torn(red, dark, seed + 7 * i + s), .07, rng.uniform(0, 6))
            rig.add("Right Leg" if s > 0 else "Left Leg", ob)


def pants(rig: Rig, spec: Pants) -> dict[int, Loft]:
    """Huge cargos: smooth at the thigh, stacking into heavy folds over the shoe."""
    out = {}
    for s, part in ((1, "Right Leg"), (-1, "Left Leg")):
        def disp(u: Arr, z: Arr, s: int = s) -> Arr:
            u2 = u if s > 0 else 1 - u
            low = 1 - smooth(.35, 1.35, z)
            out_side = np.exp(-((u2 - .25) / .16) ** 2)
            a = spec.fold * (.25 + 1.0 * low + .5 * out_side * (1 - smooth(1.2, 1.8, z)))
            seam = -.012 * np.exp(-((u2 - .25) / .004) ** 2)
            roll = kit.ridge(.7 * np.sin(z * 15 + 1.3 * np.sin(2 * math.pi * u2 + s) + 1.2 * unoise(u2, z, 3, spec.seed + 20 + s)))
            return a * (folds(u2, z, 2.9, 1.2, spec.seed + (s > 0) * 3) - .45) + .075 * (roll - .4) * (1 - smooth(.42, .75, z)) + seam
        lx = s
        rings = [(.05, .36, .40, .15, lx * .43, .02), (.16, .385, .43, .17, lx * .435, .03), (.55, .365, .39, .15, lx * .41, .01), (1.2, .33, .345, .13, lx * .37, 0),
                 (1.75, .29, .32, .12, lx * .315, 0), (2.10, .26, .305, .11, lx * .275, 0)]
        lf = Loft(rings, disp)
        pf = spec.paint(s)
        mat = kit.cloth_mat(f"pants{s}", creased(lambda U, Z, s=s, pf=pf: pf(U if s > 0 else 1 - U, Z), lambda U, Z, s=s: folds(U if s > 0 else 1 - U, Z, 2.9, 1.2, spec.seed + (s > 0) * 3)), .05, 2.10, 2048)
        rig.add(part, lf.build("leg", mat, 260, 320, .05))
        for k, (ps, u, z, w, h) in enumerate(spec.pockets):
            if ps == s:
                rig.add(part, *pocket(lf, s, u, z, w, h, spec.pocket, spec.edge, spec.seed + 10 * k))
        shoe(rig, part, s)
        out[s] = lf
    pants_top(rig, INK_TROUSER)
    return out


def pants_top(rig: Rig, color: str) -> None:
    """Hip block with fly and front seams; stays with the torso so the legs can swing."""
    hips = Loft([(1.84, .43, .30, .12, 0, 0), (2.0, .535, .31, .12, 0, 0), (BELT + .11, .525, .298, .12, 0, 0)], lambda u, z: .008 * unoise(u, z, 6, 2))

    def hp(U: Arr, Z: Arr) -> tuple[Arr, Arr]:
        c = shade(np.broadcast_to(hexc(color), (*U.shape, 3)).copy(), U, Z, 7, .16)
        fly = line(U - .485, .0012) * smooth(1.95, 2.0, Z) + line(U - .5, .0012) * .6
        return mix(c, "#56535e", .5 * fly), .5 - .4 * line(U - .5, .003)
    rig.add("Torso", hips.build("hips", kit.cloth_mat("hips", hp, 1.84, BELT + .11, 1024), 40, 240, .03))


def shoe(rig: Rig, part: str, s: int) -> None:
    """Chunky square-toe sneaker poking out from under the hem."""
    x = s * .42
    sole = Loft([(0, .29, .50, .13, x, .13), (.10, .295, .505, .14, x, .13)], lambda u, z: 0 * u)
    rig.add(part, sole.build("sole", kit.plain("sole", "#8f8f9c", .5, 0), 6, 90, .02))
    up = Loft([(.09, .265, .46, .15, x, .12), (.22, .25, .43, .15, x, .09), (.34, .20, .33, .12, x, -.02), (.55, .18, .25, .12, x, -.1)], lambda u, z: 0 * u)
    rig.add(part, up.build("upper", kit.plain("upper", "#100f13", .42, 0), 20, 90, .04))
    toe = Loft([(.10, .272, .20, .13, x, .405), (.20, .245, .16, .12, x, .38), (.25, .19, .11, .09, x, .35)], lambda u, z: 0 * u)
    rig.add(part, toe.build("toe", kit.plain("toe", "#a9a8b4", .42, 0), 10, 90, .05))
    for k in range(3):
        lace = kit.rbox("lace", (.26 - .03 * k, .05, .028), .012, kit.plain("lace", "#1d1b22", .6, 0))
        lace.location = (x, .24 - .09 * k, .275 + .05 * k)
        lace.rotation_euler = (-.5, 0, 0)
        rig.add(part, lace)


# ------------------------------------------------------------------ hair
HAIR_C = np.array([0.0, -0.03, HEAD_Z + .02])
HEAD_MID = HAIR_C + np.array([0, 0, -.15])
HAIR_R = np.array([.60, .53, .66])


def on_scalp(phi: float, psi: float, r: float) -> Arr:
    """phi 0 = front, + = character's right; psi 0 = crown. Slightly boxy so it hugs the head."""
    d = np.array([math.sin(psi) * math.sin(phi), math.sin(psi) * math.cos(phi), math.cos(psi)])
    d /= (np.abs(d) ** 2.35).sum() ** (1 / 2.35)
    return HAIR_C + HAIR_R * d * r


@dataclass
class Clump:
    pts: list[Arr]
    width: float
    thick: float


def clump_mesh(name: str, cs: list[Clump], mat: bpy.types.Material, centre: Arr) -> bpy.types.Object:
    V, F, UV, k = [], [], [], 0
    for i, c in enumerate(cs):
        n = 26
        p = kit.catmull(c.pts, n)
        t = np.linspace(0, 1, n)
        prof = (.45 + .55 * smooth(0, .3, t)) * np.clip(1 - t ** 2.1, 0, 1)
        out = p - centre
        out[:, 2] = np.where(p[:, 2] < HEAD_Z - .2, 0.05, out[:, 2])
        v, f, uv = kit.sweep(p, c.width * prof + .002, c.thick * (.35 + .65 * prof) * prof ** .3 + .001, out, 16, .9)
        V.append(v)
        uv = uv * np.array([.25, 1.0]) + np.array([i * .377, i * .61])
        UV.append(uv)
        F += [tuple(a + k for a in q) for q in f]
        k += len(v)
    return kit.mesh(name, np.concatenate(V), F, np.concatenate(UV), mat)


def scalp(mat: bpy.types.Material, face_cut: float) -> bpy.types.Object:
    """Skull cap under the clumps so no skin shows through, open over the face."""
    nu, nv = 72, 40
    v = [on_scalp(2 * math.pi * j / nu, max(.02, (1.95 - face_cut * max(0, math.cos(2 * math.pi * j / nu)) ** .6) * i / (nv - 1)), .965) for i in range(nv) for j in range(nu)]
    uv = np.array([(j / nu * 6, i / nv) for i in range(nv) for j in range(nu)])
    return kit.mesh("scalp", np.array(v), kit.grid_faces(nv, nu, True), uv, mat)


def short_hair(rig: Rig, mat: bpy.types.Material, seed: int, flick: float, curl: float, reach: float, bangs: list[tuple[float, float, float, float]],
               part_phi: float, wisps: int) -> None:
    """Layered messy cut. bangs: (phi deg at root, phi deg at tip, tip z offset from eyes, width)."""
    rng = np.random.default_rng(seed)
    cs: list[Clump] = []
    layers = ((24, .97, 2.10 * reach, 1.00, .25, .15, 46), (22, 1.01, 1.95 * reach, 1.07, .8, .16, 40), (18, 1.04, 1.72 * reach, 1.13, 1.15, .155, 38), (13, 1.06, 1.36 * reach, 1.15, 1.1, .145, 46))
    for n, r0, psi1, rad, fl, w, lo in layers:
        for i in range(n):
            ph = math.radians(lo) + (2 * math.pi - 2 * math.radians(lo)) * (i + .5 + rng.uniform(-.3, .3)) / n
            tw = rng.normal(0, .12) + curl * rng.choice((-1, 1)) * .3
            e = psi1 * rng.uniform(.78, 1.10)
            f = flick * fl * rng.uniform(.5, 1.4)
            q = on_scalp(ph + tw * .8, e * .88, rad + .04 + .05 * f + .05 * curl)
            away = np.array([math.sin(ph + tw * 2.2), math.cos(ph + tw * 2.2), 0.0])
            along = np.array([away[1], -away[0], 0.0]) * rng.choice((-1, 1)) * curl
            hook = curl * rng.uniform(.5, 1.2)                     # curly tips swing out, then turn back up
            cs.append(Clump([on_scalp(ph * .96 + part_phi * .04, .08, r0), on_scalp(ph, e * .30, r0 + .05 + .05 * curl), on_scalp(ph + tw * .3, e * .60, rad + .05 + .03 * curl) + along * .05, q - along * .03,
                             q + away * (.05 * f + .05 * hook) + along * .04 + np.array([0, 0, -.15 + .02 * hook]),
                             q + away * (.13 * f + .08 * hook) + along * .10 + np.array([0, 0, -.30 + .05 * f + .12 * hook])],
                            w * rng.uniform(.75, 1.15) * (1 + .18 * curl), .042 * rng.uniform(.8, 1.25) * (1 + .5 * curl)))
    cs += fringe(bangs, rng)
    for i in range(wisps):
        ph, s = math.radians(part_phi + 18 * (i - wisps / 2 + .5)), (-1 if i % 2 else 1)
        b = on_scalp(ph, .18, 1.06)
        ln = rng.uniform(.25, .4)
        cs.append(Clump([b, b + np.array([s * .04, .02, .12]), b + np.array([s * ln * .55, .03, .17]), b + np.array([s * ln, .05, .10])], .028, .016))
    rig.add("Head", scalp(mat, .95), clump_mesh("hair", cs, mat, HEAD_MID))


def fringe(bangs: list[tuple[float, float, float, float]], rng: np.random.Generator) -> list[Clump]:
    """Pointed locks over the forehead; tip height measured from the eye line."""
    cs = []
    eye = HEAD_Z + .02
    for i, (p0, p1, dz, w) in enumerate(bangs):
        a0, a1 = math.radians(p0), math.radians(p1)
        lift = 1.06 + .035 * (i % 3)
        root, top = on_scalp(a0 * .5, .22, lift), on_scalp(a0, .72, lift + .04)
        z = eye + dz
        tipx = .47 * math.sin(a1) * 1.12
        tipy = .385 * (1 if abs(p1) < 55 else math.cos(a1) * 1.5) + .05 + .02 * (i % 2)
        mid = np.array([(top[0] + tipx) / 2 + .02 * rng.normal(), max(tipy, .40) + .045, (top[2] * .45 + z * .55)])
        tip = np.array([tipx, tipy, z])
        cs.append(Clump([root, top, mid, tip], w, .042))
    return cs


def long_hair(rig: Rig, mat: bpy.types.Material, seed: int, length: float, bangs: list[tuple[float, float, float, float]], front: list[tuple[float, float, float, float]],
              wave: float, wisps: int) -> None:
    """Sheet of long locks from a centre part. front: (phi deg, x, tip z, width) locks falling before the shoulders."""
    rng = np.random.default_rng(seed)
    cs: list[Clump] = []
    for layer, (n, r0, w) in enumerate(((30, .92, .13), (24, .97, .135), (18, 1.02, .125))):
        for i in range(n):
            lo = math.radians(64 - 6 * layer)
            ph = lo + (2 * math.pi - 2 * lo) * (i + .5 + rng.uniform(-.25, .25)) / n
            sgn = math.sin(ph)
            end = length + rng.uniform(0, .5) + .25 * layer
            pts = [on_scalp(ph * .6 + (0 if ph < math.pi else .8 * math.pi), .10, r0), on_scalp(ph, .55, r0 + .03), on_scalp(ph, 1.15, r0 + .05), on_scalp(ph, 1.62, r0 + .04)]
            b = pts[-1]
            dz = b[2] - end
            fan = smooth(.35, .95, abs(sgn)) * (.45 + .55 * (i % 3) / 2) * min(1, (HEAD_Z - length) / 2.2) ** 2        # side locks fan out past the arms
            for k in (.25, .5, .75, 1.0):
                wv = wave * math.sin(k * 7 + i * 1.7)
                x = b[0] * (1 + .12 * k) + math.copysign(fan * .46 * math.sin(min(1, k * 1.25) * math.pi / 2), sgn) + wv
                y = b[1] * (1 - .7 * fan * k) - (1 - fan) * .16 * min(1, k * 2.5) + fan * (.06 - .34 * math.sin(k * math.pi))
                pts.append(np.array([x, y, b[2] - dz * k]))
            cs.append(Clump(pts, w * rng.uniform(.8, 1.2), .045))
    for ph, x, z, w in front:
        a = math.radians(ph)
        s = math.copysign(1, ph)
        pts = [on_scalp(a * .4, .12, .99), on_scalp(a * .9, .62, 1.01), on_scalp(a, 1.15, 1.0), np.array([s * .49, .30, HEAD_Z - .1]),
               np.array([s * (abs(x) + .03), .34, 3.95]), np.array([x + wave, .42, (3.95 + z) / 2]), np.array([x - s * .05, .42, z])]
        cs.append(Clump(pts, w, .04))
    cs += fringe(bangs, rng)
    for i in range(wisps):
        s = 1 if i % 2 else -1
        e = length + rng.uniform(-.1, .5)
        cs.append(Clump([on_scalp(s * 1.5, 1.0, 1.1), np.array([s * .60, .02, 4.1]), np.array([s * .98, .1, 3.5]), np.array([s * 1.06, .12, 2.8]), np.array([s * (.98 + .1 * rng.random()), .08, e])], .018, .012))
    rig.add("Head", scalp(mat, .95), clump_mesh("hair", cs, mat, HEAD_MID))


def bun(rig: Rig, c: tuple[float, float, float], r: float, mat: bpy.types.Material, seed: int, loose: int) -> None:
    """Knot of hair wound round itself, with a few escaping loops."""
    rng = np.random.default_rng(seed)
    o, cs = np.array(c), []
    for i in range(16):
        ax = rng.normal(size=3)
        ax /= np.linalg.norm(ax)
        e1 = np.cross(ax, [.3, .2, 1.0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(ax, e1)
        cs.append(Clump([o + r * (.90 + .05 * (i % 3)) * (math.cos(t) * e1 + math.sin(t) * e2) for t in np.linspace(0, 3.6, 9)], r * .46, r * .17))
    th, n = np.linspace(0, math.pi, 20), 28
    ball = [o + r * .93 * np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)]) for t in th for a in np.arange(n) / n * 2 * math.pi]
    uv = np.array([(a / n * 3, t / 20) for t in range(20) for a in range(n)])
    rig.add("Head", kit.mesh("bun_core", np.array(ball), kit.grid_faces(20, n, True), uv, mat))
    for _ in range(loose):
        d = rng.normal(size=3) * [1, .6, .7]
        d /= np.linalg.norm(d)
        side = np.cross(d, [0, 1, 0]) * rng.choice((-1, 1))
        cs.append(Clump([o + d * r * .8, o + d * r * 1.12, o + d * r * 1.2 + side * r * .4, o + d * r * 1.05 + side * r * .9 + np.array([0, 0, -.04])], r * .20, r * .10))
    rig.add("Head", clump_mesh("bun", cs, mat, o))


def pigtail(rig: Rig, side: int, mat: bpy.types.Material, seed: int, low: float) -> None:
    rng = np.random.default_rng(seed)
    tie = np.array([side * .64, -.06, HEAD_Z + .46])
    cs = []
    for i in range(20):
        a = 2 * math.pi * i / 20 * 2.4
        k = .30 + .70 * (i / 20) ** .5
        off = np.array([math.cos(a) * .15 * k, math.sin(a) * .15 * k, 0])
        e = low + rng.uniform(0, .75)
        wv = rng.uniform(-.06, .06)
        cs.append(Clump([tie - np.array([side * .05, 0, .02]), tie + np.array([side * .14, 0, .10]) + off * .7, tie + np.array([side * .27, .02, -.16]) + off,
                         np.array([side * .90, 0, 3.9]) + off * 1.2, np.array([side * (.92 + wv), .0, 3.2]) + off * 1.5, np.array([side * (1.06 + wv), .02, 2.7]) + off * 1.5,
                         np.array([side * (1.02 - wv), .04, e]) + off * 1.1], .125 * rng.uniform(.8, 1.2), .05))
    rig.add("Head", clump_mesh("tail", cs, mat, np.array([side * .62, -.02, 3.8])))


def bow(rig: Rig, side: int, color: str) -> None:
    m, o = kit.fabric("bow", color), np.array([side * .62, .22, HEAD_Z + .50])
    for s in (-1, 1):
        t = np.linspace(0, 1, 30)
        loop = kit.catmull([o, o + [s * .12, .04, .05], o + [s * .25, .05, .09], o + [s * .33, .04, .10]], 30)
        v, f, uv = kit.sweep(loop, (.035 + .105 * smooth(0, .75, t)) * np.clip(1 - t ** 9, 0, 1) ** .5 + .002, .035 + .035 * np.sin(t * 3.1), np.tile([0, 1.0, 0], (30, 1)), 20, .6)
        rig.add("Head", kit.mesh("loop", v, f, uv, m))
        tail = kit.catmull([o, o + [s * .07, .05, -.13], o + [s * .15, .06, -.28], o + [s * .19, .05, -.36]], 30)
        v, f, uv = kit.sweep(tail, .035 + .06 * t, np.full(30, .014), np.tile([0, 1.0, 0], (30, 1)), 14, .5)
        rig.add("Head", kit.mesh("ribbon", v, f, uv, m))
    k = kit.rbox("knot", (.10, .09, .11), .04, m)
    k.location = tuple(o + [0, .03, 0])
    rig.add("Head", k)


def ear_cup(c: tuple[float, float, float], yaw: float, tilt: float, r: float) -> list[bpy.types.Object]:
    """Headphone cup: cushion, shell and a silver ring, facing along local +X."""
    obs = []
    for nm, h, rr, x, col, ro in (("cush", .09, r * .95, 0, "#141317", .7), ("shell", .09, r, .075, "#1b1a1f", .3), ("ring", .02, r * .84, .125, "#8f919c", .25), ("disc", .03, r * .72, .13, "#131216", .3)):
        n = 40
        prof = [(0, -h / 2), (rr * .8, -h / 2), (rr, -h / 4), (rr, h / 4), (rr * .8, h / 2), (0, h / 2)]
        prof = kit.catmull([(a, b, 0) for a, b in prof], 20)
        v = [(x + q[1], max(q[0], 0) * math.cos(t), max(q[0], 0) * 1.1 * math.sin(t)) for q in prof for t in np.arange(n) / n * 2 * math.pi]
        ob = kit.mesh(nm, np.array(v), kit.grid_faces(20, n, True), None, kit.plain(nm, col, ro, .8 if nm == "ring" else 0))
        ob.location, ob.rotation_euler = c, (0, tilt, yaw)
        obs.append(ob)
    return obs


def headphones_on(rig: Rig) -> None:
    dark, sil = kit.plain("hp", "#1b1a1f", .35, 0), kit.plain("hp_s", "#9a9ca8", .25, .9)
    t = np.linspace(0, math.pi, 9)
    rig.add("Head", kit.tube("band", [(.76 * math.cos(a), 0, HEAD_Z + .12 + .80 * math.sin(a)) for a in t], .026, dark, 90),
            kit.tube("band2", [(.715 * math.cos(a), 0, HEAD_Z + .13 + .74 * math.sin(a)) for a in t[1:-1]], .014, sil, 70))
    for s in (1, -1):
        rig.add("Head", *ear_cup((s * .64, .06, HEAD_Z - .02), .25 if s > 0 else math.pi - .25, 0, .25))
        y = kit.rbox("yoke", (.05, .09, .20), .02, sil)
        y.location = (s * .76, 0, HEAD_Z + .20)
        rig.add("Head", y)


def headphones_neck(rig: Rig) -> None:
    dark = kit.plain("hp", "#1b1a1f", .35, 0)
    rig.add("Torso", kit.tube("band", [(.27, .42, 3.90), (.44, .20, 4.08), (.40, -.18, 4.17), (0, -.36, 4.18), (-.40, -.18, 4.17), (-.44, .20, 4.08), (-.27, .42, 3.90)], .035, dark, 90),
            *ear_cup((.27, .46, 3.82), math.radians(50), 0, .165), *ear_cup((-.27, .46, 3.82), math.radians(130), 0, .165))


def glasses(rig: Rig) -> None:
    m = kit.plain("frame", "#1a181d", .3, .5)
    for s in (1, -1):
        g = kit.frame_ring("lens", .30, .27, .134, .011, m)
        g.location = (s * .195, .455, HEAD_Z - .01)
        rig.add("Head", g, kit.tube("arm", [(s * .345, .455, HEAD_Z + .03), (s * .42, .30, HEAD_Z + .04), (s * .44, -.05, HEAD_Z + .02)], .011, m, 20))
    rig.add("Head", kit.tube("bridge", [(.06, .455, HEAD_Z), (0, .47, HEAD_Z + .03), (-.06, .455, HEAD_Z)], .011, m, 16))


def hair_clip(rig: Rig, side: int, z: float) -> None:
    st = kit.plain("steel", "#d8dae2", .2, 1)
    p = on_scalp(side * .95, 1.05, 1.17)
    n = np.array([math.sin(side * .95), math.cos(side * .95), .25])
    for r in (.5, -.35):
        rig.add("Head", kit.place(kit.frame_ring("clip", .035, .20, .015, .008, st), p + [0, 0, z], n, r))


def crop_top(rig: Rig, color: str, accent: str, ribbed: bool, extra: kit.Paint | None, strap: float) -> None:
    """Straight-neck cropped top with shoulder straps and a hem band."""
    z0, z1 = 2.97, 3.62

    def paint(U: Arr, Z: Arr) -> tuple[Arr, Arr]:
        c = shade(np.broadcast_to(hexc(color), (*U.shape, 3)).copy(), U, Z, 5, .2)
        r = ribs(U, 64) if ribbed else np.full(U.shape, .5)
        c = c * (.72 + .5 * r)[..., None] if ribbed else c
        hem = line(Z - 3.05, .006) + line(Z - 3.57, .005)
        c, h = mix(c, accent, .5 * hem), .25 + .5 * r - .2 * hem
        if extra is not None:
            m, _ = extra(U, Z)
            c = np.where(m[..., :1] >= 0, m, c)
        return c, h
    lf = torso_shell(rig, "crop", z0, z1, .018, paint, .035, 9, .045)
    m = kit.fabric("strap", color)
    for s in (1, -1):
        y = float(lf.at(np.array([.5]), z1)[0][0][1])
        path = kit.catmull([(s * .36, y - .03, z1 - .05), (s * .37, .29, 3.85), (s * .385, .24, SHOULDER - .01), (s * .385, 0, SHOULDER + .014), (s * .385, -.24, SHOULDER - .01), (s * .37, -.30, 3.6)], 50)
        out = np.stack([0 * path[:, 0], path[:, 1] * 2.2, np.where(path[:, 2] > 3.95, 1.0, .05)], -1)
        v, f, uv = kit.sweep(path, np.full(50, strap), np.full(50, .018), out, 12, .6)
        rig.add("Torso", kit.mesh("strap", v, f, uv, m))


def off_sleeve(rig: Rig, paint: kit.Paint, band: str, cuff_c: str, seed: int) -> None:
    """Baggy sleeve that hangs off the shoulder from a ribbed band."""
    for s in (1, -1):
        sleeve(rig, "sleeve", s, 2.14, 3.48, .235, .285, .10, .14, 2.8, paint, seed)
        cuff(rig, s, 3.38, 3.60, .255, .305, band, 46)
        cuff(rig, s, 2.03, 2.19, .195, .235, cuff_c, 44)


def face_png(path: str, iris: str, brow: str, line_c: str, lids: float, lash: float, brows: bool) -> str:
    """The sheet's tired half-lidded anime face, drawn big and shrunk for clean edges."""
    from PIL import Image, ImageDraw, ImageFilter
    S = 2048

    def P(x: float, z: float) -> tuple[float, float]:          # studs from head centre (x + = viewer's right)
        return (S * (.5 + x / .9), S * (.5 - z / .9))

    def poly(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [P(x, z) for x, z in kit.catmull([Vector((a, b, 0)) for a, b in pts], 60)[:, :2]]
    im = Image.new("RGBA", (S, S), (*(int(v * 255) for v in hexc("#e9d5d2")), 0))
    blush = Image.new("RGBA", (S, S), (214, 120, 118, 0))
    bd = ImageDraw.Draw(blush)
    for s in (-1, 1):
        x, y = P(s * .235, -.075)
        bd.ellipse((x - 190, y - 75, x + 190, y + 75), fill=(205, 105, 108, 120))
        x, y = P(s * .20, .07)
        bd.ellipse((x - 210, y - 75, x + 210, y + 75), fill=(140, 95, 105, 120))
    im = Image.alpha_composite(im, blush.filter(ImageFilter.GaussianBlur(55)))
    d = ImageDraw.Draw(im)
    ic, lc = tuple(int(v * 255) for v in hexc(iris)), tuple(int(v * 255) for v in hexc(line_c))
    for s in (-1, 1):
        cx, cz = s * .205, .018

        def q(pts: list[tuple[float, float]], s: int = s, cx: float = cx, cz: float = cz) -> list[tuple[float, float]]:
            return [(cx + s * a, cz + b) for a, b in pts]
        top, bot = .003 * lids, -.055
        white = poly(q([(-.105, -.005), (-.05, top), (.05, top), (.118, .006)])) + poly(q([(.118, .006), (.085, -.035), (.03, bot), (-.05, bot + .006), (-.105, -.005)]))
        eye = Image.new("L", (S, S), 0)
        ImageDraw.Draw(eye).polygon(white, fill=255)
        ew = Image.new("RGBA", (S, S), (238, 232, 236, 255))
        e = ImageDraw.Draw(ew)
        x, y = P(cx - s * .004, cz - .004)
        e.ellipse((x - 150, y - 150, x + 150, y + 150), fill=tuple(int(v * .32) for v in ic) + (255,))
        e.ellipse((x - 134, y - 134, x + 134, y + 134), fill=ic + (255,))
        e.ellipse((x - 105, y - 10, x + 105, y + 128), fill=tuple(min(255, int(v * 1.0 + 38)) for v in ic) + (255,))
        e.ellipse((x - 46, y - 62, x + 46, y + 50), fill=tuple(int(v * .28) for v in ic) + (255,))
        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(sh).polygon([(px, py + 42) for px, py in white[:60]] + [(white[59][0], 0), (white[0][0], 0)], fill=(20, 5, 12, 165))
        ew = Image.alpha_composite(ew, sh.filter(ImageFilter.GaussianBlur(9)))
        e = ImageDraw.Draw(ew)
        e.ellipse((x - 92, y - 52, x - 50, y - 14), fill=(255, 235, 238, 255))
        im.paste(ew, (0, 0), eye)
        d = ImageDraw.Draw(im)
        # upper lid: heavy tapered lash line, winged on the outer side
        t = .035 * lash
        up = poly(q([(-.118, -.014), (-.055, top + t), (.05, top + t * 1.25), (.125, .016 + t * .4), (.160, -.006)]))
        lo = poly(q([(.160, -.006), (.112, -.002), (.05, top - .005), (-.05, top - .005), (-.118, -.014)]))
        d.polygon(up + lo, fill=lc + (255,))
        d.polygon(poly(q([(.160, .018), (.125, .010), (.10, -.018)])) + poly(q([(.10, -.018), (.112, -.006), (.16, .018)])), fill=lc + (255,))
        d.polygon(poly(q([(.128, -.002), (.088, -.040), (.02, bot - .002)])) + poly(q([(.02, bot - .008), (.095, -.050), (.128, -.002)])), fill=lc + (255,))
        d.line(poly(q([(.03, bot - .004), (-.03, bot + .001), (-.07, -.036)])), fill=(70, 30, 38, 200), width=8)
        d.line(poly(q([(-.085, top + t + .022), (0, top + t + .036), (.10, top + t + .018)])), fill=(96, 62, 70, 190), width=9)
        if brows:
            bz = .155
            bc = tuple(int(v * 255) for v in hexc(brow))
            d.polygon(poly(q([(-.085, bz - .022), (.0, bz + .016), (.115, bz - .008)])) + poly(q([(.115, bz - .010), (.0, bz - .004), (-.085, bz - .036)])), fill=bc + (255,))
    d.line(poly([(-.042, -.186), (0, -.178), (.042, -.186)]), fill=(52, 22, 28, 255), width=19)
    d.line(poly([(-.030, -.204), (0, -.200), (.030, -.204)]), fill=(190, 140, 138, 90), width=10)
    im.resize((1024, 1024), Image.LANCZOS).save(path)
    return path


def noob_face(path: str) -> str:
    from PIL import Image, ImageDraw
    S = 2048
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(x: float, z: float) -> tuple[float, float]:
        return (S * (.5 + x / .9), S * (.5 - z / .9))
    for s in (-1, 1):
        x, y = P(s * .115, .06)
        d.ellipse((x - 52, y - 66, x + 52, y + 66), fill=(16, 12, 8, 255))
        d.ellipse((x - 22, y - 40, x + 8, y - 8), fill=(240, 225, 170, 255))
        d.polygon([P(s * .045, .115), P(s * .20, .20), P(s * .195, .165), P(s * .055, .095)], fill=(16, 12, 8, 255))
    d.line([P(-.085, -.13), P(-.03, -.125), P(.075, -.12)], fill=(16, 12, 8, 255), width=24)
    im.resize((1024, 1024), Image.LANCZOS).save(path)
    return path


def slim(rig: Rig) -> None:
    """Narrower, softer-shouldered build above the hips; the trousers keep their full width."""
    for part, obs in rig.parts.items():
        if part == "Head":
            continue
        for ob in obs:
            bpy.context.view_layer.update()
            m, me = ob.matrix_world.copy(), ob.data
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            M = np.array(m)
            w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            k = 1 - .19 * smooth(.9, 2.3, w[:, 2])
            drop = .13 * smooth(.62, 1.1, np.abs(w[:, 0])) * smooth(3.55, 4.0, w[:, 2])
            w = np.stack([w[:, 0] * k, w[:, 1] * (1 - .5 * (1 - k)), w[:, 2] - drop], -1)
            I = np.linalg.inv(M)
            me.vertices.foreach_set("co", (w @ I[:3, :3].T + I[:3, 3]).ravel())
            me.update()
