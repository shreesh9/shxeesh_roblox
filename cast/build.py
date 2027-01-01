"""Build every cast member into assets/cast3d/<name>.blend: python -m cast.build [names...]"""
import os
import sys

import bpy

from cast import parts
from cast.people import CAST

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "cast3d")


def build(name: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig = parts.Rig({})
    CAST[name](rig, OUT)
    for part, obs in rig.parts.items():
        for ob in obs:
            ob["part"] = part                       # the animator re-parents by this tag
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + ".blend"), compress=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or list(CAST):
        build(n)
