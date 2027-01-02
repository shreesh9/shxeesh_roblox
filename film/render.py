"""Render an episode's frames: python -m film.render <episode> <voice dir> <out dir> <w> <h> <fps> <samples> <gpu 0|1> <t0> <t1> [step]"""
import importlib
import json
import math
import os
import sys
import time
from dataclasses import replace

import bpy
import numpy as np
from mathutils import Vector

from film import props as P
from film import stage as S
from film.actor import Puppet, apply, channels, glide, pop, puppet, show_face, visible
from film.script import Act, Cam, Shot, Thing

Env = dict[str, np.ndarray]                     # speaker -> loudness 0..1, 100 steps a second


class Set:
    """Everything loaded once and reused by every shot."""

    def __init__(self, ep: object) -> None:
        S.open_town()
        self.rig = S.rigging()
        self.cast: dict[str, Puppet] = {n: puppet(n) for n in ep.CAST}
        self.things: dict[str, bpy.types.Object] = ep.props()
        self.outfits: dict[tuple[str, str], tuple[list[bpy.types.Object], list[bpy.types.Object]]] = ep.outfits(self.cast)
        self.counters: dict[str, bpy.types.Object] = {}
        self.petals = [P.petals(150, (26, 26, 14), P.plain("petal", "#ffb3cf", .6, 0), 3, .15), P.petals(40, (9, 8, 9), P.plain("petal2", "#ffc9dd", .6, 0), 5, .11)]
        self.rain = [P.rain(900, (26, 22, 16), 4)]
        self.splash = P.splashes(26, .3, 1)
        for p in self.cast.values():
            visible(p.parts, False)
        for o in [*(q for g in self.things.values() for q in P.descendants(g)), *(q for on, _ in self.outfits.values() for q in on), *self.petals, *self.rain, *self.splash]:
            o.hide_render = True
        self.shown: set[str] = set()

    def counter(self, who: str, value: str) -> bpy.types.Object:
        k = f"{who}|{value}"
        if k not in self.counters:
            self.counters[k] = P.counter(value)
        return self.counters[k]


def last(seq: list[tuple[float, str]], t: float) -> tuple[float, str]:
    out = seq[0]
    for k in seq:
        if k[0] <= t:
            out = k
    return out


def loud(env: Env, who: str, t: float) -> float:
    e = env.get(who)
    i = int(t * 100)
    return float(e[i]) if e is not None and 0 <= i < len(e) else 0.


def mouth(v: float) -> int:
    return 0 if v < .16 else 1 if v < .62 else 2


def do_act(st: Set, a: Act, t: float, clock: float, env: Env, az: float, room: float) -> set[str]:
    """Pose, face and counter; room is how many studs the picture is wide."""
    p = st.cast[a.who]
    v = loud(env, a.who, clock)
    apply(p, a.at, a.yaw, a.keys, t, clock, v, a.walk)
    t_look, look = last(a.looks, t)
    flap = mouth(loud(env, a.who, math.floor(clock * 14) / 14))
    blink = (clock * .37 + sum(map(ord, a.who)) * .13) % 1 < .028 and look not in ("happy", "squeeze", "shocked", "crying") and t - t_look > .4
    show_face(p, "blink" if blink and flap == 0 else look, 0 if blink and flap == 0 else flap)
    on = {a.who}
    for w in a.wears:
        on.add(f"wear:{a.who}:{w}")
    if a.count:
        t1, val = last(a.count, t)
        if val and t >= a.count[0][0]:
            g = st.counter(a.who, val)
            bpy.context.view_layer.update()
            h = p.joints["Head"].matrix_world.translation
            g.location = (h.x, h.y, h.z + 1.78 + a.lift + .05 * math.sin(clock * 2.2))
            first = t1 == a.count[0][0]
            k = pop((t - t1) / .26) if first and t1 > 0 else 1 + .28 * max(0., 1 - (t - t1) / .22) * (t1 > 0)
            g.scale = [max(.001, k * min(.74, .80 * room / P.sign_width(val)))] * 3
            g.rotation_euler = (0, .0, math.radians(az))
            on.add(f"count:{a.who}|{val}")
    return on


def do_thing(st: Set, th: Thing, t: float, az: float) -> set[str]:
    g, c = st.things[th.name], channels(th.keys, t)
    if t < th.keys[0][0] or c.get("s", 1.) < .01:
        return set()
    who, _, joint = th.parent.partition(":")
    want = (st.cast[who].joints[joint] if joint else st.cast[who].root) if who else None
    if g.parent != want:
        g.parent = want
    g.location = (c.get("x", 0), c.get("y", 0), c.get("z", 0))
    g.rotation_euler = [math.radians(c.get(k, 0)) for k in ("rx", "ry", "rz")]
    if th.face_cam:
        base = math.degrees(want.matrix_world.to_euler().z) if want else 0
        g.rotation_euler = (0, math.radians(c.get("ry", 0)), math.radians(az - base))
    g.scale = [c.get("s", 1.)] * 3
    return {"thing:" + th.name}


def air(st: Set, kind: str, clock: float, mid: Vector, cam: Vector) -> set[str]:
    near = cam + (mid - cam) * .45
    if kind == "petals":
        for o, c, sp, h in ((st.petals[0], mid, 1.1, 14), (st.petals[1], near, 1.5, 9)):
            o.location = (c.x + 1.2 * math.sin(clock * .6) - clock * .5 % 3, c.y, c.z + 2 - (clock * sp) % (h * .28))
            o.rotation_euler = (.10 * math.sin(clock * .9), .14 * math.sin(clock * .7), .12 * clock)
        return {"air:petals"}
    if kind == "rain":
        f = int(clock * 30)
        rng = np.random.default_rng(f)
        for o, c in ((st.rain[0], mid),):
            o.location = (c.x + rng.uniform(-1, 1), c.y + rng.uniform(-1, 1), c.z + 2 - (clock * 23) % 3)
            o.rotation_euler = (0, 0, rng.integers(0, 4) * math.pi / 2)
        for i, o in enumerate(st.splash):
            ph = (clock * 2.6 + i * .377) % 1
            r = np.random.default_rng(i * 977 + int(clock * 2.6 + i * .377))
            o.location = (mid.x + r.uniform(-7, 7), mid.y + r.uniform(-7, 7), 1.34)
            o.scale = [max(.02, ph)] * 3
        return {"air:rain"}
    return set()


def members(st: Set, key: str) -> list[bpy.types.Object]:
    kind, _, rest = key.partition(":")
    if kind == "count":
        return P.descendants(st.counters[rest])
    if kind == "thing":
        return P.descendants(st.things[rest])
    if kind == "wear":
        who, name = rest.split(":")
        return st.outfits[who, name][0]
    if kind == "air":
        return st.petals if rest == "petals" else [*st.rain, *st.splash]
    return st.cast[key].parts


def swap(st: Set, on: set[str]) -> None:
    """Show exactly these groups; outfits also hide what they cover."""
    for k in st.shown - on:
        visible(members(st, k), False)
    for k in on - st.shown:
        visible(members(st, k), True)
    for (who, name), (_, covers) in st.outfits.items():
        if who in on and covers:
            hide = any(f"wear:{who}:{n}" in on for (w, n), (_, c) in st.outfits.items() if w == who and c is covers)
            visible(covers, not hide)
    st.shown = on


def blend(a: Cam, b: Cam, k: float) -> Cam:
    def m(x: float, y: float) -> float:
        return x + (y - x) * k
    return Cam((m(a.target[0], b.target[0]), m(a.target[1], b.target[1]), m(a.target[2], b.target[2])), m(a.dist, b.dist), m(a.az, b.az), m(a.el, b.el), m(a.lens, b.lens), m(a.roll, b.roll))


def frame(st: Set, sh: Shot, clock: float, env: Env) -> None:
    t, k = clock - sh.t0, (clock - sh.t0) / (sh.t1 - sh.t0)
    c = blend(sh.a, sh.b, pop(t / .3) if sh.snap else glide(k) * .6 + k * .4)
    jolt = sum(a * math.exp(-(t - q) * 9) for q, a in sh.shakes if t >= q)
    c = replace(c, target=(c.target[0], c.target[1], c.target[2] - .05 * c.dist))      # faces in the upper half, words below them
    drift = Vector((math.sin(clock * 1.3), math.cos(clock * 1.7), math.sin(clock * 2.1))) * .012 * c.dist / 6
    kick = Vector((math.sin(clock * 91), 0, math.cos(clock * 77))) * jolt
    to = Vector(c.target) + kick
    cam = S.orbit(c.target, c.dist, c.az, c.el) + drift + kick * .6
    S.set_light(st.rig, sh.sky, sh.a.az + sh.sun, Vector(sh.a.target), Vector(sh.a.target) - S.orbit(sh.a.target, 1, sh.a.az, 0))
    on: set[str] = set()
    for a in sh.acts:
        on |= do_act(st, a, t, clock, env, c.az, c.dist * 20.25 / c.lens)
    bpy.context.view_layer.update()
    for th in sh.things:
        on |= do_thing(st, th, t, c.az)
    on |= air(st, sh.air, clock, Vector(sh.a.target), cam)
    swap(st, on)
    S.set_camera(st.rig, cam, to, c.lens, c.roll, (cam - Vector(c.target)).length, sh.stop * 2.6)


def envelopes(path: str) -> Env:
    return {k: np.asarray(v, float) for k, v in json.load(open(os.path.join(path, "env.json"))).items()}


def main() -> None:
    ep = importlib.import_module("film.episodes." + sys.argv[1])
    voice, out = sys.argv[2], sys.argv[3]
    w, h, fps, samples, gpu = (int(v) for v in sys.argv[4:9])
    t0, t1 = float(sys.argv[9]), float(sys.argv[10])
    step = int(sys.argv[11]) if len(sys.argv) > 11 else 1
    marks = json.load(open(os.path.join(voice, "lines.json")))
    shots: list[Shot] = ep.shots(marks)
    env = envelopes(voice)
    os.makedirs(out, exist_ok=True)
    st = Set(ep)
    S.renderer(w, h, samples, bool(gpu))
    end = min(t1, shots[-1].t1)
    for i in range(math.ceil(t0 * fps - 1e-6), math.ceil(end * fps - 1e-6), step):
        path = os.path.join(out, f"f{i:05d}.png")
        if os.path.exists(path):
            continue
        clock = i / fps
        sh = next(s for s in reversed(shots) if clock >= s.t0 - 1e-6)
        tic = time.time()
        frame(st, sh, clock, env)
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {i} {clock:.2f}s took {time.time() - tic:.1f}", flush=True)


if __name__ == "__main__":
    main()
