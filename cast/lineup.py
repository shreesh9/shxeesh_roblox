"""Whole cast in two rows from the saved models: python -m cast.lineup <out.png> <row height> <samples> names..."""
import math
import os
import sys

import bpy

from cast import render
from cast.build import OUT


def main() -> None:
    out, h, samples, names = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, step = bpy.context.scene, 2.7
    for i, n in enumerate(names):
        with bpy.data.libraries.load(os.path.join(OUT, n + ".blend")) as (src, dst):
            dst.objects = src.objects
        e, neck = bpy.data.objects.new(n, None), bpy.data.objects.new("neck", None)
        for o in (e, neck):
            sc.collection.objects.link(o)
        neck.parent, neck.rotation_euler.z = e, math.radians(-15)
        for o in dst.objects:
            sc.collection.objects.link(o)
            o.parent = neck if o["part"] == "Head" else e
        e.location.x, e.rotation_euler.z = ((len(names) - 1) / 2 - i) * step, math.radians(20)
    w, zh = step * len(names) + .1, 6.0
    render.stage(h, samples, -.35, zh - .35, w / zh, 0.0)
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.is_shadow_catcher = True
    sc.render.film_transparent = True
    for o in sc.objects:
        if o.type == "LIGHT":
            o.location *= 1.9
            o.data.size *= 2.2
            o.data.energy *= 4.0
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)


main()
