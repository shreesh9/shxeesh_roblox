"""Generate 1:1 anime/Roblox faces using the exact 4 open-corner reference eye styles:

- Extracts & caches the 4 exact hand-drawn anime eye pairs (`assets/eye_pack_4styles.png`):
    0: sharp_wing   (fierce winged / baddie / intense)
    1: bright_spike (big wide sparkly spiked)
    2: soft_cute    (big doe open round)
    3: cool_flat    (cool parallel flat-top stoic)
- Preserves ALL original open sclera corners, ink brushwork, creases, V-notch pupils, and highlights
  over transparent skin alpha while color-grading ONLY the iris to each character's unique eye color:
    shxeesh=Crimson Red, mia=Ruby Red, max=Hot Pink, zoe=Pink, lily=Ice Blue,
    leo=Emerald Green, grandma=Lavender, dad=Amber, mom=Chestnut (+beauty mark), noob=Onyx R6.
- Ultra-soft Gaussian airbrushed cheek & lip blush + full 70-expression library + per-character sets.

Usage:
    python tools/woolly_faces.py
"""
import argparse
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter, uniform_filter1d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 2          # 2x supersampling (1024x1024 -> 512x512 crisp)
W = 512 * S
REF_EYE_SHEET = os.path.join(ROOT, "assets", "eye_pack_4styles.png")

_EYE_ROW_BOXES = [
    ("sharp_wing",   24, 188),
    ("bright_spike", 188, 360),
    ("soft_cute",    360, 560),
    ("cool_flat",    560, 718),
]
_EXTRACTED_CACHE = {}


def _c(x, y):
    return (int(round(x * S)), int(round(y * S)))


def _bezier(p0, p1, p2, n=28):
    ts = np.linspace(0.0, 1.0, n)
    return [((1 - t)**2 * p0[0] + 2 * (1 - t) * t * p1[0] + t**2 * p2[0],
             (1 - t)**2 * p0[1] + 2 * (1 - t) * t * p1[1] + t**2 * p2[1]) for t in ts]


def _cbezier(p0, p1, p2, p3, n=32):
    ts = np.linspace(0.0, 1.0, n)
    return [((1 - t)**3 * p0[0] + 3 * (1 - t)**2 * t * p1[0] + 3 * (1 - t) * t**2 * p2[0] + t**3 * p3[0],
             (1 - t)**3 * p0[1] + 3 * (1 - t)**2 * t * p1[1] + 3 * (1 - t) * t**2 * p2[1] + t**3 * p3[1]) for t in ts]


def _thick_curve(draw, pts, w_start, w_mid, w_end, color):
    n = len(pts)
    for i in range(n - 1):
        u = i / max(1, n - 2)
        r = ((w_start + (w_mid - w_start) * (u * 2.0)) if u < 0.5 else (w_mid + (w_end - w_mid) * ((u - 0.5) * 2.0))) * 0.5 * S
        x0, y0 = pts[i][0] * S, pts[i][1] * S
        x1, y1 = pts[i + 1][0] * S, pts[i + 1][1] * S
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1e-6
        nx, ny = -dy / ln * r, dx / ln * r
        draw.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill=color)
        draw.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=color)
    r = w_end * 0.5 * S
    xe, ye = pts[-1][0] * S, pts[-1][1] * S
    draw.ellipse([xe - r, ye - r, xe + r, ye + r], fill=color)


def _soft_airbrush(img, cx, cy, rx, ry, color=(255, 118, 128), alpha=95, blur_px=15):
    """Smooth radial feathered airbrush mist (NEVER hard-edged circles)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=blur_px * S))
    img.alpha_composite(layer)


def _extract_single_eye(rgb):
    """Extract sclera, iris map, normalized iris luminance, and ink lines cleanly with open corners."""
    nonw = np.any(rgb < 236, axis=2)
    ys, xs = np.where(nonw)
    rgb = rgb[max(0, ys.min() - 2):min(rgb.shape[0], ys.max() + 3),
              max(0, xs.min() - 2):min(rgb.shape[1], xs.max() + 3)]
    h, w, _ = rgb.shape
    rf = rgb.astype(np.float32)
    mx = rf.max(axis=2)
    mn = rf.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    lum = (0.299 * rf[..., 0] + 0.587 * rf[..., 1] + 0.114 * rf[..., 2]) / 255.0

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny, nx = yy / h, xx / w

    iris_seed = (ny > 0.20) & (ny < 0.78) & (nx > 0.18) & (nx < 0.82) & (sat > 0.11) & (mn < 232)
    iy, ix = np.where(iris_seed)
    cy, cx = float(np.median(iy)), float(np.median(ix))
    rad_x = float(np.percentile(np.abs(ix - cx), 92) * 1.15)
    rad_y = float(np.percentile(np.abs(iy - cy), 92) * 1.18)

    dark_ink = (lum < 0.45) & (sat < 0.36)
    x_l = max(0, int(round(cx - rad_x * 1.80)))
    x_r = min(w - 1, int(round(cx + rad_x * 1.80)))
    y_top_env = np.full(w, np.nan)
    y_bot_env = np.full(w, np.nan)
    for x in range(x_l, x_r + 1):
        col = np.where(dark_ink[:, x])[0]
        up = col[(col < cy - 0.04 * rad_y) & (col > cy - rad_y * 1.65)]
        dn = col[(col > cy + 0.45 * rad_y) & (col < cy + rad_y * 1.45)]
        if len(up) > 0:
            y_top_env[x] = up.max()
        if len(dn) > 0:
            y_bot_env[x] = dn.min()

    vt = np.where(~np.isnan(y_top_env))[0]
    vb = np.where(~np.isnan(y_bot_env))[0]
    y_top_f = uniform_filter1d(np.interp(np.arange(w), vt, y_top_env[vt]), size=9)
    y_bot_f = uniform_filter1d(np.interp(np.arange(w), vb, y_bot_env[vb]), size=9)

    inside_y = (yy >= y_top_f[None, :] - 1.0) & (yy <= y_bot_f[None, :] - 0.5)
    fade_l = np.clip((xx - (cx - rad_x * 1.56)) / 14.0, 0.0, 1.0)
    fade_r = np.clip(((cx + rad_x * 1.56) - xx) / 14.0, 0.0, 1.0)
    sclera_mask = gaussian_filter(np.where(inside_y, np.minimum(fade_l, fade_r), 0.0).astype(np.float32), sigma=1.1)

    dist_iris = np.sqrt(((xx - cx) / (rad_x * 1.00)) ** 2 + ((yy - cy) / (rad_y * 1.06)) ** 2)
    geom_gate = np.clip((1.03 - dist_iris) / 0.14, 0.0, 1.0) * np.where(inside_y, 1.0, 0.0)
    sat_gate = np.clip((sat - 0.028) / 0.055, 0.0, 1.0)
    iris_w = gaussian_filter(geom_gate * sat_gate, sigma=0.75)

    core_colored = (iris_w > 0.45) & (lum > 0.08) & (lum < 0.85)
    l_lo = float(np.percentile(lum[core_colored], 8)) if np.any(core_colored) else 0.15
    l_hi = float(np.percentile(lum[core_colored], 94)) if np.any(core_colored) else 0.65
    l_norm = np.clip((lum - l_lo) / max(0.18, l_hi - l_lo), 0.0, 1.0)

    # Dark iris interior pupil/notch pixels moved together with iris during side-eye glance
    iris_dark_ink = np.where((iris_w > 0.18) | (dist_iris < 0.55), np.clip((0.24 - lum) / 0.16, 0.0, 1.0), 0.0)

    below_lid = yy > (y_bot_f[None, :] + 1.5)
    outer_ink = np.where(below_lid,
                         np.clip((0.68 - lum) / 0.40, 0.0, 1.0),
                         np.clip((0.85 - lum) / 0.46, 0.0, 1.0))
    outer_ink = np.where(iris_w > 0.22, 0.0, outer_ink)
    # Remove central pupil ink from static lid ink so shifting iris cleanly shifts pupil too
    outer_ink = np.where(dist_iris < 0.52, 0.0, outer_ink)
    # Re-add top-lash ink cleanly above iris upper edge
    top_lash_zone = yy < (y_top_f[None, :] + 3.0)
    outer_ink = np.where(top_lash_zone & (lum < 0.45), np.clip((0.85 - lum) / 0.46, 0.0, 1.0), outer_ink)

    lid_gray = np.clip((0.95 - lum) / 0.36, 0.0, 1.0) * sclera_mask * (1.0 - iris_w)
    spec_mask = (iris_w > 0.12) & (lum > 0.83)

    return dict(
        h=h, w=w, lum=lum, l_norm=l_norm, sclera_mask=sclera_mask,
        iris_w=iris_w, iris_dark_ink=iris_dark_ink, outer_ink=outer_ink,
        lid_gray=lid_gray, spec_mask=spec_mask, cx=cx, cy=cy, rad_x=rad_x, rad_y=rad_y,
        inside_y=inside_y,
    )


def _get_eye_templates():
    if _EXTRACTED_CACHE:
        return _EXTRACTED_CACHE
    if not os.path.exists(REF_EYE_SHEET):
        raise FileNotFoundError(f"Missing 4-style eye reference sheet: {REF_EYE_SHEET}")
    im = np.array(Image.open(REF_EYE_SHEET).convert("RGB"))
    _, W_ref, _ = im.shape
    for idx, (rname, y0, y1) in enumerate(_EYE_ROW_BOXES):
        band = im[y0:y1]
        ex_L = _extract_single_eye(band[:, :W_ref // 2])
        ex_R = _extract_single_eye(band[:, W_ref // 2:])
        _EXTRACTED_CACHE[idx] = (ex_L, ex_R)
        _EXTRACTED_CACHE[rname] = (ex_L, ex_R)
    return _EXTRACTED_CACHE


def _shift_x(arr, dx):
    if dx == 0:
        return arr
    out = np.zeros_like(arr)
    if dx > 0:
        out[:, dx:] = arr[:, :-dx]
    else:
        out[:, :dx] = arr[:, -dx:]
    return out


def _render_graded_ref_eye(ex, target_top, target_bot, look_x=0.0):
    lum = ex["lum"]
    l_norm = ex["l_norm"]
    sclera = ex["sclera_mask"]
    iris_w = ex["iris_w"]
    iris_dark = ex["iris_dark_ink"]
    outer_ink = ex["outer_ink"]
    lid_gray = ex["lid_gray"]
    spec = ex["spec_mask"]
    inside_y = ex["inside_y"]
    h, w = ex["h"], ex["w"]

    dx = int(round(look_x * ex["rad_x"] * 0.42))
    if dx != 0:
        iris_w = _shift_x(iris_w, dx) * inside_y
        l_norm = _shift_x(l_norm, dx)
        iris_dark = _shift_x(iris_dark, dx) * inside_y
        spec = _shift_x(spec.astype(np.float32), dx) > 0.5

    out_rgb = np.zeros((h, w, 3), dtype=np.float32)
    out_a = sclera.copy()
    sclera_tint = 252.0 - lid_gray * 62.0
    for c in range(3):
        out_rgb[..., c] = sclera_tint

    iris_rgb = np.zeros((h, w, 3), dtype=np.float32)
    t = l_norm ** 0.88
    hi_glow = np.clip((l_norm - 0.72) / 0.28, 0.0, 1.0)
    for c in range(3):
        base_c = target_top[c] * (1.0 - t) + target_bot[c] * t
        iris_rgb[..., c] = np.clip(
            base_c * (1.0 - hi_glow * 0.55) + (target_bot[c] * 0.55 + 255.0 * 0.45) * (hi_glow * 0.55),
            0.0, 255.0,
        )
    # Dark pupil/notch inside iris before static lid ink
    iris_rgb = iris_rgb * (1.0 - iris_dark[..., None] * 0.92) + 14.0 * (iris_dark[..., None] * 0.92)

    mix_w = np.clip(iris_w * sclera, 0.0, 1.0)
    for c in range(3):
        out_rgb[..., c] = out_rgb[..., c] * (1.0 - mix_w) + iris_rgb[..., c] * mix_w
    out_a = np.maximum(out_a, mix_w)

    # White specular catchlight inside iris stays crisp snow white!
    sp_m = spec & inside_y
    for c in range(3):
        out_rgb[..., c] = np.where(sp_m, 255.0, out_rgb[..., c])
    out_a = np.where(sp_m, np.maximum(out_a, 0.96), out_a)

    # Composite crisp lashes, crease & lower lid lines OVER iris & sclera
    dark_col = np.clip((lum - 0.04) * 135.0, 8.0, 56.0)
    ia = outer_ink
    new_a = ia + out_a * (1.0 - ia)
    for c in range(3):
        out_rgb[..., c] = np.where(
            new_a > 1e-4,
            (dark_col * ia + out_rgb[..., c] * out_a * (1.0 - ia)) / np.maximum(new_a, 1e-4),
            0.0,
        )
    out_a = new_a

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(out_rgb, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(out_a * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def _draw_eye(img, cx, cy, side, spec):
    d = ImageDraw.Draw(img)
    style = spec.get("eye", "ref")
    ew = float(spec.get("ew", 136.0))
    eh = float(spec.get("eh", 74.0))

    if style in ("closed_happy", "closed_sad", "wince_xd", "wink_closed"):
        if style in ("closed_happy", "wink_closed"):
            pts = _bezier((cx - ew * 0.44, cy + 6), (cx, cy - eh * 0.56), (cx + ew * 0.44, cy + 6))
            _thick_curve(d, pts, 3.8, 7.2, 4.0, (24, 16, 20, 255))
        elif style == "closed_sad":
            pts = _bezier((cx - ew * 0.42, cy - 4), (cx, cy + eh * 0.42), (cx + ew * 0.42, cy - 4))
            _thick_curve(d, pts, 3.4, 5.8, 3.4, (24, 16, 20, 255))
        else:
            in_x, out_x = cx - side * ew * 0.36, cx + side * ew * 0.42
            _thick_curve(d, [(out_x, cy - 20), (in_x, cy)], 4.4, 6.2, 4.4, (24, 16, 20, 255))
            _thick_curve(d, [(in_x, cy), (out_x, cy + 20)], 4.4, 6.2, 4.4, (24, 16, 20, 255))
        return
    if style == "dot_eye":
        rx, ry = 13.0 * S, 19.0 * S
        d.ellipse([cx * S - rx, cy * S - ry, cx * S + rx, cy * S + ry], fill=(18, 16, 22, 255))
        return
    if style == "swirl":
        pts = [(cx + math.cos(a) * 3.4 * a, cy + math.sin(a) * 3.1 * a) for a in np.linspace(0.3, 4.3 * math.pi, 72)]
        _thick_curve(d, pts, 3.8, 4.4, 3.0, (24, 16, 20, 255))
        return

    # Use EXACT extracted open-corner hand-drawn anime eye template (ZERO oval pinch!)
    tmpls = _get_eye_templates()
    row_key = spec.get("ref_row", 0)
    pair = tmpls[row_key]
    ex = pair[0] if side < 0 else pair[1]

    top_col = spec.get("iris_top", (142, 14, 18))
    bot_col = spec.get("iris_bot", (255, 48, 52))
    look_x = float(spec.get("look_x", 0.0))
    eye_rgba = _render_graded_ref_eye(ex, top_col, bot_col, look_x=look_x)

    # Scale by IRIS diameter so ALL 4 styles render BIG & uniform in eye scale (no tiny eyes!)
    eye_scale = float(spec.get("eye_scale", 1.0))
    target_iris_px = 72.0 * eye_scale * S
    px_scale = target_iris_px / max(10.0, 2.0 * ex["rad_x"])
    v_stretch = float(spec.get("v_stretch", 1.26 if row_key in (3, "cool_flat") else 1.08))

    new_w = max(8, int(round(ex["w"] * px_scale)))
    new_h = max(8, int(round(ex["h"] * px_scale * v_stretch)))
    eye_resized = eye_rgba.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # Align EXACTLY at extracted iris center `(ex["cx"], ex["cy"])` -> canvas `(cx*S, cy*S)`
    px = int(round(cx * S - ex["cx"] * px_scale))
    py = int(round(cy * S - ex["cy"] * px_scale * v_stretch))
    img.alpha_composite(eye_resized, (px, py))


def _draw_brow(img, cx, cy, side, spec):
    if spec.get("no_brow"):
        return
    d = ImageDraw.Draw(img)
    ink = (18, 16, 22, 255)
    bw = spec.get("brow_w", 62.0)
    thick = spec.get("brow_t", 4.0)
    bstyle = spec.get("brow", "mog")
    yc = cy + spec.get("brow_y", 0.0)
    if bstyle == "mog":
        pts = _bezier((cx - side * bw * 0.54, yc + 5), (cx + side * bw * 0.04, yc - 2), (cx + side * bw * 0.54, yc - 1), 20)
        _thick_curve(d, pts, thick * 1.05, thick, thick * 0.55, ink)
    elif bstyle == "angry":
        pts = _bezier((cx - side * bw * 0.56, yc + 16), (cx, yc - 2), (cx + side * bw * 0.56, yc - 16), 20)
        _thick_curve(d, pts, thick * 1.15, thick, thick * 0.60, ink)
    elif bstyle == "worried":
        pts = _bezier((cx - side * bw * 0.52, yc - 12), (cx, yc - 3), (cx + side * bw * 0.52, yc + 12), 20)
        _thick_curve(d, pts, thick * 0.85, thick * 0.80, thick * 0.50, ink)
    elif bstyle == "cocky":
        rk = 11.0 if side > 0 else -3.0
        pts = _bezier((cx - side * bw * 0.52, yc + 3), (cx, yc - 8 - rk * 0.5), (cx + side * bw * 0.54, yc - rk * 0.35), 20)
        _thick_curve(d, pts, thick, thick * 0.9, thick * 0.55, ink)
    elif bstyle == "high":
        pts = _bezier((cx - side * bw * 0.52, yc - 6), (cx, yc - 22), (cx + side * bw * 0.52, yc - 4), 20)
        _thick_curve(d, pts, thick * 0.85, thick * 0.9, thick * 0.5, ink)
    else:
        pts = _bezier((cx - side * bw * 0.50, yc + 2), (cx, yc - 7), (cx + side * bw * 0.50, yc + 2), 20)
        _thick_curve(d, pts, thick * 0.85, thick * 0.90, thick * 0.50, ink)


def _draw_mouth_ref(img, spec):
    """Exact mouth geometries traced & supersampled from the uploaded anime mouth sheet."""
    m = spec.get("mouth", "idle_flat")
    my = spec.get("mouth_y", 368.0)
    ink = (22, 18, 22, 255)
    mouth_bg = (146, 88, 92, 255)
    white = (252, 250, 250, 255)

    if spec.get("mouth_halo", True):
        _soft_airbrush(img, 256, my + 4, rx=38, ry=16, color=(248, 148, 146), alpha=72, blur_px=12)

    d = ImageDraw.Draw(img)

    if m == "idle_flat":
        _soft_airbrush(img, 256, my + 6, rx=16, ry=6, color=(238, 128, 130), alpha=48, blur_px=5)
        pts = _bezier((238, my), (256, my + 1.5), (274, my - 0.5), 16)
        _thick_curve(d, pts, 2.8, 4.0, 2.8, (26, 18, 22, 255))
    elif m == "soft_smile":
        _soft_airbrush(img, 256, my + 7, rx=16, ry=6, color=(238, 128, 130), alpha=42, blur_px=5)
        pts = _bezier((234, my - 2), (256, my + 8), (278, my - 2), 20)
        _thick_curve(d, pts, 2.6, 3.8, 2.6, (28, 20, 24, 255))
    elif m == "mog_smirk":
        pts = _bezier((216, my + 4), (260, my + 10), (298, my - 10), 22)
        _thick_curve(d, pts, 3.4, 4.8, 3.8, ink)
    elif m == "mew_pout":
        pts = _bezier((232, my + 2), (256, my - 4), (280, my + 2), 18)
        _thick_curve(d, pts, 3.6, 4.8, 3.6, ink)
    elif m == "sad_frown":
        pts = _bezier((226, my + 12), (256, my - 8), (286, my + 12), 20)
        _thick_curve(d, pts, 3.4, 4.6, 3.4, ink)
    elif m == "parted_teeth":
        top = _bezier((208, my + 2), (256, my - 18), (304, my + 2), 22)
        bot = _bezier((304, my + 2), (256, my + 18), (208, my + 2), 22)
        d.polygon([_c(x, y) for x, y in (top + bot)], fill=white)
        _thick_curve(d, top, 3.8, 4.4, 3.8, ink)
        _thick_curve(d, bot, 3.8, 4.4, 3.8, ink)
    elif m == "open_smile":
        top = _bezier((204, my - 4), (256, my - 22), (308, my - 4), 24)
        bot = _bezier((308, my - 4), (256, my + 32), (204, my - 4), 24)
        poly = [_c(x, y) for x, y in (top + bot)]
        mask = Image.new("L", img.size, 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
        ml = Image.new("RGBA", img.size, (0, 0, 0, 0)); md = ImageDraw.Draw(ml)
        md.polygon(poly, fill=mouth_bg)
        md.polygon([_c(x, y) for x, y in top] + [_c(308, my + 6), _c(204, my + 6)], fill=white)
        md.ellipse([216 * S, (my + 12) * S, 296 * S, (my + 32) * S], fill=white)
        img.alpha_composite(Image.composite(ml, Image.new("RGBA", img.size, (0, 0, 0, 0)), mask))
        d = ImageDraw.Draw(img)
        _thick_curve(d, top, 4.4, 5.2, 4.4, ink)
        _thick_curve(d, bot, 4.4, 5.2, 4.4, ink)
    elif m == "freaky_tongue":
        top = _bezier((216, my - 8), (256, my + 2), (296, my + 10), 20)
        t_left = _cbezier((220, my), (206, my + 28), (206, my + 66), (232, my + 74), 24)
        t_right = _cbezier((232, my + 74), (264, my + 66), (282, my + 32), (290, my + 10), 24)
        t_poly = [_c(x, y) for x, y in (t_left + t_right)]
        d.polygon(t_poly, fill=(198, 126, 130, 255))
        _soft_airbrush(img, 240, my + 48, rx=16, ry=18, color=(236, 170, 172), alpha=95, blur_px=6)
        _thick_curve(d, _bezier((248, my + 10), (238, my + 36), (232, my + 56), 16), 2.2, 2.8, 1.4, (132, 72, 78, 195))
        teeth = [_c(x, y) for x, y in top] + [_c(292, my + 16), _c(256, my + 10), _c(216, my + 4)]
        d.polygon(teeth, fill=white)
        _thick_curve(d, t_left + t_right, 3.8, 4.4, 3.8, ink)
        _thick_curve(d, top, 4.2, 4.8, 4.2, ink)
        _thick_curve(d, [(216, my + 4), (256, my + 10), (292, my + 16)], 2.8, 3.2, 2.8, ink)
    elif m == "small_o":
        rx, ry = 26 * S, 19 * S
        cx, cy_m = 256 * S, (my + 6) * S
        d.ellipse([cx - rx, cy_m - ry, cx + rx, cy_m + ry], fill=mouth_bg, outline=ink, width=int(4.2 * S))
        d.ellipse([cx - 18 * S, cy_m - 17 * S, cx + 18 * S, cy_m - 6 * S], fill=white)
        d.ellipse([cx - 16 * S, cy_m + 6 * S, cx + 16 * S, cy_m + 18 * S], fill=white)
    elif m == "fang_wide" or m == "shark_grin":
        hw = 54.0 if m == "shark_grin" else 48.0
        hh = 24.0 if m == "shark_grin" else 28.0
        top = _bezier((256 - hw, my - 6), (256, my + (10 if m == "shark_grin" else -16)), (256 + hw, my - 6), 22)
        bot = _bezier((256 + hw, my - 6), (256, my + hh * 1.4), (256 - hw, my - 6), 22)
        poly = [_c(x, y) for x, y in (top + bot)]
        mask = Image.new("L", img.size, 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
        ml = Image.new("RGBA", img.size, (0, 0, 0, 0)); md = ImageDraw.Draw(ml)
        md.polygon(poly, fill=white if m == "shark_grin" else mouth_bg)
        if m == "fang_wide":
            md.polygon([_c(256 - hw, my - 10), _c(256 + hw, my - 10), _c(256 + hw, my + 4),
                        _c(286, my + 12), _c(276, my), _c(256, my + 3), _c(236, my), _c(226, my + 12),
                        _c(256 - hw, my + 4)], fill=white)
            md.polygon([_c(256 - hw, my + 36), _c(256 + hw, my + 36), _c(256 + hw, my + 16),
                        _c(280, my + 8), _c(256, my + 18), _c(232, my + 8), _c(256 - hw, my + 16)], fill=white)
        else:
            _thick_curve(md, [(216, my + 10), (232, my + 18), (242, my + 10), (256, my + 16),
                              (270, my + 10), (280, my + 18), (296, my + 10)], 2.8, 3.2, 2.8, ink)
        img.alpha_composite(Image.composite(ml, Image.new("RGBA", img.size, (0, 0, 0, 0)), mask))
        d = ImageDraw.Draw(img)
        _thick_curve(d, top, 4.4, 5.4, 4.4, ink)
        _thick_curve(d, bot, 4.4, 5.4, 4.4, ink)
    elif m == "snarl_zigzag":
        top = _bezier((214, my + 6), (256, my - 14), (298, my + 6), 22)
        bot = _bezier((298, my + 6), (256, my + 10), (214, my + 6), 22)
        d.polygon([_c(x, y) for x, y in (top + bot)], fill=white)
        _thick_curve(d, top, 3.6, 4.2, 3.6, ink)
        _thick_curve(d, bot, 3.4, 3.8, 3.4, ink)
    elif m == "uwu":
        _thick_curve(d, _bezier((230, my), (243, my + 12), (256, my + 1), 16), 3.2, 4.2, 3.2, ink)
        _thick_curve(d, _bezier((256, my + 1), (269, my + 12), (282, my), 16), 3.2, 4.2, 3.2, ink)


def _draw_extras(img, spec):
    cy = spec.get("eye_y", 250.0)
    by = cy + 44.0

    if spec.get("blush", False):
        a = spec.get("blush_a", 110)
        _soft_airbrush(img, 144, by, rx=48, ry=19, color=(238, 102, 118), alpha=a, blur_px=18)
        _soft_airbrush(img, 368, by, rx=48, ry=19, color=(238, 102, 118), alpha=a, blur_px=18)
        if spec.get("hatches"):
            d = ImageDraw.Draw(img)
            for cx in (144, 368):
                for k in (-1, 0, 1):
                    hx = (cx + k * 11) * S
                    d.line([(hx - 4 * S, (by + 7) * S), (hx + 4 * S, (by - 7) * S)],
                           fill=(224, 72, 98, 145), width=max(2, int(2.0 * S)))
    elif spec.get("soft_cheek", True):
        _soft_airbrush(img, 144, by, rx=42, ry=17, color=(244, 108, 126), alpha=78, blur_px=16)
        _soft_airbrush(img, 368, by, rx=42, ry=17, color=(244, 108, 126), alpha=78, blur_px=16)

    d = ImageDraw.Draw(img)
    if spec.get("beauty_mark"):
        mx, my_b = 402 * S, (cy + 36) * S
        d.ellipse([mx - 4 * S, my_b - 4 * S, mx + 4 * S, my_b + 4 * S], fill=(102, 54, 48, 220))
    if spec.get("soft_cheek", True) and spec.get("eye", "ref") != "dot_eye":
        _soft_airbrush(img, 256, cy + 50, rx=4, ry=4, color=(192, 126, 120), alpha=32, blur_px=3)
    if spec.get("sweat"):
        sx, sy = 386, int(cy - 62)
        pts = [(sx, sy - 18), (sx + 10, sy + 4), (sx, sy + 18), (sx - 10, sy + 4)]
        d.polygon([_c(x, y) for x, y in pts], fill=(125, 210, 255, 240))
        _thick_curve(d, pts + [pts[0]], 2.2, 2.4, 2.2, (32, 85, 165, 255))
    if spec.get("tears") == "well":
        for tx in (162, 350):
            _soft_airbrush(img, tx, cy + 28, rx=22, ry=9, color=(120, 208, 255), alpha=170, blur_px=5)
    elif spec.get("tears") == "stream":
        for tx in (156, 356):
            _thick_curve(d, [(tx, cy + 22), (tx - (6 if tx < 256 else -6), cy + 92)], 11.0, 14.0, 9.0, (120, 212, 255, 215))
            _thick_curve(d, [(tx, cy + 26), (tx - (5 if tx < 256 else -5), cy + 88)], 3.0, 4.0, 2.5, (235, 250, 255, 235))


def render_face(spec):
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    cy = spec.get("eye_y", 250.0)
    sp = spec.get("eye_sep", 102.0)
    s = dict(spec)
    s.setdefault("eye_y", cy)
    s.setdefault("mouth_y", 368.0)
    s_l = dict(s)
    s_r = dict(s)
    if s.get("wink"):
        s_r["eye"] = "wink_closed"
    if s.get("side_eye"):
        s_l["look_x"] = s["side_eye"]
        s_r["look_x"] = s["side_eye"]
    _draw_eye(img, 256.0 - sp, cy, -1, s_l)
    _draw_eye(img, 256.0 + sp, cy, +1, s_r)
    _draw_brow(img, 256.0 - sp, cy - 82.0, -1, s_l)
    _draw_brow(img, 256.0 + sp, cy - 82.0, +1, s_r)
    _draw_extras(img, s)
    _draw_mouth_ref(img, s)
    return img.resize((512, 512), Image.Resampling.LANCZOS)


# Unique character iris palettes + signature eye row from `assets/eye_pack_4styles.png`:
# Row 0: sharp_wing | Row 1: bright_spike | Row 2: soft_cute | Row 3: cool_flat
CHAR_EYES = {
    "shxeesh": dict(iris_top=(142, 12, 16), iris_bot=(255, 42, 46),  ref_row=3, v_stretch=1.28, eye_scale=1.06), # Crimson Red (cool flat open)
    "mia":     dict(iris_top=(148, 12, 32), iris_bot=(255, 58, 86),  ref_row=0, v_stretch=1.10, eye_scale=1.05), # Ruby Red (sharp wing)
    "max":     dict(iris_top=(162, 22, 134),iris_bot=(255, 102, 224),ref_row=0, v_stretch=1.10, eye_scale=1.05), # Hot Pink (sharp wing)
    "zoe":     dict(iris_top=(164, 24, 138),iris_bot=(255, 106, 232),ref_row=1, v_stretch=1.04, eye_scale=1.05), # Pink (bright spike)
    "lily":    dict(iris_top=(22, 68, 178), iris_bot=(104, 198, 255),ref_row=2, v_stretch=1.04, eye_scale=1.05), # Ice Blue (soft cute)
    "leo":     dict(iris_top=(18, 128, 58), iris_bot=(98, 242, 126), ref_row=1, v_stretch=1.04, eye_scale=1.05), # Emerald Green (bright spike)
    "grandma": dict(iris_top=(104, 58, 176),iris_bot=(208, 168, 255),ref_row=2, v_stretch=1.04, eye_scale=1.02), # Lavender (soft cute)
    "dad":     dict(iris_top=(158, 62, 8),  iris_bot=(255, 178, 36), ref_row=3, v_stretch=1.26, eye_scale=1.05), # Golden Amber (cool flat)
    "mom":     dict(iris_top=(88, 40, 14),  iris_bot=(218, 134, 54), ref_row=2, v_stretch=1.04, eye_scale=1.05, beauty_mark=True), # Warm Chestnut
    "noob":    dict(iris_top=(18, 18, 24),  iris_bot=(48, 48, 60),   ref_row=3, v_stretch=1.20),
}


def _d(**kw):
    return kw


RED = CHAR_EYES["shxeesh"]
FACES = {
    # ---- Canonical Idle Set using exact open-corner reference eyes ----
    "man_idle":   _d(brow="mog", brow_w=64.0, brow_t=3.6, brow_y=2, mouth="idle_flat", **RED),
    "girl_idle":  _d(brow="soft", brow_w=62.0, brow_t=3.4, brow_y=2, mouth="idle_flat", **CHAR_EYES["mia"]),
    "woman_idle": _d(brow="soft", brow_w=62.0, brow_t=3.4, brow_y=2, mouth="soft_smile", **CHAR_EYES["mom"]),
    "noob_idle":  _d(eye="dot_eye", eye_y=250.0, eye_sep=76.0, mouth_y=346.0, brow="angry", brow_w=62.0, brow_t=9.5,
                     brow_y=-4, soft_cheek=False, mouth_halo=False, mouth="sad_frown"),

    "mog_default":    _d(brow="mog", brow_t=4.4, brow_y=5, mouth="idle_flat", **RED),
    "mog_mewing":     _d(brow="mog", brow_t=4.6, brow_y=6, mouth="mew_pout", **RED),
    "mog_side_eye":   _d(brow="cocky", brow_t=4.4, brow_y=4, side_eye=0.80, mouth="mog_smirk", **RED),
    "mog_cold_stare": _d(brow="angry", brow_t=4.8, brow_y=8, mouth="idle_flat", **RED),
    "mog_aura_smirk": _d(brow="cocky", brow_t=4.4, brow_y=4, mouth="parted_teeth", **RED),

    "hero_shxeesh": _d(brow="cocky", brow_t=4.4, brow_y=4, mouth="parted_teeth", **RED),
    "hero_mia":     _d(brow="soft", brow_t=3.6, brow_y=3, mouth="soft_smile", **CHAR_EYES["mia"]),
    "hero_max":     _d(brow="cocky", brow_t=4.4, brow_y=4, mouth="mog_smirk", **CHAR_EYES["max"]),
    "hero_zoe":     _d(brow="soft", brow_t=3.6, brow_y=3, mouth="idle_flat", **CHAR_EYES["zoe"]),

    # ---- Full 67-Expression Emotion Set mapped to the 4 reference eye styles ----
    "happy":       _d(**dict(RED, ref_row=1, v_stretch=1.05, brow="high", brow_t=4.4, blush=True, blush_a=85, mouth="open_smile")),
    "sad":         _d(**dict(CHAR_EYES["lily"], ref_row=2, brow="worried", brow_t=4.0, tears="well", mouth="sad_frown")),
    "angry":       _d(**dict(RED, ref_row=0, v_stretch=1.08, brow="angry", brow_t=5.8, brow_y=7, mouth="snarl_zigzag")),
    "confused":    _d(**dict(RED, ref_row=1, v_stretch=1.02, brow="cocky", brow_t=4.4, sweat=True, side_eye=-0.70, mouth="mew_pout")),
    "pleased":     _d(eye="closed_happy", brow="soft", brow_t=4.6, blush=True, blush_a=85, mouth="soft_smile"),
    "pain":        _d(eye="wince_xd", brow="worried", brow_t=5.4, sweat=True, mouth="snarl_zigzag"),
    "scared":      _d(**dict(RED, ref_row=1, eye_scale=1.10, v_stretch=1.08, brow="worried", brow_t=4.2, brow_y=-6, sweat=True, mouth="small_o")),
    "serious":     _d(**dict(RED, ref_row=3, brow="mog", brow_t=4.8, brow_y=6, mouth="idle_flat")),
    "silly":       _d(**dict(RED, ref_row=1, wink=True, brow="high", brow_t=4.4, blush=True, blush_a=90, mouth="freaky_tongue")),
    "flirty":      _d(**dict(CHAR_EYES["mia"], ref_row=0, wink=True, brow="cocky", brow_t=3.8, blush=True, blush_a=105, mouth="mog_smirk")),
    "nervous":     _d(**dict(RED, ref_row=2, brow="worried", brow_t=4.2, sweat=True, mouth="parted_teeth")),
    "tired":       _d(**dict(RED, ref_row=3, v_stretch=1.10, brow="worried", brow_t=4.0, brow_y=6, mouth="idle_flat")),
    "shocked":     _d(**dict(RED, ref_row=1, eye_scale=1.12, v_stretch=1.10, brow="high", brow_t=4.6, brow_y=-8, mouth="small_o")),
    "irritated":   _d(**dict(RED, ref_row=0, v_stretch=1.05, brow="angry", brow_t=5.4, brow_y=7, mouth="sad_frown")),
    "wtf":         _d(**dict(RED, ref_row=1, eye_scale=1.14, v_stretch=1.12, brow="high", brow_t=5.0, brow_y=-8, sweat=True, mouth="small_o")),
    "rage":        _d(**dict(RED, ref_row=0, eye_scale=1.08, brow="angry", brow_t=6.4, brow_y=9, mouth="fang_wide")),
    "disgusted":   _d(**dict(RED, ref_row=3, brow="angry", brow_t=5.2, brow_y=6, mouth="snarl_zigzag")),
    "confident":   _d(**dict(RED, ref_row=0, brow="cocky", brow_t=4.8, brow_y=3, mouth="mog_smirk")),
    "drunk":       _d(eye="swirl", brow="worried", brow_t=4.6, blush=True, blush_a=110, mouth="freaky_tongue"),
    "concerned":   _d(**dict(RED, ref_row=2, brow="worried", brow_t=4.2, mouth="sad_frown")),
    "curious":     _d(**dict(RED, ref_row=1, brow="cocky", brow_t=4.4, side_eye=0.65, mouth="small_o")),
    "pouty":       _d(**dict(RED, ref_row=2, brow="angry", brow_t=4.2, brow_y=5, blush=True, blush_a=90, mouth="mew_pout")),
    "sick":        _d(eye="closed_sad", brow="worried", brow_t=4.6, sweat=True, mouth="sad_frown"),
    "laughing":    _d(eye="closed_happy", brow="high", brow_t=5.0, blush=True, blush_a=95, mouth="open_smile"),
    "embarrassed": _d(**dict(CHAR_EYES["mia"], ref_row=2, side_eye=-0.75, brow="worried", brow_t=4.0, blush=True, hatches=True, blush_a=115, sweat=True, mouth="parted_teeth")),
    "incredulous": _d(**dict(RED, ref_row=3, brow="cocky", brow_t=4.8, side_eye=0.75, mouth="idle_flat")),
    "bored":       _d(**dict(RED, ref_row=3, brow="mog", brow_t=4.6, brow_y=6, side_eye=0.65, mouth="idle_flat")),
    "snooty":      _d(eye="closed_happy", brow="cocky", brow_t=4.8, mouth="mog_smirk"),
    "cold":        _d(**dict(RED, ref_row=3, brow="mog", brow_t=5.2, brow_y=7, mouth="idle_flat")),
    "calm":        _d(**dict(RED, ref_row=2, brow="soft", brow_t=4.0, mouth="soft_smile")),
    "crying":      _d(eye="closed_sad", brow="worried", brow_t=4.8, tears="stream", mouth="sad_frown"),
    "devious":     _d(**dict(RED, ref_row=0, brow="angry", brow_t=5.4, brow_y=5, mouth="shark_grin")),
    "pensive":     _d(**dict(RED, ref_row=3, side_eye=-0.65, brow="worried", brow_t=4.2, mouth="idle_flat")),
    "excited":     _d(**dict(RED, ref_row=1, eye_scale=1.08, brow="high", brow_t=4.8, blush=True, blush_a=90, mouth="open_smile")),
    "triumph":     _d(**dict(RED, ref_row=0, eye_scale=1.06, brow="cocky", brow_t=5.2, brow_y=3, mouth="fang_wide")),

    # ---- Anime/Meme Extras including Tongue-out ----
    "xd_laugh":         _d(eye="wince_xd", brow="high", brow_t=5.2, blush=True, blush_a=95, mouth="open_smile"),
    "squint_awkward":   _d(**dict(RED, ref_row=3, side_eye=0.70, brow="soft", brow_t=4.4, sweat=True, mouth="mew_pout")),
    "smug_blep":        _d(**dict(RED, ref_row=0, brow="cocky", brow_t=4.8, brow_y=4, mouth="freaky_tongue")),
    "shock_blush":      _d(**dict(CHAR_EYES["zoe"], ref_row=1, eye_scale=1.08, brow="high", brow_t=4.2, blush=True, hatches=True, blush_a=110, mouth="small_o")),
    "stare_blush":      _d(**dict(CHAR_EYES["mia"], ref_row=2, brow="soft", brow_t=3.8, blush=True, hatches=True, blush_a=105, mouth="mew_pout")),
    "puppy_beg":        _d(**dict(CHAR_EYES["zoe"], ref_row=2, eye_scale=1.08, brow="worried", brow_t=4.0, tears="well", blush=True, blush_a=90, mouth="uwu")),
    "chaotic_blep":     _d(**dict(RED, ref_row=1, eye_scale=1.06, brow="angry", brow_t=5.2, brow_y=5, mouth="freaky_tongue")),
    "dizzy":            _d(eye="swirl", brow="worried", brow_t=4.8, blush=True, blush_a=100, mouth="small_o"),
    "shy_uwu":          _d(**dict(CHAR_EYES["zoe"], ref_row=2, brow="worried", brow_t=3.8, blush=True, hatches=True, blush_a=105, mouth="uwu")),
    "unimpressed":      _d(**dict(RED, ref_row=3, brow="mog", brow_t=5.0, brow_y=6, mouth="idle_flat")),
    "cat_frown":        _d(**dict(RED, ref_row=1, brow="angry", brow_t=4.6, mouth="uwu")),
    "cocky_side":       _d(**dict(RED, ref_row=0, side_eye=0.80, brow="cocky", brow_t=5.0, brow_y=4, mouth="mog_smirk")),
    "angry_pout":       _d(**dict(RED, ref_row=2, brow="angry", brow_t=4.8, brow_y=6, blush=True, blush_a=95, mouth="mew_pout")),
    "furious_scowl":    _d(**dict(RED, ref_row=0, brow="angry", brow_t=6.2, brow_y=8, mouth="fang_wide")),
    "worried_plead":    _d(**dict(RED, ref_row=2, brow="worried", brow_t=4.2, tears="well", mouth="sad_frown")),
    "crying_sob":       _d(**dict(RED, ref_row=2, brow="worried", brow_t=4.6, tears="stream", mouth="small_o")),
    "happy_blep":       _d(eye="closed_happy", brow="high", brow_t=4.6, blush=True, blush_a=90, mouth="freaky_tongue"),
    "excited_yell":     _d(**dict(RED, ref_row=1, eye_scale=1.08, brow="high", brow_t=5.0, mouth="open_smile")),
    "confused_sweat":   _d(**dict(RED, ref_row=1, side_eye=-0.70, brow="cocky", brow_t=4.6, sweat=True, mouth="mew_pout")),
    "sad_dot":          _d(eye="dot_eye", brow="worried", brow_t=4.4, tears="well", mouth="sad_frown"),
    "freaky":           _d(**dict(RED, ref_row=0, eye_scale=1.06, brow="cocky", brow_t=5.0, brow_y=4, blush=True, blush_a=95, mouth="freaky_tongue")),
    "fang_grin":        _d(**dict(RED, ref_row=0, eye_scale=1.05, brow="cocky", brow_t=5.2, brow_y=4, mouth="fang_wide")),
}


def build(out_dir, sheet_path):
    os.makedirs(out_dir, exist_ok=True)
    _get_eye_templates()

    # 1. Generate default face PNGs + contact sheet
    items = []
    for name, spec in FACES.items():
        im = render_face(spec)
        im.save(os.path.join(out_dir, f"{name}.png"))
        items.append((name, im))

    # 2. Generate per-character eye-colored & eye-styled sets (<char>_idle.png + <char>_<expr>.png)
    av_dir = os.path.join(ROOT, "assets", "avatars_classic")
    for ch, eyecol in CHAR_EYES.items():
        is_fem = ch in ("mia", "zoe", "lily", "mom", "grandma")
        if ch == "noob":
            idle_base = FACES["noob_idle"]
        elif is_fem:
            idle_base = dict(FACES["girl_idle"], **eyecol)
        else:
            idle_base = dict(FACES["man_idle"], **eyecol)
        idle_im = render_face(idle_base)
        idle_im.save(os.path.join(out_dir, f"{ch}_idle.png"))
        c_face = os.path.join(av_dir, ch, "face.png")
        if os.path.isdir(os.path.join(av_dir, ch)):
            idle_im.save(c_face)

        for ename, spec in FACES.items():
            if spec.get("eye", "ref") != "ref":
                continue
            sp_ch = dict(spec)
            # Keep character's unique iris color while letting emotion expression choose the matching eye row
            for k in ("iris_top", "iris_bot", "beauty_mark", "eye_scale"):
                if k in eyecol:
                    sp_ch[k] = eyecol[k]
            render_face(sp_ch).save(os.path.join(out_dir, f"{ch}_{ename}.png"))

    # 3. Render crisp skin-toned contact sheet
    cols = 8
    rows = (len(items) + cols - 1) // cols
    cw, ch_cell = 220, 248
    sheet = Image.new("RGB", (cols * cw, rows * ch_cell), (247, 215, 196))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    for i, (name, im) in enumerate(items):
        x, y = (i % cols) * cw, (i // cols) * ch_cell
        d.rectangle([x, y, x + cw - 2, y + 26], fill=(24, 24, 30))
        d.text((x + 8, y + 5), name[:20], fill=(255, 255, 255), font=font)
        f_s = im.resize((196, 196), Image.Resampling.LANCZOS)
        sheet.paste(f_s, (x + 12, y + 34), f_s)
    os.makedirs(os.path.dirname(sheet_path), exist_ok=True)
    sheet.save(sheet_path, quality=92)
    print(f"GENERATED {len(items)} base + {len(CHAR_EYES)} unique-eye char face sets -> {out_dir}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "assets", "generated", "faces"))
    ap.add_argument("--sheet", default=os.path.join(ROOT, "assets", "expressions_sheet.jpg"))
    args = ap.parse_args()
    build(args.out, args.sheet)
