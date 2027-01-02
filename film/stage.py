"""Town, sky, lights and lens for a shot."""
import math
import os
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Vector

from cast.render import CACHE
from world3d.build import _col

Vec = tuple[float, float, float]
TOWN = os.path.join(CACHE, "town.blend")


@dataclass(frozen=True)
class Sky:
    ramp: tuple[tuple[float, str], ...]
    sky: float                                  # sky light strength
    sun: float
    sun_color: Vec
    sun_height: float                           # degrees from straight up
    key: float                                  # hero light strengths and tints
    key_color: Vec
    rim: float
    rims: tuple[Vec, Vec]
    exposure: float


SKIES: dict[str, Sky] = {
    "golden": Sky(((0, "#ffc27a"), (.12, "#ff9d8f"), (.30, "#b07fd6"), (.62, "#3f63c8")), 1.55, 6.5, (1, .74, .56), 62, 2.1, (1, .88, .78), 1.0, ((1, .55, .62), (1, .74, .42)), .75),
    "day": Sky(((0, "#e9f6ff"), (.14, "#b4e0ff"), (.40, "#62b2ff"), (.8, "#2f79e0")), 1.1, 5.2, (1, .94, .82), 44, 1.5, (1, .95, .9), .8, ((1, .85, .9), (1, .92, .7)), .45),
    "night": Sky(((0, "#c27bb8"), (.10, "#8a5fc0"), (.34, "#4a3a9c"), (.8, "#1f2160")), 2.3, 2.8, (.62, .62, 1), 40, 1.9, (.95, .9, 1), 1.0, ((.42, .58, 1), (1, .62, .34)), .95),
}


def open_town() -> None:
    bpy.ops.wm.open_mainfile(filepath=TOWN)
    for name in ("plaza", "road", "path"):      # just rained: the ground mirrors the sky and the shop lights
        shader = next(n for n in bpy.data.materials[name].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Roughness"].default_value = .16
    for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)


def worlds() -> dict[str, bpy.types.World]:
    out = {}
    for name, k in SKIES.items():
        w = bpy.data.worlds.new(name)
        w.use_nodes = True
        nt = w.node_tree
        tc, sep, cr = (nt.nodes.new("ShaderNode" + n) for n in ("TexCoord", "SeparateXYZ", "ValToRGB"))
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        nt.links.new(sep.outputs[2], cr.inputs[0])
        e = cr.color_ramp.elements
        e[0].position, e[0].color = k.ramp[0][0], _col(k.ramp[0][1])
        e[1].position, e[1].color = k.ramp[-1][0], _col(k.ramp[-1][1])
        for p, c in k.ramp[1:-1]:
            e.new(p).color = _col(c)
        bg = nt.nodes["Background"]
        nt.links.new(cr.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = k.sky
        out[name] = w
    return out


def lamp(name: str, kind: str, size: float) -> bpy.types.Object:
    o = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
    bpy.context.scene.collection.objects.link(o)
    if kind == "AREA":
        o.data.size = size
    else:
        o.data.angle = size
    return o


def aim(o: bpy.types.Object, at: Vector, to: Vector) -> None:
    o.location = at
    o.rotation_euler = (to - at).to_track_quat("-Z", "Y").to_euler()


@dataclass
class Rigging:
    worlds: dict[str, bpy.types.World]
    sun: bpy.types.Object
    lights: list[bpy.types.Object]
    cam: bpy.types.Object


def rigging() -> Rigging:
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end, cam.data.dof.use_dof = 5000, True
    return Rigging(worlds(), lamp("sun", "SUN", .035), [lamp("key", "AREA", 3.5), lamp("rimL", "AREA", 1.6), lamp("rimR", "AREA", 1.6)], cam)


def set_light(r: Rigging, sky: str, az: float, mid: Vector, view: Vector) -> None:
    """Warm key beside the lens and two coloured edge lights behind the cast, sun from a fixed side of the lens."""
    k, sc = SKIES[sky], bpy.context.scene
    sc.world = r.worlds[sky]
    sc.view_settings.exposure = k.exposure
    r.sun.data.energy, r.sun.data.color = k.sun, k.sun_color
    r.sun.rotation_euler = (math.radians(k.sun_height), 0, math.radians(az))
    f = Vector((view.x, view.y, 0)).normalized()
    s, up = f.cross(Vector((0, 0, 1))), Vector((0, 0, 1))
    for o, at, p, c in ((r.lights[0], mid - f * 7 - s * 4 + up * 3.5, 620 * k.key, k.key_color), (r.lights[1], mid + f * 6 - s * 5 + up * 4, 1500 * k.rim, k.rims[0]), (r.lights[2], mid + f * 6 + s * 5.5 + up * 4, 1500 * k.rim, k.rims[1])):
        aim(o, at, mid)
        o.data.energy, o.data.color = p, c


def orbit(target: Vec, dist: float, az: float, el: float) -> Vector:
    """Camera spot; az 0 looks along +Y, growing az walks round to the right (+X) side."""
    a, e = math.radians(az), math.radians(el)
    return Vector(target) + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist


def set_camera(r: Rigging, at: Vector, to: Vector, lens: float, roll: float, focus: float, stop: float) -> None:
    c = r.cam
    c.location = at
    c.rotation_euler = ((to - at).to_track_quat("-Z", "Y").to_matrix() @ _roll(roll)).to_euler()
    c.data.lens, c.data.dof.focus_distance, c.data.dof.aperture_fstop = lens, focus, stop


def _roll(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 3, "Z")


def renderer(w: int, h: int, samples: int, gpu: bool) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.transparent_max_bounces = samples, True, 4, 12
    c.use_adaptive_sampling, c.adaptive_threshold = True, .03
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    sc.render.use_persistent_data = True
    if gpu:
        pref = bpy.context.preferences.addons["cycles"].preferences
        kind = next((k for k in ("OPTIX", "CUDA", "HIP", "ONEAPI") if any(d.type == k for d in (pref.get_devices_for_type(k) or []))), None)
        if kind is None:
            raise RuntimeError("no graphics card that Blender can render with")
        pref.compute_device_type = kind
        for d in pref.devices:
            d.use = d.type == kind
        c.device, c.denoiser, c.denoising_use_gpu = "GPU", "OPENIMAGEDENOISE", True
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Punchy"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format, sc.render.image_settings.compression = "PNG", 15
