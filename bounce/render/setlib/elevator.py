"""elevator: Cozy modern brushed-steel & oak elevator cab with glowing floor panel and red STOP button."""
import math
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, wood_floor_mat, plaster_wall_mat


def build(rng, lk):
    X0, X1, Y0, Y1, H = -6.8, 6.8, -5.8, 5.8, 10.5
    lights = float(lk.get("lights", 1.0))
    fl = wood_floor_mat("elev_floor", tile=5.5, tint="#8a5a36", tint_mix=0.40, rough_mult=0.35)
    plane("elev_floor", X0 - 15, Y0 - 15, X1 + 15, Y1 + 15, 0.0, fl)
    steel = mat("elev_steel", "#b8c0cc", 0.28)
    oak = mat("elev_oak", "#7d4f2d", 0.45)
    brass = mat("elev_brass", "#e0b048", 0.24)
    trim = mat("elev_trim", "#1f2530", 0.35)

    def wall(name, center, size, p, n, extra=None):
        B = Batch(name)
        B.box((center[0], center[1], H / 2), (size[0], size[1], H), steel)
        B.box((center[0], center[1], 1.7), (size[0] + 0.05, size[1] + 0.05, 3.2), oak)
        B.box((center[0], center[1], 0.25), (size[0] + 0.08, size[1] + 0.08, 0.5), trim)
        objs = B.build()
        if extra:
            objs += extra()
        cutaway(objs, p, n)

    def back():
        out = [K.mirror((0.0, Y0 + 0.42, 5.2), 7.8, 5.2)]
        rb = Batch("elev_back_trim")
        rb.box((0.0, Y0 + 0.45, 2.9), (12.0, 0.22, 0.22), brass)
        for sx in (-3.2, 3.2):
            rb.box((sx, Y0 + 0.35, 8.6), (0.35, 0.25, 0.8), emit_mat("elev_sconce", "#ffe0a3", 4.5))
        out += rb.build()
        return out

    def right():
        pb = Batch("elev_panel")
        # Illuminated button console on screen-left (+X wall)
        pb.box((X1 - 0.30, -1.6, 3.8), (0.20, 1.8, 3.2), trim)
        for k, bz in enumerate((4.9, 4.4, 3.9, 3.4)):
            pb.cone((X1 - 0.42, -1.6, bz), 0.14, 0.14, 0.08, emit_mat("flr_b%d" % k, "#fef08a", 3.2), sides=12)
        # Prominent glowing red STOP button
        pb.cone((X1 - 0.44, -1.6, 2.75), 0.20, 0.20, 0.12, emit_mat("stop_btn", "#ff2a38", 6.5), sides=14)
        # Overhead digital floor indicator
        pb.box((X1 - 0.32, 0.0, 8.0), (0.25, 2.4, 1.1), trim)
        pb.box((X1 - 0.45, 0.0, 8.0), (0.08, 1.8, 0.7), emit_mat("floor_num", "#fb7185", 4.0))
        return pb.build()

    wall("elev_back", (0, Y0 - 0.2, 0), (X1 - X0, 0.4), (0, Y0, 0), (0, 1, 0), back)
    wall("elev_front", (0, Y1 + 0.2, 0), (X1 - X0, 0.4), (0, Y1, 0), (0, -1, 0))
    wall("elev_left", (X0 - 0.2, 0, 0), (0.4, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall("elev_right", (X1 + 0.2, 0, 0), (0.4, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), right)

    C = Batch("elev_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 18, Y1 - Y0 + 18, 0.4), mat("elev_ceil", "#252a36", 0.7))
    for lx in (-2.4, 2.4):
        C.box((lx, 0, H - 0.06), (0.65, 8.6, 0.12), emit_mat("elev_strip", "#ffebd1", 3.5 * lights))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, 0, H - 0.3), (5.0, 6.0), 750.0 * lights, "#fff2dc", shadow=True, square=False)
    S.point((X1 - 1.2, -1.6, 3.6), "#ff6b78", 90.0, 0.35)
