"""Things the story needs: love counters, food, phone, umbrella, party clothes, weather and manga marks."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter

from cast import kit
from cast.kit import Loft, catmull, hexc, lin, mesh, place, plain, rbox, rrect, tube
from film.actor import empty

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "fonts", "Montserrat-900.ttf")
MARKS = os.path.join(ROOT, ".cache", "marks")
Obs = list[bpy.types.Object]


def glow(name: str, color: str, power: float) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value, e.inputs[1].default_value = (*lin(hexc(color)), 1), power
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def group(name: str, obs: Obs) -> bpy.types.Object:
    g = empty(name, None, (0, 0, 0))
    for o in obs:
        o.parent = g
    return g


def descendants(g: bpy.types.Object) -> Obs:
    return [o for o in g.children_recursive if o.type != "EMPTY"]


def text(body: str, size: float, mat: bpy.types.Material, depth: float) -> bpy.types.Object:
    """Solid letters standing in XZ, reading correctly from -Y."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.body, cu.size, cu.align_x, cu.align_y = body, size, "CENTER", "CENTER"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = depth, size * .012, 2
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.data.materials.append(mat)
    return ob


def heart(size: float, mat: bpy.types.Material) -> bpy.types.Object:
    a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    x, z = 16 * np.sin(a) ** 3, 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)
    rows = [np.stack([x * k, np.full(48, y), z * k], -1) for k, y in ((.02, -4.2), (.55, -3.7), (.88, -2.2), (1, 0), (.88, 2.2), (.55, 3.7), (.02, 4.2))]
    return mesh("heart", np.concatenate(rows) * size / 32, kit.grid_faces(7, 48, True), None, mat)


def sign_width(value: str) -> float:
    return .50 * len(value.replace(",", "")) + .18 * value.count(",") + .46


def counter(value: str) -> bpy.types.Object:
    """Little flip-board sign. Zero glows icy, love glows pink, millions glow gold."""
    zero, rich = value.strip("0,") == "", len(value) > 3
    col = "#7fd0ff" if zero else "#ffb81f" if rich else "#ff3d8b"
    w = sign_width(value) - .16
    shell, trim = plain("ct_shell", "#17121f", .35, 0), plain("ct_trim", "#f4c26a" if not zero else "#a9bccb", .25, 1)
    lit = glow("ct_lit", col, 1.6 if zero else 1.9)
    obs = [rbox("plate", (w + .16, .22, 1.02), .16, trim), rbox("face", (w, .30, .86), .13, shell)]
    x = -w / 2 + .15
    for ch in value:
        cw = .18 if ch == "," else .50
        t = text(ch, .68 if ch != "," else .6, lit, .02)
        t.location = (x + cw / 2, -.17, -.01 if ch != "," else -.10)
        obs.append(t)
        if ch != ",":
            fl = rbox("flip", (.44, .05, .70), .05, plain("flip", "#2a2236", .5, 0))
            fl.location = (x + cw / 2, -.135, 0)
            obs.append(fl)
        x += cw
    h = heart(.36, lit)
    h.location = (0, -.05, .66)
    obs.append(h)
    if zero:
        for s in (1, -1):                            # a crack through the cold heart
            c = rbox("crack", (.035, .2, .15), .01, shell)
            c.location, c.rotation_euler = (s * .018, -.06, .66 + s * .055), (0, s * .6, 0)
            obs.append(c)
    return group("counter_" + value, obs)


def pizza() -> bpy.types.Object:
    """Open box with a pulled slice; the box lies flat and faces -Y."""
    card, crust, cheese, pep, leaf = plain("card", "#d9a873", .8, 0), plain("crust", "#c98338", .7, 0), plain("cheese", "#ffc94a", .35, 0), plain("pep", "#b3261c", .4, 0), plain("basil", "#3c8a2e", .5, 0)
    obs = [rbox("box", (1.9, 1.9, .16), .04, card)]
    lid = rbox("lid", (1.9, .08, .95), .03, card)
    lid.location, lid.rotation_euler = (0, 1.05, .5), (-.28, 0, 0)
    sign = text("SHREESH PIZZA", .19, plain("ink", "#a3201a", .6, 0), .004)
    sign.location, sign.rotation_euler = (0, 1.03, .68), (math.pi / 2 - .28, 0, 0)
    obs += [lid, sign]

    def lathe(name: str, prof: list[tuple[float, float]], m: bpy.types.Material, n: int) -> bpy.types.Object:
        a = np.arange(n) / n * 2 * math.pi
        v = np.array([(r * math.cos(t), r * math.sin(t), z) for r, z in prof for t in a])
        return mesh(name, v, kit.grid_faces(len(prof), n, True), None, m)
    obs += [lathe("crust", [(.01, .09), (.80, .09), (.86, .14), (.86, .20), (.80, .25), (.72, .21)], crust, 40), lathe("cheese", [(.76, .19), (.6, .225), (.3, .23), (.01, .232)], cheese, 40)]
    rng = np.random.default_rng(4)
    for i in range(9):
        r, a = (.55, i / 6 * 2 * math.pi) if i < 6 else (.24, i * 2.1)
        o = lathe("pep", [(.01, .262), (.10, .262), (.125, .25), (.125, .22)], pep, 18)
        o.location = (r * math.cos(a), r * math.sin(a), 0)
        b = rbox("basil", (.13, .07, .02), .009, leaf)
        b.location, b.rotation_euler = (r * .7 * math.cos(a + .5), r * .7 * math.sin(a + .5), .25), (0, .2, rng.uniform(0, 6))
        obs += [o, b]
    return group("pizza", obs)


def lunch() -> bpy.types.Object:
    """Cute pink bento holding one lump of charcoal and a flag."""
    pink, cream = plain("bento", "#f59ac0", .3, 0), plain("bento_in", "#fff3ea", .5, 0)
    coal, nt, b = kit.principled("coal", .95, .1, 0, 0)
    b.inputs["Base Color"].default_value = (.012, .011, .012, 1)
    cr = nt.nodes.new("ShaderNodeTexVoronoi")
    cr.feature, cr.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 3.2
    mr = nt.nodes.new("ShaderNodeMapRange")
    for k, v in ((1, .0), (2, .045), (3, 9.), (4, 0.)):
        mr.inputs[k].default_value = v
    nt.links.new(cr.outputs["Distance"], mr.inputs[0])
    nt.links.new(mr.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (1, .16, .02, 1)
    obs = [rbox("box", (1.45, 1.05, .42), .14, pink), rbox("in", (1.25, .85, .40), .10, cream)]
    obs[1].location = (0, 0, .04)
    a, c = np.meshgrid(np.arange(36) / 36 * 2 * math.pi, np.linspace(.02, math.pi - .02, 20))
    d = np.stack([np.sin(c) * np.cos(a), np.sin(c) * np.sin(a), np.cos(c)], -1).reshape(-1, 3)
    r = 1 + .16 * kit.noise(d[:, 0], d[:, 1], d[:, 2], 5, 3) + .07 * kit.noise(d[:, 0], d[:, 1], d[:, 2], 14, 5)
    lump = mesh("coal", d * r[:, None] * [.50, .36, .32], kit.grid_faces(20, 36, True), None, coal)
    lump.location = (0, 0, .36)
    obs.append(lump)
    for s in (-1, 1):
        leaf = rbox("leaf", (.24, .2, .03), .012, plain("lettuce", "#6cc24a", .5, 0))
        leaf.location, leaf.rotation_euler = (s * .5, -.25, .28), (.3, s * .4, s)
        obs.append(leaf)
    stick = rbox("stick", (.03, .03, .55), .01, plain("stick", "#e6cfa0", .6, 0))
    stick.location = (.16, 0, .86)
    flag = heart(.24, glow("flag", "#ff4f93", 1.6))
    flag.location = (.16, 0, 1.12)
    return group("lunch", obs + [stick, flag])


def phone() -> bpy.types.Object:
    scr = rbox("screen", (.30, .012, .56), .005, glow("screen", "#a8d4ff", 3.2))
    scr.location = (0, -.045, 0)
    return group("phone", [rbox("case", (.36, .08, .64), .035, plain("case", "#141218", .3, 0)), scr])


def comic() -> bpy.types.Object:
    a = np.linspace(0, 4 * math.pi, 70)
    r = .13 + .012 * a / math.pi
    v = np.array([(q * math.cos(t), q * math.sin(t), z) for z in (-.8, .8) for t, q in zip(a, r)])
    m = mesh("comic", v, kit.grid_faces(2, 70, False), None, plain("comic", "#ffd23e", .5, 0))
    m.modifiers.new("t", "SOLIDIFY").thickness = .012
    band = mesh("band", np.array([(.185 * math.cos(t), .185 * math.sin(t), z) for z in (-.16, .16) for t in np.arange(30) / 30 * 2 * math.pi]), kit.grid_faces(2, 30, True), None, plain("band", "#e0312f", .5, 0))
    return group("comic", [m, band])


def umbrella(color: str, second: str) -> bpy.types.Object:
    """Scalloped dome on a hooked cane; origin at the hand."""
    n, rings = 96, 14
    obs: Obs = []
    a = np.arange(n) / n * 2 * math.pi
    rows = []
    for i in range(rings):
        k = i / (rings - 1)
        r = 2.25 * math.sin(k * 1.35) / math.sin(1.35)
        rib = np.abs(np.sin(a * 4))
        rows.append(np.stack([r * np.cos(a) * (1 - .07 * k * rib), r * np.sin(a) * (1 - .07 * k * rib), 3.3 + .95 * (math.cos(k * 1.35) - math.cos(1.35)) / (1 - math.cos(1.35)) + .13 * k * k * rib], -1))
    dome = mesh("dome", np.concatenate(rows), kit.grid_faces(rings, n, True), None, plain("dome", color, .45, 0))
    dome.data.materials.append(plain("dome2", second, .45, 0))
    for f in dome.data.polygons:
        f.material_index = (f.index % n) * 8 // n % 2
    dome.modifiers.new("t", "SOLIDIFY").thickness = .03
    steel = plain("cane", "#d8dbe4", .25, 1)
    obs += [dome, tube("cane", [(0, 0, -.9), (0, 0, 1), (0, 0, 2.6), (0, 0, 4.5)], .045, steel, 30),
            tube("hook", [(0, 0, -.85), (0, 0, -1.1), (.14, 0, -1.28), (.3, 0, -1.12)], .07, plain("hook", "#5b2f1c", .4, 0), 24)]
    return group("umbrella", obs)


def party() -> bpy.types.Object:
    """Ruffled skirt worn over the trousers; origin at the hips (z = 2.1)."""
    obs: Obs = []
    for i, (z0, r0, r1, c) in enumerate(((-1.25, .55, 1.28, "#ff8fbd"), (-.85, .50, 1.12, "#ffc2da"), (-.45, .46, .96, "#ff74ad"))):
        u = np.arange(220) / 220
        rows = []
        for k in np.linspace(0, 1, 16):
            x, y, nx, ny = rrect(u, r0 + (r1 - r0) * k ** .8, (r0 + (r1 - r0) * k ** .8) * .86, .4)
            f = .11 * k * np.sin(u * 2 * math.pi * 17 + i)
            rows.append(np.stack([x + nx * f, y + ny * f, np.full(220, .22 + (z0 - .22) * k) + .05 * k * np.cos(u * 2 * math.pi * 17 + i)], -1))
        m = mesh("ruffle", np.concatenate(rows), kit.grid_faces(16, 220, True), None, plain("silk", c, .38, 0))
        m.modifiers.new("t", "SOLIDIFY").thickness = .03
        obs.append(m)
    return group("party", obs)


def big_bow() -> bpy.types.Object:
    pink = plain("bowsilk", "#ff5f9e", .35, 0)
    obs: Obs = []
    for s in (1, -1):
        r = [(.03, .07, .10, .06, 0, 0), (.25, .15, .20, .1, 0, 0), (.55, .18, .34, .14, 0, 0), (.74, .10, .28, .09, 0, 0)]
        o = Loft(r, lambda u, z: .018 * np.sin(u * 50)).build("loop", pink, 30, 60, .05)
        o.rotation_euler = (0, s * 1.25, 0)
        obs.append(o)
    return group("bow", obs + [rbox("knot", (.24, .30, .24), .09, plain("knot", "#ff86b6", .35, 0))])


def puffs(n: int, color: str, seed: int) -> Obs:
    """Round cartoon clouds, moved by the animator."""
    m, nt, b = kit.principled("puff", 1, 0, 0, 0)
    b.inputs["Base Color"].default_value = (*lin(hexc(color)), 1)
    b.inputs["Alpha"].default_value = .38
    a, c = np.meshgrid(np.arange(24) / 24 * 2 * math.pi, np.linspace(.03, math.pi - .03, 14))
    d = np.stack([np.sin(c) * np.cos(a), np.sin(c) * np.sin(a), np.cos(c)], -1).reshape(-1, 3)
    return [mesh("puff", d * (1 + .14 * kit.noise(d[:, 0] + i, d[:, 1], d[:, 2], 3, seed + i))[:, None], kit.grid_faces(14, 24, True), None, m) for i in range(n)]


def shards(n: int, mats: list[bpy.types.Material], seed: int) -> Obs:
    rng = np.random.default_rng(seed)
    return [heart(rng.uniform(.14, .34), mats[i % len(mats)]) for i in range(n)]


def petals(n: int, box: tuple[float, float, float], mat: bpy.types.Material, seed: int, size: float) -> bpy.types.Object:
    """Curled petals filling a box that wraps vertically."""
    rng = np.random.default_rng(seed)
    V, F = [], []
    shape = np.array([(-.5, 0, 0), (-.25, .32, .12), (.3, .30, .12), (.5, 0, 0), (.3, -.30, .12), (-.25, -.32, .12), (0, 0, -.05)])
    for i in range(n):
        q = rng.normal(size=(3, 3))
        q, _ = np.linalg.qr(q)
        V.append(shape * size * rng.uniform(.7, 1.3) @ q + rng.uniform(-.5, .5, 3) * box)
        F += [(7 * i + 6, 7 * i + k, 7 * i + (k + 1) % 6) for k in range(6)]
    return mesh("petals", np.concatenate(V), F, None, mat)


def rain(n: int, box: tuple[float, float, float], seed: int) -> bpy.types.Object:
    rng = np.random.default_rng(seed)
    c = rng.uniform(-.5, .5, (n, 3)) * box
    ln = rng.uniform(.5, 1.1, n)
    v = np.stack([c, c + np.stack([0 * ln + .018, 0 * ln, 0 * ln], -1), c + np.stack([.05 * ln + .018, 0 * ln, ln], -1), c + np.stack([.05 * ln, 0 * ln, ln], -1)], 1).reshape(-1, 3)
    return mesh("rain", v, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], None, glow("rain", "#bcd6ff", .5))


def splashes(n: int, size: float, seed: int) -> Obs:
    m = glow("splash", "#cfe2ff", .5)
    out = []
    for _ in range(n):
        a = np.arange(20) / 20 * 2 * math.pi
        out.append(mesh("splash", np.array([(r * math.cos(t), r * math.sin(t), z) for r, z in ((size, 0), (size * 1.12, .02)) for t in a]), kit.grid_faces(2, 20, True), None, m))
    return out


def _mark(name: str) -> str:
    """Manga marks drawn flat: vein, sweat, huff, spark, bang, drop."""
    os.makedirs(MARKS, exist_ok=True)
    path, n = os.path.join(MARKS, name + ".png"), 512
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def line(pts: list[tuple[float, float]], c: str, w: int) -> None:
        q = [(float(x), float(y)) for x, y in catmull([Vector((a, b, 0)) for a, b in pts], 40)[:, :2]]
        for col, ww in (("#ffffff", w + 26), (c, w)):
            d.line(q, fill=col, width=ww, joint="curve")
            for p in (q[0], q[-1]):
                d.ellipse((p[0] - ww / 2, p[1] - ww / 2, p[0] + ww / 2, p[1] + ww / 2), fill=col)
    if name == "vein":
        for a in range(4):
            r = math.radians(90 * a + 12)
            pts = [(168, 40), (160, 160), (40, 168)]
            line([(256 + (x - 200) * math.cos(r) - (y - 200) * math.sin(r), 256 + (x - 200) * math.sin(r) + (y - 200) * math.cos(r)) for x, y in pts], "#e5202e", 40)
    elif name in ("sweat", "drop"):
        b = [(256, 50), (350, 250), (360, 360), (256, 450), (152, 360), (162, 250)]
        q = [(float(x), float(y)) for x, y in catmull([Vector((x, y, 0)) for x, y in b + b[:1]], 90)[:, :2]]
        d.polygon(q, fill="#8fd4ff")
        d.line(q, fill="#ffffff", width=22, joint="curve")
        d.ellipse((195, 300, 245, 390), fill="#ffffff")
    elif name == "huff":
        for dy in (0, 130):
            line([(90, 190 + dy), (230, 150 + dy), (330, 200 + dy), (420, 150 + dy)], "#ffffff", 34)
    elif name == "spark":
        d.polygon([(256 + (230 if k % 2 == 0 else 62) * math.sin(k * math.pi / 4), 256 - (230 if k % 2 == 0 else 62) * math.cos(k * math.pi / 4)) for k in range(8)], fill="#fff3b0")
        im = Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(22)), im)
    elif name == "bang":
        for x in (180, 330):
            d.polygon([(x - 44, 60), (x + 44, 60), (x + 22, 320), (x - 22, 320)], fill="#ffd21f", outline="#ffffff", width=14)
            d.ellipse((x - 34, 360, x + 34, 428), fill="#ffd21f", outline="#ffffff", width=12)
    im.save(path)
    return path


def mark(name: str, size: float) -> bpy.types.Object:
    """Flat glowing picture in XZ, reading from -Y."""
    m = bpy.data.materials.new("mark_" + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tx, em, tr, mx, out = (nt.nodes.new("ShaderNode" + k) for k in ("TexImage", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    tx.image = bpy.data.images.load(_mark(name))
    em.inputs[1].default_value = 1.5
    for a, b in ((tx.outputs[0], em.inputs[0]), (tx.outputs[1], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])):
        nt.links.new(a, b)
    U, V = np.meshgrid(np.linspace(0, 1, 5), [0., 1.])
    return group("mark_" + name, [mesh(name, np.stack([(U - .5) * size, 0 * U, (V - .5) * size], -1).reshape(-1, 3), kit.grid_faces(2, 5, False), np.stack([U, V], -1).reshape(-1, 2), m)])


def tear() -> bpy.types.Object:
    a, c = np.meshgrid(np.arange(20) / 20 * 2 * math.pi, np.linspace(.02, math.pi - .02, 16))
    r = .07 * np.sin(c) * (1 - .55 * np.clip(np.cos(c), 0, 1))
    m, _, b = kit.principled("tear", .05, .8, 0, 0)
    b.inputs["Base Color"].default_value = (.45, .78, 1, 1)
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (.4, .7, 1, 1), .5
    return group("tear", [mesh("tear", np.stack([r * np.cos(a), r * np.sin(a), .11 * np.cos(c)], -1).reshape(-1, 3), kit.grid_faces(16, 20, True), None, m)])


__all__ = ["counter", "pizza", "lunch", "phone", "comic", "umbrella", "party", "big_bow", "puffs", "shards", "petals", "rain", "splashes", "mark", "tear", "glow", "descendants", "group", "place"]


def carton(name: str, crushed: bool) -> bpy.types.Object:
    """Strawberry milk with a gabled top and a striped straw; the label faces -Y, origin in its middle."""
    pink, cream, red, leaf = plain("milk_pink", "#ff9fc4", .35, 0), plain("milk_cream", "#fff4f2", .4, 0), plain("berry", "#f0304a", .3, 0), plain("berry_leaf", "#4fae3f", .5, 0)
    w, h = .46, .52                             # half width, half height
    body = np.array([(x * w, y * w, z) for z in (-h, -.10, .24, h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x * w, y * .035, h + .36) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    + [(x * w, y * .035, h + .52) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    if crushed:                                 # a fist has been here
        body[4:12, 0] *= .55
        body[4:12, 1] *= .70
        body[12:, 0] += .16
        body[12:, 2] -= .18
    box = mesh("carton", body, [(3, 2, 1, 0), *kit.grid_faces(6, 4, True), (20, 21, 22, 23)], None, pink)
    for f in box.data.polygons:
        f.use_smooth = False
    box.modifiers.new("b", "BEVEL").width = .018
    box.data.materials.append(cream)
    for f in box.data.polygons:
        if f.center.z > h + .1:
            f.material_index = 1
    obs: Obs = [box]
    word = text("MILK", .27, cream, .006)
    word.location = (0, -w - .012, -.33)
    a, c = np.meshgrid(np.arange(28) / 28 * 2 * math.pi, np.linspace(.02, math.pi - .02, 18))
    r = np.sin(c) ** .8 * (1 + .25 * np.cos(c))
    fruit = mesh("berry", np.stack([.20 * r * np.cos(a), .05 * r * np.sin(a), .23 * np.cos(c)], -1).reshape(-1, 3), kit.grid_faces(18, 28, True), None, red)
    fruit.location = (0, -w - .01, .14)
    obs += [word, fruit]
    for i in range(3):
        lf = rbox("berry_leaf", (.17, .05, .07), .02, leaf)
        lf.location, lf.rotation_euler = ((i - 1) * .09, -w - .03, .36), (0, (i - 1) * .7, 0)
        obs.append(lf)
    for i, (x, z) in enumerate(((-.07, .20), (.07, .21), (0, .11), (-.06, .04), (.06, .04))):
        seed = rbox("seed", (.02, .012, .035), .005, cream)
        seed.location = (x, -w - .062, z)
        obs.append(seed)
    if crushed:
        for o in obs[1:]:
            o.scale, o.location = (o.scale[0] * .5, 1, o.scale[2] * .8), (o.location.x * .5, -w * .78, o.location.z * .8)
    tip = .16 if crushed else 0.
    obs.append(tube("straw", [(.16 + tip, .16, h + .05), (.16 + tip, .16, h + .55), (.16 + tip, .12, h + .80), (.10 + tip, -.16, h + 1.0)], .042, plain("straw", "#ff4f7d", .3, 0), 24))
    return group(name, obs)


def stairs() -> bpy.types.Object:
    """Seven stone steps climbing away along +Y, with a low wall on each side."""
    stone, edge = plain("stair", "#d9cfc2", .7, 0), plain("stair_edge", "#f3ece0", .6, 0)
    obs: Obs = []
    for i in range(7):
        s = rbox("step", (7.2, 1.0 if i < 6 else 7., .58 * (i + 1)), .05, stone if i % 2 else edge)
        s.location = (0, i * .95 + (3. if i == 6 else 0), .29 * (i + 1))
        obs.append(s)
    for x in (-3.9, 3.9):
        for i in range(4):
            b = rbox("wall", (.6, 2.1, 1.5 + 1.1 * i), .08, edge)
            b.location = (x, .4 + 2.05 * i, (1.5 + 1.1 * i) / 2)
            obs.append(b)
    return group("stairs", obs)


def drops(n: int, seed: int) -> Obs:
    """Blobs of splashing water."""
    m, _, b = kit.principled("splash", .05, .8, 0, 0)
    b.inputs["Base Color"].default_value = (.55, .86, 1, 1)
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (.45, .78, 1, 1), .35
    rng = np.random.default_rng(seed)
    a, c = np.meshgrid(np.arange(18) / 18 * 2 * math.pi, np.linspace(.03, math.pi - .03, 12))
    d = np.stack([np.sin(c) * np.cos(a), np.sin(c) * np.sin(a), np.cos(c) * 1.35], -1).reshape(-1, 3)
    return [mesh("drop", d * rng.uniform(.07, .24), kit.grid_faces(12, 18, True), None, m) for _ in range(n)]


def lettered(letter: str) -> bpy.types.Object:
    """A carton with a letter painted on its underside."""
    g = carton("milk_" + letter, False)
    panel = rbox("panel", (.80, .80, .02), .009, plain("panel", "#fff4f2", .5, 0))
    panel.location = (0, 0, -.525)
    ink = text(letter, .74, glow("letter", "#ff1f5a", 1.1), .008)
    ink.location, ink.rotation_euler = (0, 0, -.545), (math.pi, 0, 0)
    for o in (panel, ink):
        o.parent = g
    return g


def page() -> bpy.types.Object:
    """Notebook page full of crossed-out tries; faces -Y."""
    sheet, blue, pen, red = plain("sheet", "#fffdf4", .7, 0), plain("rule", "#a9c8ee", .7, 0), plain("pen", "#2b3a8f", .5, 0), plain("redpen", "#f0304a", .5, 0)
    obs: Obs = [rbox("sheet", (1.5, .03, 1.95), .012, sheet)]
    rng = np.random.default_rng(6)

    def bar(x: float, z: float, w: float, h: float, m: bpy.types.Material, turn: float) -> None:
        b = rbox("stroke", (w, .012, h), .004, m)
        b.location, b.rotation_euler = (x, -.022, z), (0, turn, 0)
        obs.append(b)
    for i in range(8):
        z = .62 - i * .19
        bar(0, z - .07, 1.36, .008, blue, 0)
        x = -.62
        while x < .5:
            w = rng.uniform(.07, .22)
            bar(x + w / 2, z + rng.uniform(-.012, .012), w, .045, pen, rng.uniform(-.06, .06))
            x += w + .05
    bar(-.1, .43, 1.1, .03, red, .05)
    title = text("TO HER", .21, red, .004)
    title.location = (-.12, -.024, .82)
    h = heart(.20, red)
    h.location, h.scale = (.50, -.03, .82), (1, .2, 1)
    return group("page", obs + [title, h])


def cards(n: int, seed: int) -> bpy.types.Object:
    """A fan of bright number cards; they face -Y."""
    colors = ("#f0304a", "#ffc21f", "#2f9bff", "#3fbf57", "#8a5cf0")
    white = plain("cardface", "#ffffff", .35, 0)
    obs: Obs = []
    for i in range(n):
        k = (i - (n - 1) / 2) * .26
        c = plain("cardcolor", colors[(i + seed) % 5], .3, 0)
        x, z = 1.1 * math.sin(k), 1.1 * math.cos(k) - 1.1
        parts = [rbox("card", (.62, .02, .92), .009, white), rbox("cardin", (.53, .022, .83), .01, c)]
        num = text(str((i * 3 + seed) % 10), .46, white, .003)
        parts.append(num)
        holder = empty("card", None, (x, -.03 * i, z))
        holder.rotation_euler = (0, k, 0)
        for j, o in enumerate(parts):
            o.parent, o.location = holder, (0, -.006 * j, 0)
        obs.append(holder)
    return group("cards", obs)


def pillow() -> bpy.types.Object:
    o = rbox("pillow", (1.7, .62, 1.25), .29, plain("pillow", "#ffe27a", .8, 0))
    h = heart(.5, plain("pillow_heart", "#ff6fa5", .7, 0))
    h.location, h.scale = (0, -.30, 0), (1, .25, 1)
    return group("pillow", [o, h])


def sneakers() -> bpy.types.Object:
    """Two left-behind shoes, one tipped over."""
    white, blue, sole = plain("shoe", "#f7f7fb", .45, 0), plain("shoe_blue", "#3f6fe0", .45, 0), plain("sole", "#ff8fbd", .5, 0)
    obs: Obs = []
    for x, turn, tip in ((-.45, .25, 0.), (.55, -.7, 1.45)):
        g = empty("shoe", None, (x, .2 * x, .36 if tip else .08))
        g.rotation_euler = (0, tip, turn)
        for size, r, at, m in (((.60, 1.25, .16), .07, (0, 0, 0), sole), ((.54, 1.10, .36), .16, (0, .02, .22), white), ((.50, .52, .44), .14, (0, .30, .50), blue)):
            b = rbox("shoe", size, r, m)
            b.parent, b.location = g, at
        for i in range(3):
            lace = rbox("lace", (.36, .07, .05), .02, sole)
            lace.parent, lace.location = g, (0, -.05 - .15 * i, .42 - .015 * i)
        obs.append(g)
    return group("sneakers", obs)


def table() -> bpy.types.Object:
    wood = plain("table", "#c98b5e", .5, 0)
    top = rbox("top", (6.6, 1.9, .2), .08, wood)
    top.location = (0, 0, 1.5)
    obs: Obs = [top]
    for x in (-2.9, 2.9):
        leg = rbox("leg", (.26, 1.3, 1.45), .05, wood)
        leg.location = (x, 0, .72)
        obs.append(leg)
    return group("table", obs)


def bedroom(shelf: list[bpy.types.Object]) -> bpy.types.Object:
    """Lily's room at night, open towards -Y and above: bed, window, fairy lights and the shelf of cartons."""
    wall, floor, trim, wood = plain("rm_wall", "#8f7fd0", .85, 0), plain("rm_floor", "#b58a6a", .5, 0), plain("rm_trim", "#efe6ff", .6, 0), plain("rm_wood", "#d9a27a", .5, 0)
    quilt, sheet, rug = plain("rm_quilt", "#5f8ff0", .8, 0), plain("rm_sheet", "#fff1f6", .8, 0), plain("rm_rug", "#ff9fc4", .9, 0)
    obs: Obs = []

    def box(x: float, y: float, z: float, size: tuple[float, float, float], r: float, m: bpy.types.Material) -> bpy.types.Object:
        o = rbox("rm", size, r, m)
        o.location = (x, y, z)
        obs.append(o)
        return o
    box(0, -2, -.1, (26, 20, .2), .02, floor)
    box(0, 5.2, 6, (26, .3, 12), .02, wall)
    box(-10, -1, 6, (.3, 14, 12), .02, wall)
    box(11, -1, 6, (.3, 14, 12), .02, wall)
    box(0, 5.0, .35, (26, .2, .7), .04, trim)
    for i in range(9):                                 # pale stripes on the wallpaper
        box(-9 + i * 2.5, 5.04, 6, (.5, .02, 11), .008, plain("rm_stripe", "#a091dc", .85, 0))
    box(-3.9, 2.6, .55, (7.6, 4.6, 1.0), .12, wood)
    box(-3.9, 2.55, 1.28, (7.3, 4.4, .75), .28, sheet)
    box(-2.6, 2.45, 1.38, (4.9, 4.62, .78), .28, quilt)
    box(-7.75, 2.6, 1.7, (.35, 4.8, 3.2), .15, wood)
    box(-6.5, 2.7, 1.95, (1.5, 2.4, .7), .30, plain("rm_pil", "#ffd9e8", .8, 0))
    box(1.5, -2.5, .04, (8.5, 5.5, .08), .03, rug)
    box(-4.6, 5.0, 6.6, (4.4, .22, 4.4), .05, trim)    # window on the night
    box(-4.6, 4.9, 6.6, (3.9, .1, 3.9), .02, glow("rm_night", "#3a3fa8", 1.1))
    a = np.arange(40) / 40 * 2 * math.pi
    obs.append(mesh("rm_moon", np.array([(-3.9 + r * math.cos(t), 4.83, 7.3 + r * math.sin(t)) for r in (.02, .62) for t in a]), kit.grid_faces(2, 40, True), None, glow("rm_moon", "#fff3c4", 2.4)))
    for s in (-1, 0, 1):
        box(-4.6 + s * 1.95, 4.8, 6.6, (.16, .14, 4.1), .04, trim)
    box(-4.6, 4.8, 6.6, (4.1, .14, .16), .04, trim)
    for s in (-1, 1):
        box(-4.6 + s * 2.6, 4.65, 6.3, (1.1, .3, 5.2), .13, plain("rm_curtain", "#ffb3d1", .8, 0))
    for z in (4.0, 6.0, 8.0):
        box(5.2, 4.45, z, (7.4, 1.3, .18), .05, wood)
    for i, c in enumerate(shelf):
        c.location, c.rotation_euler, c.scale = (2.2 + (i % 6) * 1.2, 4.35, (4.66, 6.66)[i // 6]), (0, 0, .12 * (-1) ** i), (.92,) * 3
        obs.append(c)
    bulb = glow("rm_bulb", "#ffd58a", 5.)
    for i in range(23):
        x = -9.4 + i * .9
        b = rbox("bulb", (.15, .15, .2), .06, bulb)
        b.location = (x, 4.75, 9.6 - .55 * abs(math.sin(i * .55)))
        obs.append(b)
    box(.95, 3.9, .9, (1.3, 1.5, 1.8), .08, wood)      # night stand and lamp
    box(.95, 3.9, 2.1, (.22, .22, .7), .08, trim)
    box(.95, 3.9, 2.75, (.95, .95, .85), .2, glow("rm_shade", "#ffc27a", 2.6))
    lamp = bpy.data.objects.new("rm_lamp", bpy.data.lights.new("rm_lamp", "POINT"))
    bpy.context.scene.collection.objects.link(lamp)
    lamp.location, lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = (.95, 2.9, 3.6), 260, (1, .66, .36), .5
    return group("bedroom", [*obs, lamp])
