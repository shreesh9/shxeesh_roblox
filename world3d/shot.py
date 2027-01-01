"""One still of the town: python -m world3d.shot <out.png> <w> <h> <samples> <lens> <camera x,y,z> <target x,y,z> <sun azimuth>"""
import os
import sys
import time

import bpy
from mathutils import Vector

from cast.render import CACHE
from world3d.build import build_world, sunset

TOWN = os.path.join(CACHE, "town.blend")       # saved here, reused by world3d.scene


def focus_distance(pos: Vector) -> float:
    """Distance to the nearest cast member, or far away when the street is empty."""
    d = [(o.matrix_world.translation - pos).length for o in bpy.data.objects if o.name.startswith("hero_focus")]
    return min(d) if d else 60.0


def shoot(out: str, w: int, h: int, samples: int, lens: float, pos: Vector, to: Vector) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, True, 4
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Punchy"
    sc.view_settings.exposure = .35
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location, cam.data.lens, cam.data.clip_end = pos, lens, 5000
    cam.rotation_euler = (to - pos).to_track_quat("-Z", "Y").to_euler()
    if h > w:                                        # portrait shots get a shallow lens
        cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, .24
        cam.data.dof.focus_distance = focus_distance(pos)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)


def main() -> None:
    a = sys.argv
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(CACHE, exist_ok=True)
    build_world()
    sunset(float(a[8]))
    print("BUILT %.1fs" % (time.time() - t), len(bpy.data.objects), "objects")
    bpy.ops.wm.save_as_mainfile(filepath=TOWN)
    shoot(a[1], int(a[2]), int(a[3]), int(a[4]), float(a[5]), Vector([float(v) for v in a[6].split(",")]), Vector([float(v) for v in a[7].split(",")]))
    print("DONE %.1fs" % (time.time() - t))


if __name__ == "__main__":
    main()
