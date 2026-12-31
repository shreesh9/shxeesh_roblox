"""dining_room: Thanksgiving dining room + kitchen counter (saved set; metadata in dining_room.json).

Long dinner table behind the actors (y -5), kitchen counter on screen-right, autumn windows, pumpkins, garland.
Indoor: every wall and the ceiling are cutaways.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway, wood_floor_mat, plaster_wall_mat


def build(rng, lk):
    is_night = bool((lk or {}).get("night") or (lk or {}).get("name") == "hall_night")
    lights = float((lk or {}).get("lights", 0.38 if is_night else 0.72))
    X0, X1, Y0, Y1, H = -18.0, 18.0, -13.0, 11.0, 11.0
    planks = wood_floor_mat("dr_planks", tile=7.5, tint="#9e6034" if not is_night else "#724729", tint_mix=0.35, rough_mult=0.42)
    plane("dr_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, planks)
    wall = plaster_wall_mat("dr_wall", tint="#ead5b5" if not is_night else "#7a708c", tint_mix=0.72, tile=6.0)
    wain = mat("dr_wain", "#5e2a1b", 0.48)
    trim = mat("trim", "#f7efe2", 0.45)
    sky = emit_mat("dr_window", "#48599e" if is_night else "#ffd29e", 0.72 if is_night else 0.90)
    leaves = [mat("leaf%d" % i, c, 0.7) for i, c in enumerate(("#e2711d", "#c0392b", "#f4b400", "#a0522d"))]

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 2.0), (size[0], size[1], 4.0), wain)
        B.box((cx, cy, 4.05), (size[0] + 0.06, size[1] + 0.06, 0.25), trim)
        B.box((cx, cy, 4.0 + (H - 4.0) / 2), (size[0], size[1], H - 4.0), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):                                    # windows with warm morning light, glowing fairy orbs, framed trim
        for x in (-11.0, 0.0, 11.0):
            B.box((x, Y0 + 0.3, 6.0), (5.4, 0.2, 4.8), trim)
            B.box((x, Y0 + 0.42, 6.0), (4.8, 0.1, 4.2), sky)
            B.box((x, Y0 + 0.5, 6.0), (0.2, 0.1, 4.2), trim)
        fairy = emit_mat("dr_fairy", "#ffd384", 5.2)
        for k in range(28):                         # warm fairy lights & autumn garland
            x = X0 + 1 + k * (X1 - X0 - 2) / 27
            z = 9.5 + 0.3 * math.sin(k * 0.7)
            B.cone((x, Y0 + 0.45, z), 0.16, 0.16, 0.16, fairy if k % 2 == 0 else leaves[k % 4], sides=10)

    def right(B):                                   # kitchen counter + cabinets on x = +X1
        B.box((X1 - 1.5, 3.0, 1.7), (3.0, 12.0, 3.4), mat("cabinet", "#6b8f71", 0.6))
        B.box((X1 - 1.5, 3.0, 3.5), (3.2, 12.2, 0.3), mat("counter_top", "#efe7da", 0.3))
        B.box((X1 - 0.6, 3.0, 7.6), (1.2, 12.0, 3.0), mat("cabinet", "#6b8f71", 0.6))
        B.box((X1 - 1.2, -1.0, 3.9), (1.0, 1.6, 0.5), mat("cutboard", "#c58a50", 0.6))

    wall_group("dr_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("dr_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("dr_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall_group("dr_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1 - 3.2, 0, 0), (-1, 0, 0), right)
    # Luxury AAA CC0 PBR dining table, chandelier, console & botanicals (zero chunky slab furniture)
    import aaa_world as _aaa
    _aaa.upgrade_dining_aaa(X1, abs(Y0), is_night, lights)
    C = Batch("dr_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("ceiling", "#f2ece1" if not is_night else "#25213a", 0.8))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, -2.0, H - 0.4), (8.0, 8.0), 420.0 * lights, "#ffe3be" if not is_night else "#7d8fe6", shadow=True, square=True)
    K.area_light((0, Y0 + 1.0, 6.0), (30.0, 5.0), 170.0 * lights, "#ffd49a" if not is_night else "#6c7fd8", shadow=False, rot=(math.radians(90), 0, 0))
