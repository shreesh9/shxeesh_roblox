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
    # Left wall hero bed + nightstand + glowing bedside lantern
    place_aaa("GothicBed_01", (-X + 4.4, -3.5, 0.0), yaw=90.0, scale=1.05, occludable=True)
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

    # Cozy console/couch + potted botanicals + framed art tucked along corners
    place_aaa("Sofa_01", (-1.5, 8.6, 0.0), yaw=180.0, scale=1.0, occludable=True)
    place_aaa("potted_plant_01", (-X + 2.0, 7.6, 0.0), yaw=25.0, scale=0.95)
    place_aaa("potted_plant_02", (X - 2.2, 7.8, 0.0), yaw=-35.0, scale=1.0)
    place_aaa("boombox", (-X + 2.2, 4.2, 0.0), yaw=65.0, scale=0.95)
    place_aaa("antique_ceramic_vase_01", (X - 2.2, -3.2, 0.0), yaw=0.0, scale=1.1)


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
