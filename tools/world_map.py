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
ROOT = r"D:\Bytedance\YT\YT AI SHORTS"
for p in (ROOT, os.path.join(ROOT, "blender"), os.path.join(ROOT, "bounce", "render")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy, props as P, sets as S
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
S.sun(3.6, 48.0, -38.0, "#ffe8cc", 2.0, True)

# Dense Textured Terrain Foundation (Zero Flat Untouched Blank Void!)
grass_m = S.tex_mat("wm_grass", "grass", tile=7.5, tint="#3b6e3f", tint_mix=0.45, rough=0.88)
S.plane("world_grass", -650, -650, 650, 650, 0.0, grass_m)

B = S.Batch("wm_city_grid")
road_m = S.asphalt_mat("wm_asphalt")
sidewalk_m = S.concrete_mat("wm_sidewalk")
cob_m = S.tex_mat("wm_cobble", "stone_tile", tile=6.0, tint="#8f95ab", tint_mix=0.35, rough=0.68)
court_m = S.tex_mat("wm_court", "concrete", tile=4.0, tint="#2d5f8a", tint_mix=0.68, rough=0.65)
track_m = S.mat("wm_track", "#b94a3e", 0.72)
water_m = S.mat("wm_water", "#38bdf8", 0.08)
hedge_m = S.tex_mat("wm_hedge", "grass", tile=2.5, tint="#254f2a", tint_mix=0.60, rough=0.85)
stripe_m = S.mat("wm_yellow", "#facc15", 0.45)
white_m = S.mat("wm_white", "#f8fafc", 0.50)
roof_slate = S.tex_mat("wm_roof_slate", "roof", tile=5.0, tint="#323b4e", tint_mix=0.55, rough=0.62)
roof_terra = S.tex_mat("wm_roof_terra", "roof", tile=5.0, tint="#8b4238", tint_mix=0.58, rough=0.62)
roof_parapet = S.tex_mat("wm_parapet", "concrete", tile=4.0, tint="#646d82", tint_mix=0.45, rough=0.72)
patio_wood = S.tex_mat("wm_deck", "wood", tile=4.0, tint="#8b5a3c", tint_mix=0.45, rough=0.68)

def roof_block(cx, cy, w, d, h, roof_mat, parapet_mat=roof_parapet):
    # Full massed architectural rooftop + parapet rim + rooftop mechanical details
    B.box((cx, cy, h * 0.5), (w, d, h), parapet_mat)
    B.box((cx, cy, h + 0.5), (w - 1.6, d - 1.6, 1.0), roof_mat)
    B.box((cx - w * 0.25, cy + d * 0.15, h + 1.6), (min(5.5, w * 0.18), min(4.2, d * 0.22), 1.4), white_m)
    B.box((cx + w * 0.22, cy - d * 0.12, h + 1.4), (min(4.0, w * 0.14), min(3.5, d * 0.18), 1.1), parapet_mat)

# 1. Interconnected Main Cross-Avenues + Outer Ring Boulevards + Sidewalks
B.box((0, 0, 0.04), (440.0, 22.0, 0.08), sidewalk_m)
B.box((0, 0, 0.04), (22.0, 440.0, 0.08), sidewalk_m)
B.box((0, 0, 0.06), (440.0, 16.0, 0.09), road_m)
B.box((0, 0, 0.06), (16.0, 440.0, 0.09), road_m)

# Outer quadrant connector streets (creating real city blocks in all 4 corners!)
for ring_c in (-74.0, 74.0):
    B.box((0, ring_c, 0.04), (330.0, 14.0, 0.08), sidewalk_m)
    B.box((ring_c, 0, 0.04), (14.0, 330.0, 0.08), sidewalk_m)
    B.box((0, ring_c, 0.06), (330.0, 10.0, 0.09), road_m)
    B.box((ring_c, 0, 0.06), (10.0, 330.0, 0.09), road_m)

for k in range(-200, 201, 14):
    if abs(k) > 36:
        B.box((k, 0, 0.11), (6.0, 0.45, 0.02), stripe_m)
        B.box((0, k, 0.11), (0.45, 6.0, 0.02), stripe_m)
# Crosswalks at main crossroads + secondary avenues
for d_off in (-32.0, 32.0, -74.0, 74.0):
    for cw in range(-6, 7, 3):
        B.box((d_off, cw, 0.11), (4.2, 1.3, 0.02), white_m)
        B.box((cw, d_off, 0.11), (1.3, 4.2, 0.02), white_m)

# 2. Central Plaza Fountain Roundabout `(0, 0)`
B.cone((0, 0, 0.07), 34.0, 34.0, 0.14, cob_m, sides=40)
B.cone((0, 0, 0.25), 11.5, 11.0, 0.5, sidewalk_m, sides=32)
B.cone((0, 0, 0.45), 9.6, 9.6, 0.2, water_m, sides=32)
B.cone((0, 0, 1.2), 2.8, 1.8, 1.6, sidewalk_m, sides=20)
for ang_i in range(8):
    ang = math.radians(ang_i * 45 + 22.5)
    B.box((math.cos(ang) * 24.0, math.sin(ang) * 24.0, 0.45), (4.2, 2.0, 0.7), hedge_m)

# 3. Citadel Courtyard Paving (North)
B.box((0, 128, 0.05), (94.0, 96.0, 0.10), cob_m)
B.box((-44, 128, 1.8), (4.0, 88.0, 3.6), sidewalk_m)
B.box((44, 128, 1.8), (4.0, 88.0, 3.6), sidewalk_m)

# 4. Shreesh Academy Campus Wings & Courtyard (West)
B.box((-128, 0, 0.05), (96.0, 84.0, 0.10), sidewalk_m)
B.box((-128, 0, 0.07), (52.0, 42.0, 0.10), cob_m)
roof_block(-134, 34, 62.0, 22.0, 26.0, roof_slate)
roof_block(-164, -2, 24.0, 68.0, 24.0, roof_slate)
roof_block(-134, -34, 52.0, 18.0, 20.0, roof_slate)

# 5. Shxeesh Manor & Suburban Gardens (East)
B.box((128, 0, 0.05), (98.0, 84.0, 0.10), patio_wood)
B.box((128, -8, 0.06), (78.0, 48.0, 0.10), cob_m)
roof_block(128, 34, 68.0, 22.0, 24.0, roof_terra)
roof_block(166, -2, 22.0, 64.0, 22.0, roof_terra)
# Manor backyard pool
B.box((112, -26, 0.09), (24.0, 12.0, 0.08), white_m)
B.box((112, -26, 0.14), (21.5, 9.5, 0.06), water_m)

# 6. Downtown Plaza & Cafe Strip (South)
B.box((0, -132, 0.05), (120.0, 84.0, 0.10), cob_m)
roof_block(0, -162, 86.0, 24.0, 28.0, roof_slate)
roof_block(-58, -128, 22.0, 58.0, 26.0, roof_terra)
roof_block(58, -128, 22.0, 58.0, 26.0, roof_terra)

# 7. NW QUADRANT: Blossom Shrine & Reflecting Pond Park (-122, +122)
B.box((-126, 126, 0.05), (92.0, 92.0, 0.10), grass_m)
B.cone((-126, 126, 0.07), 30.0, 30.0, 0.12, cob_m, sides=32)
B.cone((-126, 126, 0.14), 17.5, 17.5, 0.08, water_m, sides=28)
B.box((-126, 108, 0.22), (8.0, 22.0, 0.22), patio_wood)  # Wooden pond bridge/deck
B.box((-98, 126, 0.08), (12.0, 74.0, 0.10), patio_wood)
for hx, hy in ((-162, 86), (-90, 86), (-162, 162), (-90, 162)):
    B.box((hx, hy, 0.8), (18.0, 2.2, 1.5), hedge_m)

# 8. NE QUADRANT: Skyline Heights Residential Block (+122, +122)
B.box((126, 126, 0.05), (94.0, 94.0, 0.10), cob_m)
roof_block(126, 158, 66.0, 22.0, 30.0, roof_slate)
roof_block(162, 122, 22.0, 62.0, 28.0, roof_terra)
roof_block(96, 140, 22.0, 42.0, 24.0, roof_terra)
B.box((126, 114, 0.08), (38.0, 28.0, 0.10), grass_m)  # Courtyard parklet

# 9. SW QUADRANT: Academy Sports Quad (-122, -122)
B.box((-126, -126, 0.05), (92.0, 92.0, 0.10), track_m)
B.box((-126, -126, 0.08), (64.0, 46.0, 0.08), court_m)
B.box((-126, -126, 0.13), (62.0, 0.6, 0.02), white_m)
B.box((-126, -126, 0.13), (0.6, 44.0, 0.02), white_m)
B.cone((-126, -126, 0.13), 7.5, 7.5, 0.03, white_m, sides=24)

# 10. SE QUADRANT: Night Market & Tea Courtyard (+122, -122)
B.box((126, -126, 0.05), (94.0, 94.0, 0.10), cob_m)
roof_block(162, -126, 22.0, 74.0, 24.0, roof_terra)
roof_block(126, -162, 74.0, 22.0, 26.0, roof_slate)
B.box((116, -112, 0.16), (34.0, 28.0, 0.18), patio_wood)

# Auto-build rich AAA courtyards, flanking avenues & perimeter greenery for extra expansion districts (zero bare boxes!)
EXTRA_DISTRICTS = EXTRA_JSON
for idx_ed, ed in enumerate(EXTRA_DISTRICTS):
    cx, cy = ed["center"]
    rx, ry = ed.get("road_to", [0, 0])
    mx, my = 0.5 * (cx + rx), 0.5 * (cy + ry)
    rw, rd = max(14.0, abs(cx - rx) + 14.0), max(14.0, abs(cy - ry) + 14.0)
    B.box((mx, my, 0.04), (rw + 6.0, rd + 6.0, 0.08), sidewalk_m)
    B.box((mx, my, 0.06), (rw, rd, 0.09), road_m)
    B.box((cx, cy, 0.05), (92.0, 88.0, 0.10), sidewalk_m)
    B.box((cx, cy, 0.07), (76.0, 72.0, 0.10), cob_m)
    r_mat = roof_slate if idx_ed % 2 == 0 else roof_terra
    roof_block(cx, cy + 28, 66.0, 20.0, 25.0, r_mat)
    roof_block(cx - 32, cy - 6, 18.0, 52.0, 22.0, roof_terra if r_mat is roof_slate else roof_slate)
    roof_block(cx + 32, cy - 6, 18.0, 52.0, 22.0, roof_terra if r_mat is roof_slate else roof_slate)
    B.cone((cx, cy - 4, 0.14), 8.5, 8.0, 0.45, sidewalk_m, sides=24)
    B.cone((cx, cy - 4, 0.28), 6.8, 6.8, 0.18, water_m, sides=24)

B.build()

def put(aid, x, y, yaw=0.0, s=1.0):
    try:
        P.place_aaa(aid, loc=(x, y, 0.1), yaw=yaw, scale=s)
    except Exception as e:
        print("WARN place", aid, e)

# Citadel Keep + Gates + Fire Pit + Lamps
put("modular_fort_01", 0, 160, yaw=180.0, s=0.58)
put("large_castle_door", 0, 108, yaw=0.0, s=1.35)
put("large_iron_gate", -18, 105, yaw=10.0, s=1.2)
put("large_iron_gate", 18, 105, yaw=-10.0, s=1.2)
put("stone_fire_pit", 0, 92, yaw=0.0, s=1.3)

# Shreesh Academy Campus AAA Facades & Gates
put("modular_factory_facade", -134, 24, yaw=0.0, s=0.45)
put("modular_urban_apartments_facade", -152, -2, yaw=90.0, s=0.48)
put("large_iron_gate", -88, 0, yaw=90.0, s=1.25)
put("modular_chainlink_fence", -88, -24, yaw=90.0, s=0.8)
put("WoodenTable_02", -124, -8, yaw=0.0, s=1.4)
put("WoodenTable_02", -114, 6, yaw=0.0, s=1.4)

# Shxeesh Manor AAA Facades + Interior Markers + Courtyard
put("modular_urban_apartments_facade", 128, 22, yaw=0.0, s=0.52)
put("GothicBed_01", 112, 34, yaw=90.0, s=1.15)
put("dining_table", 132, 34, yaw=0.0, s=1.15)
put("Sofa_01", 138, 10, yaw=180.0, s=1.2)
put("planter_box_01", 112, 12, yaw=0.0, s=1.3)
put("planter_box_01", 122, 12, yaw=0.0, s=1.3)

# Downtown Plaza & Cafe AAA Assets
put("modular_urban_apartments_facade", 0, -150, yaw=180.0, s=0.56)
put("modular_urban_apartments_facade", -46, -128, yaw=90.0, s=0.50)
put("modular_urban_apartments_facade", 46, -128, yaw=-90.0, s=0.50)
put("modular_fire_escape", -18, -138, yaw=180.0, s=0.7)
put("CoffeeCart_01", -16, -104, yaw=20.0, s=1.3)
put("WoodenTable_02", 14, -104, yaw=0.0, s=1.5)
put("WoodenTable_02", 26, -104, yaw=0.0, s=1.5)
put("fire_hydrant", 28, -82, yaw=0.0, s=1.25)

# Skyline North AAA Facades & Garden
put("modular_urban_apartments_facade", 126, 146, yaw=180.0, s=0.50)
put("modular_urban_apartments_facade", 150, 122, yaw=-90.0, s=0.46)
put("planter_box_01", 118, 92, yaw=0.0, s=1.25)
put("planter_box_01", 134, 92, yaw=0.0, s=1.25)

# Night Market SE AAA Assets
put("modular_urban_apartments_facade", 150, -126, yaw=-90.0, s=0.50)
put("modular_urban_apartments_facade", 126, -150, yaw=180.0, s=0.50)
put("CoffeeCart_01", 104, -106, yaw=35.0, s=1.3)
put("stone_fire_pit", 118, -114, yaw=0.0, s=1.3)
put("WoodenTable_02", 128, -102, yaw=0.0, s=1.5)
put("WoodenTable_02", 128, -124, yaw=0.0, s=1.5)

# Streetlamps lining ALL main crossroads & secondary avenues
for p_x, p_y, yaw in (
    (-36, 13, 180), (-110, 13, 180), (36, 13, 180), (110, 13, 180),
    (-36, -13, 0), (-110, -13, 0), (36, -13, 0), (110, -13, 0),
    (-13, 42, -90), (-13, 98, -90), (13, 42, 90), (13, 98, 90),
    (-13, -42, -90), (-13, -98, -90), (13, -42, 90), (13, -98, 90),
):
    put("street_lamp_01", p_x, p_y, yaw=yaw, s=1.15)
for sx, sy in ((-92, 108), (-148, 148), (104, 100), (102, -98)):
    put("street_lamp_02", sx, sy, yaw=45.0, s=1.15)
put("Lantern_01", -126, 104, yaw=0.0, s=1.8)

# Lush Sakura + Evergreen Fir + Island Trees & Ferns across ALL 4 Quadrants (Dense & Alive!)
T = S.Batch("wm_sakura_all")
rng = random.Random(2027)
sakura_spots = [
    (-36, 36), (36, 36), (-36, -36), (36, -36),
    (-52, 54), (52, 54), (-52, -54), (52, -54),
    (-100, 96), (-150, 98), (-154, 148), (-102, 154), (-144, 126),
    (96, 100), (144, 100), (-92, -92), (-158, -92), (-158, -158), (-92, -158),
    (92, -94), (92, -154),
]
for tx, ty in sakura_spots:
    S.organic_tree(T, tx, ty, rng.uniform(1.35, 1.85), "sakura", rng)
T.build()

for fx, fy, fs in (
    (-46, 98, 1.3), (46, 98, 1.3), (-54, 144, 1.35), (54, 144, 1.35),
    (-166, 124, 1.35), (-130, 166, 1.4), (-104, 136, 1.25),
    (-168, -124, 1.35), (-126, -168, 1.35), (44, -156, 1.3), (-44, -156, 1.3),
    (166, 56, 1.3), (-166, 56, 1.3), (166, -56, 1.3), (-166, -56, 1.3),
):
    put("fir_tree_01", fx, fy, yaw=fx * 3.1, s=fs)

for ix, iy in ((-28, 22), (28, 22), (-28, -22), (28, -22), (-122, -48), (122, -48), (108, 122), (-118, 138)):
    put("island_tree_01", ix, iy, yaw=(ix + iy) * 2.0, s=1.2)

for fnx, fny in ((-112, 114), (-140, 114), (-112, 138), (-140, 138), (94, 116), (94, -112), (-94, 24), (94, 24)):
    put("fern_02", fnx, fny, yaw=fnx * 1.5, s=1.25)

# Populate expansion district courtyards & surrounding greenbelt forests so no outer area looks empty
for ed in EXTRA_DISTRICTS:
    cx, cy = ed["center"]
    for dx, dy, aid, s_ in ((-22, 18, "large_iron_gate", 1.1), (22, 18, "large_iron_gate", 1.1), (0, 22, "large_castle_door", 1.2), (-24, -22, "fir_tree_01", 1.3), (24, -22, "fir_tree_01", 1.3), (0, -28, "stone_fire_pit", 1.25)):
        put(aid, cx + dx, cy + dy, yaw=0.0, s=s_)
for gx, gy in (
    (-265, -210), (-210, -255), (-145, -255), (-65, -245), (65, -245), (145, -255), (210, -255), (265, -210),
    (-265, 210), (-210, 255), (-145, 255), (-65, 245), (65, 245), (145, 255), (210, 255), (265, 210),
    (-270, -65), (-270, 65), (270, -65), (270, 65),
):
    put("fir_tree_01", gx, gy, yaw=gx * 2.3, s=1.55)
    put("island_tree_01", gx + 14, gy - 12, yaw=gy * 1.7, s=1.35)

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
