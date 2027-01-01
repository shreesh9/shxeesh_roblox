"""Who wears what: one function per character, matched to the cast sheet."""
import os
from collections.abc import Callable

import numpy as np

from cast import kit, parts as P
from cast.kit import Arr, hexc, smooth, unoise
from cast.parts import Pants, Rig, line, mix, shade

INK = "#0c0b0e"
SKIN = "#ecd6d2"
Painted = tuple[Arr, Arr]


def base(c: str, U: Arr, Z: Arr, seed: int) -> Arr:
    return shade(np.broadcast_to(hexc(c), (*U.shape, 3)).copy(), U, Z, seed, .16)


def drip(U: Arr, mid: float, seed: int) -> Arr:
    """Torn-flame edge: uneven broad steps with a few long narrow drips."""
    w = unoise(U, 0 * U, 9, seed)
    t = U * 17 + 1.1 * w
    k = np.floor(t)
    h = np.modf(np.abs(np.sin((k % 17) * 12.9898 + seed) * 43758.5453))[0]
    spike = (1 - np.abs(2 * (t - k) - 1)) ** (.5 + 1.2 * h)
    return mid + .05 * w - spike * (.03 + .21 * h ** 1.6)


def scratches(U: Arr, Z: Arr, seed: int, lo: float) -> Arr:
    """Worn distress: thin broken streaks gathered in a few patches."""
    patch = smooth(lo - .25, lo + .15, unoise(U, Z * 1.3, 6, seed))
    streak = smooth(.45, .80, unoise(U * 1.0, Z * .30, 46, seed + 1)) * smooth(-.4, .3, unoise(U, Z, 20, seed + 2))
    return np.clip(patch * streak, 0, 1)


def shxeesh(rig: Rig, tmp: str) -> None:
    red, blk = "#860e20", INK
    skin = kit.skin_mat("skin", SKIN)
    P.skin_body(rig, skin, False)
    P.head(rig, SKIN, P.face_png(os.path.join(tmp, "shxeesh_face.png"), "#d01525", "#140f14", "#0c080b", .95, 1.15, False), False)
    hm = kit.hair_mat("hair", "#09080b", "#1d1a22")
    P.short_hair(rig, hm, 4, 1.0, .25, .93,
                 [(-62, -66, -.17, .085), (62, 66, -.17, .085), (-48, -50, -.02, .10), (46, 48, -.03, .10), (-30, -24, .06, .105), (30, 30, .05, .105), (-14, -10, -.01, .11), (8, 16, -.085, .115), (-2, 2, -.03, .09)], 0, 3)

    def tee(U: Arr, Z: Arr) -> Painted:
        return base("#09080a", U, Z, 1), np.full(U.shape, .5)
    P.torso_shell(rig, "tee", 2.25, 4.0, 0, tee, .03, 3, 0)

    def jkt(U: Arr, Z: Arr) -> Painted:
        c = base(blk, U, Z, 2)
        sp = smooth(.55, .7, unoise(U, Z * .6, 9, 21)) * smooth(3.4, 2.9, Z) * smooth(.13, .07, np.abs(U - .5))
        hem = line(Z - 2.47, .006)
        return mix(mix(c, red, .9 * sp), "#050506", .6 * hem), .5 - .4 * hem
    P.jacket(rig, 2.34, jkt, "#0f0d11", .060, .085, 5)

    def cap(U: Arr, Z: Arr) -> Painted:
        e = drip(U, 3.50, 3)
        m = smooth(.008, -.008, Z - e)
        return mix(base(blk, U, Z, 4), base(red, U, Z, 5), m), .5 - .15 * m

    def low(U: Arr, Z: Arr) -> Painted:
        c = base(red, U, Z, 6)
        return mix(c, "#3d0711", .75 * smooth(.35, .6, unoise(U, Z, 4.5, 31))), np.full(U.shape, .5)
    for s in (1, -1):
        P.cap_sleeve(rig, s, 3.10, .245, .30, cap, 8)
        P.sleeve(rig, "sleeve", s, 2.14, 3.22, .235, .285, .055, .11, 3.0, low, 11)
        P.cuff(rig, s, 2.03, 2.19, .20, .24, "#2a070d", 44)
    P.choker(rig)
    P.necklace(rig, .335, [(.20, 3.62), (.24, 3.46)], False)
    P.belt(rig, "#7d0f1e", "#1a0a0d")
    P.hip_chains(rig, True, True)

    def leg(side: int) -> kit.Paint:
        def f(U: Arr, Z: Arr) -> Painted:
            c = base("#0c0b0e", U, Z, 12)
            outer = np.exp(-((U - .22) / .12) ** 4) * smooth(1.95, 1.6, Z)
            blot = smooth(.0, .10, unoise(U, Z * 1.6, 11, 41) + .55 * np.sin(Z * 19 + U * 14 + unoise(U, Z, 4, 8))) * smooth(.35, .5, outer)
            c = mix(c, base(red, U, Z, 13), .95 * blot)
            c = mix(c, "#6b6670", .5 * scratches(U, Z, 61, .75) * smooth(.9, .4, Z))
            seam = line(U - .25, .002)
            return c, .5 - .4 * seam
        return f
    legs = P.pants(rig, Pants(leg, "#0e0d10", "#8a4a54", [(1, .44, 1.32, .36, .33), (1, .20, 1.28, .34, .36), (1, .20, .78, .34, .32), (-1, .50, 1.32, .30, .33), (-1, .28, 1.26, .32, .36), (-1, .24, .74, .32, .32)], .10, 17))
    straps(rig, legs, red)


def straps(rig: Rig, legs: dict[int, kit.Loft], red: str) -> None:
    """Loose red bands drooping across each thigh, with black keepers."""
    rm, bk = kit.worn("strap", red, "#c86a72", .5), kit.fabric("keeper", "#0c0b0e")
    for s, lf in legs.items():
        part = "Right Leg" if s > 0 else "Left Leg"
        us = np.linspace(.26, .60, 40)
        uu = us if s > 0 else 1 - us
        t = np.linspace(0, 1, 40)
        pts, out = [], []
        for u, k in zip(uu, t):
            p, n = lf.at(np.array([u]), .93 + .16 * (2 * k - 1) ** 2)
            pts.append(p[0] + n[0] * .045)
            out.append(n[0])
        v, f, uv = kit.sweep(np.array(pts), np.full(40, .062), np.full(40, .022), np.array(out), 16, .5)
        rig.add(part, kit.mesh("strap", v, f, uv, rm))
        for i in (11, 26):
            rig.add(part, kit.place(kit.rbox("keeper", (.06, .07, .16), .018, bk), pts[i], out[i], 0))


def dark_cargo(ink: str, grey: float, seed: int) -> Callable[[int], kit.Paint]:
    """Plain black cargos with rubbed seams."""
    def leg(side: int) -> kit.Paint:
        def f(U: Arr, Z: Arr) -> Painted:
            c = base(ink, U, Z, seed)
            c = mix(c, "#6e6b76", grey * scratches(U, Z, seed + 10 * side, .62))
            seam = line(U - .25, .002) + line(U - .47, .0012) * smooth(.5, .6, Z)
            return mix(c, "#56535e", .35 * seam), .5 - .4 * line(U - .25, .002)
        return f
    return leg


POCKETS = [(1, .44, 1.30, .34, .33), (1, .21, 1.18, .36, .36), (1, .20, .68, .33, .34), (-1, .47, 1.30, .31, .33), (-1, .24, 1.18, .33, .36), (-1, .22, .68, .30, .32)]


def girl_base(rig: Rig, tmp: str, name: str, iris: str, skin: str) -> None:
    P.skin_body(rig, kit.skin_mat("skin", skin), True)
    P.head(rig, skin, P.face_png(os.path.join(tmp, name + "_face.png"), iris, "#1a1216", "#0c080b", 1.1, 1.05, True), False)
    P.choker(rig)


def one(c: str, seed: int) -> kit.Paint:
    return lambda U, Z: (base(c, U, Z, seed), np.full(U.shape, .5))


def mia(rig: Rig, tmp: str) -> None:
    girl_base(rig, tmp, "mia", "#a81c24", SKIN)
    hm = kit.hair_mat("hair", "#08070a", "#1b181f")
    P.long_hair(rig, hm, 3, 2.0, [(-58, -60, -.10, .11), (58, 60, -.10, .11), (-34, -46, .07, .12), (34, 46, .07, .12), (-9, -28, .12, .13), (9, 28, .12, .13)],
                [(58, .40, 3.0, .13), (-58, -.40, 2.9, .13), (74, .50, 2.6, .14), (-74, -.50, 2.7, .14), (86, .60, 3.2, .13), (-86, -.60, 3.2, .13)], .03, 6)
    P.hair_clip(rig, 1, .05)
    P.hair_clip(rig, -1, -.02)
    P.crop_top(rig, "#0b0a0d", "#2a2730", False, None, .028)
    P.necklace(rig, .315, [(.15, 3.70), (.19, 3.60)], True)
    P.off_sleeve(rig, one("#0e0d11", 3), "#0e0d11", "#0c0b0e", 23)
    P.belt(rig, "#121015", "#5b5762")
    P.hip_chains(rig, True, True)
    plain = dark_cargo("#0c0b0e", .55, 31)

    def leg(side: int) -> kit.Paint:
        def f(U: Arr, Z: Arr) -> Painted:
            c, h = plain(side)(U, Z)
            d = P.star((U - .475) * 2.5, Z - 1.20, .21, .25)
            m = smooth(.006, -.006, d + .018 * unoise(U, Z, 16, 3)) * (1 - .55 * scratches(U, Z, 5, .3))
            return mix(c, "#5d5b66", .9 * m), h
        return f
    P.pants(rig, Pants(leg, "#0e0d10", "#4a4752", [(1, .23, 1.12, .38, .34), (-1, .23, 1.12, .34, .34)], .10, 9))
    P.slim(rig)


def emblem(U: Arr, Z: Arr, cz: float) -> Arr:
    """Spiky brushed sigil on the chest."""
    x, y = (U - .5) * 3.2, Z - cz
    w = .035 * unoise(U, Z, 14, 4)
    x = np.abs(x)
    strokes = [(0, .10, 0, .47, .035), (0, .33, .10, .36, .022), (.03, .08, .20, .36, .042), (.14, .25, .25, .27, .022), (.05, .04, .30, .13, .038), (.20, .10, .27, .02, .020),
               (.05, -.02, .29, -.12, .036), (.03, -.06, .15, -.27, .040), (.13, -.23, .25, -.43, .030), (.15, -.27, .05, -.40, .026), (0, -.08, 0, -.30, .028)]
    d = np.full(U.shape, 9.0)
    for x0, y0, x1, y1, r in strokes:
        t = np.clip(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        d = np.minimum(d, np.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)) - r * (1.25 - .9 * t))
    d = np.minimum(d, np.hypot(x, y - .02) - .085)
    m = smooth(.010, -.010, d + w) * (1 - .9 * smooth(.012, .0, np.abs(np.hypot(x, y - .02) - .088)))
    return np.clip(m, 0, 1) * (.86 + .14 * unoise(U, Z, 30, 6)) * smooth(.95, .75, unoise(U, Z, 26, 11))


def max_(rig: Rig, tmp: str) -> None:
    skin = kit.skin_mat("skin", SKIN)
    P.skin_body(rig, skin, False)
    P.head(rig, SKIN, P.face_png(os.path.join(tmp, "max_face.png"), "#b81a22", "#140f14", "#0c080b", .9, 1.15, False), False)
    P.short_hair(rig, kit.hair_mat("hair", "#09080b", "#201d26"), 12, 1.0, .35, .92,
                 [(-60, -64, -.15, .10), (60, 64, -.13, .10), (-44, -42, .01, .11), (42, 44, .0, .11), (-26, -20, .06, .11), (26, 20, .05, .11), (-8, -14, -.01, .11), (10, 4, -.035, .11)], 14, 3)

    def tee(U: Arr, Z: Arr) -> Painted:
        return mix(base("#09080a", U, Z, 1), "#a4a2ae", .95 * emblem(U, Z, 3.14)), np.full(U.shape, .5)
    P.torso_shell(rig, "tee", 2.25, 4.0, 0, tee, .03, 3, 0)
    P.jacket(rig, 2.34, one(INK, 2), "#0f0d11", .085, .095, 7)
    for s in (1, -1):
        P.cap_sleeve(rig, s, 3.24, .245, .30, one(INK, 4), 8)
        P.sleeve(rig, "sleeve", s, 2.14, 3.08, .24, .29, .05, .11, 3.0, one(INK, 6), 15)
        P.cuff(rig, s, 2.92, 3.10, .262, .312, "#111014", 0)
        P.cuff(rig, s, 2.03, 2.19, .20, .24, INK, 44)
    P.headphones_neck(rig)
    P.belt(rig, "#24222a", "#77747f")
    P.hip_chains(rig, True, True)
    P.pants(rig, Pants(dark_cargo("#0c0b0e", .6, 33), "#0f0e12", "#5d5a66", POCKETS[:2] + POCKETS[3:5], .10, 21))


def zoe(rig: Rig, tmp: str) -> None:
    pink = "#c2448f"
    girl_base(rig, tmp, "zoe", "#b0212f", SKIN)
    hm = kit.hair_mat("hair", "#d9679b", "#f2a3c6")
    P.short_hair(rig, hm, 8, .12, .05, .92,
                 [(-64, -60, -.42, .11), (64, 60, -.42, .11), (-50, -48, -.20, .10), (50, 48, -.20, .10), (-32, -32, .03, .12), (32, 34, .03, .12), (-16, -14, .06, .11), (16, 16, .06, .11), (0, 2, -.055, .12)], 0, 0)
    for s in (1, -1):
        P.pigtail(rig, s, hm, 5 + s, 2.15)
        P.bow(rig, s, "#0c0b0e")

    def st(U: Arr, Z: Arr) -> Painted:
        d = P.star((U - .5) * 3.1, Z - 3.28, .225, 0)
        c = np.full((*U.shape, 3), -1.0)
        m = np.abs(d + .024) < .022
        c[m] = hexc("#e0559f")
        return c, np.zeros(U.shape)
    P.crop_top(rig, "#0b0a0d", "#2a2730", False, st, .045)
    P.necklace(rig, .305, [(.16, 3.68)], True)

    def sl(U: Arr, Z: Arr) -> Painted:
        c = base(INK, U, Z, 3)
        w = .025 * unoise(U, Z, 3, 2)
        m = sum(smooth(.082, .072, np.abs(Z + w - z)) for z in (2.84, 2.50))
        e = sum(line(np.abs(Z + w - z) - .077, .005) for z in (2.84, 2.50))
        c = mix(mix(c, base(pink, U, Z, 7), np.clip(m, 0, 1)), "#050406", np.clip(e, 0, 1))
        return c, .35 + .5 * np.clip(m, 0, 1)
    P.off_sleeve(rig, sl, pink, INK, 23)
    for s in (1, -1):
        P.cuff(rig, s, 3.23, 3.38, .325, .375, "#b9b6c8", 0)
    P.belt(rig, "#7c2f5e", "#1a0c14")
    shorts(rig, pink)
    P.slim(rig)


def shorts(rig: Rig, pink: str) -> None:
    """Denim shorts, tall socks, and slouchy leg warmers with buckled straps."""
    skin, st = kit.skin_mat("skin", SKIN), kit.plain("steel", "#c9ccd4", .25, 1)
    P.pants_top(rig, INK)
    sock = one("#0c0b0e", 5)
    for s, part in ((1, "Right Leg"), (-1, "Left Leg")):
        def d0(u: Arr, z: Arr) -> Arr:
            return .02 * unoise(u, z, 7, 4) + .012 * np.exp(-((z - 1.70) / .012) ** 2)
        x = s * .285
        rig.add(part, kit.Loft([(1.62, .285, .335, .12, s * .292, 0), (2.10, .26, .305, .11, s * .275, 0)], d0).build("short", kit.cloth_mat("short", sock, 1.62, 2.10, 512), 60, 200, .02),
                kit.Loft([(1.1, .215, .24, .12, x, 0), (1.9, .235, .27, .12, x, 0)], lambda u, z: 0 * u).build("thigh", skin, 20, 90, .02),
                kit.Loft([(1.34, .235, .262, .12, x, 0), (1.46, .237, .264, .12, x, 0)], lambda u, z: 0 * u).build("sock_top", kit.fabric("st", "#1c1a20"), 6, 90, .02))

        def warm(u: Arr, z: Arr, s: int = s) -> Arr:
            u2 = u if s > 0 else 1 - u
            low = 1 - smooth(.3, 1.0, z)
            return low * .14 * (kit.folds(u2, z, 3.6, 1.1, 41 + s) - .4) + .01 * unoise(u, z, 6, 3)
        leg = kit.Loft([(.05, .33, .36, .15, s * .37, .02), (.5, .30, .33, .14, s * .345, .01), (1.0, .245, .275, .12, x * 1.05, 0), (1.42, .228, .256, .12, x, 0)], warm)
        rig.add(part, leg.build("warmer", kit.cloth_mat("warm", one("#0e0d10", 9), .05, 1.42, 1024), 200, 260, .03))
        P.shoe(rig, part, s)
        bands = ((1.10, .07, pink), (.97, .05, "#a33a78"), (.84, .065, pink)) if s > 0 else ((.80, .045, pink),)
        for z, h, c in bands:
            lf = kit.Loft([(z - h, .275, .305, .09, s * .31, .005), (z + h, .275, .305, .09, s * .31, .005)], lambda u, zz: .006 * unoise(u, zz, 9, 2))
            rig.add(part, lf.build("band", kit.worn("band", c, "#f0a8d0", .7), 10, 120, .022))
            b = kit.frame_ring("bk", .10, .11, .02, .012, st)
            p, n = lf.at(np.array([.56 if s > 0 else .5]), z)
            rig.add(part, kit.place(b, p[0] + n[0] * .012, n[0], 0))
        rig.add(part, kit.chain("garter", [(s * .30, .36, 1.95), (s * .31, .36, 1.72), (s * .29, .30, 1.55), (s * .29, .28, 1.42)], .055, st))


def lily(rig: Rig, tmp: str) -> None:
    blue = "#1b2c5e"
    girl_base(rig, tmp, "lily", "#c8202a", SKIN)
    hm = kit.hair_mat("hair", "#0d0a0c", "#2a2024")
    P.long_hair(rig, hm, 14, 3.1, [(-60, -58, -.20, .11), (60, 58, -.20, .11), (-42, -42, .0, .12), (42, 42, .0, .12), (-22, -24, .05, .12), (22, 24, .05, .12), (-7, -6, .0, .11), (8, 8, .02, .11)],
                [(60, .42, 2.95, .14), (-60, -.42, 2.9, .14), (76, .52, 3.2, .13), (-76, -.52, 3.1, .13)], .02, 4)
    P.headphones_on(rig)
    P.crop_top(rig, blue, "#0c1430", True, None, .022)
    P.necklace(rig, .305, [(.15, 3.72), (.19, 3.62)], False)
    P.off_sleeve(rig, one(blue, 3), blue, "#16244e", 27)
    P.belt(rig, "#12131c", "#4a5068")
    P.hip_chains(rig, True, True)

    def leg(side: int) -> kit.Paint:
        def f(U: Arr, Z: Arr) -> Painted:
            c = base("#0c0b0f", U, Z, 31)
            b = base("#1d3166", U, Z, 32) * (1 + .25 * unoise(U, Z, 20, 3))[..., None]
            low = smooth(1.06, 1.03, Z + .05 * np.sin(U * 12 + side))
            patch = smooth(.006, -.006, np.maximum(np.abs(U - .47) - .085, np.abs(Z - 1.50) - .19)) if side > 0 else 0 * U
            m = np.clip(low + patch, 0, 1)
            c = mix(c, b, m)
            e = line(Z + .05 * np.sin(U * 12 + side) - 1.045, .006)
            c = mix(c, "#05060c", .8 * e)
            if side > 0:
                c = mix(c, "#a9adc4", .95 * smooth(.006, -.006, P.star((U - .47) * 2.3, Z - 1.50, .15, .1)))
            return mix(c, "#8f97b5", .5 * scratches(U, Z, 44, .68)), .5 - .4 * e
        return f
    P.pants(rig, Pants(leg, "#0f1120", "#4f5a80", [(1, .23, 1.16, .38, .36), (-1, .42, 1.16, .28, .30), (-1, .22, 1.16, .34, .36)], .11, 13))
    P.slim(rig)


def leo(rig: Rig, tmp: str) -> None:
    navy = "#131d40"
    P.skin_body(rig, kit.skin_mat("skin", SKIN), True)
    P.head(rig, SKIN, P.face_png(os.path.join(tmp, "leo_face.png"), "#b81f28", "#8d6c4c", "#120b0d", 1.0, 1.05, True), False)
    P.short_hair(rig, kit.hair_mat("hair", "#b39c80", "#e9dcc6"), 21, .8, .5, .90,
                 [(-62, -62, -.20, .10), (62, 62, -.20, .10), (-46, -46, -.03, .11), (46, 44, -.03, .11), (-28, -32, .05, .12), (28, 24, .04, .12), (-10, -12, .03, .12), (10, 4, -.02, .12)], 0, 3)
    P.torso_shell(rig, "tee", 2.84, 4.0, .022, one("#09080a", 1), .03, 3, 0)

    def jk(U: Arr, Z: Arr) -> Painted:
        c = base(navy, U, Z, 2)
        x = np.abs(U - .5)
        m = smooth(.05, .12, unoise(U, Z, 11, 12) + .9 - 9 * np.abs(x - .125) * 2 - 3.4 * np.abs(Z - 3.42 + (x - .12) * 3))
        hem = line(Z - 2.47, .006)
        return mix(mix(c, "#9aa3c6", .9 * m), "#05060e", .6 * hem), .5 - .4 * hem
    P.jacket(rig, 2.34, jk, navy, .085, .09, 11)

    def cap(U: Arr, Z: Arr) -> Painted:
        return mix(base(navy, U, Z, 4), "#090c1a", smooth(3.36, 3.30, Z + .04 * np.sin(U * 25))), np.full(U.shape, .5)

    def low(U: Arr, Z: Arr) -> Painted:
        c = base("#0e1530", U, Z, 6)
        band = smooth(.05, .04, np.abs(Z - 2.98 + .03 * np.sin(U * 12.6)))
        d = P.star((U - .32) * 2.0, Z - 2.94, .24, 0)
        c = mix(c, "#8088a8", band)
        c = mix(c, "#9aa1bd", smooth(.03, .02, np.abs(Z - 2.72 + .5 * np.abs(U - .32))) * smooth(.17, .12, np.abs(U - .33)))
        return mix(c, "#0a0f24", smooth(.006, -.006, d + .07) * .0 + smooth(.006, -.006, d + .05) * .9), np.full(U.shape, .5)
    for s in (1, -1):
        P.cap_sleeve(rig, s, 3.18, .245, .30, cap, 8)
        P.sleeve(rig, "sleeve", s, 2.14, 3.26, .24, .29, .055, .11, 3.0, low, 11)
        P.cuff(rig, s, 2.03, 2.19, .20, .24, "#0c1228", 44)
    P.choker(rig)
    P.necklace(rig, .335, [(.20, 3.56)], False)
    P.belt(rig, "#15131a", "#6b6874")
    P.hip_chains(rig, True, True)
    P.pants(rig, Pants(dark_cargo("#0d0c10", .8, 35), "#121116", "#7d7a87", POCKETS, .11, 19))


def grandma(rig: Rig, tmp: str) -> None:
    vio = "#40196a"
    girl_base(rig, tmp, "grandma", "#6d5a7c", SKIN)
    hm = kit.hair_mat("hair", "#8f8ca0", "#c6c4d4")
    P.short_hair(rig, hm, 31, .22, .1, .98,
                 [(-64, -62, -.45, .10), (64, 62, -.45, .10), (-54, -60, -.16, .10), (54, 60, -.16, .10), (-30, -46, .08, .13), (30, 46, .08, .13), (-10, -12, .07, .11), (10, 10, .07, .11)], 0, 0)
    for s in (1, -1):
        P.bun(rig, (s * .60, -.05, 5.02), .25, hm, 3 + s, 1)
    P.glasses(rig)
    for s in (1, -1):                                  # black undershirt on the shoulders
        P.cap_sleeve(rig, s, 3.52, .24, .286, one("#0a090b", 4), 8)

    def lace(U: Arr, Z: Arr) -> Painted:
        c = np.full((*U.shape, 3), -1.0)
        x = np.abs(U - .5) * 3.1
        c[(x < (Z - 3.30) * .75) & (Z < 3.64)] = hexc("#0b090d")
        for k in range(5):
            z = 3.05 + k * .07
            c[(np.abs(np.abs(x) - (.06 - np.abs((Z - z) * .9))) < .007) & (np.abs(Z - z) < .035) & (Z < 3.36)] = hexc("#8a5fc0")
        return c, np.zeros(U.shape)
    P.crop_top(rig, vio, "#170a2a", False, lace, .045)
    P.necklace(rig, .305, [(.15, 3.74), (.19, 3.64)], False)
    P.off_sleeve(rig, one(vio, 3), vio, "#2b114c", 33)
    P.belt(rig, "#121015", "#5b5762")
    P.hip_chains(rig, True, True)
    P.pants(rig, Pants(dark_cargo("#0d0c10", .5, 37), "#121116", "#5d5a66", POCKETS, .11, 25))
    P.slim(rig)


def dad(rig: Rig, tmp: str) -> None:
    P.skin_body(rig, kit.skin_mat("skin", SKIN), False)
    P.head(rig, SKIN, P.face_png(os.path.join(tmp, "dad_face.png"), "#c01c26", "#16101a", "#0c080b", 1.0, 1.1, True), False)
    P.short_hair(rig, kit.hair_mat("hair", "#0c0a0e", "#26212b"), 44, 1.0, .5, .90,
                 [(-62, -66, -.20, .12), (62, 66, -.20, .12), (-46, -54, .0, .13), (46, 52, .0, .13), (-20, -38, .10, .14), (22, 34, .08, .14), (4, 12, .02, .11)], 0, 3)
    P.torso_shell(rig, "tee", 2.25, 4.0, 0, one("#09080a", 1), .03, 3, 0)

    def jk(U: Arr, Z: Arr) -> Painted:
        c = base(INK, U, Z, 2)
        x = np.abs(U - .5)
        red = smooth(.0, .08, .55 * unoise(U, Z, 16, 12) + .35 - 22 * np.abs(x - .135) * .5 - 2.6 * np.abs(Z - 3.46))
        gr = smooth(.0, .05, .3 * unoise(U, Z, 8, 14) + .15 - 9 * np.abs(x - .115 - (3.0 - Z) * .05)) * smooth(3.05, 2.8, Z)
        return mix(mix(c, "#4b4954", .85 * gr), "#a31522", .9 * red), np.full(U.shape, .5)
    P.jacket(rig, 2.34, jk, "#0f0d11", .060, .085, 9)

    def low(U: Arr, Z: Arr) -> Painted:
        c = base(INK, U, Z, 6)
        v = Z + 1.5 * np.abs(U - .34)
        m = smooth(.10, .09, np.abs(v - 3.02))
        r = smooth(.03, .02, np.abs(v - 3.02) + .05 * unoise(U, Z, 12, 9))
        return mix(mix(c, "#57545f", .95 * m), "#5e0f18", .9 * r), np.full(U.shape, .5)
    for s in (1, -1):
        P.cap_sleeve(rig, s, 3.14, .245, .30, one(INK, 4), 8)
        P.sleeve(rig, "sleeve", s, 2.14, 3.22, .24, .29, .055, .11, 3.0, low, 17)
        P.cuff(rig, s, 2.03, 2.19, .20, .24, INK, 44)
    P.choker(rig)
    P.necklace(rig, .335, [(.20, 3.64), (.24, 3.48)], False)
    P.belt(rig, "#15131a", "#6b6874")
    P.hip_chains(rig, True, True)
    P.pants(rig, Pants(dark_cargo("#0d0c10", .8, 39), "#121116", "#7d7a87", POCKETS, .11, 29))


def mom(rig: Rig, tmp: str) -> None:
    green = "#243019"
    girl_base(rig, tmp, "mom", "#a82028", SKIN)
    hm = kit.hair_mat("hair", "#33211f", "#5d4039")
    P.short_hair(rig, hm, 52, .6, .4, 1.0,
                 [(-66, -66, -.42, .10), (66, 66, -.42, .10), (-50, -58, -.16, .13), (50, 58, -.16, .13), (-26, -50, .06, .15), (26, 50, .06, .15), (-8, -34, .18, .13), (8, 32, .18, .13)], 0, 0)
    P.bun(rig, (.04, -.08, 5.22), .27, hm, 8, 6)
    P.crop_top(rig, green, "#0d1209", True, None, .04)
    P.necklace(rig, .305, [(.15, 3.72), (.19, 3.62)], True)
    P.off_sleeve(rig, one(green, 3), green, "#1b2513", 37)
    P.belt(rig, "#121015", "#5b5762")
    P.hip_chains(rig, True, True)
    P.pants(rig, Pants(dark_cargo("#0d0c10", .5, 43), "#171a15", "#5d6157", [(1, .46, 1.52, .30, .28), (1, .46, 1.20, .30, .30), *POCKETS[1:3], (-1, .47, 1.46, .28, .28), (-1, .47, 1.14, .28, .30), *POCKETS[4:]], .11, 35))
    P.slim(rig)


def noob(rig: Rig, tmp: str) -> None:
    yel = "#e8b80f"
    P.skin_body(rig, kit.skin_mat("skin", yel), False)
    P.head(rig, yel, P.noob_face(os.path.join(tmp, "noob_face.png")), True)

    def body(U: Arr, Z: Arr) -> Painted:
        c = base(INK, U, Z, 1)
        s = sum(line(U - x, .0015) for x in (.445, .555)) * smooth(3.7, 3.6, Z) * 0
        return mix(c, "#2b2830", .6 * s), .5 - .4 * s
    P.torso_shell(rig, "hoodie", 2.30, 4.0, .05, body, .03, 13, 0)
    P.hood(rig, "#0f0d11", -.12)
    w = kit.plain("string", "#b9bac4", .5, 0)
    for s in (1, -1):
        rig.add("Torso", kit.tube("string", [(s * .17, .365, 3.80), (s * .18, .385, 3.55), (s * .18, .385, 3.28)], .013, w, 20))

    def arm(U: Arr, Z: Arr) -> Painted:
        x = (U - .36) * 1.9
        t = (3.72 - Z) / .95
        d = np.abs(x - (-.16 + .48 * t)) - .055 * np.clip(np.sin(np.clip(t, 0, 1) * np.pi), 0, 1) ** .7
        d2 = np.abs(x - (.20 - .30 * t * 2)) - .03 * np.clip(1 - 2.2 * np.abs(t - .22), 0, 1)
        m = smooth(.008, -.008, np.minimum(d, d2) + .012 * unoise(U, Z, 20, 3)) * ((t > 0) & (t < 1))
        return mix(base(INK, U, Z, 4), "#9c1020", .95 * m), np.full(U.shape, .5)
    for s in (1, -1):
        P.sleeve(rig, "sleeve", s, 2.36, 4.03, .245, .295, .03, .09, 2.6, arm, 19)
        P.cuff(rig, s, 2.22, 2.42, .225, .27, INK, 44)
    P.belt(rig, "#4a0c16", "#0d080a")
    P.hip_chains(rig, True, True)

    def leg(side: int) -> kit.Paint:
        def f(U: Arr, Z: Arr) -> Painted:
            c = base(INK, U, Z, 12)
            outer = np.exp(-((U - .22) / .12) ** 4) * smooth(1.95, 1.6, Z)
            m = smooth(.0, .10, unoise(U, Z * 1.6, 11, 45) + .5 * np.sin(Z * 23 + U * 14)) * smooth(.4, .55, outer)
            c = mix(c, base("#8e0f22", U, Z, 13), .95 * m)
            return mix(c, "#56535e", .5 * scratches(U, Z, 61, .7)), np.full(U.shape, .5)
        return f
    legs = P.pants(rig, Pants(leg, "#0e0d10", "#5d4a50", POCKETS, .12, 47))
    straps(rig, legs, "#8e0f22")


CAST = {"shxeesh": shxeesh, "mia": mia, "max": max_, "zoe": zoe, "lily": lily, "leo": leo, "grandma": grandma, "dad": dad, "mom": mom, "noob": noob}
