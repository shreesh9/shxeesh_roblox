"""Cast standing in the town, from saved files: python -m world3d.scene <out> <w> <h> <samples> <lens> <cam> <target> <sun azimuth> [name,x,y,yaw,armL,armR,headyaw ...]"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

from cast.build import OUT
from world3d.build import Batch, cards, sunset
from world3d.shot import TOWN, shoot

PIVOT = {"Head": (0, 0, 4.05), "Right Arm": (.865, 0, 3.75), "Left Arm": (-.865, 0, 3.75), "Right Leg": (.3, 0, 2.1), "Left Leg": (-.3, 0, 2.1)}


def actor(name: str, at: tuple[float, float, float], yaw: float, pose: dict[str, tuple[float, float, float]]) -> None:
    """Load a cast member and pose its six parts (degrees about x, y, z)."""
    with bpy.data.libraries.load(os.path.join(OUT, name + ".blend")) as (src, dst):
        dst.objects = src.objects
    root = bpy.data.objects.new(name, None)
    sc = bpy.context.scene.collection
    sc.objects.link(root)
    joints = {}
    for o in dst.objects:
        part = o["part"]
        if part not in joints:
            e = bpy.data.objects.new(part, None)
            sc.objects.link(e)
            e.parent, e.location = root, PIVOT.get(part, (0, 0, 0))
            e.rotation_euler = [math.radians(a) for a in pose.get(part, (0, 0, 0))]
            joints[part] = e
        sc.objects.link(o)
        o.parent = joints[part]
        o.matrix_parent_inverse = Matrix.Translation(-Vector(PIVOT.get(part, (0, 0, 0))))
    f = bpy.data.objects.new("hero_focus", None)
    sc.objects.link(f)
    f.location = (at[0], at[1], 5.2)
    root.location, root.rotation_euler = at, (0, 0, math.radians(yaw))


def light(pos: Vector, to: Vector, power: float, size: float, color: tuple[float, float, float]) -> None:
    L = bpy.data.objects.new("hero", bpy.data.lights.new("hero", "AREA"))
    bpy.context.scene.collection.objects.link(L)
    L.location, L.data.energy, L.data.size, L.data.color = pos, power, size, color
    L.rotation_euler = (to - pos).to_track_quat("-Z", "Y").to_euler()


def hero_light(cam: Vector, mid: Vector) -> None:
    """Warm key beside the camera, pink and gold edge lights behind the cast."""
    f = (mid - cam).normalized()
    r = f.cross(Vector((0, 0, 1)))
    up = Vector((0, 0, 1))
    light(mid - f * 7 - r * 5 + up * 4, mid, 620, 3.5, (1, .86, .74))
    light(mid + f * 6 - r * 5 + up * 4, mid, 1500, 1.6, (1, .55, .62))
    light(mid + f * 6 + r * 5.5 + up * 4, mid, 1500, 1.6, (1, .74, .42))


def petals(mid: Vector) -> None:
    rng = np.random.default_rng(3)
    B = Batch()
    cards(B, "sakura", rng.uniform(-1, 1, (260, 3)) * [9, 13, 6] + np.array(mid) + [0, 2, 3], .13, rng)
    B.objects("petals", {"sakura": bpy.data.materials["sakura"]}, bpy.context.scene.collection, ())


def main() -> None:
    a = sys.argv
    bpy.ops.wm.open_mainfile(filepath=TOWN)
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    sunset(float(a[8]))
    spots = []
    for spec in a[9:]:
        n, *v = spec.split(",")
        x, y, yaw, al, ar, hy = (float(q) for q in v)
        spots.append(Vector((x, y, 4.6)))
        actor(n, (x, y, 1.15), yaw, {"Left Arm": (al, 0, 0), "Right Arm": (ar, 0, 0), "Head": (0, 0, hy)})
    cam = Vector([float(v) for v in a[6].split(",")])
    if spots:
        mid = sum(spots, Vector()) / len(spots)
        hero_light(cam, mid)
        petals(mid)
    bpy.context.view_layer.update()
    shoot(a[1], int(a[2]), int(a[3]), int(a[4]), float(a[5]), Vector([float(v) for v in a[6].split(",")]), Vector([float(v) for v in a[7].split(",")]))


if __name__ == "__main__":
    main()
