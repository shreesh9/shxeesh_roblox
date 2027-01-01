"""Prop library metadata (no Blender). The geometry lives in render/proplib.py; this file says how big each prop is,
whether it can be held, how a hand holds it, and where the furniture surfaces are in each set.

Use in plan.json:
    "props": [{"prop": "cookie_jar", "on": "dining_table", "x": -3},            # sits on the table top
              {"prop": "lamp_broken", "pos": [1.6, -1.0, 0], "yaw": 30}]        # on the floor
    {"who": "leo", "do": "hold", "item": "controller", "at": "w2", "until": "w9"}   # in the right hand
"""

# name: size (x, y, z studs, base at z=0, front = +y), hand: can be held. Held items use the classic Roblox tool
# hold: the right arm points forward and the item sits upright in the fist, its front (+y) pointing away from the
# body (grip computed by grip()). Optional per-item "grip" (x, y, z in arm space) / "hold_rot" overrides.
PROPS = {
    # hand props
    "controller":   dict(size=(1.4, 0.8, 0.45), hand=True),
    "mug":          dict(size=(0.9, 0.7, 0.9), hand=True),
    "knife":        dict(size=(0.25, 2.0, 0.12), hand=True),
    "soda":         dict(size=(0.55, 0.55, 1.0), hand=True),
    "toothbrush":   dict(size=(0.18, 1.5, 0.2), hand=True),
    "ticket":       dict(size=(1.0, 0.04, 0.55), hand=True),
    "remote":       dict(size=(0.4, 1.3, 0.18), hand=True),
    "cookie":       dict(size=(0.6, 0.6, 0.15), hand=True),
    "pizza_slice":  dict(size=(1.0, 1.4, 0.15), hand=True),
    "homework":     dict(size=(1.3, 1.7, 0.12), hand=True),
    "phone":        dict(size=(0.55, 0.12, 0.95), hand=True),          # built in blender_render._hand_item
    "camera":       dict(size=(1.0, 0.6, 0.65), hand=True),
    # table / floor props
    "lamp":         dict(size=(1.4, 1.4, 3.2)),
    "lamp_broken":  dict(size=(3.0, 2.4, 0.6)),
    "mud":          dict(size=(4.5, 3.5, 0.06)),
    "cookie_jar":   dict(size=(1.3, 1.3, 1.7)),
    "plates_broken": dict(size=(3.2, 2.6, 0.2)),
    "plate_stack":  dict(size=(1.6, 1.6, 0.7)),
    "pizza_box":    dict(size=(2.4, 2.4, 0.5), hand=True),          # held flat, like a tray
    "nest":         dict(size=(1.8, 1.8, 0.7)),
    "night_light":  dict(size=(0.5, 0.25, 0.7)),
    "homework_desk": dict(size=(2.2, 1.6, 0.2)),
    "console":      dict(size=(3.0, 1.6, 2.6)),
    "skateboard":   dict(size=(0.9, 2.8, 0.45)),
    "bike":         dict(size=(0.7, 4.6, 3.0)),
    "swing_set":    dict(size=(10.0, 4.0, 7.0)),
    "bleachers":    dict(size=(12.0, 6.0, 4.5)),
    "stairs":       dict(size=(5.0, 6.0, 3.0)),
    "remote_floor": dict(size=(0.4, 1.3, 0.18)),
    "tray":         dict(size=(1.8, 1.3, 0.55), hand=True),
    # cooties (2026-11-19)
    "marker":       dict(size=(0.5, 0.5, 2.7), hand=True),
    "pool_noodle":  dict(size=(0.64, 5.0, 0.64), hand=True, grip=(0.0, 0.0, -1.7)),
    "oven_mitt":    dict(size=(0.9, 0.7, 1.0), hand=True),
    "mailbag":      dict(size=(1.5, 0.6, 1.4), hand=True),
    "microphone":   dict(size=(1.2, 1.2, 4.9)),
    "soccer_ball":  dict(size=(1.3, 1.3, 1.3)),
    "cereal_bowl":  dict(size=(1.6, 1.6, 0.7)),
    "wedding_arch": dict(size=(8.0, 1.0, 7.8)),
    "rocking_chair": dict(size=(2.2, 2.8, 4.0)),
    "shelf_photo":  dict(size=(3.0, 0.9, 1.4)),
    "sandbox":      dict(size=(9.0, 8.4, 0.9)),
    "slide":        dict(size=(3.0, 11.0, 6.4)),
    "jungle_gym":   dict(size=(6.4, 3.4, 5.0)),
    "exam_bed":     dict(size=(2.7, 6.1, 3.2)),
    "medical_cabinet": dict(size=(4.1, 1.7, 5.2)),
    # the maze (2026-11-20)
    "maze_door":    dict(size=(7.4, 2.0, 36.0)),
    "maze_slab":    dict(size=(16.0, 3.0, 36.0)),
    "door_leaf":    dict(size=(3.6, 0.4, 5.6)),
    "statue_broken": dict(size=(4.4, 4.4, 8.4)),
    "puddle":       dict(size=(4.4, 4.4, 0.1)),
    "fallen_slab":  dict(size=(9.0, 7.0, 7.5)),
    "map_paper":    dict(size=(1.5, 0.05, 1.15), hand=True),
    "map_stack":    dict(size=(2.6, 2.0, 9.8)),
    "map_pile":     dict(size=(3.0, 2.0, 0.4)),
    "pizza_box_open": dict(size=(2.4, 2.4, 2.6), hand=True),
    "finish_ribbon": dict(size=(8.4, 0.6, 4.8)),
    # rizz house
    "rose":         dict(size=(0.6, 0.5, 1.8), hand=True),
    "sunglasses":   dict(size=(1.1, 0.5, 0.4), hand=True),
    "shoebox":      dict(size=(5.8, 4.2, 3.4)),
    "matchbox":     dict(size=(1.6, 1.1, 0.7)),
    "castle":       dict(size=(12.0, 8.0, 10.5)),
    # 3D pop-in reaction icons
    "heart_icon":     dict(size=(0.95, 0.35, 0.90)),
    "bang_icon":      dict(size=(0.45, 0.35, 1.15)),
    "question_icon":  dict(size=(0.75, 0.35, 1.15)),
    "sweat_icon":     dict(size=(0.60, 0.35, 0.95)),
    "dollar_icon":    dict(size=(0.75, 0.35, 1.10)),
    "lightning_icon": dict(size=(0.75, 0.35, 1.25)),
    # battery story props
    "power_bank":     dict(size=(0.85, 0.42, 1.30), hand=True),
    "gold_bank":      dict(size=(1.15, 0.55, 1.55), hand=True),
    "cable":          dict(size=(0.25, 1.60, 0.25), hand=True),
    "outlet":         dict(size=(1.60, 0.90, 2.60)),
    # Last Wish / New Year celebration props
    "phone_dead":     dict(size=(0.55, 0.14, 0.95), hand=True),
    "party_popper":   dict(size=(0.50, 0.50, 1.05), hand=True),
    "countdown_board": dict(size=(6.7, 0.90, 8.4)),
    "ny_arch":        dict(size=(10.2, 1.0, 9.0)),
    "lantern_post":   dict(size=(1.1, 1.1, 7.7)),
    # 10-batch story props
    "paint_easel":    dict(size=(2.6, 2.2, 5.4)),
    "paintbrush":     dict(size=(0.24, 0.24, 1.8), hand=True),
    "memory_jar":     dict(size=(1.1, 1.1, 1.6)),
    "empty_jar":      dict(size=(1.1, 1.1, 1.6)),
    "glow_jar":       dict(size=(1.1, 1.1, 1.65), hand=True),
    "bank_counter":   dict(size=(7.6, 2.2, 4.2)),
    "vomit_puddle":   dict(size=(3.6, 3.0, 0.16)),
    "heavy_boots":    dict(size=(2.2, 1.8, 1.15)),
    "cake":           dict(size=(2.2, 2.2, 1.5)),
    "umbrella_prop":  dict(size=(1.8, 1.8, 2.8), hand=True, grip=(0.0, 0.0, -1.55)),
    "bandage_box":    dict(size=(1.2, 0.85, 0.7), hand=True),
    "delivery_box":   dict(size=(3.8, 3.8, 4.0)),
    "dad_photo":      dict(size=(1.0, 0.25, 1.25), hand=True),
    "lollipop":       dict(size=(0.85, 0.24, 1.7), hand=True),
    "walking_cane":   dict(size=(0.45, 0.75, 2.9), hand=True, grip=(0.0, 0.0, -1.65)),
    "baby_crib":      dict(size=(4.6, 3.0, 3.4)),
    "heart_monitor":  dict(size=(1.9, 1.5, 4.6)),
    "gold_coin":      dict(size=(0.95, 0.25, 0.95), hand=True),
    "sponge_bucket":  dict(size=(2.0, 2.0, 1.7)),
    "duffel_bag":     dict(size=(1.8, 1.0, 1.1), hand=True),
    "sedan_car":      dict(size=(7.2, 12.8, 4.2)),
    "moving_truck":   dict(size=(5.8, 13.5, 6.2)),
    "car_keys":       dict(size=(0.95, 0.65, 0.4)),
    "anger_creature": dict(size=(1.4, 1.4, 1.6)),
    "burnt_noodles":  dict(size=(1.6, 1.6, 0.6), hand=True, grip=(0.0, -0.35, -1.78), hold_rot=(-68.0, 0.0, 0.0)),
    "sunday_plate":   dict(size=(1.7, 1.7, 0.65), hand=True, grip=(0.0, -0.35, -1.78), hold_rot=(-68.0, 0.0, 0.0)),
    "exam_fail":      dict(size=(1.1, 0.14, 1.4), hand=True, grip=(0.0, -0.55, -1.62), hold_rot=(-90.0, 0.0, 0.0)),
    "flour_pile":     dict(size=(3.2, 2.8, 0.9)),
    "burnt_toast":    dict(size=(1.35, 1.35, 0.45), hand=True, grip=(0.0, -0.35, -1.75), hold_rot=(-68.0, 0.0, 0.0)),
    "laundry_basket": dict(size=(2.2, 1.8, 1.5)),
    "helping_hands":  dict(size=(2.0, 1.2, 0.8)),
    "spicy_noodles":  dict(size=(1.55, 1.55, 0.75), hand=True, grip=(0.0, -0.35, -1.78), hold_rot=(-68.0, 0.0, 0.0)),
    "pencil":         dict(size=(0.24, 0.24, 1.75), hand=True, grip=(0.0, -0.15, -1.55), hold_rot=(-40.0, 0.0, 0.0)),
    "potted_plant":   dict(size=(1.5, 1.5, 2.6)),
    "old_photo":      dict(size=(1.05, 0.12, 1.25), hand=True, grip=(0.0, -0.50, -1.62), hold_rot=(-90.0, 0.0, 0.0)),
    "model_plane":    dict(size=(1.65, 1.45, 0.65), hand=True, grip=(0.0, -0.35, -1.72), hold_rot=(-45.0, 0.0, 0.0)),
    "french_fries":   dict(size=(0.95, 0.55, 1.25), hand=True, grip=(0.0, -0.45, -1.65), hold_rot=(-82.0, 0.0, 0.0)),
    "folded_note":    dict(size=(1.05, 0.10, 0.95), hand=True, grip=(0.0, -0.50, -1.62), hold_rot=(-90.0, 0.0, 0.0)),
    "wedding_ring":   dict(size=(0.65, 0.65, 0.75), hand=True, grip=(0.0, -0.35, -1.68), hold_rot=(-60.0, 0.0, 0.0)),
    "bed_monster":    dict(size=(2.8, 2.4, 2.4)),
    "resignation_letter": dict(size=(1.1, 0.12, 1.4), hand=True, grip=(0.0, -0.55, -1.62), hold_rot=(-90.0, 0.0, 0.0)),
    "marble_statue":  dict(size=(3.2, 2.8, 6.2)),
    "kitty_cat":      dict(size=(1.4, 1.8, 1.45)),
    "frying_pan":     dict(size=(1.2, 2.1, 0.45), hand=True, grip=(0.0, -0.25, -1.65), hold_rot=(-80.0, 0.0, 0.0)),
    "rupee_note":     dict(size=(1.15, 0.08, 0.62), hand=True, grip=(0.0, -0.45, -1.62), hold_rot=(-85.0, 0.0, 0.0)),
    # Cinematic high-detail storytelling props (Shxeesh Cinema Tier)
    "engraved_box":   dict(size=(1.35, 1.05, 0.85), hand=True, grip=(0.0, -0.40, -1.68), hold_rot=(-68.0, 0.0, 0.0)),
    "coin_pouch":     dict(size=(0.95, 0.95, 1.15), hand=True, grip=(0.0, -0.35, -1.68), hold_rot=(-55.0, 0.0, 0.0)),
    "lantern_glass":  dict(size=(0.90, 0.90, 1.55), hand=True, grip=(0.0, -0.35, -1.55), hold_rot=(-25.0, 0.0, 0.0)),
    "worn_shoe":      dict(size=(0.75, 1.35, 0.65), hand=True, grip=(0.0, -0.35, -1.68), hold_rot=(-70.0, 0.0, 0.0)),
    "candle_drip":    dict(size=(0.85, 0.85, 1.15), hand=True, grip=(0.0, -0.35, -1.72), hold_rot=(-65.0, 0.0, 0.0)),
    "prescription_slip": dict(size=(1.05, 0.14, 1.32), hand=True, grip=(0.0, -0.50, -1.62), hold_rot=(-88.0, 0.0, 0.0)),
    # Citadel Bastion Aura Duel Props (R2)
    "knight_shield": dict(size=(4.6, 0.72, 6.2)),
    "imperial_sword": dict(size=(1.4, 0.34, 5.1), hand=True, grip=(0.0, -0.30, -1.95), hold_rot=(-68.0, 0.0, 0.0)),
    "aura_bolt":     dict(size=(1.1, 3.2, 1.4), hand=True, grip=(0.0, -0.55, -1.62), hold_rot=(-85.0, 0.0, 0.0)),
    "bastion_spear": dict(size=(0.68, 0.22, 6.8), hand=True, grip=(0.0, -0.32, -2.55), hold_rot=(-10.0, 0.0, 0.0)),
    # Crown Boxing Arena Props (R3)
    "boxing_glove":  dict(size=(0.95, 1.15, 1.35), hand=True, grip=(0.0, 0.02, -1.78), hold_rot=(-90.0, 0.0, 0.0)),
    "iron_glove":    dict(size=(1.00, 1.25, 1.40), hand=True, grip=(0.0, 0.02, -1.78), hold_rot=(-90.0, 0.0, 0.0)),
    "eviction_notice": dict(size=(1.05, 0.14, 1.32), hand=True, grip=(0.0, -0.50, -1.62), hold_rot=(-88.0, 0.0, 0.0)),
    "championship_belt": dict(size=(1.35, 1.35, 0.85), hand=True, grip=(0.0, -0.45, -1.68), hold_rot=(-70.0, 0.0, 0.0)),
    "ice_pack":      dict(size=(0.95, 0.75, 0.75), hand=True, grip=(0.0, -0.30, -1.68), hold_rot=(-60.0, 0.0, 0.0)),
    # R4 Tentacle Prom Props
    "prom_note":     dict(size=(1.45, 0.14, 1.05), hand=True, grip=(0.0, -0.52, -1.62), hold_rot=(-88.0, 0.0, 0.0)),
    "marry_note":    dict(size=(1.55, 0.14, 1.12), hand=True, grip=(0.0, -0.52, -1.62), hold_rot=(-88.0, 0.0, 0.0)),
    "heart_lunchbox": dict(size=(1.35, 1.05, 1.10)),
    "caf_booth_table": dict(size=(5.2, 2.6, 2.55)),
}
HAND = {k for k, v in PROPS.items() if v.get("hand")}

# Furniture tops per set: name -> (x0, y0, x1, y1, z). A prop "on" one gets z = top and x/y clamped inside.
SURFACES = {
    "dining_room": {"dining_table": (-10.0, -8.4, 10.0, -3.6, 3.05)},
    "bedroom": {"desk": (8.7, -0.5, 11.6, 5.3, 3.15), "bed": (-11.0, -6.0, -4.0, -1.0, 1.65)},
    "cafeteria": {"caf_table_l": (-26.0, 3.8, -17.0, 6.2, 3.1), "caf_table_r": (17.0, 3.8, 26.0, 6.2, 3.1)},
    "map_room": {"desk": (-4.0, -4.4, 4.0, -1.6, 3.1)},
}


# Seats per set: name -> (x, y, yaw, h). yaw = the way the sitter faces (0 = toward the camera side +y).
SEATS = {
    "dining_room": {"chair%d" % (i + 1): (x, -10.0, 0.0, 1.55) for i, x in enumerate((-8, -4, 0, 4, 8))},
    "park": {"bench%d" % (i + 1): (x, -4.6, 0.0, 1.45) for i, x in enumerate((-22.0, -6.0, 10.0, 34.0))},
    "school_front": {"bench": (30.0, 3.9, 0.0, 1.6)},
    "bedroom": {"bed": (-6.8, -3.5, -90.0, 1.65)},
    "map_room": {"chair": (0.0, -6.4, 0.0, 1.6)},
}
SWING_SEATS = ((-2.2, 0.0), (2.2, 0.0))       # seat offsets inside a swing_set prop; seat top 1.66


def seat(set_name, name, props=()):
    """-> dict(x, y, yaw, h) for a named seat in the set, or "swing1"/"swing2" on a swing_set prop in the beat."""
    import math
    if name.startswith("swing"):
        k = int(name[5:] or 1) - 1
        for p in props:
            if p.get("prop") == "swing_set":
                ox, oy = SWING_SEATS[k]
                c, s = math.cos(math.radians(p.get("yaw", 0))), math.sin(math.radians(p.get("yaw", 0)))
                x, y = p["pos"][0] + ox * c - oy * s, p["pos"][1] + ox * s + oy * c
                return dict(x=x, y=y, yaw=p.get("yaw", 0), h=1.66)
        raise ValueError("sit on %r: the beat has no swing_set prop" % name)
    x, y, yaw, h = SEATS[set_name][name]
    return dict(x=x, y=y, yaw=yaw, h=h)


def grip(name):
    """-> (loc, rot_deg) of a held item in the right arm's space (arm local -z runs shoulder -> fist, arm local +y
    = world up when the arm points forward)."""
    info = PROPS.get(name, {})
    sx, sy, sz = info.get("size", (0.5, 0.5, 0.5))
    loc = info.get("grip", (0.0, -sz * 0.5 + 0.25, -1.6 - max(0.0, sy / 2 - 0.35)))
    return loc, info.get("hold_rot", (-90.0, 0.0, 0.0))


def size(name):
    return PROPS[name]["size"]


def place_on(set_name, on, x=None, y=None):
    """-> (x, y, z) on top of furniture `on` in `set_name` (x/y default to its middle, clamped inside)."""
    x0, y0, x1, y1, z = SURFACES[set_name][on]
    x = (x0 + x1) / 2 if x is None else min(max(x, x0 + 0.5), x1 - 0.5)
    y = (y0 + y1) / 2 if y is None else min(max(y, y0 + 0.5), y1 - 0.5)
    return x, y, z
