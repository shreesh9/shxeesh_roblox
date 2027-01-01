"""Labelled picture of the whole island: python -m world3d.map <out.png> <width> <samples>"""
import glob
import os
import sys

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from cast.render import CACHE
from world3d.build import CAPE, CASTLE, FAIR, LAKE, LAVENDER, SCHOOL, SHRINE, build_world, sunset
from world3d.shot import TOWN, shoot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAM, TARGET, LENS = Vector((120, -395, 330)), Vector((4, 22, 0)), 39.5
PLACES = {"Moonfall Castle": (*CASTLE, 104), "Shreesh School": (*SCHOOL, 48), "Blossom Shrine": (*SHRINE, 40), "Fountain Plaza": (0, 0, 20), "Market Street": (2, -84, 34),
          "Lilac Hill": (*LAVENDER[:2], 14), "Pine Woods": (100, 104, 26), "Sakura Lake": (LAKE[0] - 14, LAKE[1] + 4, 14), "Fun Fair": (*FAIR, 42), "Lighthouse Cape": (*CAPE, 42), "Harbour": (52, -172, 14)}


def label(path: str) -> None:
    """Draw each name where its place lands in the picture."""
    from bpy_extras.object_utils import world_to_camera_view
    im = Image.open(path).convert("RGB").point([round(255 * min(1, 1.12 * (i / 255) ** .80)) for i in range(256)] * 3)      # lift the evening light so the map reads
    im = ImageEnhance.Color(im).enhance(1.12)
    W, H = im.size
    font = ImageFont.truetype(sorted(glob.glob(os.path.join(ROOT, "assets", "fonts", "**", "*ontserrat*9*.ttf"), recursive=True))[0], W // 76)
    d = ImageDraw.Draw(im, "RGBA")
    u = W / 1600
    for name, at in PLACES.items():
        p = world_to_camera_view(bpy.context.scene, bpy.context.scene.camera, Vector(at))
        x, y, t = p.x * W, (1 - p.y) * H, name.upper()
        w = d.textlength(t, font=font) / 2 + 14 * u
        y -= 30 * u
        d.polygon([(x - 7 * u, y + 15 * u), (x + 7 * u, y + 15 * u), (x, y + 28 * u)], fill=(92, 58, 46, 255))
        d.rounded_rectangle((x - w, y - 17 * u, x + w, y + 17 * u), 11 * u, fill=(255, 247, 232, 240), outline=(92, 58, 46, 255), width=round(2.5 * u))
        d.text((x, y), t, font=font, fill=(82, 46, 40), anchor="mm")
    im.save(path)


def main() -> None:
    out, w, samples = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(CACHE, exist_ok=True)
    build_world()
    sunset(-38.0)
    bpy.ops.wm.save_as_mainfile(filepath=TOWN)
    shoot(out, w, int(w * .7), samples, LENS, CAM, TARGET)
    label(out)


if __name__ == "__main__":
    main()
