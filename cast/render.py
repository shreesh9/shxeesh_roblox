"""Turntable still of one character: python -m cast.render <name> <out.png> <height px> <samples> [crop z0 z1]"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache")


def stage(h: int, samples: int, z0: float, z1: float, aspect: float, yaw: float) -> None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.cycles.max_bounces = 5
    sc.render.resolution_x, sc.render.resolution_y = int(h * aspect), h
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "Medium High Contrast"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs[0].default_value = (.95, .94, 1, 1)
    bg.inputs[1].default_value = .22
    lp, b2, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeMixShader")
    b2.inputs[0].default_value = (.96, .96, .97, 1)
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1])
    nt.links.new(b2.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0])
    mid = Vector((0, 0, (z0 + z1) / 2))
    a = math.radians(yaw)
    D = 22
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = mid + Vector((math.sin(a) * D, math.cos(a) * D, .6))
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit, cam.data.sensor_height = "VERTICAL", 24
    cam.data.lens = 24 * D / (z1 - z0)
    for ang, el, size, e, col in ((-38, 42, 3, 520, (1, .97, .95)), (55, 20, 6, 90, (.93, .95, 1)), (150, 45, 4, 420, (.95, .93, 1)), (-140, 35, 4, 420, (1, .95, .98))):
        L = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
        sc.collection.objects.link(L)
        t, p = math.radians(yaw + ang), math.radians(el)
        L.location = mid + Vector((math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), math.sin(p))) * 8
        L.rotation_euler = (mid - L.location).to_track_quat("-Z", "Y").to_euler()
        L.data.energy, L.data.size, L.data.color = e, size, col


def turn(rig: "parts.Rig", deg: float) -> None:
    """The sheet turns the heads to camera."""
    e = bpy.data.objects.new("neck", None)
    bpy.context.scene.collection.objects.link(e)
    bpy.context.view_layer.update()
    for ob in rig.parts["Head"]:
        ob.parent = e
    e.rotation_euler.z = math.radians(deg)


def main() -> None:
    a = sys.argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from cast import parts
    people = importlib.import_module("cast.people")
    rig = parts.Rig({})
    os.makedirs(CACHE, exist_ok=True)
    people.CAST[a[1]](rig, CACHE)
    turn(rig, -17)
    z0, z1 = (float(a[5]), float(a[6])) if len(a) > 6 else (-.1, 5.35)
    stage(int(a[3]), int(a[4]), z0, z1, float(a[7]) if len(a) > 7 else .52, 27.0)
    bpy.context.scene.render.filepath = a[2]
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
