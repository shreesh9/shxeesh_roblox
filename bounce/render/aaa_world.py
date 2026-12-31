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


def build_midnight_plaza(rng, lk):
    """AAA New Year (Jan 1) Midnight Clocktower Plaza: giant 11:59 clockface, JAN 1 archway, stage, braziers & festive square."""
    cob = S.wet_puddle_mat("ny_puddle_cobble", tile=7.5, tint="#4a486b", tint_mix=0.42,
                           puddle_scale=0.07, puddle_thresh=0.47) if lk.get("puddles") else S.tex_mat(
        "ny_cobble", "stone_tile", tile=7.5, tint="#626084", tint_mix=0.38, rough=0.66, normal=0.85)
    S.plane("ny_ground", -900, -900, 900, 900, 0.0, cob)

    # Distant citadel silhouette & cityscape wings framing the New Year countdown plaza
    place_aaa("modular_fort_01", (0.0, -108.0, 0.0), yaw=0.0, scale=0.58)
    place_aaa("modular_urban_apartments_facade", (-68.0, -28.0, 0.0), yaw=68.0, scale=0.52)
    place_aaa("modular_urban_apartments_facade", (68.0, -28.0, 0.0), yaw=-68.0, scale=0.52)
    place_aaa("modular_urban_apartments_facade", (0.0, 74.0, 0.0), yaw=180.0, scale=0.55)
    place_aaa("large_castle_door", (0.0, -26.5, 0.06), yaw=0.0, scale=1.22)
    place_aaa("large_iron_gate", (-14.5, -24.5, 0.06), yaw=12.0, scale=1.12)
    place_aaa("large_iron_gate", (14.5, -24.5, 0.06), yaw=-12.0, scale=1.12)

    # Bespoke Clocktower Masonry Base, Giant Glowing 11:59 Clockface & "JAN 1 • NEW YEAR" Portal Arch
    B = S.Batch("ny_clocktower")
    stone_m = S.tex_mat("ny_tower_stone", "stone_tile", tile=4.0, tint="#2d2b44", tint_mix=0.55, rough=0.72)
    trim_m = S.mat("ny_gold_trim", "#fbbf24", 0.28)
    dial_glow = S.emit_mat("ny_dial_glow", "#fff4cc", strength=2.8)
    hand_m = S.mat("ny_clock_hand", "#0f172a", 0.25)
    arch_bg = S.mat("ny_arch_bg", "#140f2b", 0.40)

    B.box((0.0, -28.5, 11.5), (12.8, 5.2, 23.0), stone_m)
    B.box((0.0, -28.5, 23.6), (14.0, 6.0, 1.2), trim_m)
    B.box((0.0, -28.5, 25.8), (9.0, 4.4, 3.6), stone_m)
    B.box((0.0, -28.5, 28.4), (5.2, 3.4, 2.2), trim_m)
    # Glowing circular 11:59 clock dial
    B.cone((0.0, -25.8, 15.6), 4.6, 4.6, 0.35, trim_m, sides=32)
    B.cone((0.0, -25.62, 15.6), 4.1, 4.1, 0.22, dial_glow, sides=32)
    # Clock hands set right before Midnight (11:59)
    B.box((-0.12, -25.44, 17.2), (0.32, 0.16, 3.4), hand_m)
    B.box((-1.05, -25.44, 16.5), (0.38, 0.16, 2.4), hand_m)
    # Clean "JAN 1 • NEW YEAR" luminous archway banner across lower portal
    B.box((0.0, -25.6, 8.6), (16.4, 0.5, 2.4), arch_bg)
    B.box((0.0, -25.6, 9.85), (16.6, 0.55, 0.22), trim_m)
    B.box((0.0, -25.6, 7.35), (16.6, 0.55, 0.22), trim_m)
    # Raised plaza stage deck (z=0.35 cleanly below stage feet / center mic podium behind actors)
    B.box((0.0, -14.0, 0.12), (24.0, 10.0, 0.24), stone_m)
    B.build()

    # Crisp 3D New Year text on archway banner
    import sets_school as _ss
    _ss.text("JAN 1  HAPPY NEW YEAR", (0.0, -25.25, 8.6), 1.18, "#fde68a",
             rot=(math.radians(90), 0, math.radians(180)))

    # Warm flickering New Year braziers, glowing streetlamps & festive overhead lanterns
    place_aaa("stone_fire_pit", (-11.0, -16.5, 0.06), yaw=0.0, scale=1.12)
    place_aaa("stone_fire_pit", (11.0, -16.5, 0.06), yaw=0.0, scale=1.12)
    S.point((-11.0, -16.5, 2.0), "#ff9e44", energy=220.0, radius=0.8)
    S.point((11.0, -16.5, 2.0), "#ff9e44", energy=220.0, radius=0.8)
    S.point((0.0, -23.0, 15.6), "#fde68a", energy=260.0, radius=1.2)
    place_aaa("boombox", (-8.2, -11.5, 0.24), yaw=24.0, scale=1.05)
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
