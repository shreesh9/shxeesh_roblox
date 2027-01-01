"""Build the unified Shxeesh Living World Master Map & render a dense top-down 3D overview.

Places all active AAA districts AND fills all surrounding quadrant blocks cleanly (`zero empty voids`):
  - Center (0, 0):        Central Fountain Plaza & Sakura Roundabout
  - North  (0, +135):     Citadel Hill (`castle_plaza`)
  - West   (-125, 0):     Shreesh Academy Campus (`school_front`)
  - East   (+125, 0):     Shxeesh Manor Estate (`driveway`)
  - South  (0, -130):     Downtown Plaza, Pizza & Cafe Strip (`town_square`)
  - NW     (-122, +122):  Blossom Shrine & Pine Park (`sakura_park`)
  - NE     (+122, +122):  Skyline Residences (`residential_north`)
  - SW     (-122, -122):  Academy Sports Quad (`campus_south`)
  - SE     (+122, -122):  Night Market & Tea Courtyard (`night_market`)

Auto-expansion API:
  `register_district(district_id, title, assets, kind="plaza")` appends any newly built reference-reel
  venue onto the next connected perimeter block in `assets/world_map_registry.json` & re-renders `world_map.png`.

Outputs:
  - assets/world_map.png              (crisp annotated top-down 3D world map)
  - assets/world_map_registry.json    (expanding manifest of districts, perimeter slots & AAA assets)

Usage:
    python tools/world_map.py
"""
import argparse
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402


CORE_DISTRICTS = [
    {
        "id": "castle_plaza",
        "title": "CITADEL HILL",
        "center": [0, 140],
        "badge_pos": [0, 178],
        "color": "#a855f7",
        "assets": ["modular_fort_01", "large_castle_door", "large_iron_gate", "stone_fire_pit", "street_lamp_01", "fir_tree_01"],
    },
    {
        "id": "school_front",
        "title": "SHREESH ACADEMY",
        "center": [-128, 0],
        "badge_pos": [-134, -38],
        "color": "#38bdf8",
        "assets": ["modular_factory_facade", "large_iron_gate", "modular_chainlink_fence", "street_lamp_01", "WoodenTable_02"],
    },
    {
        "id": "driveway",
        "title": "SHXEESH MANOR",
        "center": [128, 0],
        "badge_pos": [134, -38],
        "color": "#f59e0b",
        "assets": ["modular_urban_apartments_facade", "GothicBed_01", "ClassicConsole_01", "dining_table", "planter_box_01"],
    },
    {
        "id": "town_square",
        "title": "DOWNTOWN & CAFE",
        "center": [0, -132],
        "badge_pos": [0, -172],
        "color": "#ec4899",
        "assets": ["modular_urban_apartments_facade", "modular_fire_escape", "CoffeeCart_01", "CashRegister_01", "WoodenTable_02"],
    },
    {
        "id": "sakura_park",
        "title": "BLOSSOM PARK",
        "center": [-116, 116],
        "badge_pos": [-124, 172],
        "color": "#f472b6",
        "assets": ["fir_tree_01", "island_tree_01", "Lantern_01", "fern_02", "WoodenTable_02"],
    },
    {
        "id": "residential_north",
        "title": "SKYLINE HEIGHTS",
        "center": [116, 116],
        "badge_pos": [124, 172],
        "color": "#22d3ee",
        "assets": ["modular_urban_apartments_facade", "modular_fire_escape", "planter_box_01", "street_lamp_02"],
    },
    {
        "id": "campus_south",
        "title": "SPORTS QUAD",
        "center": [-116, -116],
        "badge_pos": [-124, -172],
        "color": "#4ade80",
        "assets": ["modular_chainlink_fence", "SchoolChair_01", "fir_tree_01", "street_lamp_01"],
    },
    {
        "id": "night_market",
        "title": "NIGHT MARKET",
        "center": [116, -116],
        "badge_pos": [124, -172],
        "color": "#fb7185",
        "assets": ["CoffeeCart_01", "stone_fire_pit", "WoodenTable_02", "chinese_chandelier", "street_lamp_02"],
    },
]

# Pre-allocated seamless expansion slots along outer avenues for future reference-reel sets
EXPANSION_SLOTS = [
    {"center": [-225, 0],   "badge_pos": [-225, -48],  "road_to": [-170, 0]},
    {"center": [225, 0],    "badge_pos": [225, -48],   "road_to": [170, 0]},
    {"center": [0, 235],    "badge_pos": [0, 272],     "road_to": [0, 175]},
    {"center": [0, -235],   "badge_pos": [0, -272],    "road_to": [0, -175]},
    {"center": [-225, 126], "badge_pos": [-225, 176],  "road_to": [-160, 116]},
    {"center": [225, 126],  "badge_pos": [225, 176],   "road_to": [160, 116]},
    {"center": [-225, -126],"badge_pos": [-225, -176], "road_to": [-160, -116]},
    {"center": [225, -126], "badge_pos": [225, -176],  "road_to": [160, -116]},
]


def _registry_path():
    return os.path.join(ROOT, "assets", "world_map_registry.json")


def _load_extra_districts():
    rp = _registry_path()
    if not os.path.exists(rp):
        return []
    try:
        data = json.load(open(rp, encoding="utf8"))
    except Exception:
        return []
    core_ids = {d["id"] for d in CORE_DISTRICTS}
    return [d for d in (data.get("districts") or []) if d.get("id") not in core_ids]


def register_district(district_id, title, assets, kind="plaza", color="#facc15"):
    """Register or update a custom reference-reel venue onto the connected world grid."""
    extras = _load_extra_districts()
    existing = next((d for d in extras if d["id"] == district_id), None)
    if existing is None:
        idx = len(extras) % len(EXPANSION_SLOTS)
        slot = EXPANSION_SLOTS[idx]
        existing = {
            "id": district_id,
            "title": title.upper(),
            "center": list(slot["center"]),
            "badge_pos": list(slot["badge_pos"]),
            "road_to": list(slot["road_to"]),
            "color": color,
            "kind": kind,
            "assets": list(assets),
        }
        extras.append(existing)
    else:
        existing["title"] = title.upper()
        existing["assets"] = list(assets)
        existing["kind"] = kind
    all_d = CORE_DISTRICTS + extras
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    with open(_registry_path(), "w", encoding="utf8") as f:
        json.dump({"world_size_studs": [420, 420], "districts": all_d}, f, indent=2)
    return all_d


_BLENDER_SCRIPT = r"""
import json, math, os, random, sys
ROOT = r"PROJECT_ROOT"
for p in (ROOT, os.path.join(ROOT, "blender"), os.path.join(ROOT, "bounce", "render")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy, props as P, sets as S, aaa_world
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.resolution_x = 1800
scene.render.resolution_y = 1800
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

# Sky & Crisp Warm Daylight Shadows
lk = S.look_for("driveway", "sakura_dusk")
S.sky(scene, "day", lk)
S.sun(3.6, 48.0, -38.0, "#ffe8cc", 2.1, True)

EXTRA_DISTRICTS = EXTRA_JSON
aaa_world.build_living_world(extra_districts=EXTRA_DISTRICTS, glow=False, prom_pad=False, include_lamps_lights=False)

# Orthographic top-down overhead camera covering full world (-210..+210)
cam_d = bpy.data.cameras.new("WorldMapCam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = ORTHO_SCALE
cam = bpy.data.objects.new("WorldMapCam", cam_d)
scene.collection.objects.link(cam)
cam.location = (0.0, 0.0, 240.0)
cam.rotation_euler = (0.0, 0.0, 0.0)
scene.camera = cam

out_raw = r"OUT_RAW_PATH"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = out_raw
bpy.ops.render.render(write_still=True)
print("WORLD_MAP_RENDER_OK")
"""


def _annotate_map(raw_png, out_png, districts, ortho_scale=420.0):
    """Clean AAA cartographic atlas overlay (no neon boxes/HUD banners — subtle drop-shadowed map typography & brass pins)."""
    im = Image.open(raw_png).convert("RGBA").resize((1500, 1500), Image.Resampling.LANCZOS)
    W, H = im.size
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    try:
        sz_t = 22 if ortho_scale > 500 else 26
        sz_d = 16 if ortho_scale > 500 else 19
        sz_s = 11 if ortho_scale > 500 else 13
        f_title = ImageFont.truetype("C:/Windows/Fonts/Montserrat-Bold.ttf", sz_t) if os.path.exists("C:/Windows/Fonts/Montserrat-Bold.ttf") else ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", sz_t)
        f_dist = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", sz_d)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", sz_s)
    except Exception:
        f_title = f_dist = f_sub = ImageFont.load_default()

    # Subtle architectural top strip (no neon outlines)
    d.rectangle([0, 0, W, 50], fill=(12, 16, 22, 195))
    d.line([(0, 50), (W, 50)], fill=(212, 175, 55, 110), width=1)
    d.text((24, 12), f"SHXEESH LIVING WORLD ATLAS  |  {len(districts)} CONNECTED DISTRICTS",
           fill=(244, 244, 245, 245), font=f_title)

    ortho_half = ortho_scale * 0.5
    def w2p(wx, wy):
        px = (wx + ortho_half) / (2 * ortho_half) * W
        py = (ortho_half - wy) / (2 * ortho_half) * H
        return px, py

    placed = []
    for dist in districts:
        cx, cy = w2p(*dist["center"])
        # Keep non-overlapping clean map offsets directly above/below each district
        bx, by = w2p(*(dist.get("badge_pos") or dist["center"]))
        tx_w = int(d.textlength(dist["title"], font=f_dist))
        tx_x = max(18, min(W - tx_w - 18, int(bx - tx_w * 0.5)))
        tx_y = max(68, min(H - 42, int(by - 12)))
        for px0, py0, px1, py1 in placed:
            if not (tx_x + tx_w < px0 - 12 or tx_x > px1 + 12 or tx_y + 28 < py0 - 6 or tx_y > py1 + 6):
                tx_y = py1 + 12
        placed.append((tx_x, tx_y, tx_x + tx_w, tx_y + 26))
        # Subtle brass cartographic pin + crisp floating shadow text (zero neon HUD banners!)
        d.line([(cx, cy), (tx_x + tx_w * 0.5, tx_y + 10)], fill=(228, 200, 130, 150), width=2)
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(228, 185, 85, 235), outline=(255, 255, 255, 235), width=2)
        for ox, oy in ((-1, 1), (1, 1), (0, 2)):
            d.text((tx_x + ox, tx_y + oy), dist["title"], fill=(6, 10, 16, 215), font=f_dist)
        d.text((tx_x, tx_y), dist["title"], fill=(248, 250, 252, 248), font=f_dist)

    out = Image.alpha_composite(im, overlay).convert("RGB")
    out.save(out_png, quality=92)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", nargs=3, metavar=("ID", "TITLE", "ASSETS_CSV"),
                    help="Optional new district to append & re-render (e.g. arcade_strip \"ARCADE STRIP\" CoffeeCart_01,Television_01)")
    args = ap.parse_args()

    if args.register:
        did, title, csv_a = args.register
        districts = register_district(did, title, [x.strip() for x in csv_a.split(",") if x.strip()])
    else:
        extras = _load_extra_districts()
        districts = CORE_DISTRICTS + extras

    raw_png = os.path.join(ROOT, "assets", "_world_map_raw.png")
    out_png = os.path.join(ROOT, "assets", "world_map.png")
    reg_json = _registry_path()
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    extra_only = [d for d in districts if d["id"] not in {c["id"] for c in CORE_DISTRICTS}]
    ortho_scale = 575.0 if extra_only else 420.0
    code = (_BLENDER_SCRIPT
            .replace("PROJECT_ROOT", ROOT)
            .replace("OUT_RAW_PATH", raw_png)
            .replace("EXTRA_JSON", json.dumps(extra_only))
            .replace("ORTHO_SCALE", str(ortho_scale)))
    blender = settings.blender_exe()
    r = subprocess.run([blender, "-b", "--python-expr", code], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(raw_png):
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise RuntimeError("Failed to render world_map")
    _annotate_map(raw_png, out_png, districts, ortho_scale=ortho_scale)
    if os.path.exists(raw_png):
        os.remove(raw_png)
    with open(reg_json, "w", encoding="utf8") as f:
        json.dump({"world_size_studs": [int(ortho_scale), int(ortho_scale)], "districts": districts}, f, indent=2)
    print(f"WORLD_MAP_READY ({len(districts)} districts) -> {out_png} & {reg_json}")


if __name__ == "__main__":
    main()
