"""Prepare an external voiceover: tighten pauses, speed to a target length, force-align every word.

    python bounce/tools/vo_prep.py <clip_dir> <script.txt> [target_seconds=89] [max_pause=0.22]

Reads <clip_dir>/audio/vo_raw.(mp3|wav). Writes <clip_dir>/audio/vo.wav (48 kHz mono) and
<clip_dir>/timings.json = {"words": [...], "times": [[start, end], ...]}.
"""
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import settings  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
import narrate as N  # noqa: E402

clip, script = sys.argv[1], sys.argv[2]
target = float(sys.argv[3]) if len(sys.argv) > 3 else 89.0
_vcfg = settings.load()["voice"]
_dflt_maxp = float(_vcfg.get("max_pause", 0.22))
_pp = os.path.join(clip, "plan.json")
if os.path.exists(_pp):
    try:
        _pdata = json.load(open(_pp, encoding="utf8"))
        if any(b.get("speaker") for b in (_pdata.get("beats") or [])):
            _dflt_maxp = max(_dflt_maxp, float(_vcfg.get("dramatic_pause_between_speakers_sec", 0.24)))
    except Exception:
        pass
maxp = float(sys.argv[4]) if len(sys.argv) > 4 else _dflt_maxp
A = os.path.join(clip, "audio")
raw = [os.path.join(A, f) for f in os.listdir(A) if f.startswith("vo_raw")][0]
SR = N.SR


def read(path, sr):
    tmp = os.path.join(A, "_tmp.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(sr), "-ac", "1", tmp], check=True)
    f = wave.open(tmp)
    a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    f.close()
    return a


def write(path, a, sr):
    w = wave.open(path, "w")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


_acfg = settings.load().get("audio") or {}
_intro_sec = float(_acfg.get("intro_music_hook_sec", 0.0))
a = read(raw, SR)
a = N.tidy(a, SR, maxp)
d0 = len(a) / SR
speed = min(1.25, max(1.0, d0 / target))
tight = os.path.join(A, "_tight.wav")
write(tight, a, SR)
out48 = os.path.join(A, "vo.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tight, "-filter:a", "atempo=%.4f" % speed, "-ar", "48000",
                "-ac", "1", out48], check=True)
a = read(out48, SR)
if _intro_sec > 0.01:
    lead = np.zeros(int(round(_intro_sec * SR)), dtype=np.float32)
    a = np.concatenate([lead, a])
    write(out48, a, SR)
dur = len(a) / SR
raw_txt = open(script, encoding="utf8").read()
clean_txt = re.sub(r"\[[a-zA-Z0-9_]+\s*:\s*(.*?)\]", r"\1", raw_txt, flags=re.DOTALL)
toks = clean_txt.split()
align = N.aligner()
T = align(a[int(round(_intro_sec * SR)):] if _intro_sec > 0.01 else a, toks)
T = N.fill(T, toks, len(a) / SR - _intro_sec)
if _intro_sec > 0.01:
    T = [(s + _intro_sec, e + _intro_sec) for s, e in T]
json.dump(dict(words=toks, times=[[round(s, 3), round(e, 3)] for s, e in T], duration=round(dur, 3)),
          open(os.path.join(clip, "timings.json"), "w"), indent=0)
miss = sum(1 for x in align(a, toks) if x is None)
print("raw %.1fs  tidy %.1fs  speed %.3f  final %.1fs  words %d  unaligned %d" % (
    len(read(raw, SR)) / SR, d0, speed, dur, len(toks), miss))
