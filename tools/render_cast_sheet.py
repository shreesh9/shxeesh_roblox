"""Render all 10 1:1 streetwear characters onto a crisp white studio cast sheet (4 top + 6 bottom)."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402

TOP_ROW = ["shxeesh", "mia", "max", "zoe"]
BOT_ROW = ["lily", "leo", "grandma", "dad", "mom", "noob"]
ALL = TOP_ROW + BOT_ROW

_BLENDER_CODE = r"""
import math, os, sys
import bpy
from mathutils import Vector

ROOT = r"PROJECT_ROOT"
sys.path.insert(0, os.path.join(ROOT, "blender"))
import rbx_import

OUT = r"OUT_DIR"
os.makedirs(OUT, exist_ok=True)
CHARS = ["shxeesh", "mia", "max", "zoe", "lily", "leo", "grandma", "dad", "mom", "noob"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
R = scene.render
R.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
except Exception:
    pass

R.film_transparent = True
R.resolution_x = 720
R.resolution_y = 1040
R.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - High Contrast"

# High-contrast moody studio 3-point lighting matching cast .png (deep blacks + crisp rim highlights)
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.18, 0.20, 0.24, 1); bg.inputs[1].default_value = 0.28

def add_area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size; ld.color = color
    ob = bpy.data.objects.new(name, ld); scene.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

add_area("Key", (4.8, 8.8, 7.6), (0, 0, 2.95), 760.0, 4.2, (1.0, 0.97, 0.94))
add_area("Fill", (-6.2, 8.0, 4.4), (0, 0, 2.90), 210.0, 6.0, (0.86, 0.92, 1.0))
add_area("RimL", (-4.8, -6.5, 6.8), (0, 0, 3.0), 920.0, 4.0, (0.95, 0.97, 1.0))
add_area("RimR", (4.8, -6.5, 6.8), (0, 0, 3.0), 920.0, 4.0, (0.95, 0.97, 1.0))

cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 74.0
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
cam.location = (0.0, 13.6, 3.05)
cam.rotation_euler = (Vector((0.0, 0.0, 2.85)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

for ch in CHARS:
    adir = os.path.join(ROOT, "assets", "avatars_classic", ch)
    rig = rbx_import.import_avatar(adir, ch)
    rig["root"].rotation_euler = (0.0, 0.0, math.radians(8.0 if ch in ("mia","zoe","lily","mom") else -8.0))
    R.filepath = os.path.join(OUT, f"{ch}.png")
    bpy.ops.render.render(write_still=True)
    for o in list(rig["collection"].objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(rig["collection"])
print("CAST_RENDERS_OK")
"""


def main():
    tmp_dir = os.path.join(ROOT, "bounce", "out", "thumbs", "cast_1to1")
    os.makedirs(tmp_dir, exist_ok=True)
    code = _BLENDER_CODE.replace("PROJECT_ROOT", ROOT).replace("OUT_DIR", tmp_dir)
    r = subprocess.run([settings.blender_exe(), "-b", "--python-expr", code], capture_output=True, text=True)
    if r.returncode != 0 or "CAST_RENDERS_OK" not in r.stdout:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise RuntimeError("Cast sheet Blender render failed")

    W, H = 2400, 1620
    sheet = Image.new("RGB", (W, H), (252, 252, 254))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
    except Exception:
        font = ImageFont.load_default()

    def draw_row(names, y_top, card_h, margin_x):
        n = len(names)
        span_w = W - 2 * margin_x
        cw = span_w // n
        for idx, nm in enumerate(names):
            im = Image.open(os.path.join(tmp_dir, f"{nm}.png")).convert("RGBA")
            # Crop cleanly around opaque pixels while preserving constant world-height scale (bottom-aligned!)
            bb = im.getbbox()
            if bb:
                im = im.crop(bb)
            # Fixed constant zoom factor across all characters (tall cast .png proportions)
            scale = 0.67 if card_h >= 700 else 0.61
            nw, nh = int(im.width * scale), int(im.height * scale)
            im_s = im.resize((nw, nh), Image.Resampling.LANCZOS)
            cx = margin_x + cw * idx + cw // 2
            px = cx - nw // 2
            py = y_top + (card_h - 68 - nh)
            # Tight grounded studio contact shadow right beneath sneakers (matches cast .png!)
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sh)
            sd.ellipse([cx - int(nw * 0.34), py + nh - 12, cx + int(nw * 0.34), py + nh + 10], fill=(16, 16, 22, 95))
            sh = sh.filter(ImageFilter.GaussianBlur(7))
            sheet.paste(Image.alpha_composite(sheet.convert("RGBA"), sh).convert("RGB"))
            sheet.paste(im_s, (px, py), im_s)
            d = ImageDraw.Draw(sheet)
            label = f"—  {nm}  —"
            tw = d.textlength(label, font=font)
            d.text((cx - tw * 0.5, y_top + card_h - 46), label, fill=(26, 26, 34), font=font)

    draw_row(TOP_ROW, y_top=45, card_h=750, margin_x=290)
    draw_row(BOT_ROW, y_top=825, card_h=750, margin_x=90)

    out = os.path.join(ROOT, "assets", "cast_lineup.jpg")
    sheet.save(out, quality=94)
    print("CAST_LINEUP_1TO1_SAVED ->", out)


if __name__ == "__main__":
    main()
