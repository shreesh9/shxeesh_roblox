"""Narration for an episode with Kokoro: python -m film.voice <episode> <out dir> <kokoro model> <voices file>

Writes vo.wav, lines.json (start and end of every line), words.json (captions) and env.json (loudness per speaker)."""
import importlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass

import numpy as np
import onnx
import soundfile as sf
from kokoro_onnx import Kokoro
from onnx import TensorProto, helper

from film.script import Line

SR = 48000
# locked voices: narration blend per cast member
MIX: dict[str, dict[str, float]] = {
    "mia": {"af_heart": .46, "af_nicole": .38, "af_aoede": .16},
    "shxeesh": {"am_onyx": .55, "am_michael": .45},
    "lily": {"af_bella": .55, "af_sky": .45},
    "max": {"am_onyx": 1.},
    "leo": {"am_puck": .6, "am_liam": .4},
    "noob": {"am_echo": .5, "am_puck": .5},
}


# a steady half semitone below the blend is part of Shxeesh's locked voice
DEPTH: dict[str, float] = {"shxeesh": -.5}
# how much wider than the model's own reading the voice moves up and down: flat reading is what sounds like a machine
RANGE: dict[str, float] = {"mia": 1.45, "lily": 1.38, "shxeesh": 1.22, "max": 1.14, "leo": 1.3, "noob": 1.5}
STRESS = (1.24, 3.2, 1.16)                      # a *starred* word: longer, semitones higher, louder
FRAME = 600                                     # samples per duration step of the model, at 24 kHz


def directed(path: str) -> str:
    """Copy of the model whose timing and melody can be steered: extra inputs stretch (per sound) and melody (per half step)."""
    out = path.replace(".onnx", ".directed.onnx")
    if os.path.exists(out):
        return out
    m = onnx.load(path)
    g = m.graph
    length, tune = "/encoder/Div_output_0", "/encoder/Squeeze_output_0"
    for src, knob in ((length, "stretch"), (tune, "melody")):
        for n in g.node:
            for i, name in enumerate(n.input):
                if name == src:
                    n.input[i] = src + "_led"
        at = next(i for i, n in enumerate(g.node) if src in n.output)
        g.node.insert(at + 1, helper.make_node("Mul", [src, knob], [src + "_led"], name="led_" + knob))
        g.input.append(helper.make_tensor_value_info(knob, TensorProto.FLOAT, [knob + "_length"]))
    g.node.append(helper.make_node("Identity", ["/encoder/Clip_output_0"], ["steps"]))
    g.node.append(helper.make_node("Identity", [tune], ["tune"]))
    g.output.append(helper.make_tensor_value_info("steps", TensorProto.FLOAT, None))
    g.output.append(helper.make_tensor_value_info("tune", TensorProto.FLOAT, None))
    onnx.save(m, out)
    return out


@dataclass(frozen=True)
class Take:
    audio: np.ndarray                           # 48 kHz
    words: list[tuple[float, float]]            # start and end of every spoken word, seconds into the audio


def speak(k: Kokoro, ln: Line) -> Take:
    """Read a line twice: once to hear the model's own melody, then again with the melody and rhythm shaped."""
    style = sum(w * k.get_voice_style(v) for v, w in MIX[ln.who].items())
    spoken = ln.say.split()
    stressed = [w.startswith("*") for w in spoken]
    sounds = [k.tokenizer.phonemize(w.replace("*", ""), "en-us").strip() for w in spoken]
    whole = k.tokenizer.phonemize(ln.say.replace("*", ""), "en-us").strip()
    if len(whole.split()) == len(sounds):       # running speech when its words can be told apart
        sounds = whole.split()
    tokens, owner = [0], [-1]
    for i, w in enumerate(sounds):
        ids = k.tokenizer.tokenize(w + (" " if i < len(sounds) - 1 else ""), None)
        tokens += ids
        owner += [i] * len(ids)
    tokens, own = tokens + [0], np.array(owner + [-1])
    low = 2 ** (DEPTH.get(ln.who, 0.) / 12)
    rng = np.random.default_rng(len(ln.say) * 31 + len(spoken))
    pace = np.array([STRESS[0] if x else .95 + .07 * rng.standard_normal() * .5 for x in stressed])
    pace[-1] = max(pace[-1], 1.05)              # people slow down into the end of a thought
    stretch = np.where(own >= 0, pace[own], 1.).astype(np.float32)
    feed = {"tokens": np.array([tokens], np.int64), "style": style[len(tokens) - 3].astype(np.float32), "speed": np.array([ln.speed / low], np.float32), "stretch": stretch}
    _, steps, tune = k.sess.run(None, feed | {"melody": np.ones(1, np.float32)})
    ends = np.cumsum(steps.ravel())
    edge = np.array([[ends[np.flatnonzero(own == i)[0] - 1], ends[np.flatnonzero(own == i)[-1]]] for i in range(len(sounds))])
    f0 = tune.ravel()
    on = f0 > 60
    st = 12 * np.log2(np.maximum(f0, 60) / 100)
    mid = float(np.median(st[on]))
    now = np.arange(len(f0)) / 2
    bump = sum(STRESS[1] * np.exp(-((now - a - .4 * (b - a)) / (.55 * (b - a))) ** 2) for (a, b), x in zip(edge, stressed) if x)
    want = np.clip((st - mid) * RANGE[ln.who], -8, 12) + mid + ln.pitch + bump
    a = k.sess.run(None, feed | {"melody": (2 ** ((want - st) / 12)).astype(np.float32)})[0].ravel()
    loud = np.interp(np.arange(len(a)) / FRAME, edge.mean(1), [STRESS[2] if x else 1. for x in stressed])
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", "24000", "-ac", "1", "-i", "-", "-af",
                        f"asetrate={24000 * low:.2f},aresample={SR},highpass=f=70,bass=g=2:f=130,treble=g=1.5:f=5500,aecho=1:1:11|23|37:.055|.035|.02", "-f", "f32le", "-ar", str(SR), "-"],
                       input=(a * loud).astype(np.float32).tobytes(), capture_output=True, check=True)
    b = np.frombuffer(p.stdout, np.float32).astype(float)
    b = b / np.sqrt((b[np.abs(b) > .012] ** 2).mean()) * .15 * ln.gain
    lit = np.flatnonzero(np.abs(b) > .012)
    first, end = max(0, lit[0] - 400), min(len(b), lit[-1] + 2400)
    b = b[first:end].copy()
    b[-1400:] *= np.linspace(1, 0, 1400)
    sec = np.clip(edge * FRAME / 24000 / low - first / SR, 0, len(b) / SR)
    return Take(b, [(float(x), float(y)) for x, y in sec])


def spans(ln: Line, take: Take, t0: float) -> list[tuple[float, float, str, str]]:
    """Caption words with the times they are really spoken; 847~3 covers three spoken words."""
    show = ln.show.split()
    groups = [int(w.split("~")[1]) if "~" in w else 1 for w in show]
    if sum(groups) != len(take.words):
        raise ValueError(f"captions do not match the voice: {ln.show!r} vs {ln.say!r}")
    out, i = [], 0
    for w, n in zip(show, groups):
        out.append((round(t0 + take.words[i][0], 3), round(t0 + take.words[i + n - 1][1], 3), w.split("~")[0], ln.tint))
        i += n
    return out


def main() -> None:
    ep = importlib.import_module("film.episodes." + sys.argv[1])
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    k = Kokoro(directed(sys.argv[3]), sys.argv[4])
    t, chunks, marks, words, env = ep.LEAD, [np.zeros(int(ep.LEAD * SR))], [], [], {}
    takes = []
    for ln in ep.LINES:
        take = speak(k, ln)
        b = take.audio
        d = len(b) / SR
        marks.append((round(t, 3), round(t + d, 3)))
        words += spans(ln, take, t)
        takes.append((ln.who, t, b))
        chunks += [b, np.zeros(int(ln.pause * SR))]
        t = sum(map(len, chunks)) / SR
    vo = np.concatenate(chunks)
    for who in {w for w, _, _ in takes}:
        e = np.zeros(len(vo) // 480 + 1)
        for w, t0, b in takes:
            if w == who:
                lv = np.sqrt(np.add.reduceat(b ** 2, np.arange(0, len(b), 480)) / 480)
                i = int(t0 * 100)
                e[i:i + len(lv)] = np.clip(lv / .22, 0, 1)
        env[who] = np.round(e, 3).tolist()
    sf.write(os.path.join(out, "vo.wav"), vo * min(1., .95 / np.abs(vo).max()), SR)
    for name, data in (("lines", marks), ("words", words), ("env", env)):
        json.dump(data, open(os.path.join(out, name + ".json"), "w"))
    print("seconds", round(t, 2), "words", len(words))


if __name__ == "__main__":
    main()
