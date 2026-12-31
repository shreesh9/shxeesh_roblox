"""Rebuild all 10 Main Cast characters 1:1 to `assets/cast .png` with AAA cloth folds, normal maps, & tall proportions:

1. Tall Stacked Streetwear Proportions (matching `cast .png` head-to-height ratio):
   - Elongated 2.35-stud stacked flared legs (`Z=0.00` grounded!) with wide JNCO cargo silhouettes pooling
     cleanly over chunky two-tone platform sneakers (`Torso.center.y = +0.35`).
   - Sculpted hourglass female waist/bust & sleek athletic male stance (zero boxy brick arms).
2. Tangent-Space Cloth Normal Maps (`_nrm.png`), Specular Roughness Maps (`_rough.png`), & AO Crease Depth:
   - Real draped cloth fold geometry (`5–8` horizontal stacked gather rings) + Sobel-derived normal maps
     and ambient occlusion darkening in crevices so fabrics shade like heavy cotton/denim/knit in Cycles.
   - Cylindrical UV aspect compensation (`aspect = 0.36`) so Zoe's hollow star, Max's Y2K gothic chest print,
     and Mia/Lily thigh stars render 1:1 symmetrical without horizontal stretching.

Usage:
    python tools/rebuild_cast_1to1.py
"""
import copy
import json
import math
import os
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AV_DIR = os.path.join(ROOT, "assets", "avatars_classic")
DONOR_DIR = os.path.join(ROOT, "town-story-engine-main", "assets", "avatars_classic")


def _rgb(hex_s):
    h = hex_s.lstrip("#")
    return [round(int(h[i:i + 2], 16) / 255.0, 4) for i in (0, 2, 4)]


def _rgb_t(hex_s):
    h = hex_s.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _normals(verts, faces):
    v = np.asarray(verts, dtype=np.float64)
    vn = np.zeros_like(v)
    for a, b, c in faces:
        n = np.cross(v[b] - v[a], v[c] - v[a])
        vn[a] += n
        vn[b] += n
        vn[c] += n
    ln = np.linalg.norm(vn, axis=1, keepdims=True)
    vn = np.where(ln > 1e-8, vn / np.maximum(ln, 1e-8), np.array([0.0, 1.0, 0.0]))
    return v.round(5).tolist(), vn.round(5).tolist()


def _quad_normals_and_uvs(verts, faces, uvs=None):
    v_l, vn_l = _normals(verts, faces)
    if uvs is None:
        uvs = [[0.5, 0.5] for _ in verts]
    return v_l, faces, uvs, vn_l


def _loft_rings_uv(rings, close_caps=True, v_span=(0.0, 1.0), cap_u=0.05, cap_v=0.05):
    """Loft rings where index 0 == back (+Z) and midpoint (u=0.5) == dead-center FRONT (-Z)."""
    verts, faces, uvs = [], [], []
    nr = len(rings)
    ns = len(rings[0])
    v0, v1 = v_span
    for i, r in enumerate(rings):
        vv = v0 + (v1 - v0) * (1.0 - i / max(1, nr - 1))
        for k in range(ns):
            verts.append(r[k])
            uvs.append([round(k / max(1, ns), 4), round(vv, 4)])
        verts.append(r[0])
        uvs.append([1.0, round(vv, 4)])
    stride = ns + 1
    for i in range(nr - 1):
        b0, b1 = i * stride, (i + 1) * stride
        for s in range(ns):
            faces.append([b0 + s, b0 + s + 1, b1 + s + 1])
            faces.append([b0 + s, b1 + s + 1, b1 + s])
    if close_caps:
        c0 = len(verts)
        verts.append(np.mean(rings[0], axis=0).tolist())
        uvs.append([cap_u, cap_v])
        for s in range(ns):
            faces.append([c0, s + 1, s])
        c1 = len(verts)
        verts.append(np.mean(rings[-1], axis=0).tolist())
        uvs.append([cap_u, cap_v])
        be = (nr - 1) * stride
        for s in range(ns):
            faces.append([c1, be + s, be + s + 1])
    return _quad_normals_and_uvs(verts, faces, uvs)


def _rounded_rect_ring(y, rx, rz, n=28, roundness=0.45, cx=0.0, cz=0.0, ripple=0.0, phase=0.0):
    pts = []
    for k in range(n):
        ang = 0.5 * math.pi + 2.0 * math.pi * k / n
        ca, sa = math.cos(ang), math.sin(ang)
        p = 2.0 / max(0.2, min(1.0, roundness))
        r_mod = 1.0 + ripple * math.sin(ang * 4.0 + phase)
        x = cx + rx * r_mod * math.copysign(abs(ca) ** (2.0 / p), ca)
        z = cz + rz * r_mod * math.copysign(abs(sa) ** (2.0 / p), sa)
        pts.append([x, y, z])
    return pts


def _bevel_box_uv(cx, cy, cz, hx, hy, hz, bevel=0.035, n=16, v_span=(0.15, 0.85)):
    rings = [
        _rounded_rect_ring(cy - hy, max(0.01, hx - bevel), max(0.01, hz - bevel), n=n, roundness=0.55, cx=cx, cz=cz),
        _rounded_rect_ring(cy - hy + bevel, hx, hz, n=n, roundness=0.42, cx=cx, cz=cz),
        _rounded_rect_ring(cy + hy - bevel, hx, hz, n=n, roundness=0.42, cx=cx, cz=cz),
        _rounded_rect_ring(cy + hy, max(0.01, hx - bevel), max(0.01, hz - bevel), n=n, roundness=0.55, cx=cx, cz=cz),
    ]
    return _loft_rings_uv(rings, close_caps=True, v_span=v_span)


def _tube_curve(pts, rad_or_list, n_sides=8, closed=True):
    pts = [np.asarray(p, dtype=np.float64) for p in pts]
    n = len(pts)
    verts, faces = [], []
    up = np.array([0.0, 1.0, 0.0])
    for i in range(n):
        tan = pts[1] - pts[0] if i == 0 else (pts[-1] - pts[-2] if i == n - 1 else pts[i + 1] - pts[i - 1])
        tl = np.linalg.norm(tan) or 1e-6
        tan = tan / tl
        s1 = np.cross(tan, up)
        if np.linalg.norm(s1) < 1e-4:
            s1 = np.cross(tan, np.array([1.0, 0.0, 0.0]))
        s1 /= (np.linalg.norm(s1) or 1e-6)
        s2 = np.cross(s1, tan)
        r = rad_or_list[i] if isinstance(rad_or_list, (list, tuple)) else rad_or_list
        for k in range(n_sides):
            a = 2.0 * math.pi * k / n_sides
            verts.append((pts[i] + (s1 * math.cos(a) + s2 * math.sin(a)) * r).tolist())
    for i in range(n - 1):
        b0, b1 = i * n_sides, (i + 1) * n_sides
        for k in range(n_sides):
            k2 = (k + 1) % n_sides
            faces.append([b0 + k, b0 + k2, b1 + k2])
            faces.append([b0 + k, b1 + k2, b1 + k])
    if closed:
        c0 = len(verts); verts.append(pts[0].tolist())
        c1 = len(verts); verts.append(pts[-1].tolist())
        be = (n - 1) * n_sides
        for k in range(n_sides):
            faces.append([c0, (k + 1) % n_sides, k])
            faces.append([c1, be + k, be + (k + 1) % n_sides])
    return _quad_normals_and_uvs(verts, faces)


def _acc(aid, name, part, mesh_t, tint_hex="#FFFFFF", tex_name=None):
    v, f, u, n = mesh_t
    return {
        "id": aid,
        "name": name,
        "part": part,
        "texture": tex_name,
        "tint": _rgb(tint_hex),
        "verts": v,
        "faces": f,
        "uvs": u,
        "normals": n,
    }


def _merge_meshes(list_of_tuples):
    av, af, au, an = [], [], [], []
    for v, f, u, n in list_of_tuples:
        b = len(av)
        av.extend(v); au.extend(u); an.extend(n)
        af.extend([[x + b, y + b, z + b] for x, y, z in f])
    return av, af, au, an


# ==============================================================================
# Cloth Texture + Normal Map + Roughness Map + Crease AO Engine
# ==============================================================================

def _cloth_fields(base_hex, folds=4, fold_amp=0.10, weave_amp=0.022, seam_ys=(), seed=11):
    """Return `(rgb_arr, height_arr, rough_arr)` for organic draped cloth creases + velvet weave."""
    r, g, b = _rgb_t(base_hex)
    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32)
    u = xx / 512.0
    v = yy / 512.0
    rng = np.random.default_rng(seed)

    # Organic skewed draped creases (no stiff uniform horizontal rings!)
    warp = 0.25 * np.sin(u * 2.0 * np.pi + v * 3.0) + 0.14 * np.cos(u * 6.0 * np.pi - v * 2.0)
    wave = (
        np.sin((v * folds + warp) * 2.0 * np.pi) * 0.55
        + np.sin((v * (folds * 1.45) - u * 0.7 + warp) * 2.0 * np.pi) * 0.30
        + np.cos((u * 3.0 + v * 2.2) * 2.0 * np.pi) * 0.15
    )
    ao = 1.0 - fold_amp * np.clip(-wave, 0.0, 1.0)
    micro_x = np.sin(xx * 0.90) * weave_amp
    micro_y = np.cos(yy * 0.90) * weave_amp
    grain = rng.normal(0.0, 0.016, (512, 512)).astype(np.float32)

    h = (wave * 0.32 + micro_x * 0.22 + micro_y * 0.22 + grain * 1.5).astype(np.float32)
    shade = np.clip(ao * (0.95 + wave * 0.045 + micro_x * 0.28 + grain), 0.32, 1.15)

    for sy in seam_ys:
        band = np.exp(-((yy - sy) ** 2) / 9.0)
        h -= band * 0.32
        shade *= (1.0 - 0.24 * band)
        st = np.exp(-((yy - sy) ** 2) / 2.2) * np.clip(np.sin(xx * 0.45), 0.0, 1.0)
        h += st * 0.40
        shade += st * 0.12

    rgb = np.stack([np.clip(r * shade, 0, 255),
                    np.clip(g * shade, 0, 255),
                    np.clip(b * shade, 0, 255)], axis=-1).astype(np.uint8)
    rough = np.clip(0.76 - 0.06 * wave + grain * 0.35, 0.48, 0.94).astype(np.float32)
    return rgb, h, rough


def _height_to_normal(h, strength=2.6):
    # Sobel central differences wrapped cleanly on U
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, -gy, np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    n_rgb = np.stack([
        np.clip((nx * inv * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((ny * inv * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((nz * inv * 0.5 + 0.5) * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)
    return Image.fromarray(n_rgb, "RGB")


def _star_pts_uv(cx, cy, r_out, r_in, u_aspect=0.38):
    """Draw aspect-compensated star on cylindrical UV so it looks 1:1 geometric (NEVER flat-squashed!)."""
    pts = []
    for k in range(10):
        ang = math.radians(-90 + k * 36)
        rr = r_out if k % 2 == 0 else r_in
        pts.append((cx + math.cos(ang) * rr * u_aspect, cy + math.sin(ang) * rr))
    return pts


def _make_textures(av_name, av_dir):
    os.makedirs(av_dir, exist_ok=True)
    saved = {}

    def _save_bundle(tag, rgb_im, h_arr, rough_arr=None):
        fn = f"acc_{av_name}_{tag}.png"
        stem = os.path.join(av_dir, f"acc_{av_name}_{tag}")
        rgb_im.save(stem + ".png")
        _height_to_normal(h_arr).save(stem + "_nrm.png")
        if rough_arr is not None:
            r_u8 = np.clip(rough_arr * 255.0, 0, 255).astype(np.uint8)
            Image.fromarray(r_u8, "L").save(stem + "_rough.png")
        saved[tag] = fn
        return fn

    def _paint_overlay(rgb, h, rough, draw_fn, mask_height=0.55, target_rough=0.45):
        ov = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        draw_fn(d)
        ov_arr = np.asarray(ov, dtype=np.float32)
        a = ov_arr[..., 3:4] / 255.0
        out_rgb = (rgb.astype(np.float32) * (1.0 - a) + ov_arr[..., :3] * a).astype(np.uint8)
        m2 = a[..., 0]
        h2 = h + m2 * mask_height
        r2 = rough * (1.0 - m2) + target_rough * m2
        return Image.fromarray(out_rgb, "RGB"), h2, r2

    if av_name == "shxeesh":
        rgb, h, rgh = _cloth_fields("#0e0f14", folds=4, fold_amp=0.14, seam_ys=(24, 486))
        def _jkt(d):
            flame = [(0, 512), (0, 425)]
            for x in range(0, 520, 12):
                pk = 398 + int(22 * math.sin(x * 0.08) + 12 * math.cos(x * 0.21))
                flame.append((x, pk))
            flame += [(512, 425), (512, 512)]
            d.polygon(flame, fill=(102, 12, 20, 255))
            d.line(flame[1:-1], fill=(142, 22, 32, 220), width=2)
            d.rectangle([0, 484, 512, 512], fill=(20, 20, 26, 255))
        _save_bundle("jkt", *_paint_overlay(rgb, h, rgh, _jkt, 0.28, 0.56))

        # Shxeesh inner tee with BOLD Black & Crimson Y2K spiky gothic sigil matching Max's design!
        rgb, h, rgh = _cloth_fields("#0a0b0e", folds=5, fold_amp=0.14, seam_ys=(490,))
        def _stee(d):
            cx, cy = 256, 224
            for ang_d in range(0, 360, 45):
                a = math.radians(ang_d)
                sp_r = 104 if ang_d in (90, 270) else (80 if ang_d % 90 == 0 else 54)
                pts = [(cx + math.cos(a + 0.16) * 16 * 0.34, cy + math.sin(a + 0.16) * 16),
                       (cx + math.cos(a) * sp_r * 0.34, cy + math.sin(a) * sp_r),
                       (cx + math.cos(a - 0.16) * 16 * 0.34, cy + math.sin(a - 0.16) * 16)]
                d.polygon(pts, fill=(214, 28, 42, 255))
            d.ellipse([cx - 22 * 0.34, cy - 22, cx + 22 * 0.34, cy + 22],
                      fill=(12, 13, 17, 255), outline=(232, 42, 56, 255), width=3)
        _save_bundle("tee", *_paint_overlay(rgb, h, rgh, _stee, 0.28, 0.48))

        rgb, h, rgh = _cloth_fields("#0e0f14", folds=9, fold_amp=0.24, seam_ys=(220, 488))
        def _slv(d):
            d.polygon([(0, 145), (85, 180), (170, 120), (256, 170), (340, 124), (425, 178), (512, 142), (512, 232), (0, 232)],
                      fill=(114, 16, 24, 255))
            d.polygon([(0, 315), (90, 276), (185, 326), (272, 274), (368, 324), (455, 282), (512, 310), (512, 488), (0, 488)],
                      fill=(108, 14, 22, 255))
            d.rectangle([0, 486, 512, 512], fill=(18, 18, 24, 255))
        _save_bundle("slv", *_paint_overlay(rgb, h, rgh, _slv, 0.35, 0.58))

        rgb, h, rgh = _cloth_fields("#0d0e13", folds=11, fold_amp=0.28, seam_ys=(130, 250, 375))
        def _pnt(d):
            for y in (175, 295, 415):
                d.rectangle([175, y, 338, y + 22], fill=(122, 18, 26, 255))
        _save_bundle("pant", *_paint_overlay(rgb, h, rgh, _pnt, 0.45, 0.40))

    elif av_name == "mia":
        rgb, h, rgh = _cloth_fields("#101116", folds=8, fold_amp=0.18, weave_amp=0.055, seam_ys=(28, 484))
        _save_bundle("top", Image.fromarray(rgb, "RGB"), h, rgh)

        rgb, h, rgh = _cloth_fields("#0e0f14", folds=11, fold_amp=0.28, seam_ys=(145, 310))
        def _mpnt(d):
            # Upright crisp 1:1 distressed charcoal star on front thigh (u_aspect=0.38)
            d.polygon(_star_pts_uv(256, 250, 62, 24, 0.38), fill=(52, 54, 62, 230), outline=(88, 92, 105, 240))
            d.polygon(_star_pts_uv(235, 385, 40, 16, 0.38), fill=(48, 50, 58, 220), outline=(78, 82, 92, 230))
        _save_bundle("pant", *_paint_overlay(rgb, h, rgh, _mpnt, 0.30, 0.62))

    elif av_name == "max":
        rgb, h, rgh = _cloth_fields("#0f1015", folds=6, fold_amp=0.18, seam_ys=(490,))
        def _mtee(d):
            # Aspect-compensated crisp Y2K gothic thorny cross-star (`u_aspect=0.34`!)
            cx, cy = 256, 220
            for ang_d in range(0, 360, 45):
                a = math.radians(ang_d)
                sp_r = 112 if ang_d in (90, 270) else (88 if ang_d % 90 == 0 else 60)
                pts = [(cx + math.cos(a + 0.14) * 16 * 0.34, cy + math.sin(a + 0.14) * 16),
                       (cx + math.cos(a) * sp_r * 0.34, cy + math.sin(a) * sp_r),
                       (cx + math.cos(a - 0.14) * 16 * 0.34, cy + math.sin(a - 0.14) * 16)]
                d.polygon(pts, fill=(235, 238, 245, 255))
            d.ellipse([cx - 24 * 0.34, cy - 24, cx + 24 * 0.34, cy + 24],
                      fill=(16, 17, 22, 255), outline=(235, 238, 245, 255), width=3)
        _save_bundle("tee", *_paint_overlay(rgb, h, rgh, _mtee, 0.25, 0.58))

        rgb, h, rgh = _cloth_fields("#121319", folds=9, fold_amp=0.24, seam_ys=(420,))
        def _mslv(d):
            for y in (418, 455):
                d.rectangle([0, y, 512, y + 14], fill=(64, 68, 78, 255))
        _save_bundle("slv", *_paint_overlay(rgb, h, rgh, _mslv, 0.20, 0.68))

    elif av_name == "zoe":
        rgb, h, rgh = _cloth_fields("#101116", folds=3, fold_amp=0.09, weave_amp=0.03, seam_ys=(24, 486))
        def _ztop(d):
            # True 1:1 symmetrical neon-pink hollow star matching crop-top circumference ratio (`u_aspect=0.19`)!
            d.polygon(_star_pts_uv(256, 255, 118, 48, 0.19), fill=(244, 86, 170, 255))
            d.polygon(_star_pts_uv(256, 255, 76, 31, 0.19), fill=(16, 17, 22, 255))
        _save_bundle("top", *_paint_overlay(rgb, h, rgh, _ztop, 0.35, 0.46))

        rgb, h, rgh = _cloth_fields("#101116", folds=5, fold_amp=0.15, weave_amp=0.03)
        def _zarm(d):
            for y0, y1 in ((74, 138), (195, 258), (318, 382), (432, 488)):
                d.rectangle([0, y0, 512, y1], fill=(236, 78, 162, 255))
                d.line([(0, y0), (512, y0)], fill=(168, 38, 108, 240), width=3)
        _save_bundle("arm", *_paint_overlay(rgb, h, rgh, _zarm, 0.32, 0.62))

    elif av_name == "lily":
        # Velvety midnight-navy smooth crop top (NO cardboard vertical stripes!)
        rgb, h, rgh = _cloth_fields("#172d50", folds=7, fold_amp=0.18, weave_amp=0.045, seam_ys=(28, 484))
        _save_bundle("top", Image.fromarray(rgb, "RGB"), h, rgh)

        rgb, h, rgh = _cloth_fields("#132342", folds=11, fold_amp=0.28, seam_ys=(150, 320))
        def _lpnt(d):
            d.polygon(_star_pts_uv(256, 245, 62, 24, 0.38), fill=(226, 232, 242, 255), outline=(140, 160, 195, 255))
        _save_bundle("pant", *_paint_overlay(rgb, h, rgh, _lpnt, 0.38, 0.52))

    elif av_name in ("leo", "dad"):
        is_leo = av_name == "leo"
        base = "#18325c" if is_leo else "#15161c"
        s1 = (224, 232, 244, 255) if is_leo else (142, 20, 30, 255)
        s2 = (92, 118, 158, 255) if is_leo else (172, 178, 190, 255)
        rgb, h, rgh = _cloth_fields(base, folds=6, fold_amp=0.20, seam_ys=(472,))
        def _rjkt(d):
            d.polygon(_star_pts_uv(175, 195, 36, 15, 0.38), fill=s1)
            d.rectangle([0, 474, 512, 512], fill=s2)
        _save_bundle("jkt", *_paint_overlay(rgb, h, rgh, _rjkt, 0.30, 0.54))

        rgb, h, rgh = _cloth_fields(base, folds=9, fold_amp=0.24, seam_ys=(464,))
        def _rslv(d):
            d.polygon([(140, 210), (256, 155), (372, 210), (372, 255), (256, 200), (140, 255)], fill=s1)
            d.polygon([(156, 280), (256, 234), (356, 280), (356, 315), (256, 268), (156, 315)], fill=s2)
            d.rectangle([0, 466, 512, 512], fill=s1)
        _save_bundle("slv", *_paint_overlay(rgb, h, rgh, _rslv, 0.30, 0.54))

    elif av_name == "grandma":
        rgb, h, rgh = _cloth_fields("#4a1873", folds=7, fold_amp=0.18, weave_amp=0.045, seam_ys=(28, 484))
        _save_bundle("top", Image.fromarray(rgb, "RGB"), h, rgh)

    elif av_name == "mom":
        rgb, h, rgh = _cloth_fields("#3a4925", folds=7, fold_amp=0.18, weave_amp=0.045, seam_ys=(28, 484))
        _save_bundle("top", Image.fromarray(rgb, "RGB"), h, rgh)

    elif av_name == "noob":
        rgb, h, rgh = _cloth_fields("#0e0f14", folds=7, fold_amp=0.20, seam_ys=(300, 472))
        def _nhood(d):
            d.rectangle([175, 290, 337, 455], outline=(38, 40, 48, 255), width=4)
            d.polygon([(125, 85), (188, 195), (152, 218), (105, 100)], fill=(148, 18, 28, 255))
            d.polygon([(387, 85), (324, 195), (360, 218), (407, 100)], fill=(148, 18, 28, 255))
        _save_bundle("hood", *_paint_overlay(rgb, h, rgh, _nhood, 0.35, 0.58))

        rgb, h, rgh = _cloth_fields("#0e0f14", folds=8, fold_amp=0.22)
        def _nslv(d):
            d.polygon([(120, 45), (218, 155), (178, 190), (255, 305), (208, 320), (145, 195), (180, 160), (96, 62)],
                      fill=(152, 18, 28, 255))
            d.polygon([(392, 45), (294, 155), (334, 190), (257, 305), (304, 320), (367, 195), (332, 160), (416, 62)],
                      fill=(152, 18, 28, 255))
        _save_bundle("slv", *_paint_overlay(rgb, h, rgh, _nslv, 0.32, 0.56))

        rgb, h, rgh = _cloth_fields("#0d0e13", folds=11, fold_amp=0.28, seam_ys=(130, 250, 375))
        def _npnt(d):
            for y in (165, 285, 405):
                d.rectangle([175, y, 338, y + 24], fill=(142, 18, 28, 255))
        _save_bundle("pant", *_paint_overlay(rgb, h, rgh, _npnt, 0.45, 0.42))

    if "pant" not in saved:
        rgb, h, rgh = _cloth_fields("#0d0e13", folds=11, fold_amp=0.28, seam_ys=(150, 325))
        _save_bundle("pant", Image.fromarray(rgb, "RGB"), h, rgh)

    return saved


# ==============================================================================
# 3D Sculpted Cloth Builders (Stacked Folds + Flared Bell Cargos + Hardware)
# ==============================================================================

def _crop_top(base_id, name, color_hex, top_tex=None, rx=0.77, rz=0.56):
    # Scooped bust crop wrapping outside sculpted female bust (`z_front=-0.57`)
    rings = [
        _rounded_rect_ring(0.14, rx * 0.89, rz * 0.93, n=28, roundness=0.54, cz=-0.07),
        _rounded_rect_ring(0.32, rx * 0.99, rz * 1.03, n=28, roundness=0.56, cz=-0.08, ripple=0.015),
        _rounded_rect_ring(0.56, rx * 1.03, rz * 1.06, n=28, roundness=0.56, cz=-0.08),
        _rounded_rect_ring(0.76, rx * 0.95, rz * 0.93, n=28, roundness=0.50, cz=-0.05),
    ]
    tint = "#FFFFFF" if top_tex else color_hex
    return [_acc(base_id, name, "Torso", _loft_rings_uv(rings, True, (0.04, 0.96)), tint, top_tex)]


def _hands(base_id, prefix, skin_hex, arm_rx=0.25, arm_rz=0.27):
    out = []
    for side_idx, part in enumerate(("Left Arm", "Right Arm")):
        hnd = _bevel_box_uv(0.0, -0.89, 0.0, arm_rx * 0.94, 0.12, arm_rz * 0.92, bevel=0.045)
        out.append(_acc(base_id + side_idx, f"{prefix}Hand{side_idx}", part, hnd, skin_hex))
    return out


def _slouch_arm_warmers(base_id, prefix, color_hex, arm_tex=None, skin_hex="#F7D7C4", rx=0.27, rz=0.30):
    """Billowing Y2K ruffled knit arm warmers tapering at bicep & flaring out into wide bunched wrist cuffs."""
    out = []
    tint = "#FFFFFF" if arm_tex else color_hex
    for side_idx, part in enumerate(("Left Arm", "Right Arm")):
        rings = [
            _rounded_rect_ring(-0.77, rx * 1.38, rz * 1.38, n=24, roundness=0.58, ripple=0.04, phase=0.2),
            _rounded_rect_ring(-0.62, rx * 1.24, rz * 1.24, n=24, roundness=0.56, ripple=0.03, phase=1.4),
            _rounded_rect_ring(-0.44, rx * 1.40, rz * 1.40, n=24, roundness=0.58, ripple=0.045, phase=2.6),
            _rounded_rect_ring(-0.24, rx * 1.22, rz * 1.22, n=24, roundness=0.55, ripple=0.03, phase=0.8),
            _rounded_rect_ring(-0.04, rx * 1.32, rz * 1.32, n=24, roundness=0.56, ripple=0.04, phase=2.0),
            _rounded_rect_ring(0.16, rx * 1.14, rz * 1.14, n=24, roundness=0.52),
            _rounded_rect_ring(0.34, rx * 1.04, rz * 1.04, n=24, roundness=0.48),
        ]
        out.append(_acc(base_id + side_idx, f"{prefix}_ArmWarm_{side_idx}", part,
                        _loft_rings_uv(rings, True, (0.02, 0.98)), tint, arm_tex))
    out.extend(_hands(base_id + 5, prefix, skin_hex, arm_rx=rx * 0.92, arm_rz=rz * 0.92))
    return out


def _baggy_jacket_and_sleeves(base_id, prefix, body_hex, jkt_tex=None, slv_tex=None, tee_tex=None,
                              skin_hex="#F7D7C4", rx=0.88, rz=0.48, arm_rx=0.40, arm_rz=0.42,
                              sleeveless=False, open_front=True, hoodie_strings=False, tiered_puffs=False):
    out = []
    if open_front and not sleeveless:
        # Must sit cleanly OUTSIDE `parts["Torso"]` (`z=-0.470`) so chest graphic is NEVER buried inside Torso!
        tee = _loft_rings_uv([
            _rounded_rect_ring(-0.96, rx * 0.99, rz * 1.04, n=28, roundness=0.44),
            _rounded_rect_ring(-0.20, rx * 1.00, rz * 1.05, n=28, roundness=0.44),
            _rounded_rect_ring(0.45, rx * 0.99, rz * 1.04, n=28, roundness=0.44),
            _rounded_rect_ring(0.95, rx * 0.98, rz * 1.02, n=28, roundness=0.42),
        ], True, (0.04, 0.96))
        out.append(_acc(base_id + 90, f"{prefix}InnerTee", "Torso", tee, "#FFFFFF" if tee_tex else "#0a0b0e", tee_tex))
        back = _bevel_box_uv(0.0, 0.0, 0.14, rx * 1.04, 0.95, rz * 0.86, bevel=0.05)
        lpan = _bevel_box_uv(-rx * 0.76, 0.0, -0.05, rx * 0.27, 0.95, rz * 1.05, bevel=0.045)
        rpan = _bevel_box_uv(rx * 0.76, 0.0, -0.05, rx * 0.27, 0.95, rz * 1.05, bevel=0.045)
        out.append(_acc(base_id, f"{prefix}JacketBody", "Torso", _merge_meshes([back, lpan, rpan]),
                        "#FFFFFF" if jkt_tex else body_hex, jkt_tex))
    elif tee_tex or sleeveless:
        rings = [
            _rounded_rect_ring(-0.96, rx * 1.00, rz * 1.00, n=28, roundness=0.46, ripple=0.015),
            _rounded_rect_ring(-0.35, rx * 1.02, rz * 1.03, n=28, roundness=0.46, ripple=0.02),
            _rounded_rect_ring(0.35, rx * 1.01, rz * 1.02, n=28, roundness=0.44),
            _rounded_rect_ring(0.95, rx * 0.96, rz * 0.96, n=28, roundness=0.42),
        ]
        use_tex = tee_tex or jkt_tex
        out.append(_acc(base_id, f"{prefix}ShirtBody", "Torso",
                        _loft_rings_uv(rings, True, (0.04, 0.96)),
                        "#FFFFFF" if use_tex else body_hex, use_tex))
    else:
        rings = [
            _rounded_rect_ring(-0.96, rx * 1.03, rz * 1.03, n=28, roundness=0.48, ripple=0.02),
            _rounded_rect_ring(-0.25, rx * 1.05, rz * 1.06, n=28, roundness=0.48, ripple=0.025),
            _rounded_rect_ring(0.40, rx * 1.04, rz * 1.05, n=28, roundness=0.46),
            _rounded_rect_ring(0.95, rx * 0.98, rz * 0.98, n=28, roundness=0.42),
        ]
        out.append(_acc(base_id, f"{prefix}HoodieBody", "Torso",
                        _loft_rings_uv(rings, True, (0.04, 0.96)),
                        "#FFFFFF" if jkt_tex else body_hex, jkt_tex))

    # Sculpted low collarbone / hood rim sitting cleanly below the visible 3D neck
    c_pts = [[math.sin(a) * 0.50, 0.96 + 0.04 * math.cos(a), math.cos(a) * 0.34 + 0.14]
             for a in np.linspace(-math.pi * 0.72, math.pi * 0.72, 15)]
    out.append(_acc(base_id + 1, f"{prefix}HoodCollar", "Torso", _tube_curve(c_pts, 0.11, 10, True), body_hex))

    if hoodie_strings:
        s1 = _tube_curve([[-0.16, 0.88, -rz * 1.04], [-0.17, 0.56, -rz * 1.08], [-0.16, 0.34, -rz * 1.05]], 0.020, 6, True)
        s2 = _tube_curve([[0.16, 0.88, -rz * 1.04], [0.17, 0.52, -rz * 1.08], [0.16, 0.28, -rz * 1.05]], 0.020, 6, True)
        out.append(_acc(base_id + 3, f"{prefix}Drawstrings", "Torso", _merge_meshes([s1, s2]), "#e2e8f0"))

    for s_idx, part in enumerate(("Left Arm", "Right Arm")):
        if sleeveless:
            band = _bevel_box_uv(0.0, 0.38, 0.0, arm_rx * 1.03, 0.18, arm_rz * 1.03, bevel=0.025)
            out.append(_acc(base_id + 10 + s_idx * 3, f"{prefix}ArmBand{s_idx}", part, band, "#111218"))
            warm = _loft_rings_uv([
                _rounded_rect_ring(-0.77, arm_rx * 1.15, arm_rz * 1.15, n=24, roundness=0.52, ripple=0.03),
                _rounded_rect_ring(-0.50, arm_rx * 1.06, arm_rz * 1.06, n=24, roundness=0.50),
                _rounded_rect_ring(-0.24, arm_rx * 1.14, arm_rz * 1.14, n=24, roundness=0.52, ripple=0.03),
                _rounded_rect_ring(-0.04, arm_rx * 1.05, arm_rz * 1.05, n=24, roundness=0.48),
            ], True, (0.04, 0.96))
            out.append(_acc(base_id + 11 + s_idx * 3, f"{prefix}Forearm{s_idx}", part, warm,
                            "#FFFFFF" if slv_tex else body_hex, slv_tex))
            continue

        # Stacked puffy cloth sleeve creases tapering at elbow/cuff (NO stiff flat pipes!)
        mults = (1.16, 1.05, 1.20, 1.04, 1.14, 1.00) if tiered_puffs else (1.12, 1.06, 1.16, 1.04, 1.10, 0.99)
        ys = (-0.77, -0.52, -0.24, 0.06, 0.42, 0.92)
        rings = [
            _rounded_rect_ring(yy, arm_rx * mm, arm_rz * mm, n=24, roundness=0.54,
                               ripple=0.035 if idx % 2 == 0 else 0.015, phase=idx * 1.1)
            for idx, (yy, mm) in enumerate(zip(ys, mults))
        ]
        out.append(_acc(base_id + 10 + s_idx * 3, f"{prefix}Sleeve{s_idx}", part,
                        _loft_rings_uv(rings, True, (0.02, 0.98)),
                        "#FFFFFF" if slv_tex else body_hex, slv_tex))
    out.extend(_hands(base_id + 20, prefix, skin_hex, arm_rx=arm_rx * 0.88, arm_rz=arm_rz * 0.88))
    return out


def _baggy_cargo_pants(base_id, prefix, pant_tex=None, pant_hex="#0e0f14", sneaker_main="#15161c",
                       sole_hex="#e2e8f0", strap_hex=None, leg_rx=0.39, leg_rz=0.41, female=False):
    """Tall stacked 2.35-stud baggy flared JNCO cargos (`y = +1.15..-1.17`) + pockets + platform sneakers."""
    out = []
    hip_w = 0.74 if female else 0.88
    hip_d = 0.48 if female else 0.50
    hip = _loft_rings_uv([
        _rounded_rect_ring(-1.16, hip_w, hip_d, n=24, roundness=0.48),
        _rounded_rect_ring(-0.74, hip_w * 0.98, hip_d * 0.98, n=24, roundness=0.48),
    ], True)
    out.append(_acc(base_id, f"{prefix}PantWaist", "Torso", hip, "#FFFFFF" if pant_tex else pant_hex, pant_tex))

    for s_idx, part in enumerate(("Left Leg", "Right Leg")):
        sx = -1 if s_idx == 0 else 1
        # 8 bunched stacked horizontal cloth rings pouring into wide bell-bottom hem over shoes!
        specs = [
            (-0.96, 1.54, 0.04),
            (-0.72, 1.40, 0.02),
            (-0.44, 1.52, 0.045),
            (-0.14, 1.36, 0.02),
            (0.18, 1.42, 0.035),
            (0.52, 1.30, 0.02),
            (0.86, 1.24, 0.015),
            (1.18, 1.22, 0.01),
        ]
        leg_rings = [
            _rounded_rect_ring(yy, leg_rx * sc, leg_rz * sc, n=24, roundness=0.54, ripple=rip, phase=idx * 1.3)
            for idx, (yy, sc, rip) in enumerate(specs)
        ]
        use_tex = pant_tex if (s_idx == 1 or prefix not in ("Mia", "Lily")) else None
        out.append(_acc(base_id + 10 + s_idx * 10, f"{prefix}CargoLeg{s_idx}", part,
                        _loft_rings_uv(leg_rings, True, (0.04, 0.96)),
                        "#FFFFFF" if use_tex else pant_hex, use_tex))

        # Sculpted 3D cargo bellows pockets + overhanging top flaps
        p1 = _bevel_box_uv(sx * (leg_rx * 1.34), 0.34, 0.0, 0.13, 0.24, leg_rz * 0.85, bevel=0.03)
        f1 = _bevel_box_uv(sx * (leg_rx * 1.38), 0.52, 0.0, 0.14, 0.07, leg_rz * 0.88, bevel=0.02)
        p2 = _bevel_box_uv(sx * (leg_rx * 1.46), -0.34, 0.0, 0.15, 0.25, leg_rz * 0.90, bevel=0.03)
        f2 = _bevel_box_uv(sx * (leg_rx * 1.50), -0.14, 0.0, 0.16, 0.07, leg_rz * 0.92, bevel=0.02)
        out.append(_acc(base_id + 11 + s_idx * 10, f"{prefix}CargoPkt{s_idx}", part,
                        _merge_meshes([p1, f1, p2, f2]), "#14151b"))

        if strap_hex:
            # Multi-tier 3D crimson streetwear straps + buckles down outer cargo pockets
            st1 = _tube_curve([[sx * 0.44, 0.68, -0.44], [sx * 0.62, 0.32, 0.0], [sx * 0.44, -0.02, 0.44]], 0.042, 6, True)
            st2 = _tube_curve([[sx * 0.52, 0.05, -0.48], [sx * 0.68, -0.32, -0.04], [sx * 0.50, -0.62, 0.42]], 0.042, 6, True)
            st3 = _tube_curve([[sx * 0.58, -0.52, -0.50], [sx * 0.70, -0.80, -0.08], [sx * 0.56, -0.96, 0.38]], 0.040, 6, True)
            sb1 = _bevel_box_uv(sx * (leg_rx * 1.58), 0.24, -0.12, 0.06, 0.09, 0.09, bevel=0.012)
            sb2 = _bevel_box_uv(sx * (leg_rx * 1.66), -0.42, -0.12, 0.06, 0.09, 0.09, bevel=0.012)
            out.append(_acc(base_id + 12 + s_idx * 10, f"{prefix}Strap{s_idx}", part,
                            _merge_meshes([st1, st2, st3]), strap_hex))
            out.append(_acc(base_id + 13 + s_idx * 10, f"{prefix}StrapBuckle{s_idx}", part,
                            _merge_meshes([sb1, sb2]), "#e2e8f0"))

        # Wide chunky two-tone platform sneakers anchored at exact y=-1.175 floor!
        sole = _bevel_box_uv(0.0, -1.075, -0.10, leg_rx * 1.46, 0.10, leg_rz * 1.58, bevel=0.04)
        mid = _bevel_box_uv(0.0, -0.95, -0.08, leg_rx * 1.38, 0.08, leg_rz * 1.46, bevel=0.035)
        upper = _bevel_box_uv(0.0, -0.86, -0.05, leg_rx * 1.28, 0.12, leg_rz * 1.32, bevel=0.045)
        tongue = _bevel_box_uv(0.0, -0.78, -leg_rz * 1.18, leg_rx * 0.65, 0.10, 0.10, bevel=0.025)
        out.append(_acc(base_id + 14 + s_idx * 10, f"{prefix}ShoeSole{s_idx}", part, sole, sole_hex))
        out.append(_acc(base_id + 15 + s_idx * 10, f"{prefix}ShoeMid{s_idx}", part, mid, "#2a2c36"))
        out.append(_acc(base_id + 16 + s_idx * 10, f"{prefix}ShoeUpper{s_idx}", part, _merge_meshes([upper, tongue]), sneaker_main))
    return out


def _zoe_skirt_and_boots(base_id):
    out = []
    # 24-pleat A-line skater mini skirt around hips (`Torso` y=-0.76..-1.56)
    rings = []
    for fy, r_base, amp in ((-0.74, 0.71, 0.015), (-1.14, 0.90, 0.05), (-1.54, 1.08, 0.085)):
        ring = []
        for k in range(48):
            ang = 0.5 * math.pi + 2.0 * math.pi * k / 48
            wob = amp if k % 2 == 0 else -amp * 0.68
            ring.append([math.cos(ang) * (r_base + wob), fy, math.sin(ang) * (r_base * 0.62 + wob)])
        rings.append(ring)
    out.append(_acc(base_id, "ZoePleatedSkirt", "Torso", _loft_rings_uv(rings, False), "#121318"))

    # Tall black thigh-high boots/warmers + chunky twin pink strapped leather belts & silver buckles (`y = -1.175..0.52`)
    for s_idx, part in enumerate(("Left Leg", "Right Leg")):
        boot_r = [
            _rounded_rect_ring(-0.98, 0.44, 0.46, n=22, roundness=0.55, ripple=0.025),
            _rounded_rect_ring(-0.46, 0.40, 0.42, n=22, roundness=0.55),
            _rounded_rect_ring(0.05, 0.42, 0.44, n=22, roundness=0.55, ripple=0.02),
            _rounded_rect_ring(0.56, 0.39, 0.41, n=22, roundness=0.52),
        ]
        out.append(_acc(base_id + 10 + s_idx * 5, f"ZoeBoot{s_idx}", part, _loft_rings_uv(boot_r, True), "#111217"))
        sole = _bevel_box_uv(0.0, -1.07, -0.09, 0.46, 0.105, 0.54, bevel=0.045)
        out.append(_acc(base_id + 11 + s_idx * 5, f"ZoeBootSole{s_idx}", part, sole, "#181920"))
        s1 = _bevel_box_uv(0.0, 0.22, 0.0, 0.44, 0.095, 0.46, bevel=0.025)
        s2 = _bevel_box_uv(0.0, -0.10, 0.0, 0.45, 0.095, 0.47, bevel=0.025)
        out.append(_acc(base_id + 12 + s_idx * 5, f"ZoeBootPinkStrap{s_idx}", part, _merge_meshes([s1, s2]), "#ec4899"))
        b1 = _bevel_box_uv(0.0, 0.22, -0.47, 0.12, 0.11, 0.04, bevel=0.012)
        b2 = _bevel_box_uv(0.0, -0.10, -0.48, 0.12, 0.11, 0.04, bevel=0.012)
        out.append(_acc(base_id + 13 + s_idx * 5, f"ZoeBootBuckle{s_idx}", part, _merge_meshes([b1, b2]), "#e2e8f0"))
    return out


def _hardware_belt_chains_and_neck(base_id, prefix, rx=0.86, rz=0.47, belt_hex="#18181b",
                                   chain_hex="#e2e8f0", choker=False, choker_hex="#14151a", female=False):
    out = []
    belt = _loft_rings_uv([
        _rounded_rect_ring(-0.92, rx * 1.03, rz * 1.04, n=24, roundness=0.44),
        _rounded_rect_ring(-0.77, rx * 1.03, rz * 1.04, n=24, roundness=0.44),
    ], True)
    out.append(_acc(base_id, f"{prefix}BeltBand", "Torso", belt, belt_hex))
    buckle = _bevel_box_uv(0.0, -0.84, -rz * 1.06, 0.17, 0.11, 0.045, bevel=0.012)
    out.append(_acc(base_id + 1, f"{prefix}MetalBuckle", "Torso", buckle, chain_hex))

    c1_pts = [[-rx * 0.58 + k * (rx * 0.62 / 8), -0.85 - 0.36 * math.sin(math.pi * k / 8),
               -rz * 1.06 - 0.04 * math.sin(math.pi * k / 8)] for k in range(9)]
    c2_pts = [[-rx * 0.86 + k * (rx * 0.78 / 8), -0.84 - 0.56 * math.sin(math.pi * k / 8),
               -rz * 1.02 - 0.09 * math.sin(math.pi * k / 8)] for k in range(9)]
    out.append(_acc(base_id + 2, f"{prefix}MetalChain", "Torso",
                    _merge_meshes([_tube_curve(c1_pts, 0.024, 6, True), _tube_curve(c2_pts, 0.021, 6, True)]),
                    chain_hex))

    if female:
        n1_pts = [[math.sin(a) * 0.30, 0.96 - 0.16 * max(0.0, math.cos(a)),
                   -0.05 - math.cos(a) * 0.49] for a in np.linspace(-math.pi * 0.52, math.pi * 0.52, 13)]
        pendant = _bevel_box_uv(0.0, 0.77, -0.55, 0.040, 0.062, 0.018, bevel=0.008)
        meshes = [_tube_curve(n1_pts, 0.015, 6, True), pendant]
    else:
        n1_pts = [[math.sin(a) * 0.38, 0.95 - 0.18 * max(0.0, math.cos(a)),
                   -math.cos(a) * (rz * 1.07) - 0.03] for a in np.linspace(-math.pi * 0.60, math.pi * 0.60, 13)]
        n2_pts = [[math.sin(a) * 0.42, 0.91 - 0.30 * max(0.0, math.cos(a)),
                   -math.cos(a) * (rz * 1.09) - 0.04] for a in np.linspace(-math.pi * 0.58, math.pi * 0.58, 13)]
        meshes = [_tube_curve(n1_pts, 0.018, 6, True), _tube_curve(n2_pts, 0.016, 6, True)]
    out.append(_acc(base_id + 3, f"{prefix}MetalNecklace", "Torso", _merge_meshes(meshes), chain_hex))

    # Clean subtle slender 3D neck (`0.08` studs clear gap between torso top y=0.98 and horizontal chin y=1.06)
    nx, nz = (0.20, 0.19) if female else (0.23, 0.21)
    neck_skin = "#E3B61C" if prefix == "Noob" else "#E6B89D"
    n_mesh = _loft_rings_uv([
        _rounded_rect_ring(0.88, nx * 1.12, nz * 1.12, n=20, roundness=0.85),
        _rounded_rect_ring(1.02, nx, nz, n=20, roundness=0.85),
        _rounded_rect_ring(1.16, nx * 0.96, nz * 0.96, n=20, roundness=0.85),
    ], True)
    out.append(_acc(base_id + 5, f"{prefix}Neck", "Torso", n_mesh, neck_skin))

    if choker:
        chk = _loft_rings_uv([
            _rounded_rect_ring(0.99, 0.225, 0.215, n=20, roundness=0.85),
            _rounded_rect_ring(1.045, 0.220, 0.210, n=20, roundness=0.85),
        ], True)
        out.append(_acc(base_id + 4, f"{prefix}Choker", "Torso", chk, choker_hex))
    return out


def _headphones(base_id, prefix, mode="head", color_hex="#181920"):
    if mode == "head":
        band_pts = [[math.cos(a) * 0.80, 0.10 + math.sin(a) * 0.80, -0.02] for a in np.linspace(0.0, math.pi, 17)]
        band = _tube_curve(band_pts, 0.068, 8, True)
        lcup = _bevel_box_uv(-0.81, -0.02, -0.02, 0.12, 0.24, 0.23, bevel=0.045)
        rcup = _bevel_box_uv(0.81, -0.02, -0.02, 0.12, 0.24, 0.23, bevel=0.045)
        return [_acc(base_id, f"{prefix}Headphones", "Head", _merge_meshes([band, lcup, rcup]), color_hex)]
    # Neck mode for Max: resting around base of NEW visible 3D neck cleanly below chin!
    band_pts = [[math.sin(a) * 0.50, 0.99 - 0.12 * math.cos(a), math.cos(a) * 0.42 + 0.02]
                for a in np.linspace(-math.pi * 0.68, math.pi * 0.68, 15)]
    band = _tube_curve(band_pts, 0.080, 8, True)
    lcup = _bevel_box_uv(-0.42, 0.83, -0.53, 0.15, 0.23, 0.18, bevel=0.055)
    rcup = _bevel_box_uv(0.42, 0.83, -0.53, 0.15, 0.23, 0.18, bevel=0.055)
    return [_acc(base_id, f"{prefix}HeadphonesNeck", "Torso", _merge_meshes([band, lcup, rcup]), color_hex)]


def _hair_clips_pair(base_id, prefix):
    c1 = _bevel_box_uv(0.42, 0.19, -0.62, 0.11, 0.023, 0.022, bevel=0.008)
    c2 = _bevel_box_uv(0.46, 0.12, -0.62, 0.10, 0.021, 0.022, bevel=0.008)
    return [_acc(base_id, f"{prefix}HairClipMetal", "Head", _merge_meshes([c1, c2]), "#e2e8f0")]


def _zoe_ribbon_tails(base_id):
    """Hanging satin black bow tails flowing behind Zoe's twin tails matching cast .png."""
    tails = []
    for sgn in (-1, 1):
        p1 = [[sgn * 0.62, 0.48, -0.05], [sgn * 0.78, 0.14, 0.06], [sgn * 0.86, -0.22, 0.12]]
        p2 = [[sgn * 0.56, 0.46, -0.10], [sgn * 0.66, 0.16, -0.04], [sgn * 0.72, -0.14, 0.02]]
        tails.append(_tube_curve(p1, [0.045, 0.050, 0.028], 6, True))
        tails.append(_tube_curve(p2, [0.040, 0.045, 0.024], 6, True))
    return [_acc(base_id, "ZoeRibbonTailsBow", "Head", _merge_meshes(tails), "#101115")]


def _normalize_hair_tex_white(src_path, dst_path):
    """Convert colored donor hair texture into bright neutral silk-white strand map so ANY tint color hits cleanly."""
    im = Image.open(src_path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    mn, mx = float(np.percentile(lum, 5)), float(np.percentile(lum, 98))
    norm = np.clip((lum - mn) / max(10.0, mx - mn), 0.0, 1.0)
    # Remap into luminous 155..255 white strand range keeping all dark hair strand grooves crisp!
    out_v = np.clip(155.0 + norm * 100.0, 0, 255).astype(np.uint8)
    res = np.stack([out_v, out_v, out_v, arr[..., 3].astype(np.uint8)], axis=-1)
    Image.fromarray(res, "RGBA").save(dst_path)


def _donor_hair_layer(av_name, donor_av, acc_index, new_name, tint_hex, lift_y=0.0,
                      scale_xyz=(1.0, 1.0, 1.0), mirror_x=False, tex_tag="acc_hair_bang.png",
                      clamp_min_y=None, recolor_white=False):
    """Extract a real high-poly Roblox UGC hair mesh (`tess[0]`, `mia[0]`, etc.) as clean volumetric Head hair layer."""
    av_dir = os.path.join(AV_DIR, av_name)
    d_dir = os.path.join(DONOR_DIR, donor_av)
    d_data = json.load(open(os.path.join(d_dir, "avatar.json"), encoding="utf8"))
    acc = copy.deepcopy(d_data["accessories"][acc_index])
    sx, sy, sz = scale_xyz
    verts = []
    for vx, vy, vz in acc["verts"]:
        nx = (-vx if mirror_x else vx) * sx
        ny = vy * sy + lift_y
        if clamp_min_y is not None and ny < clamp_min_y:
            ny = clamp_min_y + 0.15 * (ny - clamp_min_y)
        nz = vz * sz
        verts.append([round(nx, 5), round(ny, 5), round(nz, 5)])
    acc["verts"] = verts
    if mirror_x:
        acc["faces"] = [[f[0], f[2], f[1]] for f in acc["faces"]]
        acc["normals"] = [[-nx, ny, nz] for nx, ny, nz in acc["normals"]]
    acc["name"] = new_name
    acc["tint"] = _rgb(tint_hex)
    if acc.get("texture"):
        src_tx = os.path.join(d_dir, acc["texture"])
        if os.path.exists(src_tx):
            dst_tx = os.path.join(av_dir, tex_tag)
            if recolor_white:
                _normalize_hair_tex_white(src_tx, dst_tx)
            else:
                shutil.copy2(src_tx, dst_tx)
            acc["texture"] = tex_tag
    return [acc]


# ==============================================================================
# Tall Proportioned Body Refiner (Idempotent 2.35-stud Legs, Grounded at Z=0.00!)
# ==============================================================================

def _paint_body(av_dir, skin_hex, base_shirt_hex="#0e0f14", base_pants_hex="#0c0d12", crop_midriff=False):
    sk = _rgb_t(skin_hex)
    sh = _rgb_t(base_shirt_hex)
    pt = _rgb_t(base_pants_hex)
    im = Image.new("RGB", (512, 512), sk if crop_midriff else sh)
    if crop_midriff:
        d = ImageDraw.Draw(im)
        # Keep lower abdomen & full hips/legs dark (`y >= 290`) so ZERO bare skin thigh gaps ever peek!
        d.rectangle([0, 290, 512, 512], fill=pt)
    im.save(os.path.join(av_dir, "body.png"))


def _stretch_legs_and_lift(parts, leg_x=0.38, leg_h=2.35):
    lift = round((leg_h - 2.0) * 0.5, 4)  # +0.175? Wait: leg is 2.35 tall -> top at -1.0 -> center at -2.175 -> torso center +0.35!
    parts["Torso"]["center"] = [0, round(leg_h - 2.0, 4), 0]
    for side, sgn in (("Left Leg", -1), ("Right Leg", 1)):
        ys = [v[1] for v in parts[side]["verts"]]
        cur_h = max(ys) - min(ys)
        if abs(cur_h - leg_h) > 0.03:
            yc = (max(ys) + min(ys)) * 0.5
            sy = leg_h / max(0.5, cur_h)
            parts[side]["verts"] = [[round(v[0], 5), round((v[1] - yc) * sy, 5), round(v[2], 5)]
                                    for v in parts[side]["verts"]]
        parts[side]["pivot"] = [sgn * leg_x, -1.0, 0]
        parts[side]["center"] = [sgn * leg_x, round(-1.0 - leg_h * 0.5, 4), 0]


def _lift_head_and_soften_jaw(parts, slim_anime=True):
    """Shape EVERY Head horizontally (`1.18 wide x 0.94 tall` matching `cast .png`!) nested cleanly over delicate neck."""
    parts["Head"]["pivot"] = [0, 1.05, 0]
    parts["Head"]["center"] = [0, 1.53, 0]
    donor_red = json.load(open(os.path.join(DONOR_DIR, "red", "avatar.json"), encoding="utf8"))
    raw_verts = donor_red["parts"]["Head"]["verts"]
    parts["Head"]["uvs"] = copy.deepcopy(donor_red["parts"]["Head"]["uvs"])
    parts["Head"]["faces"] = copy.deepcopy(donor_red["parts"]["Head"]["faces"])
    parts["Head"]["normals"] = copy.deepcopy(donor_red["parts"]["Head"]["normals"])
    hv = []
    for x, y, z in raw_verts:
        if slim_anime:
            # HORIZONTALLY shaped cute Roblox-anime head (`W = 1.16 > H = 0.94`, subtle bottom bevel — NEVER vertical egg!)
            nx = x * 0.97
            ny = y * 0.78
            nz = z * 0.93
            if ny < -0.18:
                t = min(1.0, (-0.18 - ny) / 0.30)
                nx *= (1.0 - 0.08 * (t ** 1.4))
                nz *= (1.0 - 0.06 * (t ** 1.4))
        else:
            # Classic Noob horizontal R6 cylinder (`W = 1.16 > H = 0.96`)
            nx, ny, nz = x * 0.97, y * 0.80, z * 0.94
        hv.append([round(nx, 5), round(ny, 5), round(nz, 5)])
    parts["Head"]["verts"] = hv


def _sculpt_tall_female(av_name):
    t_dir = os.path.join(AV_DIR, av_name)
    src = json.load(open(os.path.join(AV_DIR, "mia", "avatar.json"), encoding="utf8"))
    dst_p = os.path.join(t_dir, "avatar.json")
    dst = json.load(open(dst_p, encoding="utf8"))
    parts = copy.deepcopy(src["parts"])
    waist_xs = [abs(x) for x, y, _ in parts["Torso"]["verts"] if abs(y + 0.22) < 0.15]
    if waist_xs and max(waist_xs) > 0.68:
        tv = []
        for x, y, z in parts["Torso"]["verts"]:
            if -0.75 < y < 0.30:
                w = max(0.0, 1.0 - abs(y + 0.22) / 0.55)
                x *= (1.0 - 0.14 * w)
                z *= (1.0 - 0.08 * w)
            tv.append([round(x, 5), round(y, 5), round(z, 5)])
        parts["Torso"]["verts"] = tv
    for side, sgn in (("Left Arm", -1), ("Right Arm", 1)):
        parts[side]["pivot"] = [sgn * 0.68, 0.5, 0]
        parts[side]["center"] = [sgn * 0.96, 0.0, 0]
    _lift_head_and_soften_jaw(parts, slim_anime=(av_name != "noob"))
    _stretch_legs_and_lift(parts, leg_x=0.45, leg_h=2.35)
    dst["parts"] = parts
    with open(dst_p, "w", encoding="utf8") as f:
        json.dump(dst, f)


def _sculpt_tall_male(av_name):
    p = os.path.join(AV_DIR, av_name, "avatar.json")
    src = json.load(open(os.path.join(AV_DIR, "shxeesh", "avatar.json"), encoding="utf8"))
    dst = json.load(open(p, encoding="utf8"))
    parts = copy.deepcopy(src["parts"])
    if av_name == "noob":
        donor_red = json.load(open(os.path.join(DONOR_DIR, "red", "avatar.json"), encoding="utf8"))
        parts["Head"] = copy.deepcopy(donor_red["parts"]["Head"])
    tw = max(abs(v[0]) for v in parts["Torso"]["verts"]) * 2.0
    if tw > 1.78:
        sx = 1.72 / tw
        parts["Torso"]["verts"] = [[round(x * sx, 5), round(y, 5), round(z * 0.94, 5)]
                                    for x, y, z in parts["Torso"]["verts"]]
    for side, sgn in (("Left Arm", -1), ("Right Arm", 1)):
        aw = max(abs(v[0]) for v in parts[side]["verts"]) * 2.0
        if aw > 0.78:
            ax = 0.74 / aw
            parts[side]["verts"] = [[round(x * ax, 5), round(y, 5), round(z * 0.84, 5)]
                                    for x, y, z in parts[side]["verts"]]
        parts[side]["pivot"] = [sgn * 0.85, 0.5, 0]
        parts[side]["center"] = [sgn * 1.22, 0.0, 0]
    _lift_head_and_soften_jaw(parts, slim_anime=(av_name != "noob"))
    _stretch_legs_and_lift(parts, leg_x=0.49, leg_h=2.35)
    dst["parts"] = parts
    with open(p, "w", encoding="utf8") as f:
        json.dump(dst, f)


def _keep_hairs(av_name, donor_av=None, acc_index=0, new_name=None, tint_hex="#18181b",
                lift_y=0.0, mirror_x=False, scale_xyz=(1.0, 1.0, 1.0), custom_bow_hex=None, recolor_white=False):
    av_dir = os.path.join(AV_DIR, av_name)
    p = os.path.join(av_dir, "avatar.json")
    data = json.load(open(p, encoding="utf8"))
    kept = []
    for a in data["accessories"]:
        nm = a.get("name", "").lower()
        is_head_item = (a.get("part") == "Head") and all(k not in nm for k in ("sunglass", "lilybangs", "headphones", "hairclip", "ribbontail", "layeredbangs"))
        if donor_av is None and is_head_item:
            if "bow" in nm and custom_bow_hex:
                a["tint"] = _rgb(custom_bow_hex)
            elif tint_hex and "glasses" not in nm and "bow" not in nm:
                a["tint"] = _rgb(tint_hex)
            kept.append(a)
        elif donor_av is not None and ("round glasses" in nm):
            kept.append(a)

    if donor_av is not None:
        d_dir = os.path.join(DONOR_DIR, donor_av)
        d_data = json.load(open(os.path.join(d_dir, "avatar.json"), encoding="utf8"))
        acc = copy.deepcopy(d_data["accessories"][acc_index])
        sx, sy, sz = scale_xyz
        verts = []
        for vx, vy, vz in acc["verts"]:
            nx = (-vx if mirror_x else vx) * sx
            ny = vy * sy + lift_y
            nz = vz * sz
            verts.append([round(nx, 5), round(ny, 5), round(nz, 5)])
        acc["verts"] = verts
        if mirror_x:
            acc["faces"] = [[f[0], f[2], f[1]] for f in acc["faces"]]
            acc["normals"] = [[-nx, ny, nz] for nx, ny, nz in acc["normals"]]
        if new_name:
            acc["name"] = new_name
        if tint_hex:
            acc["tint"] = _rgb(tint_hex)
        if acc.get("texture"):
            src_tx = os.path.join(d_dir, acc["texture"])
            if os.path.exists(src_tx):
                dst_tx = os.path.join(av_dir, "acc_hair_ref.png")
                if recolor_white:
                    _normalize_hair_tex_white(src_tx, dst_tx)
                else:
                    shutil.copy2(src_tx, dst_tx)
                acc["texture"] = "acc_hair_ref.png"
        kept.insert(0, acc)
    data["accessories"] = kept
    with open(p, "w", encoding="utf8") as f:
        json.dump(data, f)


def _save_accs(av_name, new_accs, skin_hex="#F5D0BC", crop_midriff=False,
               base_shirt_hex="#0e0f14", base_pants_hex="#0b0c10"):
    av_dir = os.path.join(AV_DIR, av_name)
    p = os.path.join(av_dir, "avatar.json")
    data = json.load(open(p, encoding="utf8"))
    data["parts"]["Head"]["color"] = _rgb(skin_hex)
    _paint_body(av_dir, skin_hex, base_shirt_hex=base_shirt_hex,
                base_pants_hex=base_pants_hex, crop_midriff=crop_midriff)
    # Assign solid pant texture to base Left/Right Leg cores so skin NEVER peeks out of knee/thigh seams!
    Image.new("RGB", (64, 64), _rgb_t(base_pants_hex)).save(os.path.join(av_dir, "limb_pant.png"))
    for leg_p in ("Left Leg", "Right Leg"):
        if leg_p in data["parts"]:
            data["parts"][leg_p]["texture"] = "limb_pant.png"
    head_items = [a for a in data["accessories"] if a.get("part") == "Head"]
    data["accessories"] = head_items + new_accs
    with open(p, "w", encoding="utf8") as f:
        json.dump(data, f)


def main():
    for fem in ("mia", "mom", "grandma", "lily", "zoe"):
        _sculpt_tall_female(fem)
    for male in ("shxeesh", "max", "leo", "dad", "noob"):
        _sculpt_tall_male(male)

    SKIN = "#F5D0BC"  # Warm porcelain matching `cast .png` contrast

    # 1. SHXEESH (horizontal wider hair framing 1.16x0.94 horizontal head cleanly)
    tex = _make_textures("shxeesh", os.path.join(AV_DIR, "shxeesh"))
    _keep_hairs("shxeesh", donor_av="remy", acc_index=0, new_name="ShxeeshSpikyHair",
                tint_hex="#18181f", lift_y=0.02, scale_xyz=(1.12, 0.96, 1.10))
    shx_accs = (
        _baggy_jacket_and_sleeves(930100, "Shx", "#0e0f14", jkt_tex=tex["jkt"], slv_tex=tex["slv"],
                                  tee_tex=tex["tee"], open_front=True, tiered_puffs=True) +
        _hardware_belt_chains_and_neck(930130, "Shx", belt_hex="#7c121b") +
        _baggy_cargo_pants(930150, "Shx", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#e2e8f0", strap_hex="#7c121b")
    )
    _save_accs("shxeesh", shx_accs, skin_hex=SKIN)

    # 2. MIA (Voluminous horizontal hair framing 1.16x0.94 head + curtain bangs + clips)
    tex = _make_textures("mia", os.path.join(AV_DIR, "mia"))
    _keep_hairs("mia", donor_av="nora", acc_index=0, new_name="MiaLongHair",
                tint_hex="#1b1b21", lift_y=-0.01, scale_xyz=(1.15, 0.98, 1.12))
    mia_accs = (
        _donor_hair_layer("mia", "tess", 0, "MiaLayeredBangs", "#1b1b21", lift_y=0.04,
                          scale_xyz=(1.08, 0.90, 1.06), tex_tag="acc_hair_bang.png") +
        _hair_clips_pair(930290, "Mia") +
        _crop_top(930200, "MiaCropTop", "#101116", top_tex=tex["top"]) +
        _slouch_arm_warmers(930210, "Mia", "#101116", arm_tex=tex["top"]) +
        _hardware_belt_chains_and_neck(930230, "Mia", rx=0.72, rz=0.45, choker=True, female=True) +
        _baggy_cargo_pants(930250, "Mia", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#e2e8f0",
                           leg_rx=0.37, leg_rz=0.39, female=True)
    )
    _save_accs("mia", mia_accs, skin_hex=SKIN, crop_midriff=True)

    # 3. MAX
    tex = _make_textures("max", os.path.join(AV_DIR, "max"))
    _keep_hairs("max", donor_av="remy", acc_index=0, new_name="MaxWolfHair",
                tint_hex="#1a1a22", lift_y=0.02, mirror_x=True, scale_xyz=(1.12, 0.96, 1.10))
    max_accs = (
        _headphones(930390, "Max", mode="neck", color_hex="#14151c") +
        _baggy_jacket_and_sleeves(930300, "Max", "#101116", slv_tex=tex["slv"], tee_tex=tex["tee"],
                                  sleeveless=True, open_front=False) +
        _hardware_belt_chains_and_neck(930330, "Max") +
        _baggy_cargo_pants(930350, "Max", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#e2e8f0")
    )
    _save_accs("max", max_accs, skin_hex=SKIN)

    # 4. ZOE (Horizontal anime pastel bangs covering forehead + pigtails + bows + ribbon tails)
    tex = _make_textures("zoe", os.path.join(AV_DIR, "zoe"))
    _keep_hairs("zoe", donor_av=None, tint_hex="#fbc6db", custom_bow_hex="#0e0f14")
    zoe_accs = (
        _donor_hair_layer("zoe", "tess", 0, "ZoeLayeredBangs", "#ff9ec4", lift_y=0.04,
                          scale_xyz=(1.08, 0.88, 1.06), mirror_x=True, tex_tag="acc_hair_bang.png",
                          clamp_min_y=-0.42, recolor_white=True) +
        _zoe_ribbon_tails(930495) +
        _crop_top(930400, "ZoeCropTop", "#101116", top_tex=tex["top"]) +
        _slouch_arm_warmers(930410, "Zoe", "#101116", arm_tex=tex["arm"]) +
        _hardware_belt_chains_and_neck(930430, "Zoe", rx=0.72, rz=0.45, choker=True, choker_hex="#ec4899", female=True) +
        _zoe_skirt_and_boots(930450)
    )
    _save_accs("zoe", zoe_accs, skin_hex=SKIN, base_pants_hex=SKIN, crop_midriff=True)

    # 5. LILY (Horizontal anime bangs & long black locks + headphones)
    tex = _make_textures("lily", os.path.join(AV_DIR, "lily"))
    _keep_hairs("lily", donor_av="nora", acc_index=0, new_name="LilyLongHair",
                tint_hex="#20181d", lift_y=-0.01, scale_xyz=(1.13, 0.98, 1.10))
    lil_accs = (
        _donor_hair_layer("lily", "tess", 0, "LilyLayeredBangs", "#20181d", lift_y=0.03,
                          scale_xyz=(1.08, 0.90, 1.06), tex_tag="acc_hair_bang.png") +
        _headphones(930590, "Lily", mode="head", color_hex="#14151c") +
        _crop_top(930500, "LilyCropTop", "#172d50", top_tex=tex["top"]) +
        _slouch_arm_warmers(930510, "Lily", "#172d50", arm_tex=tex["top"]) +
        _hardware_belt_chains_and_neck(930530, "Lily", rx=0.72, rz=0.45, choker=True, female=True) +
        _baggy_cargo_pants(930550, "Lily", pant_tex=tex["pant"], pant_hex="#132342", sneaker_main="#162138",
                           sole_hex="#e2e8f0", leg_rx=0.37, leg_rz=0.39, female=True)
    )
    _save_accs("lily", lil_accs, skin_hex=SKIN, crop_midriff=True, base_pants_hex="#132342")

    # 6. LEO (Bangs lowered cleanly onto brow line over wider horizontal head!)
    tex = _make_textures("leo", os.path.join(AV_DIR, "leo"))
    _keep_hairs("leo", donor_av="jax", acc_index=0, new_name="LeoBlondeHair",
                tint_hex="#f6d89e", lift_y=-0.07, scale_xyz=(1.18, 0.96, 1.14))
    leo_accs = (
        _baggy_jacket_and_sleeves(930600, "Leo", "#18325c", jkt_tex=tex["jkt"], slv_tex=tex["slv"], open_front=True) +
        _hardware_belt_chains_and_neck(930630, "Leo") +
        _baggy_cargo_pants(930650, "Leo", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#e2e8f0")
    )
    _save_accs("leo", leo_accs, skin_hex=SKIN)

    # 7. GRANDMA (Re-read unmodified donor buns + glasses cleanly scaled horizontal!)
    tex = _make_textures("grandma", os.path.join(AV_DIR, "grandma"))
    _keep_hairs("grandma", donor_av=None, tint_hex="#eeeaff", scale_xyz=(1.04, 0.94, 1.02))
    gma_accs = (
        _crop_top(930700, "GmaCropTop", "#4a1873", top_tex=tex["top"]) +
        _slouch_arm_warmers(930710, "Gma", "#4a1873", arm_tex=tex["top"]) +
        _hardware_belt_chains_and_neck(930730, "Gma", rx=0.72, rz=0.45, choker=True, female=True) +
        _baggy_cargo_pants(930750, "Gma", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#e2e8f0",
                           leg_rx=0.37, leg_rz=0.39, female=True)
    )
    _save_accs("grandma", gma_accs, skin_hex=SKIN, crop_midriff=True)

    # 8. DAD
    tex = _make_textures("dad", os.path.join(AV_DIR, "dad"))
    _keep_hairs("dad", donor_av="ben", acc_index=0, new_name="DadWavyHair",
                tint_hex="#261d1b", lift_y=-0.05, scale_xyz=(1.15, 0.96, 1.12))
    dad_accs = (
        _donor_hair_layer("dad", "tess", 0, "DadLayeredBangs", "#261d1b", lift_y=0.04,
                          scale_xyz=(1.06, 0.84, 1.05), mirror_x=True, tex_tag="acc_hair_bang.png", clamp_min_y=-0.28) +
        _baggy_jacket_and_sleeves(930800, "Dad", "#15161c", jkt_tex=tex["jkt"], slv_tex=tex["slv"], open_front=True) +
        _hardware_belt_chains_and_neck(930830, "Dad") +
        _baggy_cargo_pants(930850, "Dad", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#e2e8f0")
    )
    _save_accs("dad", dad_accs, skin_hex=SKIN)

    # 9. MOM (Curly updo + chestnut layered curtain bangs covering tall forehead cleanly!)
    tex = _make_textures("mom", os.path.join(AV_DIR, "mom"))
    _keep_hairs("mom", donor_av="rosa", acc_index=0, new_name="MomCurlyUpdoHair",
                tint_hex="#86563c", lift_y=0.01, scale_xyz=(1.14, 0.98, 1.10), recolor_white=True)
    mom_accs = (
        _donor_hair_layer("mom", "tess", 0, "MomLayeredBangs", "#86563c", lift_y=0.04,
                          scale_xyz=(1.06, 0.84, 1.05), tex_tag="acc_hair_bang.png",
                          clamp_min_y=-0.28, recolor_white=True) +
        _crop_top(930900, "MomCropTop", "#3a4925", top_tex=tex["top"]) +
        _slouch_arm_warmers(930910, "Mom", "#3a4925", arm_tex=tex["top"]) +
        _hardware_belt_chains_and_neck(930930, "Mom", rx=0.72, rz=0.45, choker=True, female=True) +
        _baggy_cargo_pants(930950, "Mom", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#e2e8f0",
                           leg_rx=0.37, leg_rz=0.39, female=True)
    )
    _save_accs("mom", mom_accs, skin_hex=SKIN, crop_midriff=True)

    # 10. NOOB
    tex = _make_textures("noob", os.path.join(AV_DIR, "noob"))
    _keep_hairs("noob", donor_av=None)
    noob_accs = (
        _baggy_jacket_and_sleeves(931000, "Noob", "#0e0f14", jkt_tex=tex["hood"], slv_tex=tex["slv"],
                                  skin_hex="#F6C927", open_front=False, hoodie_strings=True) +
        _hardware_belt_chains_and_neck(931030, "Noob", belt_hex="#7c121b") +
        _baggy_cargo_pants(931050, "Noob", pant_tex=tex["pant"], sneaker_main="#14151b", sole_hex="#14151b", strap_hex="#7c121b")
    )
    _save_accs("noob", noob_accs, skin_hex="#F6C927", base_shirt_hex="#0e0f14", base_pants_hex="#0d0e13")

    print("REBUILT_ALL_10_CAST_AAA_NORMAL_MAPS_AND_TALL_PROPORTIONS")


if __name__ == "__main__":
    main()
