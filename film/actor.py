"""Cast members as posable puppets: pops between poses, idle life, talking mouths, and things held or worn."""
import math
import os
from dataclasses import dataclass, field

import bpy
from mathutils import Matrix, Vector

from cast.build import OUT
from film.faces import face

PIVOT: dict[str, tuple[float, float, float]] = {"Head": (0, 0, 4.05), "Right Arm": (.865, 0, 3.75), "Left Arm": (-.865, 0, 3.75), "Torso": (0, 0, 2.1)}
LEGS: dict[str, tuple[float, float, float]] = {"Right Leg": (.3, 0, 2.1), "Left Leg": (-.3, 0, 2.1)}
# channel -> (joint, axis); angles in degrees, arms swing forward with + on x and outward with + on y
ANGLES: dict[str, tuple[str, int, float]] = {
    "hp": ("Head", 0, 1), "hr": ("Head", 1, 1), "hy": ("Head", 2, 1), "rx": ("Right Arm", 0, 1), "ro": ("Right Arm", 1, -1), "rz": ("Right Arm", 2, 1),
    "lx": ("Left Arm", 0, 1), "lo": ("Left Arm", 1, 1), "lz": ("Left Arm", 2, 1), "rl": ("Right Leg", 0, 1), "ll": ("Left Leg", 0, 1)}
Key = tuple[float, dict[str, float]]


@dataclass
class Puppet:
    name: str
    root: bpy.types.Object
    tilt: bpy.types.Object                    # whole body, turns about the hips
    body: bpy.types.Object                    # above the hips
    joints: dict[str, bpy.types.Object]
    parts: list[bpy.types.Object]
    face_node: bpy.types.Node | None
    images: dict[str, bpy.types.Image] = field(default_factory=dict)


def empty(name: str, parent: bpy.types.Object | None, at: tuple[float, float, float]) -> bpy.types.Object:
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.location = parent, at
    return e


def load_parts(name: str) -> list[bpy.types.Object]:
    with bpy.data.libraries.load(os.path.join(OUT, name + ".blend")) as (src, dst):
        dst.objects = src.objects
    return list(dst.objects)


def attach(ob: bpy.types.Object, joint: bpy.types.Object, pivot: tuple[float, float, float]) -> None:
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = joint
    ob.matrix_parent_inverse = Matrix.Translation(-Vector(pivot))


def puppet(name: str) -> Puppet:
    root = empty(name, None, (0, 0, 0))
    hips = empty(name + "_tilt", root, (0, 0, 2.1))
    base = empty(name + "_base", hips, (0, 0, -2.1))
    body = empty(name + "_body", base, (0, 0, 2.1))
    up = empty(name + "_up", body, (0, 0, -2.1))
    joints = {p: empty(f"{name}_{p}", up, at) for p, at in PIVOT.items()} | {p: empty(f"{name}_{p}", base, at) for p, at in LEGS.items()}
    parts = load_parts(name)
    node = None
    for o in parts:
        part = o["part"]
        attach(o, joints[part], (PIVOT | LEGS)[part])
        if part == "Head" and o.name.split(".")[0] == "Head":
            node = next(n for n in o.data.materials[0].node_tree.nodes if n.name == "FACE")
    return Puppet(name, root, hips, body, joints, parts, node)


def wear(p: Puppet, source: str, names: tuple[str, ...], grow: float) -> list[bpy.types.Object]:
    """Borrow clothes from another cast member; grow fits the width, the depth gets extra so they sit on top."""
    out = []
    for o in load_parts(source):
        if o.name.split(".")[0] in names:
            part = o["part"]
            attach(o, p.joints[part], (PIVOT | LEGS)[part])
            o.scale = (o.scale[0] * grow, o.scale[1] * (grow + .18), o.scale[2])
            out.append(o)
        else:
            bpy.data.objects.remove(o)
    return out


def pop(x: float) -> float:
    """Ease out with a small overshoot."""
    if x <= 0:
        return 0.
    if x >= 1:
        return 1.
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def glide(x: float) -> float:
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def channels(keys: list[Key], t: float) -> dict[str, float]:
    """Each key starts a move towards its values; "d" is how long it takes, "soft": 1 drops the overshoot."""
    now: dict[str, float] = {}
    for t0, k in keys:
        d = k.get("d", .22)
        if t < t0:
            break
        e = 1. if t0 <= 0 and "d" not in k else (glide if k.get("soft") else pop)((t - t0) / d)
        for c, v in k.items():
            if c not in ("d", "soft"):
                now[c] = now.get(c, 0.) + (v - now.get(c, 0.)) * e
    return now


def apply(p: Puppet, at: tuple[float, float, float], yaw: float, keys: list[Key], t: float, clock: float, voice: float, walk: float) -> None:
    """Pose for this frame. voice 0..1 makes the head and chest bounce; walk is steps per second."""
    c = channels(keys, t)
    seed = sum(map(ord, p.name)) % 7
    breath = math.sin(clock * 2.4 + seed)
    w = math.sin(clock * math.pi * walk) if walk else 0.
    hop = abs(math.cos(clock * math.pi * walk)) * .16 if walk else 0.
    p.root.location = (at[0] + c.get("x", 0), at[1] + c.get("y", 0), at[2] + c.get("z", 0) + hop)
    p.root.rotation_euler = (0, 0, math.radians(yaw + c.get("yaw", 0)))
    sq = 1 + c.get("sq", 0) + .012 * voice
    p.root.scale = (1 - (sq - 1) * .5, 1 - (sq - 1) * .5, sq)
    p.tilt.rotation_euler = [math.radians(c.get(k, 0)) for k in ("tx", "ty", "tz")]
    p.body.rotation_euler = (math.radians(c.get("lean", 0) + .8 * breath - 2.5 * voice), math.radians(c.get("side", 0) + 4 * w), math.radians(c.get("twist", 0)))
    idle = {"rx": 2 * breath - 34 * w, "lx": 2 * breath + 34 * w, "ro": 4 + breath, "lo": 4 + breath, "rl": 36 * w, "ll": -36 * w,
            "hp": -1.2 * breath + 5 * voice, "hr": 2.5 * voice * math.sin(clock * 9)}
    talk = 16 * min(1., voice * 1.6)            # hands work while the mouth does
    idle["rx"] += (abs(c.get("rx", 0)) < 50) * talk * max(0., math.sin(clock * 5.1 + seed))
    idle["lx"] += (abs(c.get("lx", 0)) < 50) * talk * max(0., math.sin(clock * 4.3 + seed + 2))
    rot = {j: [0., 0., 0.] for j in p.joints}
    for ch, (j, ax, sg) in ANGLES.items():
        rot[j][ax] += sg * math.radians(c.get(ch, 0) + idle.get(ch, 0))
    for j, r in rot.items():
        p.joints[j].rotation_euler = r


def show_face(p: Puppet, look: str, level: int) -> None:
    key = f"{look}{level}"
    if key not in p.images:
        p.images[key] = bpy.data.images.load(face(p.name, look, level))
    if p.face_node is None:
        raise ValueError(f"{p.name} has no face to draw on")
    p.face_node.image = p.images[key]


def visible(obs: list[bpy.types.Object], on: bool) -> None:
    for o in obs:
        if o.hide_render == on:
            o.hide_render = not on
