"""Render clean 3D studio showcases for the 10-character upgraded cast preview.

Renders only from `cast upgrade/preview_avatars/<name>/` and writes PNGs to
`cast upgrade/` without touching the active live cast.

Usage:
    .venv/Scripts/python.exe tools/render_cast_upgrade.py
"""
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.path.join(ROOT, "blender_app", "blender.exe")
PREVIEW_AVATARS = os.path.join(ROOT, "cast upgrade", "preview_avatars")
OUT_DIR = os.path.join(ROOT, "cast upgrade")
PREVIEW_FACES = os.path.join(OUT_DIR, "preview_faces")
RENDERS_TMP = os.path.join(OUT_DIR, "_tmp_renders")

EXPR_SAMPLES = [
    ("shxeesh", "wtf"),
    ("mia", "xd_laugh"),
    ("max", "devious"),
    ("zoe", "puppy_beg"),
    ("mom", "pleased"),
    ("dad", "angry"),
    ("grandma", "shocked"),
    ("leo", "triumph"),
    ("lily", "smug_blep"),
    ("noob", "crying_sob"),
]

ORDER = [
    ("shxeesh", "1. Shxeesh (Lead)"),
    ("mia", "2. Mia (Shxeesh GF)"),
    ("max", "3. Max (Bully)"),
    ("zoe", "4. Zoe (Max GF)"),
    ("mom", "5. Mom"),
    ("dad", "6. Dad"),
    ("grandma", "7. Grandma"),
    ("leo", "8. Leo (Best Friend)"),
    ("lily", "9. Lily (Sister)"),
    ("noob", "10. Noob (NPC)"),
]


def run_blender():
    import bpy
    from mathutils import Vector

    sys.path.insert(0, os.path.join(ROOT, "blender"))
    import rbx_import  # noqa: E402

    os.makedirs(RENDERS_TMP, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    R = scene.render
    R.engine = "CYCLES"
    cy = scene.cycles
    cy.samples = 48
    cy.use_denoising = True
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 6, 3, 3
    cy.transparent_max_bounces = 16

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                if any(d.type == kind for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type == kind
                    cy.device = "GPU"
                    print("BLENDER DEVICE:", kind, flush=True)
                    break
            except Exception:
                continue
    except Exception as e:
        print("CPU fallback:", e, flush=True)

    R.film_transparent = True
    R.image_settings.file_format = "PNG"
    R.image_settings.color_mode = "RGBA"
    R.image_settings.color_depth = "8"
    R.resolution_x = 900
    R.resolution_y = 1120
    R.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.76, 0.78, 0.84, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit = "AUTO"
    cam.data.sensor_width = 36.0
    cam.data.lens = 52.0
    cam.data.clip_start = 0.1
    cam.data.clip_end = 500.0
    # Slight top-front studio angle for natural R6 grounding
    cam.location = Vector((0.0, 13.6, 3.2))
    cam.rotation_mode = "QUATERNION"
    aim = (Vector((0.0, 0.0, 2.9)) - cam.location).normalized()
    cam.rotation_quaternion = aim.to_track_quat("-Z", "Y")

    def add_sun(name, energy, az_deg, elev_deg, angle_deg, color):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.angle = math.radians(angle_deg)
        ld.color = color
        ob = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(ob)
        a = math.radians(az_deg)
        e = math.radians(elev_deg)
        # Camera sits along +Y
        f = Vector((0.0, 1.0, 0.0))
        side = Vector((-1.0, 0.0, 0.0))
        h = f * math.cos(a) + side * math.sin(a)
        v = (h * math.cos(e) + Vector((0.0, 0.0, math.sin(e)))).normalized()
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = (-v).to_track_quat("-Z", "Y")

    add_sun("key", 2.8, 32, 42, 7.0, (1.0, 0.98, 0.94))
    add_sun("fill", 0.95, -52, 16, 22.0, (0.86, 0.91, 1.0))
    add_sun("rim_l", 2.6, 140, 28, 4.0, (1.0, 0.96, 0.92))
    add_sun("rim_r", 2.2, -142, 26, 4.0, (0.86, 0.92, 1.0))

    angles = [
        ("front", 0.0),
        ("three_quarter", -34.0),
        ("back", 180.0),
    ]

    for cname, _label in ORDER:
        adir = os.path.join(PREVIEW_AVATARS, cname)
        rig = rbx_import.import_avatar(adir, cname)
        r = rig["root"]
        r.rotation_mode = "XYZ"
        r.location = (0.0, 0.0, 0.0)
        for ob in rig["collection"].objects:
            if ob.type == "MESH" and ob.name.endswith("_Head"):
                for poly in ob.data.polygons:
                    poly.use_smooth = False

        for tag, yaw_deg in angles:
            r.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
            bpy.context.view_layer.update()
            out_png = os.path.join(RENDERS_TMP, f"{cname}_{tag}.png")
            R.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print("RENDERED", out_png, flush=True)

        # Render tight portrait closeup of idle face on character
        r.rotation_euler = (0.0, 0.0, 0.0)
        head_ob = rig["parts"]["Head"]
        bpy.context.view_layer.update()
        hz = head_ob.matrix_world.translation.z
        R.resolution_x, R.resolution_y = 720, 720
        cam.location = Vector((0.0, 5.2, hz + 0.15))
        cam.rotation_quaternion = (Vector((0.0, 0.0, hz + 0.02)) - cam.location).normalized().to_track_quat("-Z", "Y")
        bpy.context.view_layer.update()
        R.filepath = os.path.join(RENDERS_TMP, f"{cname}_closeup.png")
        bpy.ops.render.render(write_still=True)

        # Also swap one sample expression onto this character's head to showcase expressions in 3D
        expr_map = dict(EXPR_SAMPLES)
        ename = expr_map.get(cname)
        if ename:
            ep = os.path.join(PREVIEW_FACES, f"{ename}.png")
            if os.path.exists(ep):
                eimg = bpy.data.images.load(ep, check_existing=True)
                for slot in head_ob.material_slots:
                    for n in slot.material.node_tree.nodes:
                        if n.type == "TEX_IMAGE":
                            n.image = eimg
                R.filepath = os.path.join(RENDERS_TMP, f"{cname}_expr_{ename}.png")
                bpy.ops.render.render(write_still=True)

        # Restore full-body camera settings for next character
        R.resolution_x, R.resolution_y = 900, 1120
        cam.location = Vector((0.0, 13.6, 3.2))
        cam.rotation_quaternion = (Vector((0.0, 0.0, 2.9)) - cam.location).normalized().to_track_quat("-Z", "Y")

        # Clean collection so scene stays fast & light
        for ob in list(rig["collection"].objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(rig["collection"])


def _load_font(size):
    from PIL import ImageFont
    for candidate in (
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _load_bold_font(size):
    from PIL import ImageFont
    for candidate in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ):
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                pass
    return _load_font(size)


def _paste_with_shadow(canvas, sprite_path, box_x, box_y, box_w, box_h):
    from PIL import Image, ImageFilter
    im = Image.open(sprite_path).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        pad = 16
        crop_box = (
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(im.width, bbox[2] + pad),
            min(im.height, bbox[3] + pad),
        )
        # Keep bottom vertical baseline uniform across characters by only cropping horizontally + top gently?
        # Even better: keep original studio crop (fixed camera scale!) so character heights stay 1:1 comparable!
    scale = min(box_w / im.width, box_h / im.height)
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    im = im.resize((nw, nh), Image.LANCZOS)
    px = box_x + (box_w - nw) // 2
    py = box_y + (box_h - nh) // 2

    # Soft studio floor shadow near feet
    alpha = im.split()[3]
    shad = Image.new("RGBA", (nw, nh), (15, 18, 25, 0))
    shad.putalpha(alpha.point(lambda v: int(v * 0.24)))
    shad = shad.filter(ImageFilter.GaussianBlur(radius=max(3, nw // 55)))
    canvas.alpha_composite(shad, (px + max(2, nw // 90), py + max(4, nh // 55)))
    canvas.alpha_composite(im, (px, py))


def compose_sheets():
    from PIL import Image, ImageDraw

    title_font = _load_bold_font(44)
    sub_font = _load_font(24)
    label_font = _load_bold_font(28)
    small_font = _load_bold_font(22)

    # 1. Lineup sheet: 2 rows x 5 cols in exact order 1..10
    cw, ch = 460, 580
    pad_x, pad_y = 36, 36
    header_h = 110
    W = cw * 5 + pad_x * 6
    H = header_h + ch * 2 + pad_y * 3
    lineup = Image.new("RGBA", (W, H), (222, 224, 230, 255))
    d = ImageDraw.Draw(lineup)
    d.text((pad_x, 26), "UPGRADED 10-CHARACTER CAST PREVIEW (1:1 R6 3D)", fill=(24, 26, 34, 255), font=title_font)
    d.text((pad_x, 78), "Order: 1. Shxeesh | 2. Mia | 3. Max | 4. Zoe | 5. Mom | 6. Dad | 7. Grandma | 8. Leo | 9. Lily | 10. Noob",
           fill=(75, 80, 95, 255), font=sub_font)

    for idx, (cname, label) in enumerate(ORDER):
        row = idx // 5
        col = idx % 5
        x0 = pad_x + col * (cw + pad_x)
        y0 = header_h + pad_y + row * (ch + pad_y)
        d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=20, fill=(235, 237, 242, 255), outline=(200, 204, 214, 255), width=2)
        p = os.path.join(RENDERS_TMP, f"{cname}_front.png")
        _paste_with_shadow(lineup, p, x0 + 16, y0 + 12, cw - 32, ch - 78)
        tw = d.textlength(label, font=label_font)
        d.text((x0 + (cw - tw) / 2, y0 + ch - 52), label, fill=(25, 27, 36, 255), font=label_font)

    out_lineup = os.path.join(OUT_DIR, "cast_upgrade_lineup.png")
    lineup.convert("RGB").save(out_lineup)
    print("WROTE", out_lineup)

    def make_turnaround_sheet(chars_slice, title_text, out_name):
        rows = len(chars_slice)
        col_w, row_h = 460, 560
        left_col = 260
        pad = 28
        top_h = 100
        SW = left_col + col_w * 3 + pad * 5
        SH = top_h + rows * (row_h + pad) + pad
        img = Image.new("RGBA", (SW, SH), (222, 224, 230, 255))
        dr = ImageDraw.Draw(img)
        dr.text((pad, 24), title_text, fill=(24, 26, 34, 255), font=title_font)
        headers = ["FRONT", "3/4 ANGLE", "BACK"]
        for ci, htxt in enumerate(headers):
            hx = left_col + pad * (ci + 1) + ci * col_w + col_w / 2 - dr.textlength(htxt, font=small_font) / 2
            dr.text((hx, 74), htxt, fill=(75, 80, 95, 255), font=small_font)

        for ri, (cname, label) in enumerate(chars_slice):
            ry = top_h + pad + ri * (row_h + pad)
            dr.rounded_rectangle([pad, ry, SW - pad, ry + row_h], radius=18, fill=(235, 237, 242, 255), outline=(200, 204, 214, 255), width=2)
            # Name on left column
            parts = label.split(" (", 1)
            dr.text((pad + 24, ry + row_h // 2 - 28), parts[0], fill=(24, 26, 34, 255), font=label_font)
            if len(parts) > 1:
                dr.text((pad + 24, ry + row_h // 2 + 10), "(" + parts[1], fill=(90, 95, 112, 255), font=small_font)

            for ci, tag in enumerate(("front", "three_quarter", "back")):
                bx = left_col + pad * (ci + 1) + ci * col_w
                p = os.path.join(RENDERS_TMP, f"{cname}_{tag}.png")
                _paste_with_shadow(img, p, bx + 10, ry + 12, col_w - 20, row_h - 24)

        out_p = os.path.join(OUT_DIR, out_name)
        img.convert("RGB").save(out_p)
        print("WROTE", out_p)

    make_turnaround_sheet(ORDER[:4], "STARS SHOWCASE: SHXEESH, MIA, MAX, ZOE (FRONT / 3-4 / BACK)", "cast_upgrade_stars_showcase.png")
    make_turnaround_sheet(ORDER[4:], "FAMILY & FRIENDS SHOWCASE: MOM, DAD, GRANDMA, LEO, LILY, NOOB", "cast_upgrade_family_friends.png")

    def make_closeup_grid(title_text, suffix_fn, sub_label_fn, out_name):
        gcw, gch = 440, 480
        gp = 32
        ghh = 110
        GW = gcw * 5 + gp * 6
        GH = ghh + gch * 2 + gp * 3
        grid = Image.new("RGBA", (GW, GH), (222, 224, 230, 255))
        gd = ImageDraw.Draw(grid)
        gd.text((gp, 24), title_text, fill=(24, 26, 34, 255), font=title_font)
        for idx, (cname, label) in enumerate(ORDER):
            row, col = divmod(idx, 5)
            x0 = gp + col * (gcw + gp)
            y0 = ghh + gp + row * (gch + gp)
            gd.rounded_rectangle([x0, y0, x0 + gcw, y0 + gch], radius=20, fill=(235, 237, 242, 255), outline=(200, 204, 214, 255), width=2)
            p = os.path.join(RENDERS_TMP, suffix_fn(cname))
            if os.path.exists(p):
                _paste_with_shadow(grid, p, x0 + 18, y0 + 10, gcw - 36, gch - 76)
            txt = sub_label_fn(cname, label)
            tw = gd.textlength(txt, font=small_font)
            gd.text((x0 + (gcw - tw) / 2, y0 + gch - 50), txt, fill=(25, 27, 36, 255), font=small_font)
        out_p = os.path.join(OUT_DIR, out_name)
        grid.convert("RGB").save(out_p)
        print("WROTE", out_p)

    idle_tags = {
        "shxeesh": "man_idle", "max": "man_idle", "leo": "man_idle", "noob": "man_idle",
        "mia": "woman_idle", "zoe": "woman_idle", "mom": "woman_idle", "lily": "woman_idle",
        "dad": "classic neutral", "grandma": "classic neutral",
    }
    expr_map = dict(EXPR_SAMPLES)
    make_closeup_grid(
        "IDLE FACES CLOSEUP: MAN IDLE (SHXEESH/MAX/LEO/NOOB) & WOMAN IDLE (MIA/ZOE/MOM/LILY)",
        lambda c: f"{c}_closeup.png",
        lambda c, lbl: f"{lbl.split(' (')[0]} [{idle_tags[c]}]",
        "cast_upgrade_faces_closeup.png",
    )
    make_closeup_grid(
        "NEW EXPRESSIONS APPLIED IN 3D ON ALL 10 CAST MEMBERS (SAMPLES)",
        lambda c: f"{c}_expr_{expr_map[c]}.png",
        lambda c, lbl: f"{lbl.split(' (')[0]} -> '{expr_map[c]}'",
        "cast_upgrade_expr_on_chars.png",
    )


def main():
    if "--blender" in sys.argv:
        run_blender()
        return
    cmd = [BLENDER, "-b", "--python", os.path.abspath(__file__), "--", "--blender"]
    print("Running:", " ".join(cmd), flush=True)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit(res.returncode)
    compose_sheets()


if __name__ == "__main__":
    main()
