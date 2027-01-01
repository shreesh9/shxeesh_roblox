"""AAA CC0 PBR glTF environment assembler + Shxeesh Living World shared layout.

Every placed structure, streetlight, tree, bed, chandelier, table, sofa, or cafe cart
comes from real Poly Haven CC0 PBR .gltf geometry via blender/props.place_aaa().
No blocky fallback primitives are reused in hero framing.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if os.path.join(ROOT, "blender") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "blender"))
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import props as rbx_props  # noqa: E402
import sets as S  # noqa: E402


def place_aaa(asset_id, loc=(0, 0, 0), yaw=0.0, scale=1.0, shadows=True, occludable=False):
    root = rbx_props.place_aaa(asset_id, loc=loc, yaw=yaw, scale=scale, shadows=shadows)
    if occludable:
        S.occluder(list(root.children_recursive))
    return root


def street_lamp(loc, yaw=0.0, glow=True, energy=140.0, scale=1.0):
    """Place AAA cast-iron street_lamp_01 with optional warm glowing pool (shadowless to save VRAM)."""
    r = place_aaa("street_lamp_01", loc=loc, yaw=yaw, scale=scale, shadows=False, occludable=True)
    if glow:
        lp = S.point((loc[0], loc[1], loc[2] + 12.2 * scale), "#ffd28a", energy=energy, radius=0.55)
        try:
            lp.data.use_shadow = False
        except Exception:
            pass
    return r


def upgrade_bedroom_aaa(X, Y, is_night, lights):
    """Place luxury PBR furniture inside bedroom (replacing chunky procedural slabs)."""
    # Left wall hero bed (never occludable so sleepers never float in mid-air!) + nightstand + glowing bedside lantern
    place_aaa("GothicBed_01", (-X + 4.4, -3.5, 0.0), yaw=90.0, scale=1.05, occludable=False)
    place_aaa("ClassicNightstand_01", (-X + 2.1, -8.8, 0.0), yaw=90.0, scale=1.15, occludable=True)
    place_aaa("Lantern_01", (-X + 2.1, -8.8, 2.88), yaw=20.0, scale=1.1)
    S.point((-X + 2.1, -8.8, 3.6), "#ffc978", energy=150.0 if is_night else 90.0, radius=0.45)

    # Right wall desk + classic laptop + articulated arm lamp + school chair + bookshelf cabinet
    place_aaa("metal_office_desk", (X - 2.4, 2.2, 0.0), yaw=-90.0, scale=1.0, occludable=True)
    place_aaa("classic_laptop", (X - 2.4, 1.4, 2.82), yaw=-82.0, scale=0.85)
    place_aaa("desk_lamp_arm_01", (X - 2.4, 3.8, 2.82), yaw=-110.0, scale=0.85)
    place_aaa("SchoolChair_01", (X - 4.8, 1.5, 0.0), yaw=80.0, scale=1.0, occludable=True)
    place_aaa("GothicCabinet_01", (X - 2.2, -6.4, 0.0), yaw=-90.0, scale=0.92, occludable=True)
    S.point((X - 2.8, 3.5, 4.9), "#ffd18a", energy=180.0 if is_night else 110.0, radius=0.45)

    # Cozy couch + low coffee table + armchair + botanicals + real AAA framed wall paintings
    place_aaa("Sofa_01", (-1.5, 8.6, 0.0), yaw=180.0, scale=1.0, occludable=False)
    place_aaa("CoffeeTable_01", (-1.5, 5.1, 0.0), yaw=0.0, scale=0.95, occludable=True)
    place_aaa("book_encyclopedia_set_01", (-1.9, 5.1, 1.52), yaw=14.0, scale=0.95)
    place_aaa("modern_arm_chair_01", (-5.4, 5.8, 0.0), yaw=-135.0, scale=0.95, occludable=True)
    place_aaa("potted_plant_01", (-X + 2.0, 7.6, 0.0), yaw=25.0, scale=0.95)
    place_aaa("potted_plant_02", (X - 2.2, 7.8, 0.0), yaw=-35.0, scale=1.0)
    place_aaa("boombox", (-X + 2.2, 4.2, 0.0), yaw=65.0, scale=0.95)
    place_aaa("antique_ceramic_vase_01", (X - 2.2, -3.2, 0.0), yaw=0.0, scale=1.1)
    # Framed oil/landscape paintings replacing flat colored squares on back, left, and right walls
    place_aaa("fancy_picture_frame_01", (-6.8, -Y + 0.35, 6.2), yaw=0.0, scale=0.95)
    place_aaa("fancy_picture_frame_01", (-X + 0.35, -3.5, 6.8), yaw=90.0, scale=1.05)
    place_aaa("fancy_picture_frame_01", (X - 0.35, 2.2, 6.6), yaw=-90.0, scale=1.0)


def upgrade_school_hall_aaa(HX, WY, HH, is_night, lights):
    """Add rich CC0 PBR framed art, console tables, botanicals, study nook & lanterns to school_hall."""
    glow_e = 120.0 if is_night else 65.0
    # Ornate framed paintings at high gallery height & open wall bays (replaces blocky primary-colored posters)
    for fx in (-34.0, -20.0, -4.0, 28.0, 42.0):
        place_aaa("fancy_picture_frame_01", (fx, -WY + 0.35, 9.2), yaw=0.0, scale=1.10)
    for fx in (-38.0, -16.0, 12.0, 42.0):
        place_aaa("fancy_picture_frame_01", (fx, WY - 0.35, 9.2), yaw=180.0, scale=1.10)
    # Lush indoor botanicals flanking doorway bays & corridor corners (safely outside |y| < 6.0 walk lane)
    for px, py, yaw, sc in (
        (-45.0, -WY + 1.4, 20.0, 1.0),
        (-7.5, -WY + 1.4, -15.0, 1.05),
        (17.5, -WY + 1.4, 10.0, 1.0),
        (-23.5, WY - 1.4, -165.0, 1.0),
        (10.5, WY - 1.4, 160.0, 1.05),
        (29.5, WY - 1.4, -170.0, 1.0),
    ):
        place_aaa("potted_plant_01" if int(abs(px)) % 2 else "potted_plant_02", (px, py, 0.0), yaw=yaw, scale=sc, occludable=True)
    for fx, fy in ((-15.5, -WY + 1.5), (26.5, -WY + 1.5), (-32.0, WY - 1.5), (38.0, WY - 1.5)):
        place_aaa("fern_02", (fx, fy, 0.0), yaw=fx * 2.5, scale=0.80)
    # Walnut hallway display console + books + ceramic vase opposite locker bay + corner study chair
    place_aaa("ClassicConsole_01", (-20.0, WY - 1.4, 0.0), yaw=180.0, scale=1.05, occludable=True)
    place_aaa("book_encyclopedia_set_01", (-21.0, WY - 1.4, 3.65), yaw=180.0, scale=0.95)
    place_aaa("antique_ceramic_vase_01", (-18.8, WY - 1.4, 3.65), yaw=0.0, scale=0.95)
    place_aaa("SchoolChair_01", (27.5, WY - 1.8, 0.0), yaw=180.0, scale=0.95, occludable=True)
    # Warm suspended ceiling lanterns along center axis for specular highlights & soft bokeh
    for cx in (-22.0, 0.0, 22.0):
        place_aaa("chinese_chandelier", (cx, 0.0, HH - 2.3), yaw=0.0, scale=0.85, shadows=False)
        S.point((cx, 0.0, HH - 2.9), "#ffdfa8", energy=glow_e, radius=0.75)


def upgrade_dining_aaa(X, Y, is_night, lights):
    """Replace boxy dining furniture with ornate PBR dining table, chandelier, console & greenery."""
    place_aaa("dining_table", (0.0, -3.5, 0.0), yaw=0.0, scale=1.05, occludable=True)
    for cx, yaw in ((-4.8, 90.0), (4.8, -90.0)):
        place_aaa("WoodenChair_01", (cx, -3.5, 0.0), yaw=yaw, scale=0.95, occludable=True)
    place_aaa("antique_ceramic_vase_01", (0.0, -3.5, 3.28), yaw=0.0, scale=1.05)
    place_aaa("Chandelier_01", (0.0, -3.5, 7.6), yaw=0.0, scale=1.0)
    S.point((0.0, -3.5, 7.3), "#ffd896", energy=220.0 * lights, radius=0.8)
    place_aaa("ClassicConsole_01", (0.0, -Y + 1.8, 0.0), yaw=0.0, scale=1.1, occludable=True)
    place_aaa("book_encyclopedia_set_01", (-1.5, -Y + 1.8, 3.72), yaw=12.0, scale=1.0)
    place_aaa("potted_plant_01", (-X + 2.2, -Y + 2.2, 0.0), yaw=30.0, scale=1.05)
    place_aaa("potted_plant_02", (X - 2.2, -Y + 2.2, 0.0), yaw=-30.0, scale=1.05)


def upgrade_driveway_aaa(lk):
    """Add real urban facades, cast-iron streetlamps, botanical ferns, and lush island trees."""
    glow = (lk or {}).get("name") in ("sakura_dusk", "moonlit", "night", "golden", "dusk", "rainy_twilight")
    for lx in (-42.0, 26.0, 88.0, -98.0):
        street_lamp((lx, 21.8, 0.12), yaw=180.0, glow=glow, energy=160.0)
    for lx in (-68.0, -4.0, 62.0):
        street_lamp((lx, 51.8, 0.12), yaw=0.0, glow=glow, energy=150.0)
    # Lush PBR planters & botanicals flanking the manor entrance + lawn
    for px in (12.5, 19.5):
        place_aaa("planter_box_01", (px, -27.2, 0.08), yaw=0.0, scale=1.1)
    for fx, fy, fyaw in ((-16.0, -29.0, 20.0), (25.0, -28.5, -25.0), (36.0, -28.5, 15.0)):
        place_aaa("fern_02", (fx, fy, 0.06), yaw=fyaw, scale=0.85)
    for tx, ty, ts in ((-42.0, -34.0, 1.15), (56.0, -32.0, 1.25), (-52.0, 74.0, 1.35), (60.0, 76.0, 1.30)):
        place_aaa("island_tree_01", (tx, ty, 0.0), yaw=tx * 1.7, scale=ts)
    # AAA urban neighborhood facades on distant across-street/side horizons
    place_aaa("modular_urban_apartments_facade", (-110.0, -52.0, 0.0), yaw=8.0, scale=0.45)
    place_aaa("modular_urban_apartments_facade", (115.0, -54.0, 0.0), yaw=-8.0, scale=0.45)
    place_aaa("fire_hydrant", (-11.0, 21.5, 0.12), yaw=0.0, scale=0.95)


def upgrade_school_front_aaa(lk):
    """Upgrade school campus foreground & horizon with grand wrought-iron gates, streetlamps, urban skyline & foliage."""
    glow = bool(lk.get("night")) or lk.get("name") in ("sakura_dusk", "golden", "dusk", "rainy_twilight")
    # Grand wrought-iron academy gate wings flanking campus entrance
    place_aaa("large_iron_gate", (-13.8, -19.5, 0.06), yaw=0.0, scale=1.15, occludable=True)
    place_aaa("large_iron_gate", (13.8, -19.5, 0.06), yaw=0.0, scale=1.15, occludable=True)
    for gx in (-28.0, 28.0):
        place_aaa("modular_chainlink_fence", (gx, -19.5, 0.06), yaw=0.0, scale=0.75)
    # Cast-iron glowing avenue streetlights along both sides of the road
    for lx in (-54.0, -24.0, 24.0, 54.0):
        street_lamp((lx, 4.4, 0.16), yaw=180.0, glow=glow, energy=165.0)
        street_lamp((lx + 14.0, -4.4, 0.16), yaw=0.0, glow=glow, energy=150.0)
    # Detailed campus wing facades + foliage flanking the brick academy
    place_aaa("modular_factory_facade", (-118.0, -40.0, 0.0), yaw=6.0, scale=0.42)
    place_aaa("modular_urban_apartments_facade", (118.0, -40.0, 0.0), yaw=-6.0, scale=0.48)
    place_aaa("fire_hydrant", (16.0, -4.2, 0.16), yaw=0.0, scale=0.95)
    for tx, ty, ts in ((-42.0, -24.0, 1.15), (44.0, -24.0, 1.15), (-58.0, 14.0, 1.25), (62.0, 14.0, 1.25)):
        place_aaa("island_tree_01", (tx, ty, 0.0), yaw=tx * 2.1, scale=ts)
    for fx, fy in ((-19.0, -21.0), (19.0, -21.0), (-34.0, 3.8), (34.0, 3.8)):
        place_aaa("fern_02", (fx, fy, 0.06), yaw=fx * 3.0, scale=0.80)


def upgrade_park_aaa(lk):
    """Add real cafe cart, outdoor wooden tables, streetlamps, iron gates, and lush foliage in park."""
    glow = bool(lk.get("night")) or lk.get("name") in ("sakura_dusk", "golden", "dusk", "rainy_twilight")
    place_aaa("CoffeeCart_01", (-18.0, -20.0, 0.06), yaw=0.0, scale=1.05, occludable=True)
    place_aaa("CashRegister_01", (-18.0, -19.2, 3.35), yaw=0.0, scale=0.85)
    for cx in (-11.0, -25.0):
        place_aaa("WoodenTable_02", (cx, -16.0, 0.06), yaw=0.0, scale=1.35, occludable=True)
        place_aaa("WoodenChair_01", (cx - 1.8, -16.0, 0.06), yaw=90.0, scale=0.85, occludable=True)
        place_aaa("WoodenChair_01", (cx + 1.8, -16.0, 0.06), yaw=-90.0, scale=0.85, occludable=True)
    for lx in (-38.0, -10.0, 18.0, 46.0):
        street_lamp((lx, 4.3, 0.1), yaw=180.0, glow=glow, energy=155.0)
        street_lamp((lx + 14.0, -4.3, 0.1), yaw=0.0, glow=glow, energy=155.0)
    for tx, ty, ts in ((-26.0, 14.0, 1.25), (24.0, 14.0, 1.3), (-38.0, -16.0, 1.2), (38.0, -18.0, 1.25)):
        place_aaa("island_tree_01", (tx, ty, 0.0), yaw=tx * 1.9, scale=ts)
    for fx, fy in ((-15.0, -7.0), (15.0, -7.0), (-6.0, 6.2), (16.0, 6.2)):
        place_aaa("fern_02", (fx, fy, 0.04), yaw=fx * 4.0, scale=0.85)
    place_aaa("modular_urban_apartments_facade", (0.0, -82.0, 0.0), yaw=0.0, scale=0.55)


def build_castle_plaza(rng, lk):
    """AAA Stone Castle Citadel Courtyard: modular_fort_01, castle door, iron gates, glowing fire pit & streetlamps."""
    is_night = bool(lk.get("night")) or lk.get("name") in ("moonlit", "sakura_dusk", "rainy_twilight")
    stone_floor = S.wet_puddle_mat("castle_puddle_cobble", tile=8.0, tint="#5f667c", tint_mix=0.45,
                                   puddle_scale=0.07, puddle_thresh=0.47) if lk.get("puddles") else S.tex_mat(
        "castle_cobble", "stone_tile", tile=8.0, tint="#7e8496", tint_mix=0.35, rough=0.68, normal=0.85)
    turf = S.tex_mat("castle_turf", "grass", tile=9.0, tint="#22382c" if is_night else "#3d6b34", tint_mix=0.55)
    S.plane("castle_ground", -900, -900, 900, 900, 0.0, turf)
    S.plane("castle_courtyard", -56, -42, 56, 48, 0.06, stone_floor)

    # Massive PBR Castle Keep backdrop pushed clear behind stage + grand arched Oak Castle Door + Iron Entry Gates
    place_aaa("modular_fort_01", (0.0, -112.0, 0.0), yaw=0.0, scale=0.55)
    place_aaa("large_castle_door", (0.0, -24.5, 0.08), yaw=0.0, scale=1.25)
    place_aaa("large_iron_gate", (-14.5, -23.0, 0.08), yaw=12.0, scale=1.15)
    place_aaa("large_iron_gate", (14.5, -23.0, 0.08), yaw=-12.0, scale=1.15)

    # Central stone fire pit & twin avenues of glowing cast-iron streetlamps
    place_aaa("stone_fire_pit", (0.0, -14.0, 0.06), yaw=0.0, scale=1.15)
    S.point((0.0, -14.0, 1.8), "#ff9e44", energy=220.0 if is_night else 110.0, radius=0.7)
    for lx in (-22.0, -10.5, 10.5, 22.0):
        street_lamp((lx, -18.0, 0.08), yaw=0.0, glow=is_night, energy=170.0)
        street_lamp((lx, 18.0, 0.08), yaw=180.0, glow=is_night, energy=155.0)

    # Distant atmospheric pines, sakura trees & mountains
    T = S.Batch("castle_nature")
    for (tx, ty) in ((-34.0, -20.0), (34.0, -20.0), (-38.0, 14.0), (38.0, 14.0)):
        S.organic_tree(T, tx, ty, 1.35, "sakura", rng)
    S.distant_mountains(T, bool(lk.get("night")), lk)
    S.lantern_string(T, (-10.5, -18.0, 11.2), (10.5, -18.0, 11.2), count=9, sag=0.9)
    T.build()
    for tx, ty, ts in ((-48.0, -28.0, 1.3), (48.0, -28.0, 1.3), (-44.0, 32.0, 1.4), (44.0, 32.0, 1.4)):
        place_aaa("island_tree_01", (tx, ty, 0.0), yaw=tx * 1.5, scale=ts, shadows=False)
    for fx, fy in ((-19.0, -21.0), (19.0, -21.0), (-26.0, 12.0), (26.0, 12.0)):
        place_aaa("fern_02", (fx, fy, 0.04), yaw=fx * 2.5, scale=0.9, shadows=False)


def build_town_square(rng, lk):
    """AAA Urban Downtown Plaza: apartment facades, fire escapes, coffee cart, outdoor dining & streetlamps."""
    is_night = bool(lk.get("night")) or lk.get("name") in ("sakura_dusk", "moonlit", "rainy_twilight", "dusk")
    walk = S.wet_puddle_mat("ts_puddle_walk", tile=7.5, tint="#aba2ba", tint_mix=0.35) if lk.get("puddles") else S.concrete_mat("ts_walk")
    road = S.wet_puddle_mat("ts_puddle_road", tile=10.0, tint="#3b3d4f", tint_mix=0.55) if lk.get("puddles") else S.asphalt_mat("ts_road")
    S.plane("ts_plaza", -900, -900, 900, 900, 0.0, walk)
    B = S.Batch("ts_road_markings")
    B.box((0.0, 26.0, 0.04), (900.0, 26.0, 0.08), road)
    for x in range(-120, 121, 14):
        B.box((x, 26.0, 0.09), (6.0, 0.5, 0.02), S.mat("ts_stripe", "#facc15", 0.55))
    B.box((0.0, -18.5, 5.2), (16.0, 0.4, 2.2), S.mat("ts_brand_bg", "#b91c1c", 0.45))
    B.build()
    import sets_school as _ss
    import settings as _settings_mod
    brand_txt = ((_settings_mod.load().get("branding") or {}).get("pizza_shop_name")) or "SHREESH PIZZA"
    _ss.text(brand_txt, (0.0, -18.2, 5.2), 1.45, "#fff8e8",
             rot=(math.radians(90), 0, math.radians(180)))

    # Surrounding multi-story brick urban street facades + wrought-iron fire escapes
    place_aaa("modular_urban_apartments_facade", (0.0, -34.0, 0.0), yaw=0.0, scale=0.55)
    place_aaa("modular_urban_apartments_facade", (-72.0, -24.0, 0.0), yaw=68.0, scale=0.52)
    place_aaa("modular_urban_apartments_facade", (72.0, -24.0, 0.0), yaw=-68.0, scale=0.52)
    place_aaa("modular_fire_escape", (-22.0, -21.5, 8.0), yaw=0.0, scale=0.65)
    place_aaa("modular_urban_apartments_facade", (0.0, 68.0, 0.0), yaw=180.0, scale=0.55)

    # Cozy outdoor cafe zone + glowing cast-iron streetlamps + park botanicals
    place_aaa("CoffeeCart_01", (-12.0, -14.0, 0.0), yaw=12.0, scale=1.05, occludable=True)
    place_aaa("CashRegister_01", (-12.0, -13.2, 3.25), yaw=12.0, scale=0.85)
    for tx in (8.0, 18.0):
        place_aaa("WoodenTable_02", (tx, -12.0, 0.0), yaw=0.0, scale=1.35, occludable=True)
        place_aaa("WoodenChair_01", (tx - 1.9, -12.0, 0.0), yaw=90.0, scale=0.85, occludable=True)
        place_aaa("WoodenChair_01", (tx + 1.9, -12.0, 0.0), yaw=-90.0, scale=0.85, occludable=True)
    for lx in (-28.0, -6.0, 16.0, 38.0):
        street_lamp((lx, 12.2, 0.0), yaw=180.0, glow=is_night, energy=165.0)
        street_lamp((lx, -16.5, 0.0), yaw=0.0, glow=is_night, energy=155.0)
    place_aaa("fire_hydrant", (22.0, 11.8, 0.0), yaw=0.0, scale=0.95)
    place_aaa("boombox", (11.5, -15.0, 0.0), yaw=-20.0, scale=1.1)

    T = S.Batch("ts_foliage")
    for (tx, ty) in ((-30.0, -10.0), (30.0, -10.0)):
        S.organic_tree(T, tx, ty, 1.35, "sakura", rng)
    S.distant_mountains(T, bool(lk.get("night")), lk)
    S.lantern_string(T, (-26.0, -15.0, 9.6), (26.0, -15.0, 9.6), count=13, sag=1.1)
    T.build()
    for tx, ty, ts in ((-42.0, 2.0, 1.25), (42.0, 2.0, 1.25)):
        place_aaa("island_tree_01", (tx, ty, 0.0), yaw=tx * 1.6, scale=ts)
    for px in (-22.0, -16.0, 12.0, 22.0):
        place_aaa("planter_box_01", (px, -17.5, 0.0), yaw=0.0, scale=1.1)


def _add_upright_disk(name, center, r, depth, mat, sides=48):
    """Create a vertical disk / stepped cylinder facing +Y (ideal for tower clock dials, bezels & rosettes)."""
    cx, cy, cz = center
    y0, y1 = cy - depth * 0.5, cy + depth * 0.5
    vs, fs = [], []
    for y in (y0, y1):
        for k in range(sides):
            a = 2 * math.pi * k / sides
            vs.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    for k in range(sides):
        k2 = (k + 1) % sides
        fs.append((k, k2, sides + k2, sides + k))
    fs.append(tuple(range(sides - 1, -1, -1)))
    fs.append(tuple(sides + k for k in range(sides)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _add_clock_bar(name, center, length, width, depth, angle_deg, mat):
    """Create a vertical bar rotated in the XZ wall plane (facing +Y; angle_deg=0 points straight up 12:00)."""
    cx, cy, cz = center
    ar = math.radians(angle_deg)
    ca, sa = math.cos(ar), math.sin(ar)
    hw, hd, hl = width * 0.5, depth * 0.5, length * 0.5
    # Local coords around pivot: horizontal x, depth y, vertical z in [-hl, +hl]
    corners = [(-hw, -hd, -hl), (hw, -hd, -hl), (hw, hd, -hl), (-hw, hd, -hl),
               (-hw, -hd, hl), (hw, -hd, hl), (hw, hd, hl), (-hw, hd, hl)]
    vs = []
    for lx, ly, lz in corners:
        rx = lx * ca - lz * sa
        rz = lx * sa + lz * ca
        vs.append((cx + rx, cy + ly, cz + rz))
    fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build_midnight_plaza(rng, lk):
    """AAA Ancient European Gothic Clocktower Square: ornate 11:59 astronomical clocktower, townhouses & cobblestone plaza."""
    cob = S.wet_puddle_mat("ny_puddle_cobble", tile=7.5, tint="#4c4a6b", tint_mix=0.40,
                           puddle_scale=0.07, puddle_thresh=0.47) if lk.get("puddles") else S.tex_mat(
        "ny_cobble", "stone_tile", tile=7.5, tint="#666385", tint_mix=0.38, rough=0.66, normal=0.85)
    S.plane("ny_ground", -900, -900, 900, 900, 0.0, cob)

    # Distant European citadel & enclosed historic townhouse facades framing the square
    place_aaa("modular_fort_01", (0.0, -118.0, 0.0), yaw=0.0, scale=0.60)
    place_aaa("modular_urban_apartments_facade", (-56.0, -28.0, 0.0), yaw=72.0, scale=0.56)
    place_aaa("modular_urban_apartments_facade", (56.0, -28.0, 0.0), yaw=-72.0, scale=0.56)
    place_aaa("modular_urban_apartments_facade", (-32.0, -38.0, 0.0), yaw=12.0, scale=0.52)
    place_aaa("modular_urban_apartments_facade", (32.0, -38.0, 0.0), yaw=-12.0, scale=0.52)
    place_aaa("modular_urban_apartments_facade", (0.0, 74.0, 0.0), yaw=180.0, scale=0.56)
    place_aaa("large_castle_door", (0.0, -25.6, 0.06), yaw=0.0, scale=1.28)
    place_aaa("large_iron_gate", (-14.8, -24.5, 0.06), yaw=14.0, scale=1.18)
    place_aaa("large_iron_gate", (14.8, -24.5, 0.06), yaw=-14.0, scale=1.18)

    # Ancient European Gothic Clocktower Architecture (weathered stone buttresses, spires & stained glass)
    B = S.Batch("eu_clocktower")
    stone_m = S.tex_mat("eu_tower_stone", "stone_tile", tile=3.5, tint="#3a3752", tint_mix=0.58, rough=0.76, normal=0.9)
    trim_stone = S.tex_mat("eu_tower_trim", "stone_tile", tile=2.5, tint="#524d6e", tint_mix=0.50, rough=0.68, normal=0.7)
    slate_m = S.tex_mat("eu_slate_roof", "roof", tile=3.0, tint="#1d253b", tint_mix=0.55, rough=0.58, normal=0.8)
    gold_m = S.mat("eu_gilded_gold", "#e0b34a", 0.24)
    bronze_m = S.mat("eu_dark_bronze", "#261f1a", 0.35)
    glass_amber = S.emit_mat("eu_glass_amber", "#fbbf24", strength=1.55)
    glass_blue = S.emit_mat("eu_glass_blue", "#818cf8", strength=1.25)
    dial_parchment = S.emit_mat("eu_dial_parchment", "#fef3c7", strength=1.35)

    # Stepped granite plinth, main gothic shaft & carved stone corner buttresses (y = -29.0)
    B.box((0.0, -29.0, 1.1), (16.4, 7.6, 2.2), trim_stone)
    B.box((0.0, -29.0, 12.6), (13.6, 5.8, 21.8), stone_m)
    for bx in (-6.6, -4.2, 4.2, 6.6):
        B.box((bx, -26.3, 12.0), (1.35, 1.4, 23.0), trim_stone)
        B.box((bx, -25.9, 5.5), (1.65, 1.65, 11.0), stone_m)
    # Horizontal carved stone stringcourse moldings & corbel cornices
    for cz, cw, cd in ((9.2, 14.8, 6.5), (11.4, 15.2, 6.8), (23.4, 15.6, 7.2), (29.8, 12.6, 6.2)):
        B.box((0.0, -29.0, cz), (cw, cd, 0.72), trim_stone)
        B.box((0.0, -29.0, cz + 0.45), (cw + 0.5, cd + 0.4, 0.26), gold_m)
    # Recessed gothic portal arch framing the oak door
    B.box((0.0, -25.9, 9.8), (8.2, 0.9, 1.1), trim_stone)
    B.box((-3.8, -25.9, 4.8), (1.4, 1.1, 9.4), trim_stone)
    B.box((3.8, -25.9, 4.8), (1.4, 1.1, 9.4), trim_stone)
    # Glowing stained-glass lancet windows flanking shaft & belfry gallery (z = 24..29)
    for wx in (-5.3, 5.3):
        B.box((wx, -26.05, 15.5), (1.1, 0.25, 4.4), bronze_m)
        B.box((wx, -25.98, 15.5), (0.76, 0.16, 4.0), glass_amber)
    B.box((0.0, -29.0, 26.6), (11.2, 5.0, 5.8), stone_m)
    for lx in (-3.4, 0.0, 3.4):
        B.box((lx, -26.45, 26.5), (1.6, 0.28, 3.8), bronze_m)
        B.box((lx, -26.36, 26.5), (1.2, 0.18, 3.4), glass_amber if lx == 0.0 else glass_blue)
    # Steep slate gothic central spire & 4 ornate corner turret pinnacles
    B.cone((0.0, -29.0, 30.0), 5.6, 0.28, 14.0, slate_m, sides=8, rot=math.radians(22.5))
    B.cone((0.0, -29.0, 44.0), 0.35, 0.04, 2.4, gold_m, sides=12)
    for px in (-5.6, 5.6):
        B.box((px, -26.3, 27.0), (1.8, 1.8, 6.4), trim_stone)
        B.cone((px, -26.3, 30.2), 1.35, 0.08, 5.6, slate_m, sides=6)
        B.cone((px, -26.3, 35.8), 0.18, 0.02, 1.1, gold_m, sides=8)
    # Low stone stage terrace curb cleanly integrated with the cobblestone plaza
    B.box((0.0, -14.5, 0.12), (24.0, 10.5, 0.24), trim_stone)
    B.build()

    # True vertical upright Gothic Astronomical Clock Dial at z=17.4 (facing +Y cleanly!)
    clock_c = (0.0, -25.85, 17.4)
    _add_upright_disk("eu_clock_case", (clock_c[0], clock_c[1] - 0.10, clock_c[2]), 4.95, 0.48, bronze_m, sides=48)
    _add_upright_disk("eu_clock_gold_ring", (clock_c[0], clock_c[1] + 0.02, clock_c[2]), 4.55, 0.34, gold_m, sides=48)
    _add_upright_disk("eu_clock_face", (clock_c[0], clock_c[1] + 0.12, clock_c[2]), 4.08, 0.18, dial_parchment, sides=48)
    _add_upright_disk("eu_clock_inner_ring", (clock_c[0], clock_c[1] + 0.20, clock_c[2]), 2.55, 0.08, bronze_m, sides=48)
    _add_upright_disk("eu_clock_inner_dial", (clock_c[0], clock_c[1] + 0.22, clock_c[2]), 2.38, 0.08, dial_parchment, sides=48)
    # 12 sculpted radial gold hour markers around the dial
    for hr in range(12):
        ang = -hr * 30.0
        rad = math.radians(ang)
        mx = clock_c[0] - math.sin(rad) * 3.45
        mz = clock_c[2] + math.cos(rad) * 3.45
        w_m = 0.28 if hr % 3 == 0 else 0.15
        l_m = 0.92 if hr % 3 == 0 else 0.65
        _add_clock_bar(f"eu_clk_tick_{hr}", (mx, clock_c[1] + 0.24, mz), l_m, w_m, 0.10, ang, bronze_m)
    # Ornate gilded hands locked at 11:59 (just before midnight strike) + central rosette boss
    _add_clock_bar("eu_clk_hour", (clock_c[0] + 0.62, clock_c[1] + 0.32, clock_c[2] + 0.92), 2.35, 0.32, 0.12, 32.0, bronze_m)
    _add_clock_bar("eu_clk_min", (clock_c[0] + 0.16, clock_c[1] + 0.38, clock_c[2] + 1.48), 3.45, 0.20, 0.12, 6.0, gold_m)
    _add_upright_disk("eu_clock_boss", (clock_c[0], clock_c[1] + 0.44, clock_c[2]), 0.42, 0.16, gold_m, sides=24)

    # Warm flickering European braziers, ornate iron streetlamps & cozy golden plaza illumination
    place_aaa("stone_fire_pit", (-11.2, -16.5, 0.06), yaw=0.0, scale=1.15)
    place_aaa("stone_fire_pit", (11.2, -16.5, 0.06), yaw=0.0, scale=1.15)
    S.point((-11.2, -16.5, 2.0), "#ff9e44", energy=220.0, radius=0.8)
    S.point((11.2, -16.5, 2.0), "#ff9e44", energy=220.0, radius=0.8)
    S.point((0.0, -21.5, 17.4), "#fde68a", energy=240.0, radius=1.4)
    # Soft front bounce fill so close-ups show 4-style eyes & bangs crisply while preserving moonlit gothic mood
    S.point((0.0, 9.5, 4.6), "#dde8ff", energy=115.0, radius=4.2)
    S.point((0.0, -0.5, 4.2), "#ffe6cc", energy=65.0, radius=3.8)
    for lx in (-22.0, -12.0, 12.0, 22.0):
        street_lamp((lx, -18.5, 0.06), yaw=0.0, glow=True, energy=175.0)
        street_lamp((lx, 18.5, 0.06), yaw=180.0, glow=True, energy=160.0)

    T = S.Batch("ny_foliage_lights")
    for (tx, ty) in ((-32.0, -18.0), (32.0, -18.0), (-36.0, 16.0), (36.0, 16.0)):
        S.organic_tree(T, tx, ty, 1.38, "sakura", rng)
    S.distant_mountains(T, True, lk)
    S.lantern_string(T, (-22.0, -18.5, 11.4), (22.0, -18.5, 11.4), count=13, sag=1.2)
    S.lantern_string(T, (-12.0, -18.5, 11.4), (12.0, 18.5, 11.4), count=11, sag=1.4)
    S.lantern_string(T, (12.0, -18.5, 11.4), (-12.0, 18.5, 11.4), count=11, sag=1.4)
    T.build()
    for fx, fy, fs in ((-44.0, -26.0, 1.3), (44.0, -26.0, 1.3), (-42.0, 30.0, 1.35), (42.0, 30.0, 1.35)):
        place_aaa("island_tree_01", (fx, fy, 0.0), yaw=fx * 2.1, scale=fs, shadows=False)
    for px in (-18.0, 18.0):
        place_aaa("planter_box_01", (px, -19.0, 0.06), yaw=0.0, scale=1.05)


def build_citadel_bastion(rng, lk):
    """AAA Cliffside Citadel Bastion, Snowy Alpine Ridge & Orbital Horizon (R2 Unlimited Aura)."""
    cob = S.wet_puddle_mat("cb_puddle_cobble", tile=7.5, tint="#585270", tint_mix=0.38,
                           puddle_scale=0.07, puddle_thresh=0.47) if lk.get("puddles") else S.tex_mat(
        "cb_cobble", "stone_tile", tile=7.5, tint="#736c8a", tint_mix=0.36, rough=0.66, normal=0.85)
    turf = S.tex_mat("cb_turf", "grass", tile=9.0, tint="#35583a", tint_mix=0.48)
    S.plane("cb_ground", -900, -900, 900, 900, 0.0, turf)
    S.plane("cb_terrace", -52, -32, 52, 42, 0.06, cob)

    # Grand stone fortress keep backdrop + carved bastion entrance portal + wrought iron gates
    place_aaa("modular_fort_01", (0.0, -108.0, 0.0), yaw=0.0, scale=0.56)
    place_aaa("large_castle_door", (0.0, -25.2, 0.08), yaw=0.0, scale=1.25)
    place_aaa("large_iron_gate", (-14.5, -24.2, 0.08), yaw=12.0, scale=1.16)
    place_aaa("large_iron_gate", (14.5, -24.2, 0.08), yaw=-12.0, scale=1.16)
    place_aaa("modular_urban_apartments_facade", (-66.0, -26.0, 0.0), yaw=74.0, scale=0.52)
    place_aaa("modular_urban_apartments_facade", (66.0, -26.0, 0.0), yaw=-74.0, scale=0.52)

    B = S.Batch("cb_bastion_masonry")
    stone_m = S.tex_mat("cb_stone", "stone_tile", tile=3.6, tint="#48425e", tint_mix=0.50, rough=0.72, normal=0.85)
    trim_m = S.tex_mat("cb_trim", "stone_tile", tile=2.5, tint="#696082", tint_mix=0.45, rough=0.64, normal=0.7)
    gold_m = S.mat("cb_gold", "#e5b84b", 0.20, metal=0.92)
    bronze_m = S.mat("cb_bronze", "#3a2c22", 0.28, metal=0.88)
    snow_m = S.mat("cb_snow_cap", "#eef2ff", 0.65)

    # Carved cliffside parapet battlements & flanking sculpted stone/bronze pillars (ZERO neon banners/strips)
    B.box((0.0, -27.5, 4.2), (38.0, 4.2, 8.4), stone_m)
    B.box((0.0, -27.5, 8.6), (39.0, 4.6, 0.6), trim_m)
    for bx in range(-18, 19, 6):
        B.box((float(bx), -26.8, 10.2), (2.4, 2.6, 2.8), trim_m)
    for px in (-18.5, 18.5):
        B.box((px, -14.0, 6.0), (2.6, 2.6, 12.0), stone_m)
        B.box((px, -14.0, 12.2), (3.1, 3.1, 0.6), gold_m)
        B.box((px, -14.0, 9.2), (2.8, 2.8, 0.45), bronze_m)
    # Snow-capped jagged alpine canyon peaks along distant horizon
    for mx, my, mr, mh in ((-85.0, -145.0, 38.0, 56.0), (88.0, -145.0, 42.0, 62.0), (-42.0, -165.0, 44.0, 68.0), (45.0, -165.0, 40.0, 60.0), (0.0, -185.0, 48.0, 74.0)):
        B.cone((mx, my, 0.0), mr, mr * 0.28, mh * 0.72, stone_m, sides=7, rot=mx * 0.1)
        B.cone((mx, my, mh * 0.72), mr * 0.28, 0.0, mh * 0.28, snow_m, sides=7, rot=mx * 0.1)
    B.build()

    # Warm flickering bastion braziers, ornate iron streetlamps & soft silver face bounce fill
    place_aaa("stone_fire_pit", (-11.5, -16.0, 0.06), yaw=0.0, scale=1.15)
    place_aaa("stone_fire_pit", (11.5, -16.0, 0.06), yaw=0.0, scale=1.15)
    S.point((-11.5, -16.0, 2.0), "#ff9e44", energy=220.0, radius=0.8)
    S.point((11.5, -16.0, 2.0), "#ff9e44", energy=220.0, radius=0.8)
    S.point((0.0, 9.5, 4.8), "#e0e7ff", energy=110.0, radius=4.2)
    for lx in (-22.0, -10.5, 10.5, 22.0):
        street_lamp((lx, -17.5, 0.06), yaw=0.0, glow=True, energy=165.0)
        street_lamp((lx, 17.5, 0.06), yaw=180.0, glow=True, energy=150.0)

    T = S.Batch("cb_foliage_lights")
    for (tx, ty) in ((-30.0, -15.0), (30.0, -15.0), (-34.0, 14.0), (34.0, 14.0)):
        S.organic_tree(T, tx, ty, 1.38, "sakura", rng)
    S.distant_mountains(T, bool(lk.get("night")), lk)
    S.lantern_string(T, (-22.0, -17.5, 11.2), (22.0, -17.5, 11.2), count=13, sag=1.2)
    T.build()
    for fx, fy, fs in ((-44.0, -24.0, 1.3), (44.0, -24.0, 1.3), (-42.0, 28.0, 1.35), (42.0, 28.0, 1.35)):
        place_aaa("island_tree_01", (fx, fy, 0.0), yaw=fx * 1.9, scale=fs, shadows=False)
    for px in (-18.0, 18.0):
        place_aaa("planter_box_01", (px, -18.5, 0.06), yaw=0.0, scale=1.05)


def build_crown_arena(rng, lk):
    """AAA Crown Boxing Hall & Underground Steel Cage Pit (R3 — zero neon banners, PBR leather/brass/brick)."""
    floor_m = S.wet_puddle_mat("ca_concrete", tile=6.5, tint="#3f3a46", tint_mix=0.45,
                               puddle_scale=0.08, puddle_thresh=0.48) if lk.get("puddles") else S.concrete_mat("ca_floor")
    canvas_m = S.tex_mat("ca_canvas", "concrete", tile=5.0, tint="#cbd5e1", tint_mix=0.58, rough=0.78)
    brick_w = S.tex_mat("ca_brick", "stone_tile", tile=14.0, tint="#3a2826", tint_mix=0.62, rough=0.78, normal=0.85)
    oak_m = S.tex_mat("ca_oak", "wood", tile=3.5, tint="#5c3a21", tint_mix=0.45, rough=0.62)
    steel_m = S.mat("ca_steel", "#334155", 0.25, metal=0.90)
    brass_m = S.mat("ca_brass", "#d4af37", 0.20, metal=0.94)
    red_leather = S.mat("ca_red_rope", "#991b1b", 0.42)
    navy_leather = S.mat("ca_navy", "#1e293b", 0.48)
    warm_lamp = S.emit_mat("ca_lamp", "#ffe4a8", strength=2.4)

    S.plane("ca_ground", -900, -900, 900, 900, 0.0, floor_m)
    # Main Boxing Canvas Stage flush at z=0.05 (zero step height collisions) & rich spectator hall perimeter
    B = S.Batch("ca_hall_architecture")
    B.box((0.0, -4.5, 0.03), (30.0, 23.0, 0.06), canvas_m)
    for sx, sw, sd in ((0.0, 31.6, 0.65),):
        B.box((sx, -16.2, 0.14), (sw, sd, 0.28), red_leather)
    for sx in (-16.0, 16.0):
        B.box((sx, -4.5, 0.14), (0.65, 24.0, 0.28), red_leather)

    # Four sculpted brass corner posts + padded turnbuckles at y=-16.0 & y=+8.5 (wide clearance so cameras never clip!)
    for cx, cy in ((-15.5, -16.0), (15.5, -16.0), (-15.5, 8.5), (15.5, 8.5)):
        B.cone((cx, cy, 3.0), 0.36, 0.32, 6.0, brass_m, sides=16)
        B.box((cx, cy, 3.2), (0.72, 0.72, 3.6), red_leather if cx < 0 else navy_leather)
    # Back (-Y) and side (X=+-15.5) taut crimson braided ropes (front +Y stays completely clear for low/close cameras!)
    for rz in (1.7, 3.0, 4.3):
        B.box((0.0, -16.0, rz), (30.8, 0.14, 0.14), red_leather)
        B.box((-15.5, -3.75, rz), (0.14, 24.4, 0.14), red_leather)
        B.box((15.5, -3.75, rz), (0.14, 24.4, 0.14), red_leather)

    # Arena weathered brick perimeter back wall, tiered oak grandstands, steel rafters & warm hanging tungsten shades
    B.box((0.0, -34.0, 12.0), (88.0, 3.2, 24.0), brick_w)
    B.box((-44.0, -6.0, 12.0), (3.2, 64.0, 24.0), brick_w)
    B.box((44.0, -6.0, 12.0), (3.2, 64.0, 24.0), brick_w)
    for tier in range(3):
        B.box((0.0, -25.0 - tier * 2.5, 1.4 + tier * 2.2), (62.0, 2.4, 1.8), oak_m)
    for rx in (-24.0, -8.0, 8.0, 24.0):
        B.box((rx, -10.0, 21.5), (0.85, 48.0, 1.2), steel_m)
    for lx in (-12.0, 0.0, 12.0):
        B.cone((lx, -4.0, 19.6), 1.4, 0.4, 1.2, steel_m, sides=16)
        B.cone((lx, -4.0, 18.9), 0.72, 0.72, 0.28, warm_lamp, sides=16)
    # Hanging heavy leather punching bag in rear left underground cage zone
    B.cone((-18.5, -16.5, 11.2), 0.08, 0.08, 9.0, steel_m, sides=8)
    B.cone((-18.5, -16.5, 5.2), 1.25, 1.25, 5.4, red_leather, sides=18)
    B.build()

    # AAA Chainlink Pit Fences, Brick Urban Doorway & Kitchen Table Background Vignettes
    for fx, fy, yaw in ((-22.0, -18.5, 18.0), (-14.0, -21.5, 0.0), (14.5, -21.5, 0.0), (22.5, -18.5, -18.0)):
        place_aaa("modular_chainlink_fence", (fx, fy, 0.06), yaw=yaw, scale=0.95)
    place_aaa("large_castle_door", (0.0, -32.0, 0.06), yaw=0.0, scale=1.18)
    place_aaa("modular_urban_apartments_facade", (-58.0, -32.0, 0.0), yaw=74.0, scale=0.52)
    place_aaa("modular_urban_apartments_facade", (58.0, -32.0, 0.0), yaw=-74.0, scale=0.52)
    place_aaa("WoodenTable_02", (20.5, -16.5, 0.06), yaw=-15.0, scale=1.15)

    # Strong 3-point HBO Championship Arena Spotlights + Rim Backlights + Clean Front Fill
    S.point((0.0, -2.5, 15.5), "#fff4dc", energy=720.0, radius=3.2)
    S.point((-10.5, -12.0, 12.5), "#ffb36b", energy=420.0, radius=2.6)
    S.point((10.5, -12.0, 12.5), "#ffb36b", energy=420.0, radius=2.6)
    S.point((0.0, 10.5, 5.8), "#eef2ff", energy=280.0, radius=4.8)
    S.point((-6.5, 6.5, 5.2), "#fde68a", energy=140.0, radius=3.5)
    street_lamp((-26.0, -14.0, 0.06), yaw=35.0, glow=True, energy=160.0)
    street_lamp((26.0, -14.0, 0.06), yaw=-35.0, glow=True, energy=160.0)

    T = S.Batch("ca_foliage")
    S.distant_mountains(T, True, lk)
    T.build()


def _realistic_building(B, mats, cx, cy, w, d, floors=3, wall_m=None, roof_m=None,
                        front="s", awning_col=None, bay_step=10.5, seed=7):
    """Build complete 4-sided realistic multi-story architecture: granite plinth, brick/plaster facade,
    corner pilasters, floor cornices, recessed multi-pane lit/reflective windows, mahogany storefronts,
    projecting cafe awnings, stepped pitched hipped shingle roof, brick chimney & rooftop detail."""
    import random as _r
    rng = _r.Random(seed + int(cx * 3 + cy * 5))
    floor_h = 6.6
    h = max(12.0, floors * floor_h)
    wm = wall_m or mats["brick_red"]
    rm = roof_m or mats["roof_slate"]
    trim = mats["limestone"]
    plinth = mats["granite"]
    bronze = mats["bronze"]
    gl_dark = mats["glass_dark"]
    gl_warm = mats["glass_warm"]
    wood = mats["mahogany"]

    # 1. Granite plinth base + water-table ledge + textured exterior walls
    B.box((cx, cy, 0.9), (w + 1.1, d + 1.1, 1.8), plinth)
    B.box((cx, cy, 1.9), (w + 1.4, d + 1.4, 0.35), trim)
    B.box((cx, cy, 1.8 + h * 0.5), (w, d, h), wm)

    # 2. Corner pilasters + floor belt cornices + overhanging top roofline entablature
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box((cx + sx * (w * 0.5 - 0.35), cy + sy * (d * 0.5 - 0.35), 1.8 + h * 0.5),
                  (1.5, 1.5, h + 0.3), trim)
    for fl in range(1, floors + 1):
        cz = 1.8 + fl * floor_h
        is_top = (fl == floors)
        B.box((cx, cy, cz), (w + (1.3 if is_top else 0.75), d + (1.3 if is_top else 0.75),
                             0.78 if is_top else 0.42), trim)
    # Overhanging roof eave soffit cornice
    B.box((cx, cy, 1.8 + h + 0.55), (w + 2.0, d + 2.0, 0.55), trim)

    # 3. Recessed multi-pane windows on ALL 4 sides (North, South, East, West)
    def _add_window_x(wx, wy, wz, side_y, is_warm):
        s_y = wy + side_y * 0.14
        B.box((wx, s_y + side_y * 0.18, wz - 1.75), (3.8, 0.58, 0.30), trim)     # projecting stone sill
        B.box((wx, s_y + side_y * 0.14, wz + 1.80), (3.9, 0.50, 0.36), trim)     # upper stone lintel
        B.box((wx, s_y, wz), (3.4, 0.24, 3.3), bronze)                           # bronze casing frame
        B.box((wx, s_y + side_y * 0.08, wz), (2.95, 0.14, 2.85), gl_warm if is_warm else gl_dark)
        B.box((wx, s_y + side_y * 0.15, wz), (0.14, 0.10, 2.9), bronze)          # vertical mullion
        B.box((wx, s_y + side_y * 0.15, wz + 0.22), (3.0, 0.10, 0.14), bronze)   # transom bar

    def _add_window_y(wx, wy, wz, side_x, is_warm):
        s_x = wx + side_x * 0.14
        B.box((s_x + side_x * 0.18, wy, wz - 1.75), (0.58, 3.8, 0.30), trim)
        B.box((s_x + side_x * 0.14, wy, wz + 1.80), (0.50, 3.9, 0.36), trim)
        B.box((s_x, wy, wz), (0.24, 3.4, 3.3), bronze)
        B.box((s_x + side_x * 0.08, wy, wz), (0.14, 2.95, 2.85), gl_warm if is_warm else gl_dark)
        B.box((s_x + side_x * 0.15, wy, wz), (0.10, 0.14, 2.9), bronze)
        B.box((s_x + side_x * 0.15, wy, wz + 0.22), (0.10, 3.0, 0.14), bronze)

    nx = max(2, int((w - 6.0) // bay_step))
    ny = max(2, int((d - 6.0) // bay_step))
    xs = [cx - (w - 9.0) * 0.5 + (w - 9.0) * (k / max(1, nx - 1)) for k in range(nx)]
    ys = [cy - (d - 9.0) * 0.5 + (d - 9.0) * (k / max(1, ny - 1)) for k in range(ny)]

    for fl in range(floors):
        wz = 1.8 + fl * floor_h + 3.4
        for idx_x, wx in enumerate(xs):
            for side_nm, side_y in (("s", -1), ("n", 1)):
                if fl == 0 and side_nm == front and abs(wx - cx) < 4.5:
                    continue  # leave center bay for grand entrance portal
                _add_window_x(wx, cy + side_y * (d * 0.5), wz, side_y, rng.random() < (0.65 if fl == 0 else 0.40))
        for idx_y, wy in enumerate(ys):
            for side_nm, side_x in (("w", -1), ("e", 1)):
                if fl == 0 and side_nm == front and abs(wy - cy) < 4.5:
                    continue
                _add_window_y(cx + side_x * (w * 0.5), wy, wz, side_x, rng.random() < (0.65 if fl == 0 else 0.40))

    # 4. Grand Entrance Portal, Stone Stoop Steps & Optional Cafe Awning on `front`
    awn_m = mats["awn_red"] if awning_col == "red" else (
        mats["awn_navy"] if awning_col == "navy" else (mats["awn_green"] if awning_col == "green" else None)
    )
    if front in ("s", "n"):
        sy = -1 if front == "s" else 1
        ey = cy + sy * (d * 0.5)
        B.box((cx, ey + sy * 0.9, 0.35), (7.6, 2.2, 0.7), plinth)             # entrance stoop step
        B.box((cx, ey + sy * 0.16, 3.6), (6.4, 0.55, 5.4), trim)              # carved stone surround
        B.box((cx, ey + sy * 0.25, 3.3), (5.0, 0.28, 4.7), wood)              # twin mahogany doors
        B.box((cx, ey + sy * 0.40, 3.3), (0.22, 0.16, 4.6), bronze)           # center astragal + hardware
        B.box((cx, ey + sy * 0.32, 6.2), (6.8, 0.70, 0.55), trim)             # pediment header
        if awn_m is not None:
            B.box((cx, ey + sy * 1.45, 5.65), (min(w * 0.72, 26.0), 2.8, 0.32), awn_m)
            for ax in (-min(w * 0.30, 10.0), 0.0, min(w * 0.30, 10.0)):
                B.box((cx + ax, ey + sy * 1.45, 5.50), (0.22, 2.8, 0.22), trim)
    else:
        sx = -1 if front == "w" else 1
        ex = cx + sx * (w * 0.5)
        B.box((ex + sx * 0.9, cy, 0.35), (2.2, 7.6, 0.7), plinth)
        B.box((ex + sx * 0.16, cy, 3.6), (0.55, 6.4, 5.4), trim)
        B.box((ex + sx * 0.25, cy, 3.3), (0.28, 5.0, 4.7), wood)
        B.box((ex + sx * 0.40, cy, 3.3), (0.16, 0.22, 4.6), bronze)
        B.box((ex + sx * 0.32, cy, 6.2), (0.70, 6.8, 0.55), trim)
        if awn_m is not None:
            B.box((ex + sx * 1.45, cy, 5.65), (2.8, min(d * 0.72, 26.0), 0.32), awn_m)

    # 5. Stepped Pitched Hipped Shingle Roof + Brick Chimney Stack + Rooftop Skylights (ZERO flat slabs!)
    rz0 = 1.8 + h + 0.85
    steps = 5
    roof_h = min(w, d) * 0.26
    roof_h = max(4.2, min(8.2, roof_h))
    sh = roof_h / steps
    for st_i in range(steps):
        u = st_i / steps
        inset = u * min(w, d) * 0.38
        B.box((cx, cy, rz0 + (st_i + 0.5) * sh), (max(2.5, w + 1.4 - inset), max(2.5, d + 1.4 - inset), sh + 0.04), rm)
    # Gilded ridge crest + brick chimney stack w/ terracotta flue pot + bronze HVAC louver box
    ridge_w = max(2.2, w - d * 0.5) if w >= d else 1.4
    ridge_d = 1.4 if w >= d else max(2.2, d - w * 0.5)
    B.box((cx, cy, rz0 + roof_h + 0.25), (ridge_w, ridge_d, 0.48), trim)
    ch_x = cx - w * 0.26
    ch_y = cy + d * 0.18
    B.box((ch_x, ch_y, rz0 + roof_h * 0.85), (2.6, 2.6, roof_h * 0.95), mats["brick_red"])
    B.box((ch_x, ch_y, rz0 + roof_h * 1.35), (3.0, 3.0, 0.45), trim)
    B.box((cx + w * 0.22, cy - d * 0.16, rz0 + roof_h * 0.70), (3.4, 2.8, 1.5), bronze)


def build_living_world(extra_districts=None, glow=True, prom_pad=False, rng_seed=2027, include_lamps_lights=True):
    """Unified, ultra-realistic 11-district Shxeesh Living World shared cleanly across World Map Atlas,
    World Walkthrough showcase, and urban exterior shots (textured grass/dirt/cement/cobblestone/brick/roofs/roads)."""
    import random as _r
    rng = _r.Random(rng_seed)

    # Multi-layered Box-Projected CC0 PBR Materials (crisp on horizontal ground, vertical facades & sloped roofs)
    grass_m = S.tex_mat("wl_grass", "grass", tile=8.5, tint="#2d6e32", tint_mix=0.54, bright=0.94, rough=0.88, normal=0.85)
    dirt_m = S.dirt_mat("wl_dirt", tint="#4c311f")
    road_m = S.wet_puddle_mat("wl_road", prefix="asphalt", tile=10.5, tint="#2b2d36",
                              tint_mix=0.45, puddle_scale=0.06, puddle_thresh=0.52) if glow else S.tex_mat(
        "wl_road", "asphalt", tile=10.0, tint="#2c2f38", tint_mix=0.40, bright=0.88, rough=0.72, normal=0.65)
    cement_m = S.tex_mat("wl_cement", "concrete", tile=9.0, tint="#cfc9be", tint_mix=0.35, bright=1.02, rough=0.84, normal=0.68)
    joint_m = S.mat("wl_joint", "#7d7973", 0.92)
    curb_m = S.pbr_mat("wl_curb", "concrete", tile=6.0, tint="#e2ddd3", tint_mix=0.48, rough_mult=0.85, normal=0.72)
    cob_m = S.pbr_mat("wl_cobble", "stone_tile", tile=8.0, tint="#8c8899", tint_mix=0.35, rough_mult=0.78, normal=0.88)
    brick_red = S._brick_mat("wl_brick_red", "#9e3f32", "#843025", "#dfd5c9", scale=1.35)
    brick_dark = S._brick_mat("wl_brick_dk", "#475569", "#334155", "#cbd5e1", scale=1.35)
    plaster_cream = S.pbr_mat("wl_plaster_cream", "plaster", tile=10.0, tint="#eae0cf", tint_mix=0.65, rough_mult=0.90, normal=0.55)
    plaster_warm = S.pbr_mat("wl_plaster_warm", "plaster", tile=10.0, tint="#d8bea2", tint_mix=0.65, rough_mult=0.88, normal=0.55)
    roof_slate = S.pbr_mat("wl_roof_slate", "roof", tile=6.5, tint="#2d364a", tint_mix=0.58, rough_mult=0.82, normal=0.82)
    roof_terra = S.pbr_mat("wl_roof_terra", "roof", tile=6.5, tint="#924134", tint_mix=0.62, rough_mult=0.82, normal=0.82)
    limestone = S.pbr_mat("wl_limestone", "concrete", tile=8.0, tint="#e5dfd3", tint_mix=0.55, rough_mult=0.75, normal=0.55)
    granite = S.pbr_mat("wl_granite", "stone_tile", tile=7.0, tint="#585d6b", tint_mix=0.50, rough_mult=0.85, normal=0.85)
    mahogany = S.pbr_mat("wl_mahogany", "wood", tile=4.5, tint="#5c331c", tint_mix=0.55, rough_mult=0.55, normal=0.65)
    patio_wood = S.wood_floor_mat("wl_patio_wood", tile=7.5, tint="#8f5c38", tint_mix=0.35, rough_mult=0.62)
    bronze = S.mat("wl_bronze", "#27272a", 0.30, metal=0.88)
    gold_m = S.mat("wl_gold", "#e5b84b", 0.20, metal=0.94)
    glass_dark = S.mat("wl_glass_dk", "#16293d", 0.05, spec=0.92, coat=0.85)
    glass_warm = S.emit_mat("wl_glass_warm", "#ffd684", 1.15 if glow else 0.35)
    water_m = S.mat("wl_water", "#2b8fc7", 0.04, spec=0.95, coat=0.9)
    hedge_m = S.tex_mat("wl_hedge", "grass", tile=2.5, tint="#24522a", tint_mix=0.62, rough=0.86, normal=0.9)
    court_m = S.tex_mat("wl_court", "concrete", tile=6.0, tint="#255a8c", tint_mix=0.68, rough=0.64, normal=0.45)
    track_m = S.tex_mat("wl_track", "concrete", tile=5.5, tint="#a63e34", tint_mix=0.68, rough=0.76, normal=0.65)
    stripe_m = S.mat("wl_yellow", "#f2c230", 0.45)
    white_m = S.mat("wl_white", "#f4f4f0", 0.50)

    mats = dict(
        brick_red=brick_red, brick_dark=brick_dark, plaster_cream=plaster_cream, plaster_warm=plaster_warm,
        roof_slate=roof_slate, roof_terra=roof_terra, limestone=limestone, granite=granite,
        mahogany=mahogany, bronze=bronze, gold_m=gold_m, glass_dark=glass_dark, glass_warm=glass_warm,
        awn_red=S.mat("wl_awn_red", "#991b1b", 0.65), awn_navy=S.mat("wl_awn_navy", "#1e3a8a", 0.65),
        awn_green=S.mat("wl_awn_green", "#166534", 0.65),
    )

    S.plane("wl_ground", -680, -680, 680, 680, 0.0, grass_m)
    B = S.Batch("wl_city_grid")

    # 1. Multi-layer Realistic Streets: Raised Curbs, Scored Cement Sidewalks, Cast-Iron Storm Drains, Asphalt & Crosswalks
    B.box((0, 0, 0.04), (448.0, 24.0, 0.08), cement_m)       # sidewalk base top=0.08
    B.box((0, 0, 0.04), (24.0, 448.0, 0.08), cement_m)
    B.box((0, 0, 0.055), (448.0, 16.0, 0.09), road_m)        # dark asphalt road top=0.10 (above sidewalk base, framed by curbs top=0.24!)
    B.box((0, 0, 0.055), (16.0, 448.0, 0.09), road_m)
    for ring_c in (-74.0, 74.0):
        B.box((0, ring_c, 0.04), (336.0, 15.6, 0.08), cement_m)
        B.box((ring_c, 0, 0.04), (15.6, 336.0, 0.08), cement_m)
        B.box((0, ring_c, 0.055), (336.0, 10.0, 0.09), road_m)
        B.box((ring_c, 0, 0.055), (10.0, 336.0, 0.09), road_m)
        for side in (-1, 1):
            B.box((0, ring_c + side * 5.2, 0.12), (336.0, 0.48, 0.24), curb_m)
            B.box((ring_c + side * 5.2, 0, 0.12), (0.48, 336.0, 0.24), curb_m)
    # Main avenue granite curbs & cement expansion joints + gutter storm grates
    for k in range(-210, 211, 12):
        if abs(k) > 36:
            B.box((k, 0, 0.108), (5.5, 0.36, 0.02), stripe_m)
            B.box((0, k, 0.108), (0.36, 5.5, 0.02), stripe_m)
            for sgn in (-1, 1):
                B.box((k, sgn * 10.0, 0.088), (0.14, 4.0, 0.015), joint_m)
                B.box((sgn * 10.0, k, 0.088), (4.0, 0.14, 0.015), joint_m)
    for side in (-1, 1):
        for seg0, seg1 in ((-224.0, -82.0), (-66.0, -34.0), (34.0, 66.0), (82.0, 224.0)):
            ln = seg1 - seg0
            mid = 0.5 * (seg0 + seg1)
            B.box((mid, side * 8.2, 0.12), (ln, 0.52, 0.24), curb_m)
            B.box((side * 8.2, mid, 0.12), (0.52, ln, 0.24), curb_m)
    for d_off in (-34.0, 34.0, -74.0, 74.0):
        for cw in range(-6, 7, 3):
            B.box((d_off, cw, 0.11), (4.2, 1.25, 0.02), white_m)
            B.box((cw, d_off, 0.11), (1.25, 4.2, 0.02), white_m)
        for sx in (-6.6, 6.6):
            B.box((d_off, sx, 0.105), (1.8, 1.1, 0.03), bronze)
        B.cone((d_off + 3.0, 3.0, 0.10), 1.05, 1.05, 0.025, bronze, sides=16)

    # 2. Central Fountain Plaza (0, 0) + Soil/Mulch Tree Basins + Promenade
    B.cone((0, 0, 0.06), 36.0, 36.0, 0.12, cob_m, sides=48)       # cobblestone plaza top=0.18
    if prom_pad:
        B.box((0, 24.5, 0.10), (44.0, 12.0, 0.18), cob_m)
    B.cone((0, 0, 0.18), 10.6, 10.2, 0.50, limestone, sides=36)    # rim top=0.68
    B.cone((0, 0, 0.22), 8.9, 8.9, 0.52, water_m, sides=36)        # water basin top=0.74 (cleanly inside!)
    B.cone((0, 0, 0.72), 3.4, 2.2, 2.2, limestone, sides=24)
    B.cone((0, 0, 2.8), 1.4, 0.6, 1.2, limestone, sides=20)
    for ang_i in range(8):
        ang = math.radians(ang_i * 45 + 22.5)
        hx, hy = math.cos(ang) * 24.5, math.sin(ang) * 24.5
        if prom_pad and hy > 14.0 and abs(hx) < 22.0:
            continue  # keep North promenade clear for 10-cast lineup & cameras!
        B.box((hx, hy, 0.20), (4.8, 2.4, 0.40), granite)
        B.box((hx, hy, 0.42), (4.3, 1.9, 0.14), dirt_m)
        B.box((hx, hy, 0.78), (3.8, 1.5, 0.65), hedge_m)

    # Helper: textured dirt ring + granite curb around roadside/park trees so no tree sticks bare out of grass
    def _tree_well(tx, ty, r=2.6):
        B.cone((tx, ty, 0.08), r + 0.35, r + 0.35, 0.18, granite, sides=16)
        B.cone((tx, ty, 0.16), r, r, 0.14, dirt_m, sides=16)

    # 3. North: Citadel Hill (0, 128)
    B.box((0, 128, 0.06), (94.0, 96.0, 0.12), cob_m)
    B.box((-44, 128, 2.2), (4.6, 88.0, 4.4), granite)
    B.box((44, 128, 2.2), (4.6, 88.0, 4.4), granite)
    B.box((-44, 128, 4.6), (5.2, 89.0, 0.55), limestone)
    B.box((44, 128, 4.6), (5.2, 89.0, 0.55), limestone)

    # 4. West: Shreesh Academy Campus (-128, 0) — Heritage Crimson Brick University Halls
    B.box((-128, 0, 0.05), (96.0, 84.0, 0.10), cement_m)
    B.box((-128, 0, 0.07), (52.0, 42.0, 0.10), cob_m)
    _realistic_building(B, mats, -134, 34, 62.0, 22.0, floors=3, wall_m=brick_red, roof_m=roof_slate, front="s", seed=11)
    _realistic_building(B, mats, -164, -2, 24.0, 68.0, floors=3, wall_m=brick_red, roof_m=roof_slate, front="e", seed=12)
    _realistic_building(B, mats, -134, -34, 52.0, 18.0, floors=2, wall_m=brick_red, roof_m=roof_slate, front="n", seed=13)

    # 5. East: Shxeesh Manor Estate (128, 0) — Cream Stucco Villa + Terracotta Shingle Roofs + Wood Deck + Pool
    B.box((128, 0, 0.05), (98.0, 84.0, 0.10), patio_wood)
    B.box((128, -8, 0.07), (78.0, 48.0, 0.10), cob_m)
    _realistic_building(B, mats, 128, 34, 68.0, 22.0, floors=3, wall_m=plaster_cream, roof_m=roof_terra, front="s", seed=21)
    _realistic_building(B, mats, 166, -2, 22.0, 64.0, floors=3, wall_m=plaster_cream, roof_m=roof_terra, front="w", seed=22)
    B.box((112, -26, 0.10), (24.5, 12.5, 0.12), limestone)
    B.box((112, -26, 0.15), (21.5, 9.5, 0.08), water_m)

    # 6. South: Downtown & Cafe Strip (0, -132) — 4-Floor Brick Brownstones w/ Burgundy & Navy Awnings (raised cobblestone plaza z_top=0.13)
    B.box((0, -132, 0.065), (120.0, 84.0, 0.13), cob_m)
    _realistic_building(B, mats, 0, -162, 86.0, 24.0, floors=4, wall_m=brick_red, roof_m=roof_slate, front="n", awning_col="red", seed=31)
    _realistic_building(B, mats, -58, -128, 22.0, 58.0, floors=3, wall_m=plaster_warm, roof_m=roof_terra, front="e", awning_col="navy", seed=32)
    _realistic_building(B, mats, 58, -128, 22.0, 58.0, floors=3, wall_m=brick_dark, roof_m=roof_slate, front="w", awning_col="green", seed=33)

    # 7. NW: Blossom Park (-126, 126) — Dirt Soil Planters, Pond Curb & Timber Bridge
    B.box((-126, 126, 0.04), (92.0, 92.0, 0.08), grass_m)
    B.cone((-126, 126, 0.06), 30.0, 30.0, 0.12, cob_m, sides=40)       # top=0.18
    B.cone((-126, 126, 0.16), 19.2, 18.8, 0.20, granite, sides=36)    # rim top=0.36
    B.cone((-126, 126, 0.18), 17.5, 17.5, 0.22, water_m, sides=36)    # water top=0.40 cleanly visible!
    B.box((-126, 108, 0.42), (8.0, 22.0, 0.18), patio_wood)           # oak bridge spanning pond cleanly above water
    B.box((-129.8, 108, 1.05), (0.35, 22.0, 1.15), mahogany)
    B.box((-122.2, 108, 1.05), (0.35, 22.0, 1.15), mahogany)
    B.box((-98, 126, 0.08), (12.0, 74.0, 0.10), patio_wood)
    for hx, hy in ((-162, 86), (-90, 86), (-162, 162), (-90, 162)):
        B.box((hx, hy, 0.22), (19.0, 2.8, 0.44), dirt_m)
        B.box((hx, hy, 0.85), (18.0, 2.2, 1.4), hedge_m)

    # 8. NE: Skyline Heights Residential Block (126, 126)
    B.box((126, 126, 0.05), (94.0, 94.0, 0.10), cob_m)
    _realistic_building(B, mats, 126, 158, 66.0, 22.0, floors=4, wall_m=brick_dark, roof_m=roof_slate, front="s", seed=41)
    _realistic_building(B, mats, 162, 122, 22.0, 62.0, floors=4, wall_m=plaster_cream, roof_m=roof_terra, front="w", seed=42)
    _realistic_building(B, mats, 96, 140, 22.0, 42.0, floors=3, wall_m=brick_red, roof_m=roof_terra, front="e", seed=43)
    B.box((126, 114, 0.08), (38.0, 28.0, 0.10), grass_m)
    B.box((126, 114, 0.11), (18.0, 10.0, 0.08), dirt_m)

    # 9. SW: Academy Sports Quad (-126, -126) — Textured Tartan Track, Cobalt Court & Pavilion
    B.box((-126, -126, 0.05), (92.0, 92.0, 0.10), track_m)
    B.box((-126, -126, 0.08), (64.0, 46.0, 0.08), court_m)
    B.box((-126, -126, 0.13), (62.0, 0.6, 0.02), white_m)
    B.box((-126, -126, 0.13), (0.6, 44.0, 0.02), white_m)
    B.cone((-126, -126, 0.13), 7.5, 7.5, 0.03, white_m, sides=24)

    # 10. SE: Night Market & Tea Courtyard (126, -126) — Lit Shopfronts, Burgundy/Green Awnings & Wood Market Deck
    B.box((126, -126, 0.05), (94.0, 94.0, 0.10), cob_m)
    _realistic_building(B, mats, 162, -126, 22.0, 74.0, floors=3, wall_m=plaster_warm, roof_m=roof_terra, front="w", awning_col="red", seed=51)
    _realistic_building(B, mats, 126, -162, 74.0, 22.0, floors=3, wall_m=brick_red, roof_m=roof_slate, front="n", awning_col="green", seed=52)
    B.box((116, -112, 0.16), (34.0, 28.0, 0.18), patio_wood)

    # 11. Expansion Districts (Midnight Plaza W, Citadel Bastion E, Crown Arena N): FULL Realistic Architecture + Hero Landmarks!
    for idx_ed, ed in enumerate(extra_districts or []):
        cx, cy = ed["center"]
        did = ed.get("id", "")
        rx, ry = ed.get("road_to", [0, 0])
        mx, my = 0.5 * (cx + rx), 0.5 * (cy + ry)
        rw, rd = max(16.0, abs(cx - rx) + 16.0), max(16.0, abs(cy - ry) + 16.0)
        B.box((mx, my, 0.04), (rw + 6.0, rd + 6.0, 0.08), cement_m)
        B.box((mx, my, 0.055), (rw, rd, 0.09), road_m)
        B.box((cx, cy, 0.05), (92.0, 88.0, 0.10), cement_m)
        B.box((cx, cy, 0.07), (76.0, 72.0, 0.10), cob_m)

        if did == "crown_arena":
            _realistic_building(B, mats, cx - 32, cy - 6, 18.0, 52.0, floors=3, wall_m=brick_red, roof_m=roof_slate, front="e", awning_col="red", seed=61)
            _realistic_building(B, mats, cx + 32, cy - 6, 18.0, 52.0, floors=3, wall_m=brick_red, roof_m=roof_slate, front="w", awning_col="red", seed=62)
            _realistic_building(B, mats, cx, cy + 28, 66.0, 20.0, floors=3, wall_m=brick_dark, roof_m=roof_slate, front="s", seed=63)
        elif did == "midnight_plaza":
            _realistic_building(B, mats, cx, cy + 28, 66.0, 20.0, floors=3, wall_m=granite, roof_m=roof_slate, front="s", seed=71)
            _realistic_building(B, mats, cx - 32, cy - 6, 18.0, 52.0, floors=3, wall_m=plaster_cream, roof_m=roof_slate, front="e", awning_col="navy", seed=72)
            _realistic_building(B, mats, cx + 32, cy - 6, 18.0, 52.0, floors=3, wall_m=plaster_cream, roof_m=roof_slate, front="w", awning_col="navy", seed=73)
        else:
            wm_ = granite if did == "citadel_bastion" else brick_dark
            rm_ = roof_slate if idx_ed % 2 == 0 else roof_terra
            _realistic_building(B, mats, cx, cy + 28, 66.0, 20.0, floors=3, wall_m=wm_, roof_m=rm_, front="s", seed=81 + idx_ed)
            _realistic_building(B, mats, cx - 32, cy - 6, 18.0, 52.0, floors=3, wall_m=plaster_warm, roof_m=roof_terra, front="e", seed=82 + idx_ed)
            _realistic_building(B, mats, cx + 32, cy - 6, 18.0, 52.0, floors=3, wall_m=plaster_warm, roof_m=roof_terra, front="w", seed=83 + idx_ed)

    # Soil tree basins across avenues & parklands
    sakura_spots = [
        (-36, 36), (36, 36), (-36, -36), (36, -36),
        (-52, 54), (52, 54), (-52, -54), (52, -54),
        (-100, 96), (-150, 98), (-154, 148), (-102, 154), (-144, 126),
        (96, 100), (144, 100), (-92, -92), (-158, -92), (-158, -158), (-92, -158),
        (92, -94), (92, -154),
    ]
    for tx, ty in sakura_spots:
        _tree_well(tx, ty, 2.7)

    B.build()

    # Hero Landmarks for Crown Arena, Midnight Plaza, Citadel Bastion
    ed_ids = {d.get("id") for d in (extra_districts or [])}
    if ed_ids & {"crown_arena", "midnight_plaza", "citadel_bastion"}:
        L = S.Batch("wl_landmarks")
        snow_l = S.mat("wl_snow", "#eef2ff", 0.65)
        red_l = mats["awn_red"]
        if "crown_arena" in ed_ids:
            L.box((0.0, 235.0, 0.22), (24.0, 22.0, 0.28), white_m)
            for px in (-11.5, 11.5):
                for py in (224.0, 246.0):
                    L.cone((px, py, 2.8), 0.42, 0.36, 5.4, gold_m, sides=12)
            for rz in (1.8, 3.0, 4.2):
                L.box((0.0, 224.0, rz), (23.0, 0.22, 0.22), red_l)
                L.box((0.0, 246.0, rz), (23.0, 0.22, 0.22), red_l)
                L.box((-11.5, 235.0, rz), (0.22, 22.0, 0.22), red_l)
                L.box((11.5, 235.0, rz), (0.22, 22.0, 0.22), red_l)
        if "midnight_plaza" in ed_ids:
            L.box((-225.0, 0.0, 12.0), (13.0, 10.0, 24.0), granite)
            L.box((-225.0, 0.0, 24.2), (14.2, 11.2, 0.75), limestone)
            L.cone((-225.0, 0.0, 24.6), 6.2, 0.3, 14.0, roof_slate, sides=8)
            L.cone((-225.0, -5.2, 16.5), 3.6, 3.6, 0.35, gold_m, sides=24)
            L.cone((-225.0, -5.45, 16.5), 3.0, 3.0, 0.15, S.emit_mat("wl_dial", "#fef3c7", 1.25 if glow else 0.4), sides=24)
        if "citadel_bastion" in ed_ids:
            for sx, sy, sr, sh in ((225.0, 18.0, 12.0, 28.0), (246.0, 6.0, 14.0, 34.0), (206.0, 12.0, 10.0, 22.0)):
                L.cone((sx, sy, 0.0), sr, sr * 0.30, sh * 0.72, granite, sides=7)
                L.cone((sx, sy, sh * 0.72), sr * 0.30, 0.0, sh * 0.28, snow_l, sides=7)
        L.build()
        if "citadel_bastion" in ed_ids:
            import proplib as _proplib
            bs_sh = _proplib.build("knight_shield")
            bs_sh.location = (225.0, -6.0, 0.16)
            bs_sh.scale = (1.6, 1.6, 1.6)

    def _put(aid, x, y, yaw=0.0, s=1.0):
        try:
            place_aaa(aid, loc=(x, y, 0.10), yaw=yaw, scale=s, shadows=True)
        except Exception:
            pass

    # Flush Poly Haven CC0 architectural portals, gates, cafes, fire escapes & furniture (no overlapping flat shells)
    _put("modular_fort_01", 0, 160, yaw=180.0, s=0.58)
    _put("large_castle_door", 0, 108, yaw=0.0, s=1.35)
    _put("large_iron_gate", -18, 105, yaw=10.0, s=1.2)
    _put("large_iron_gate", 18, 105, yaw=-10.0, s=1.2)
    _put("stone_fire_pit", 0, 92, yaw=0.0, s=1.3)
    _put("large_iron_gate", -88, 0, yaw=90.0, s=1.25)
    _put("modular_chainlink_fence", -88, -24, yaw=90.0, s=0.8)
    _put("WoodenTable_02", -124, -8, yaw=0.0, s=1.4)
    _put("WoodenTable_02", -114, 6, yaw=0.0, s=1.4)
    _put("planter_box_01", 112, 12, yaw=0.0, s=1.3)
    _put("planter_box_01", 122, 12, yaw=0.0, s=1.3)
    _put("modular_fire_escape", -18, -149, yaw=180.0, s=0.7)
    _put("CoffeeCart_01", -16, -104, yaw=20.0, s=1.3)
    _put("WoodenTable_02", 14, -104, yaw=0.0, s=1.5)
    _put("WoodenTable_02", 26, -104, yaw=0.0, s=1.5)
    _put("fire_hydrant", 28, -82, yaw=0.0, s=1.25)
    _put("planter_box_01", 118, 92, yaw=0.0, s=1.25)
    _put("planter_box_01", 134, 92, yaw=0.0, s=1.25)
    _put("CoffeeCart_01", 104, -106, yaw=35.0, s=1.3)
    _put("stone_fire_pit", 118, -114, yaw=0.0, s=1.3)
    _put("WoodenTable_02", 128, -102, yaw=0.0, s=1.5)
    _put("WoodenTable_02", 128, -124, yaw=0.0, s=1.5)

    for ed in (extra_districts or []):
        cx, cy = ed["center"]
        for dx, dy, aid, s_ in ((-22, 18, "large_iron_gate", 1.1), (22, 18, "large_iron_gate", 1.1),
                                (0, 22, "large_castle_door", 1.2), (-24, -22, "fir_tree_01", 1.3),
                                (24, -22, "fir_tree_01", 1.3), (0, -28, "stone_fire_pit", 1.25)):
            _put(aid, cx + dx, cy + dy, yaw=0.0, s=s_)

    # Ornate Cast-Iron Streetlamps along ALL main avenues & squares + warm pools of light
    for k_i, (p_x, p_y, yaw) in enumerate((
        (-36, 11.2, 180), (-110, 11.2, 180), (36, 11.2, 180), (110, 11.2, 180),
        (-36, -11.2, 0), (-110, -11.2, 0), (36, -11.2, 0), (110, -11.2, 0),
        (-11.2, 42, -90), (-11.2, 98, -90), (11.2, 42, 90), (11.2, 98, 90),
        (-11.2, -42, -90), (-11.2, -98, -90), (11.2, -42, 90), (11.2, -98, 90),
    )):
        if include_lamps_lights and (k_i % 2 == 0):
            street_lamp((p_x, p_y, 0.10), yaw=yaw, glow=glow, energy=185.0, scale=1.15)
        else:
            _put("street_lamp_01", p_x, p_y, yaw=yaw, s=1.15)
    for sx, sy in ((-92, 108), (-148, 148), (104, 100), (102, -98)):
        _put("street_lamp_02", sx, sy, yaw=45.0, s=1.15)
    _put("Lantern_01", -126, 104, yaw=0.0, s=1.8)

    # Organic Sakura Blossom Trees, Evergreen Conifers, Island Palms/Oaks & Ferns
    T = S.Batch("wl_trees")
    for tx, ty in sakura_spots:
        S.organic_tree(T, tx, ty, rng.uniform(1.35, 1.85), "sakura", rng)
    S.lantern_string(T, (-24.0, -102.0, 9.8), (24.0, -102.0, 9.8), count=11, sag=1.0)
    S.lantern_string(T, (104.0, -106.0, 9.8), (138.0, -124.0, 9.8), count=9, sag=0.9)
    T.build()

    for fx, fy, fs in (
        (-46, 98, 1.3), (46, 98, 1.3), (-54, 144, 1.35), (54, 144, 1.35),
        (-166, 124, 1.35), (-130, 166, 1.4), (-104, 136, 1.25),
        (-168, -124, 1.35), (-126, -168, 1.35), (44, -156, 1.3), (-44, -156, 1.3),
        (166, 56, 1.3), (-166, 56, 1.3), (166, -56, 1.3), (-166, -56, 1.3),
    ):
        _put("fir_tree_01", fx, fy, yaw=fx * 3.1, s=fs)
    for ix, iy in ((-28, 22), (28, 22), (-28, -22), (28, -22), (-122, -48), (122, -48), (108, 122), (-118, 138)):
        _put("island_tree_01", ix, iy, yaw=(ix + iy) * 2.0, s=1.2)
    for fnx, fny in ((-112, 114), (-140, 114), (-112, 138), (-140, 138), (94, 116), (94, -112), (-94, 24), (94, 24)):
        _put("fern_02", fnx, fny, yaw=fnx * 1.5, s=1.25)
    for gx, gy in (
        (-265, -210), (-210, -255), (-145, -255), (-65, -245), (65, -245), (145, -255), (210, -255), (265, -210),
        (-265, 210), (-210, 255), (-145, 255), (-65, 245), (65, 245), (145, 255), (210, 255), (265, 210),
        (-270, -65), (-270, 65), (270, -65), (270, 65),
    ):
        _put("fir_tree_01", gx, gy, yaw=gx * 2.3, s=1.55)
        _put("island_tree_01", gx + 14, gy - 12, yaw=gy * 1.7, s=1.35)
