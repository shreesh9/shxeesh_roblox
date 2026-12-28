"""Build the 12 custom cast avatars from the user's reference cast sheet.

Reads base R6 body/head geometry and bundled hair/glasses meshes from existing
assets/avatars_classic/ files (no local Roblox install or API key needed), paints
custom 2048x1024 clothing atlases directly in 3D stud space, builds custom 3D
accessories (headphones, bags, beanie, flat-top, bow, star clips, mustache), and
writes avatars_classic/<name>.json + assets/avatars_classic/<name>/.
"""
import json
import math
import os
import shutil

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS = os.path.join(ROOT, "avatars_classic")
BUILT = os.path.join(ROOT, "assets", "avatars_classic")
ATLAS_W, ATLAS_H = 2048, 1024

# Base R6 meshes come from the existing built red avatar (already in Roblox stud space)
BASE_AVATAR = os.path.join(BUILT, "red", "avatar.json")
CLASSIC_FACE = os.path.join(ROOT, "assets", "generated", "faces_classic", "neutral.png")


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def shade(c, k):
    c = np.asarray(c, dtype=np.float64)
    return c * (1.0 + k) if k < 0 else c + (1.0 - c) * k


def blend(dst, mask, col):
    if mask.any():
        dst[mask] = np.asarray(col, dtype=np.float64)


# ------------------------------------------------------------------ 2D pattern helpers in 3D stud space

def star_mask(u, v, cx, cy, r_out, r_in=None, rot=0.0):
    """5-point star SDF mask centered at (cx, cy)."""
    r_in = r_in or r_out * 0.42
    dx, dy = u - cx, v - cy
    ang = np.arctan2(dy, dx) - rot
    dist = np.hypot(dx, dy)
    sec = 2 * math.pi / 5.0
    a = np.abs(((ang % sec) + sec) % sec - sec / 2.0) / (sec / 2.0)
    rad = r_out * (1.0 - a) + r_in * a
    return dist <= rad


def flame_mask(u, v, y_base=-1.0, height=0.85, freq=5.5, amp=0.22):
    """Stylized jagged flame tongues rising from y_base."""
    t = np.sin(u * freq) * 0.5 + 0.5
    t2 = np.sin(u * (freq * 2.1) + 1.3) * 0.5 + 0.5
    top = y_base + height * (0.45 + 0.35 * t + 0.20 * t2)
    return (v >= y_base) & (v <= top)


def flower_mask(u, v, centers, r=0.09):
    """Simple 5-petal daisy mask at list of (cx, cy)."""
    pet = np.zeros(u.shape, dtype=bool)
    ctr = np.zeros(u.shape, dtype=bool)
    for cx, cy in centers:
        ctr |= np.hypot(u - cx, v - cy) < r * 0.38
        for k in range(5):
            ang = k * 2 * math.pi / 5.0
            px, py = cx + math.cos(ang) * r * 0.62, cy + math.sin(ang) * r * 0.62
            pet |= np.hypot(u - px, v - py) < r * 0.42
    return pet & ~ctr, ctr


# ------------------------------------------------------------------ outfit painter

def paint_part(part, x, y, z, nx, ny, nz, S):
    """Evaluate RGB color for every texel of Torso / Left Arm / Right Arm / Left Leg / Right Leg."""
    n = x.shape[0]
    skin = rgb(S.get("skin", "#F5CDB0"))
    out = np.tile(skin, (n, 1))
    front = nz < -0.5
    back = nz > 0.5
    outer = (nx < -0.5) if "Left" in part else (nx > 0.5)

    top = S["top"]
    bot = S["bottom"]

    if part in ("Torso", "Left Arm", "Right Arm"):
        kind = top["kind"]
        base = rgb(top["color"])
        sec = rgb(top.get("secondary", "#ffffff"))
        acc = rgb(top.get("accent", "#ffffff"))
        inner = rgb(top.get("inner", "#15161a"))
        out[:] = base

        if part == "Torso":
            scoop = 0.80 - 0.16 * (1.0 - np.clip(np.abs(x) / 0.5, 0, 1) ** 2)
            neck = front & (np.abs(x) < 0.48) & (y > scoop)
            rim = front & (np.abs(x) < 0.56) & (y > scoop - 0.07) & ~neck

            if kind == "hoodie_flames":
                # Black hoodie + red hood collar + subtle red pocket/strings + flames at hem
                blend(out, rim, acc)
                blend(out, neck, skin)
                blend(out, front & flame_mask(x, y, -1.0, 0.42, 5.2, 0.2), acc)
                blend(out, back & flame_mask(x, y, -1.0, 0.36, 5.2, 0.2), acc)
                for sx in (-0.16, 0.16):
                    blend(out, front & (np.abs(x - sx) < 0.025) & (y < scoop - 0.07) & (y > 0.18), acc)
                pocket = front & (np.abs(x) < 0.56) & (y < -0.35) & (y > -0.78)
                edge = pocket & ((np.abs(np.abs(x) - 0.56) < 0.025) | (np.abs(y + 0.35) < 0.025))
                blend(out, edge, shade(base, 0.22))

            elif kind == "hoodie_stars":
                # Cropped lavender hoodie with white drawstring & star chest/sleeves
                crop_y = top.get("crop_y", -0.68)
                blend(out, rim, acc)
                blend(out, neck, skin)
                blend(out, front & (y < crop_y), skin)
                blend(out, front & (y >= crop_y) & (y < crop_y + 0.08), shade(base, -0.20))
                for sx in (-0.14, 0.14):
                    blend(out, front & (np.abs(x - sx) < 0.025) & (y < scoop - 0.07) & (y > 0.22), acc)

            elif kind == "cardigan_crop":
                # Open cardigan over crop top (+ optional floral + necklace + midriff skin)
                crop_y = top.get("crop_y", -0.58)
                open_w = top.get("open_w", 0.46)
                open_m = front & (np.abs(x) < open_w)
                blend(out, open_m & (y >= crop_y), inner)
                blend(out, open_m & (y < crop_y), skin)
                blend(out, front & (np.abs(x) >= open_w) & (np.abs(x) < open_w + 0.06), shade(base, -0.25))
                blend(out, neck, skin)
                if top.get("floral"):
                    pet, ctr = flower_mask(x, y, [(-0.72, -0.45), (0.72, -0.55), (-0.7, 0.2)], r=0.11)
                    blend(out, front & pet, sec)
                    blend(out, front & ctr, acc)
                if top.get("necklace") == "pearls":
                    ang = np.abs(x) < 0.38
                    arc = front & ang & (np.abs(y - (0.58 + 0.45 * x * x)) < 0.035)
                    blend(out, arc, rgb("#f6f5f0"))
                elif top.get("necklace") == "silver":
                    arc = front & (np.abs(x) < 0.32) & (np.abs(y - (0.56 + 0.55 * x * x)) < 0.022)
                    blend(out, arc, rgb("#d4d8e0"))
                    pend = front & (np.hypot(x, y - 0.53) < 0.045)
                    blend(out, pend, rgb("#e8ecf2"))

            elif kind in ("bomber", "varsity", "flannel", "puffer_vest", "zip_hoodie"):
                open_w = top.get("open_w", 0.38)
                if kind == "puffer_vest":
                    # Vest body with horizontal quilt lines over black hoodie
                    for qy in (-0.55, -0.15, 0.25, 0.65):
                        blend(out, (np.abs(nz) > 0.5) & (np.abs(y - qy) < 0.025), shade(base, -0.28))
                    open_w = 0.26
                if kind == "flannel":
                    # Plaid grid on flannel
                    gx = ((np.floor((x + 2) * 3.2) % 2) == 0)
                    gy = ((np.floor((y + 2) * 3.2) % 2) == 0)
                    plaid = gx ^ gy
                    blend(out, plaid, sec)
                    blend(out, gx & gy, shade(base, -0.35))
                    open_w = 0.34
                open_m = front & (np.abs(x) < open_w) & (y < 0.78)
                blend(out, open_m, inner)
                # collar/zipper placket
                blend(out, front & (np.abs(np.abs(x) - open_w) < 0.045) & (y < 0.80), shade(base, -0.22))
                blend(out, neck, skin)
                blend(out, rim, sec if kind == "varsity" else shade(base, -0.22))
                # ribbed hem for bomber / varsity
                if kind in ("bomber", "varsity"):
                    blend(out, (y < -0.82) & (np.abs(ny) < 0.5), sec if kind == "varsity" else shade(base, -0.28))
                if kind == "varsity":
                    # snap buttons down front + letter patch on viewer-right (character-left +x)
                    if top.get("letter") == "L":
                        # Viewer-right chest is -x in Roblox coords; viewer-left-to-right is +x -> -x
                        cx, cy = -0.54, 0.24
                        L_vert = front & (np.abs(x - (cx + 0.09)) < 0.05) & (y > cy - 0.18) & (y < cy + 0.18)
                        L_horz = front & (x <= cx + 0.13) & (x > cx - 0.13) & (np.abs(y - (cy - 0.14)) < 0.05)
                        blend(out, L_vert | L_horz, acc)
                    for by in (-0.65, -0.35, -0.05, 0.25, 0.55):
                        blend(out, front & (np.hypot(x - (open_w + 0.02), y - by) < 0.03), sec)
                if top.get("necklace") == "silver":
                    arc = front & (np.abs(x) < 0.30) & (np.abs(y - (0.56 + 0.6 * x * x)) < 0.022)
                    blend(out, arc, rgb("#d4d8e0"))
                    blend(out, front & (np.hypot(x, y - 0.52) < 0.045), rgb("#e8ecf2"))

            elif kind == "off_shoulder":
                # Off-shoulder sweater exposing upper chest/collarbone
                blend(out, front & (y > 0.45), skin)
                blend(out, back & (y > 0.55), skin)
                # ribbed fold at top of sweater
                blend(out, front & (y <= 0.45) & (y > 0.34), shade(base, -0.18))
                blend(out, front & (np.abs(np.sin(x * 16.0)) > 0.7) & (y <= 0.34), shade(base, -0.08))
                if top.get("necklace") == "silver":
                    arc = front & (np.abs(x) < 0.32) & (np.abs(y - (0.62 + 0.5 * x * x)) < 0.02)
                    blend(out, arc, rgb("#d8dce4"))

            elif kind == "tracksuit":
                # Yellow tracksuit with black collar & center zip line
                blend(out, front & (np.abs(x) < 0.03), acc)
                blend(out, rim, acc)
                blend(out, neck, skin)
                blend(out, (y < -0.84) & (np.abs(ny) < 0.5), acc)

            # Bottom waist/belt details on Torso bottom
            if bot.get("belt") and not top.get("crop_y"):
                pass

        else:
            # Arms
            sleeve_col = rgb(top.get("sleeve_color", top["color"]))
            out[:] = sleeve_col
            if kind == "off_shoulder":
                blend(out, y > 0.55, skin)
                blend(out, (y <= 0.55) & (y > 0.44), shade(sleeve_col, -0.16))
            elif kind == "puffer_vest":
                # Sleeves are the inner black hoodie!
                out[:] = inner
            elif kind == "flannel":
                gx = ((np.floor((x + 2) * 3.2) % 2) == 0)
                gy = ((np.floor((y + 2) * 3.2) % 2) == 0)
                blend(out, gx ^ gy, sec)
                blend(out, gx & gy, shade(sleeve_col, -0.35))
            elif kind == "hoodie_flames":
                blend(out, flame_mask(x + z, y, -0.62, 0.78, 5.5, 0.2), acc)
            elif kind == "varsity":
                # Pink varsity has colored upper sleeve with white star; blue varsity has white sleeve + striped cuff
                if top.get("stars"):
                    blend(out, y > -0.05, rgb(top["color"]))
                    sm = star_mask(z, y, 0.0, 0.30, 0.24) & (outer | front)
                    blend(out, sm, rgb("#ffffff"))
                blend(out, (y <= -0.45) & (y > -0.62), rgb(top["color"]))
                blend(out, (y <= -0.51) & (y > -0.56), sleeve_col)
            elif kind == "cardigan_crop" and top.get("floral"):
                pet, ctr = flower_mask(z, y, [(0.0, -0.32), (0.0, 0.25)], r=0.11)
                blend(out, outer & pet, sec)
                blend(out, outer & ctr, acc)
            elif kind == "tracksuit":
                # Double black stripes visible along outer & front-outer edge of arm
                st1 = (outer | (front & (np.abs(x) > 0.30))) & (np.abs(z - 0.10) < 0.05)
                st2 = (outer | (front & (np.abs(x) > 0.30))) & (np.abs(z + 0.10) < 0.05)
                blend(out, st1 | st2, acc)

            if top.get("stars") and kind != "varsity":
                # Lavender hoodie stars on sleeves
                sm = star_mask(z, y, 0.0, 0.05, 0.26) & outer
                blend(out, sm, rgb("#ffffff"))

            # Cuffs & hands
            cut = -0.62
            if kind not in ("varsity",):
                blend(out, (y <= cut + 0.09) & (y > cut), shade(sleeve_col if kind != "puffer_vest" else inner, -0.22))
            blend(out, y <= cut, skin)
            blend(out, ny < -0.5, skin)
            blend(out, ny > 0.5, sleeve_col if kind not in ("puffer_vest", "off_shoulder") else (inner if kind == "puffer_vest" else skin))

    else:
        # Legs
        kind = bot["kind"]
        base = rgb(bot["color"])
        shoe = rgb(bot.get("shoes", "#f0f0f0"))
        sole = rgb(bot.get("sole", "#ffffff"))
        sec = rgb(bot.get("secondary", "#ffffff"))
        out[:] = base

        if kind in ("cargo", "jeans", "cargo_flames", "cargo_stars"):
            # Waistband + belt + cargo pockets + subtle seam
            blend(out, (np.abs(x) > 0.42) & (np.abs(nz) > 0.5), shade(base, -0.14))
            if bot.get("belt"):
                blend(out, (y > 0.80) & (np.abs(ny) < 0.5), rgb("#18181c"))
                if "Left" in part:
                    blend(out, front & (y > 0.80) & (x < -0.28), rgb("#d8b44c"))
            # Cargo side pockets
            if "cargo" in kind:
                pk = outer & (y > -0.28) & (y < 0.25) & (np.abs(z) < 0.34)
                blend(out, pk, shade(base, -0.12))
                pk_line = outer & (np.abs(y - 0.14) < 0.025) & (np.abs(z) < 0.34)
                blend(out, pk_line, shade(base, -0.28))
            if bot.get("chain") and "Right" in part:
                # Silver hip chain drooping on viewer-left/right hip
                ch_y = 0.48 - 0.25 * (1.0 - (z * 2.0) ** 2)
                blend(out, (front | outer) & (np.abs(y - ch_y) < 0.028) & (y > 0.2), rgb("#d8dce4"))
            if bot.get("strap") and "Right" in part:
                blend(out, front & (np.abs(x + 0.2) < 0.045) & (y > 0.28) & (y < 0.82), rgb(bot["strap"]))
            if kind == "cargo_flames":
                blend(out, (front | outer) & flame_mask(x + z, y, -0.74, 0.72, 5.2, 0.2), rgb(bot.get("flame_color", "#ef2323")))
            if kind == "cargo_stars":
                sm = (front | outer) & (star_mask(x, y, 0.05, 0.1, 0.16) | star_mask(x, y, -0.12, -0.45, 0.14))
                blend(out, sm, rgb("#ffffff"))

        elif kind == "skirt_warmers":
            # Pleated or denim skirt at top (y >= 0.24), bare thigh, fluffy leg warmers (-0.72..0.05), shoes
            skirt_col = base
            blend(out, (y < 0.24) & (y >= 0.05), skin)
            if bot.get("pleated"):
                pl = ((np.floor((x + z) * 5.5) % 2) == 0) & (y >= 0.24)
                blend(out, pl, shade(skirt_col, -0.25))
            if bot.get("belt"):
                blend(out, (y > 0.82) & (np.abs(ny) < 0.5), rgb("#18181c"))
            # Leg warmers
            warm_col = rgb(bot.get("warmer_color", "#f7c7dc"))
            warm_m = (y < 0.05) & (y >= -0.74)
            blend(out, warm_m, warm_col)
            if bot.get("warmer_stripe"):
                blend(out, (y < 0.05) & (y >= -0.12), rgb(bot["warmer_stripe"]))
                blend(out, (y < -0.52) & (y >= -0.74), rgb(bot["warmer_stripe"]))
            if bot.get("warmer_stars"):
                blend(out, warm_m & (front | outer) & star_mask(x, y, 0.0, -0.36, 0.18), rgb("#ffffff"))

        elif kind == "tracksuit":
            edge = outer | (front & (np.abs(x) > 0.32))
            st1 = edge & (np.abs(z - 0.10) < 0.05)
            st2 = edge & (np.abs(z + 0.10) < 0.05)
            blend(out, st1 | st2, rgb(bot.get("stripe", "#141518")))

        # Hem + sneakers
        if kind != "skirt_warmers":
            blend(out, (y < -0.68) & (y >= -0.74), shade(base, -0.25))
        blend(out, y < -0.74, shoe)
        blend(out, (y < -0.74) & (y > -0.88) & front & (np.abs(x) < 0.20), sec)
        blend(out, y < -0.92, sole)
        blend(out, ny < -0.5, shade(sole, -0.45))
        blend(out, ny > 0.5, base)

    return out


def render_atlas(base_parts, spec, scale=2):
    W, H = 1024 * scale, 512 * scale
    img = np.zeros((H, W, 3), dtype=np.float64)
    filled = np.zeros((H, W), dtype=bool)
    rnd = np.random.RandomState(19)
    for pname in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        p = base_parts[pname]
        V = np.array(p["verts"], dtype=np.float64)
        N = np.array(p["normals"], dtype=np.float64)
        T = np.array(p["uvs"], dtype=np.float64)
        P = T * np.array([W, H])
        for f in p["faces"]:
            (x0, y0), (x1, y1), (x2, y2) = P[f[0]], P[f[1]], P[f[2]]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-9:
                continue
            xa, xb = max(int(np.floor(min(x0, x1, x2))) - 1, 0), min(int(np.ceil(max(x0, x1, x2))) + 1, W)
            ya, yb = max(int(np.floor(min(y0, y1, y2))) - 1, 0), min(int(np.ceil(max(y0, y1, y2))) + 1, H)
            if xa >= xb or ya >= yb:
                continue
            gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
            w1 = ((gx - x0) * (y2 - y0) - (x2 - x0) * (gy - y0)) / area
            w2 = ((x1 - x0) * (gy - y0) - (gx - x0) * (y1 - y0)) / area
            w0 = 1.0 - w1 - w2
            mask = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not mask.any():
                continue
            b0, b1, b2 = w0[mask][:, None], w1[mask][:, None], w2[mask][:, None]
            pos = b0 * V[f[0]] + b1 * V[f[1]] + b2 * V[f[2]]
            nrm = N[f[0]]
            col = paint_part(
                pname,
                pos[:, 0], pos[:, 1], pos[:, 2],
                np.full(len(pos), nrm[0]), np.full(len(pos), nrm[1]), np.full(len(pos), nrm[2]),
                spec,
            )
            k = 1.0 - 0.08 * (1.0 - (pos[:, 1] + 1.0) / 2.0) - (0.05 if abs(nrm[0]) > 0.5 else 0.0)
            col = col * k[:, None]
            yy, xx = np.nonzero(mask)
            img[yy + ya, xx + xa] = col
            filled[yy + ya, xx + xa] = True
    img += rnd.normal(0, 0.005, img.shape[:2])[:, :, None] * filled[:, :, None]
    for _ in range(8):
        if filled.all():
            break
        acc, cnt = np.zeros_like(img), np.zeros(filled.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * sh[:, :, None]
            cnt += sh
        new = (~filled) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        filled |= new
    out = np.clip(img, 0, 1) * 255 + 0.5
    return Image.fromarray(out.astype(np.uint8), "RGB").convert("RGBA")


# ------------------------------------------------------------------ procedural 3D accessory mesh builder

class MeshBuilder:
    def __init__(self):
        self.verts = []
        self.normals = []
        self.uvs = []
        self.faces = []

    def add_box(self, center, size, rot_y=0.0, rot_x=0.0, rot_z=0.0):
        cx, cy, cz = center
        sx, sy, sz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
        # 6 faces with separate vertices so shading stays crisp and blocky
        faces_spec = [
            ((0, 0, -1), [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz)]),
            ((0, 0, 1),  [(sx, -sy, sz), (-sx, -sy, sz), (-sx, sy, sz), (sx, sy, sz)]),
            ((-1, 0, 0), [(-sx, -sy, sz), (-sx, -sy, -sz), (-sx, sy, -sz), (-sx, sy, sz)]),
            ((1, 0, 0),  [(sx, -sy, -sz), (sx, -sy, sz), (sx, sy, sz), (sx, sy, -sz)]),
            ((0, 1, 0),  [(-sx, sy, -sz), (sx, sy, -sz), (sx, sy, sz), (-sx, sy, sz)]),
            ((0, -1, 0), [(-sx, -sy, sz), (sx, -sy, sz), (sx, -sy, -sz), (-sx, -sy, -sz)]),
        ]
        rx, ry, rz = math.radians(rot_x), math.radians(rot_y), math.radians(rot_z)
        cx_, sx_ = math.cos(rx), math.sin(rx)
        cy_, sy_ = math.cos(ry), math.sin(ry)
        cz_, sz_ = math.cos(rz), math.sin(rz)

        def rot(p):
            x, y, z = p
            # X then Y then Z
            y, z = y * cx_ - z * sx_, y * sx_ + z * cx_
            x, z = x * cy_ + z * sy_, -x * sy_ + z * cy_
            x, y = x * cz_ - y * sz_, x * sz_ + y * cz_
            return [round(x + cx, 5), round(y + cy, 5), round(z + cz, 5)]

        def rot_n(n):
            x, y, z = n
            y, z = y * cx_ - z * sx_, y * sx_ + z * cx_
            x, z = x * cy_ + z * sy_, -x * sy_ + z * cy_
            x, y = x * cz_ - y * sz_, x * sz_ + y * cz_
            return [round(x, 4), round(y, 4), round(z, 4)]

        for n, pts in faces_spec:
            base = len(self.verts)
            rn = rot_n(n)
            for pt, uv in zip(pts, ((0, 0), (1, 0), (1, 1), (0, 1))):
                self.verts.append(rot(pt))
                self.normals.append(rn)
                self.uvs.append(list(uv))
            self.faces.append([base, base + 1, base + 2])
            self.faces.append([base, base + 2, base + 3])

    def build(self, aid, name, part, tint_hex, tex=None):
        c = rgb(tint_hex).tolist()
        return dict(id=aid, name=name, part=part, texture=tex, tint=[round(x, 4) for x in c],
                    verts=self.verts, normals=self.normals, uvs=self.uvs, faces=self.faces)


def make_headphones_head():
    """Shxeesh's red/black gaming headphones around the head."""
    bk = MeshBuilder()
    for i in range(9):
        ang = math.radians(-80 + i * 20)
        x = 0.98 * math.sin(ang)
        y = 0.08 + 0.95 * math.cos(ang)
        bk.add_box((x, y, 0.02), (0.16, 0.24, 0.26), rot_z=-math.degrees(ang))
    bk.add_box((-1.02, 0.02, 0.02), (0.22, 0.56, 0.54))
    bk.add_box((1.02, 0.02, 0.02), (0.22, 0.56, 0.54))
    rd = MeshBuilder()
    rd.add_box((-1.11, 0.02, 0.02), (0.08, 0.36, 0.36))
    rd.add_box((1.11, 0.02, 0.02), (0.08, 0.36, 0.36))
    rd.add_box((0.0, 1.06, 0.02), (0.60, 0.06, 0.20))
    return [
        bk.build(900101, "ShxeeshHeadphonesBase", "Head", "#16171c"),
        rd.build(900102, "ShxeeshHeadphonesRed", "Head", "#ef2323"),
    ]


def make_red_streak():
    """Bold red streak tucked into the front-center bangs of Shxeesh's black spiky hair."""
    mb = MeshBuilder()
    mb.add_box((0.04, 0.48, -0.66), (0.16, 0.44, 0.14), rot_z=12, rot_x=-10)
    mb.add_box((-0.04, 0.68, -0.52), (0.14, 0.30, 0.22), rot_z=-8, rot_x=-20)
    return [mb.build(900103, "ShxeeshRedStreak", "Head", "#e61e24")]


def make_mom_bun():
    """Messy brown top bun on top of Mom's hair with gold clip."""
    bun = MeshBuilder()
    bun.add_box((0.0, 0.80, 0.08), (0.58, 0.38, 0.54), rot_x=10)
    bun.add_box((0.06, 0.96, 0.06), (0.38, 0.18, 0.38), rot_z=-8)
    clip = MeshBuilder()
    clip.add_box((0.28, 0.78, -0.14), (0.20, 0.09, 0.10), rot_z=-25)
    return [
        bun.build(900202, "MomTopBun", "Head", "#5c4336"),
        clip.build(900201, "MomGoldClip", "Head", "#e5c158"),
    ]


def make_dad_hair():
    """Dad's short spiky black hair (clean sides, spiky top)."""
    mb = MeshBuilder()
    mb.add_box((0.0, 0.56, 0.02), (1.30, 0.34, 1.30))
    mb.add_box((0.0, 0.32, 0.40), (1.26, 0.36, 0.52))
    mb.add_box((-0.60, 0.32, 0.12), (0.12, 0.34, 0.76))
    mb.add_box((0.60, 0.32, 0.12), (0.12, 0.34, 0.76))
    for sx, h, rz in ((-0.40, 0.28, 18), (-0.15, 0.34, 6), (0.12, 0.36, -6), (0.38, 0.28, -18)):
        mb.add_box((sx, 0.74, -0.18), (0.22, h, 0.32), rot_z=rz, rot_x=-14)
        mb.add_box((sx, 0.68, 0.16), (0.22, h * 0.9, 0.32), rot_z=rz, rot_x=10)
    return [mb.build(900301, "DadSpikyHair", "Head", "#17181c")]


def make_neck_headphones():
    """Leo's white headphones resting clearly around the neck/upper chest."""
    mb = MeshBuilder()
    for i in range(7):
        ang = math.radians(100 + i * (160 / 6))
        x = 0.58 * math.sin(ang)
        z = 0.05 - 0.54 * math.cos(ang)
        mb.add_box((x, 1.00, z), (0.15, 0.12, 0.15), rot_y=math.degrees(ang))
    mb.add_box((-0.52, 0.74, -0.56), (0.22, 0.34, 0.24), rot_y=15, rot_x=18)
    mb.add_box((0.52, 0.74, -0.56), (0.22, 0.34, 0.24), rot_y=-15, rot_x=18)
    trim = MeshBuilder()
    trim.add_box((-0.52, 0.74, -0.66), (0.14, 0.22, 0.08), rot_y=15, rot_x=18)
    trim.add_box((0.52, 0.74, -0.66), (0.14, 0.22, 0.08), rot_y=-15, rot_x=18)
    return [
        mb.build(900501, "LeoNeckPhones", "Torso", "#f4f5f7"),
        trim.build(900502, "LeoNeckPhonesPad", "Torso", "#273043"),
    ]


def make_flattop():
    """Max's crisp flat-top black hair."""
    mb = MeshBuilder()
    mb.add_box((0.0, 0.58, 0.0), (1.30, 0.44, 1.30))      # blocky crown
    mb.add_box((0.0, 0.32, 0.36), (1.28, 0.42, 0.62))     # back fade
    mb.add_box((-0.60, 0.28, 0.12), (0.12, 0.42, 0.85))   # left sideburn
    mb.add_box((0.60, 0.28, 0.12), (0.12, 0.42, 0.85))    # right sideburn
    mb.add_box((0.0, 0.45, -0.60), (1.22, 0.16, 0.12))    # crisp hairline
    return [mb.build(900601, "MaxFlattop", "Head", "#17181d")]


def make_beanie_and_hair():
    """Sam's dark green cuffed beanie + black bangs underneath."""
    bn = MeshBuilder()
    bn.add_box((0.0, 0.64, 0.02), (1.36, 0.52, 1.36))     # dome
    bn.add_box((0.0, 0.88, 0.02), (1.05, 0.18, 1.05))     # top taper
    bn.add_box((0.0, 0.36, 0.0), (1.42, 0.26, 1.42))      # ribbed cuff
    hr = MeshBuilder()
    for sx in (-0.42, -0.18, 0.06, 0.30, 0.48):
        hr.add_box((sx, 0.20, -0.62), (0.20, 0.24, 0.12), rot_z=(sx * 12))
    hr.add_box((0.0, 0.12, 0.58), (1.28, 0.50, 0.18))     # back hair under beanie
    hr.add_box((-0.62, 0.12, 0.15), (0.14, 0.42, 0.82))
    hr.add_box((0.62, 0.12, 0.15), (0.14, 0.42, 0.82))
    return [
        bn.build(900701, "SamBeanie", "Head", "#1f472e"),
        hr.build(900702, "SamBangs", "Head", "#17181c"),
    ]


def make_mustache():
    """Bob's thick black handlebar mustache."""
    mb = MeshBuilder()
    mb.add_box((0.0, -0.14, -0.63), (0.48, 0.17, 0.10))
    mb.add_box((-0.29, -0.16, -0.62), (0.24, 0.17, 0.10), rot_z=22)
    mb.add_box((0.29, -0.16, -0.62), (0.24, 0.17, 0.10), rot_z=-22)
    mb.add_box((-0.40, -0.12, -0.62), (0.14, 0.14, 0.10), rot_z=-25)
    mb.add_box((0.40, -0.12, -0.62), (0.14, 0.14, 0.10), rot_z=25)
    return [mb.build(901001, "BobMustache", "Head", "#141418")]


def make_crossbody(aid, name, body_hex, strap_hex, side=-1, clasp_hex="#d8b44c"):
    """Smooth continuous crossbody strap + purse/bag on Torso (side=-1 -> viewer right/-x hip)."""
    bag = MeshBuilder()
    bag.add_box((side * 1.15, -0.82, -0.22), (0.26, 0.48, 0.50))
    strap = MeshBuilder()
    # Continuous smooth bar across front and back
    strap.add_box((0.0, 0.14, -0.53), (2.48, 0.13, 0.05), rot_z=side * -42)
    strap.add_box((0.0, 0.14, 0.53), (2.48, 0.13, 0.05), rot_z=side * -42)
    strap.add_box((-side * 0.85, 1.02, 0.0), (0.13, 0.06, 1.08))
    clasp = MeshBuilder()
    clasp.add_box((side * 1.15, -0.76, -0.48), (0.12, 0.10, 0.04))
    return [
        bag.build(aid, name, "Torso", body_hex),
        strap.build(aid + 1, name + "Strap", "Torso", strap_hex),
        clasp.build(aid + 2, name + "Clasp", "Torso", clasp_hex),
    ]


def make_tote(aid, name, body_hex):
    """Grandma's beige floral tote bag hanging cleanly at viewer-right (-x) side."""
    bag = MeshBuilder()
    bag.add_box((-1.26, -1.08, -0.24), (0.34, 0.54, 0.50))
    hnd = MeshBuilder()
    hnd.add_box((-1.26, -0.68, -0.38), (0.08, 0.34, 0.06))
    hnd.add_box((-1.26, -0.68, -0.10), (0.08, 0.34, 0.06))
    hnd.add_box((-1.26, -0.50, -0.24), (0.08, 0.06, 0.32))
    flw = MeshBuilder()
    flw.add_box((-1.26, -1.06, -0.50), (0.18, 0.18, 0.03), rot_z=45)
    return [
        bag.build(aid, name, "Torso", body_hex),
        hnd.build(aid + 1, name + "Handle", "Torso", "#7c6552"),
        flw.build(aid + 2, name + "Flower", "Torso", "#9b6bc2"),
    ]


def make_bow():
    """Lily's pastel-blue bow on the left-viewer side of her head."""
    mb = MeshBuilder()
    mb.add_box((-0.66, 0.52, -0.18), (0.14, 0.18, 0.18), rot_y=20)
    mb.add_box((-0.72, 0.56, -0.02), (0.12, 0.22, 0.26), rot_x=20, rot_y=25)
    mb.add_box((-0.72, 0.48, -0.34), (0.12, 0.22, 0.26), rot_x=-20, rot_y=25)
    return [mb.build(900901, "LilyBow", "Head", "#6aa5e8")]


def make_clips(aid, positions, color="#facc15"):
    mb = MeshBuilder()
    for px, py, pz in positions:
        mb.add_box((px, py, pz), (0.14, 0.14, 0.08))
        mb.add_box((px, py, pz), (0.14, 0.14, 0.08), rot_z=45)
    return [mb.build(aid, "StarClips", "Head", color)]


# ------------------------------------------------------------------ bundled hair extraction / recolor

def load_acc(src_char, idx=0):
    d = json.load(open(os.path.join(BUILT, src_char, "avatar.json")))
    acc = dict(d["accessories"][idx])
    return acc, os.path.join(BUILT, src_char, acc["texture"]) if acc.get("texture") else None


def copy_recolor_tex(src_path, dst_path, target_hex, keep_shading=True, lift=0.0):
    im = Image.open(src_path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float64) / 255.0
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    trg = rgb(target_hex)
    if keep_shading:
        m = max(0.15, float(lum.mean()))
        fac = np.clip(lum / m, 0.45, 1.45)
        new_rgb = np.clip(trg[None, None, :] * fac[:, :, None] + lift, 0.0, 1.0)
    else:
        new_rgb = np.broadcast_to(trg, arr[:, :, :3].shape).copy()
    out = np.dstack([new_rgb, arr[:, :, 3]])
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(dst_path)


def add_shxeesh_red_streak(acc, src_path, dst_path):
    """Paint a vivid red highlight on the front-center bangs of remy's spiky hair."""
    im = Image.open(src_path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float64) / 255.0
    H, W = arr.shape[:2]
    V, T = acc["verts"], acc["uvs"]
    # Find triangles in the front-center bangs (-0.25 < x < 0.22, y > 0.12, z < -0.5)
    mask = np.zeros((H, W), dtype=bool)
    for f in acc["faces"]:
        pts = [V[i] for i in f]
        cx = sum(p[0] for p in pts) / 3.0
        cy = sum(p[1] for p in pts) / 3.0
        cz = sum(p[2] for p in pts) / 3.0
        if -0.20 <= cx <= 0.18 and cy >= 0.10 and cz <= -0.45:
            us = [T[i][0] * W for i in f]
            vs = [T[i][1] * H for i in f]
            xa, xb = max(0, int(min(us)) - 2), min(W, int(max(us)) + 3)
            ya, yb = max(0, int(min(vs)) - 2), min(H, int(max(vs)) + 3)
            mask[ya:yb, xa:xb] = True
    arr[mask, :3] = rgb("#e61e24")
    Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(dst_path)


# ------------------------------------------------------------------ 12 cast specifications

CAST = {
    "shxeesh": dict(
        role="main kid (formerly red)",
        height=1.0,
        skin="#F5CDB0",
        top=dict(kind="hoodie_flames", color="#16171c", accent="#e61e24"),
        bottom=dict(kind="cargo_flames", color="#15161b", flame_color="#e61e24", chain=True, strap="#e61e24",
                    shoes="#d92027", secondary="#ffffff", sole="#ffffff"),
    ),
    "mom": dict(
        role="mom",
        height=1.16,
        skin="#F5CDB0",
        top=dict(kind="cardigan_crop", color="#70855c", inner="#f4f3ef", secondary="#ffffff", accent="#f5c542",
                 crop_y=-0.52, open_w=0.45, floral=True, necklace="silver"),
        bottom=dict(kind="jeans", color="#365c8d", belt=True, shoes="#f4f4f2", secondary="#dcdcdc", sole="#ffffff"),
    ),
    "dad": dict(
        role="dad",
        height=1.2,
        skin="#F5CDB0",
        top=dict(kind="bomber", color="#1c2538", inner="#141519", necklace="silver"),
        bottom=dict(kind="cargo", color="#b09673", shoes="#202228", secondary="#f4f4f2", sole="#ffffff"),
    ),
    "mia": dict(
        role="mia",
        height=1.0,
        skin="#F5CDB0",
        top=dict(kind="hoodie_stars", color="#a98ad6", accent="#ffffff", crop_y=-0.68, stars=True),
        bottom=dict(kind="cargo_stars", color="#1a1c22", chain=True, shoes="#22242a", secondary="#ffffff", sole="#ffffff"),
    ),
    "leo": dict(
        role="leo",
        height=1.0,
        skin="#F5CDB0",
        top=dict(kind="varsity", color="#1d448f", sleeve_color="#f4f5f7", secondary="#f4f5f7",
                 inner="#f4f5f7", accent="#f5c63d", letter="L"),
        bottom=dict(kind="cargo", color="#22252d", shoes="#1d2f52", secondary="#ffffff", sole="#ffffff"),
    ),
    "max": dict(
        role="max",
        height=1.05,
        skin="#F5CDB0",
        top=dict(kind="puffer_vest", color="#f26616", inner="#17181d"),
        bottom=dict(kind="cargo_flames", color="#7e8289", flame_color="#23252b", shoes="#202228",
                    secondary="#ffffff", sole="#ffffff"),
    ),
    "sam": dict(
        role="sam",
        height=1.0,
        skin="#F5CDB0",
        top=dict(kind="flannel", color="#1e492e", secondary="#131615", inner="#141519", necklace="silver"),
        bottom=dict(kind="cargo", color="#4e392a", chain=True, shoes="#1e2026", secondary="#ffffff", sole="#ffffff"),
    ),
    "zoe": dict(
        role="zoe",
        height=1.0,
        skin="#F5CDB0",
        top=dict(kind="varsity", color="#f578b0", sleeve_color="#ffffff", secondary="#ffffff",
                 inner="#16171c", stars=True, necklace="silver"),
        bottom=dict(kind="skirt_warmers", color="#1d1e24", pleated=True, belt=True,
                    warmer_color="#f7cde0", warmer_stripe="#ffffff", shoes="#202228",
                    secondary="#f578b0", sole="#ffffff"),
    ),
    "lily": dict(
        role="lily",
        height=1.0,
        skin="#F5CDB0",
        top=dict(kind="off_shoulder", color="#8ab7e4", necklace="silver"),
        bottom=dict(kind="skirt_warmers", color="#3a5d8e", belt=True, warmer_color="#678dc4",
                    warmer_stripe="#f2f4f8", warmer_stars=True, shoes="#f4f5f7",
                    secondary="#678dc4", sole="#ffffff"),
    ),
    "bob": dict(
        role="bob",
        height=1.15,
        skin="#F5CDB0",
        top=dict(kind="tracksuit", color="#f2c41a", accent="#15161a"),
        bottom=dict(kind="tracksuit", color="#f2c41a", stripe="#15161a", shoes="#f4f5f7",
                    secondary="#dcdcdc", sole="#ffffff"),
    ),
    "grandma": dict(
        role="grandma",
        height=1.1,
        skin="#F5CDB0",
        top=dict(kind="cardigan_crop", color="#58256f", inner="#16171c", secondary="#b57ce0", accent="#e3b6ff",
                 crop_y=-0.99, open_w=0.40, floral=True, necklace="pearls"),
        bottom=dict(kind="cargo", color="#202127", shoes="#18191e", secondary="#40424a", sole="#26282e"),
    ),
    "noob": dict(
        role="noob",
        height=1.0,
        skin="#F5CD30",
        top=dict(kind="zip_hoodie", color="#1c1d22", inner="#1b6be6"),
        bottom=dict(kind="cargo", color="#53633c", shoes="#202228", secondary="#ffffff", sole="#ffffff"),
    ),
}


def safe_copy(src, dst):
    if os.path.abspath(src) != os.path.abspath(dst):
        shutil.copy(src, dst)


def build_accessories(name, out_dir):
    accs = []
    if name == "shxeesh":
        acc, tex = load_acc("remy", 0)
        dst = os.path.join(out_dir, "acc_hair.png")
        copy_recolor_tex(tex, dst, "#16171c", keep_shading=False)
        acc["texture"] = "acc_hair.png"
        accs = [acc] + make_red_streak() + make_headphones_head()
    elif name == "mom":
        acc, tex = load_acc("mom", 0)
        safe_copy(tex, os.path.join(out_dir, acc["texture"]))
        accs = [acc] + make_mom_bun() + make_crossbody(900210, "MomPurse", "#f4f3ef", "#f4f3ef", side=-1)
    elif name == "dad":
        accs = make_dad_hair()
    elif name == "mia":
        # Load existing mia black space buns (built from zoe's buns mesh) or fallback
        d_mia = json.load(open(os.path.join(BUILT, "mia", "avatar.json")))
        acc = dict(d_mia["accessories"][0])
        safe_copy(os.path.join(BUILT, "mia", acc["texture"]), os.path.join(out_dir, "acc_hair.png"))
        acc["texture"] = "acc_hair.png"
        accs = [acc] + make_clips(900401, [(-0.46, 0.52, -0.52)], "#facc15") + make_crossbody(900410, "MiaBag", "#1b1c22", "#1b1c22", side=-1, clasp_hex="#ffffff")
    elif name == "leo":
        acc, tex = load_acc("jax", 0)
        safe_copy(tex, os.path.join(out_dir, acc["texture"]))
        accs = [acc] + make_neck_headphones()
    elif name == "max":
        accs = make_flattop()
    elif name == "sam":
        accs = make_beanie_and_hair()
    elif name == "zoe":
        acc, tex = load_acc("dex", 0)
        dst = os.path.join(out_dir, "acc_hair.png")
        copy_recolor_tex(tex, dst, "#ff7eb8")
        acc["texture"] = "acc_hair.png"
        accs = [acc] + make_clips(900801, [(-0.52, 0.48, -0.48), (0.52, 0.48, -0.48)], "#facc15")
    elif name == "lily":
        acc, tex = load_acc("nora", 0)
        dst = os.path.join(out_dir, "acc_hair.png")
        copy_recolor_tex(tex, dst, "#eef2f7", lift=0.05)
        acc["texture"] = "acc_hair.png"
        accs = [acc] + make_bow()
    elif name == "bob":
        accs = make_mustache()
    elif name == "grandma":
        acc_hair, tex_hair = load_acc("grandma", 0)
        safe_copy(tex_hair, os.path.join(out_dir, acc_hair["texture"]))
        acc_gl, tex_gl = load_acc("teacher", 1)
        safe_copy(tex_gl, os.path.join(out_dir, acc_gl["texture"]))
        accs = [acc_hair, acc_gl] + make_tote(901101, "GrandmaTote", "#ece3d0")
    elif name == "noob":
        accs = []
    return accs


def main():
    base = json.load(open(BASE_AVATAR, encoding="utf8"))
    base_parts = base["parts"]
    for name, spec in CAST.items():
        out_dir = os.path.join(BUILT, name)
        os.makedirs(out_dir, exist_ok=True)
        # Body atlas
        atlas = render_atlas(base_parts, spec, scale=2)
        atlas.save(os.path.join(out_dir, "body.png"))
        # Face
        shutil.copy(CLASSIC_FACE, os.path.join(out_dir, "face.png"))
        # Parts (update Head skin color)
        parts = json.loads(json.dumps(base_parts))
        parts["Head"]["color"] = rgb(spec["skin"]).tolist()
        # Accessories
        accs = build_accessories(name, out_dir)
        av = dict(name=name, rig="R6", height=spec["height"], parts=parts, accessories=accs)
        json.dump(av, open(os.path.join(out_dir, "avatar.json"), "w"))
        # Spec JSON in avatars_classic/
        sp = dict(name=name, role=spec["role"], height=spec["height"],
                  body_colors={p: spec["skin"] for p in ("head", "torso", "left_arm", "right_arm", "left_leg", "right_leg")},
                  face="assets/generated/faces_classic/neutral.png")
        json.dump(sp, open(os.path.join(SPECS, name + ".json"), "w"), indent=2)
        print("built", name, "-> height", spec["height"], "accs", len(accs))


if __name__ == "__main__":
    main()
