"""Render a segmented story clip end to end.

    python bounce/tools/story_render.py <clip_dir> [--res 540x960] [--samples 12] [--quality preview|final]
                                        [--segs 0,3,5] [--only-post]

<clip_dir>/story.py defines SEGMENTS and build(index); timings.json holds word times; audio/vo.wav the voice.
Steps: each segment -> run.py (frames in <clip>/segs/<i>/frames) -> joined into <clip>/frames (absolute numbering)
-> word captions (1-2 words, just below the middle) -> sfx.json from the segments' "sfx" effects + impacts
-> audio mix (audio_tools/mix.py) -> <clip>/out.mp4.
"""
import argparse
import glob
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

_t_start = time.perf_counter()

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
sys.path.insert(0, HERE)
import post  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("--res", default="540x960")
ap.add_argument("--samples", type=int, default=12)
ap.add_argument("--quality", default=None)
ap.add_argument("--segs", default=None)
ap.add_argument("--only-post", action="store_true")
ap.add_argument("--ambience", action="store_true", help="add per-set ambience beds (off by default: user 2026-11-18)")
ap.add_argument("--jobs", type=int, default=3, help="segments rendered at the same time")
ap.add_argument("--grade", default="vivid", help="colour grade preset from grade.py, or none")
ap.add_argument("--music-db", default=None, help="music bed level under the voice, dB (defaults to settings.json)")
args = ap.parse_args()
clip = os.path.abspath(args.clip)

spec = importlib.util.spec_from_file_location("story", os.path.join(clip, "story.py"))
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)
FPS = story.FPS
segs = list(range(len(story.SEGMENTS))) if not args.segs else [int(s) for s in args.segs.split(",")]

# ------------------------------------------------------------------ 1. render segments
_t_render = 0.0
if not args.only_post:
    _t0 = time.perf_counter()
    from concurrent.futures import ThreadPoolExecutor

    def render_seg(i):
        out = os.path.join(clip, "segs", str(i))
        cmd = [sys.executable, os.path.join(B, "run.py"), os.path.join(clip, "story.py"), "--fps", str(FPS),
               "--res", args.res, "--samples", str(args.samples), "--sheet-only", "--no-watermark", "--out", out]
        if args.quality:
            cmd += ["--quality", args.quality]
        env = dict(os.environ, SEG=str(i))
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ok = "done ->" in r.stdout
        print("segment %d %s %s" % (i, story.SEGMENTS[i][0], "ok" if ok else "FAILED"), flush=True)
        if not ok:
            print(r.stdout[-2000:], r.stderr[-2000:], flush=True)
        return ok

    with ThreadPoolExecutor(max(1, args.jobs)) as ex:
        results = list(ex.map(render_seg, segs))
    if not all(results):
        sys.exit(1)
    _t_render = time.perf_counter() - _t0

# ------------------------------------------------------------------ 2. collect segment metadata + audio mix cues
fdir = os.path.join(clip, "frames")
import foley  # noqa: E402
sfx, pairs, src_paths, amb, post_fx = [], [], [], [], []
POST_EFFECT_KINDS = {"flash", "vignette", "speed_lines", "glitch", "rule_banner", "chat_bubble"}
prev_set = None
for i, (name, t0, t1, set_name, fn) in enumerate(story.SEGMENTS):
    f0, f1 = story.frames_of(t0, t1)
    src = sorted(glob.glob(os.path.join(clip, "segs", str(i), "frames", "*.png")))
    if len(src) != f1 - f0:
        print("segment %d has %d frames, expected %d" % (i, len(src), f1 - f0))
    for k, s in enumerate(src[: f1 - f0]):
        src_paths.append(s)
        pairs.append((s, os.path.join(fdir, "%04d.png" % (f0 + k + 1))))
    bake = json.load(open(os.path.join(clip, "segs", str(i), "bake.json")))
    base = f0 / FPS
    fx, bed = foley.segment(bake, base, set_name, prev_set)
    sfx += fx
    if bed and args.ambience:          # ambience beds read as hiss/noise to the user: off unless asked for
        amb.append(bed)
    prev_set = set_name
    for e in bake.get("effects", []):
        if e["kind"] == "sfx":
            sfx.append([round(base + e["t"], 3), e["name"], e.get("gain", 1.0), e.get("dur")])
        elif e["kind"] in POST_EFFECT_KINDS:
            pe = dict(e)
            pe["t"] = base + float(pe.get("t", 0.0))
            if "t0" in pe:
                pe["t0"] = base + float(pe["t0"])
            if "t1" in pe:
                pe["t1"] = base + float(pe["t1"])
            post_fx.append(pe)
sfx.sort(key=lambda e: e[0])
json.dump(sfx, open(os.path.join(clip, "sfx.json"), "w"))
json.dump(amb, open(os.path.join(clip, "amb.json"), "w"))

tm = json.load(open(os.path.join(clip, "timings.json")))
words, times = tm["words"], tm["times"]
cp = os.path.join(clip, "captions.json")       # a dub (tools/dub.py): staging keeps the source words, captions
if os.path.exists(cp):                         # show the spoken language
    c = json.load(open(cp, encoding="utf8"))
    words, times = c["words"], c["times"]
caps = []
for k, w in enumerate(words):
    t0 = times[k][0]
    t1 = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
    text = w.strip('".,!?;:¿¡').lower()
    if text:
        caps.append([t0, t1, text, "word"])
data = dict(fps=FPS, captions=caps, effects=post_fx)

# ------------------------------------------------------------------ 3. grade + captions + audio + encode
_t_mix0 = time.perf_counter()
_mix_env = dict(os.environ)
if args.music_db is not None:
    _mix_env["MUSIC_DB"] = args.music_db
subprocess.run([sys.executable, os.path.join(ROOT, "audio_tools", "mix.py"), "%.3f" % tm["duration"]], cwd=clip,
               check=True, env=_mix_env)
_t_mix = time.perf_counter() - _t_mix0

silent = os.path.join(clip, "silent.mp4")
out = os.path.join(clip, "out.mp4")
stream_final = (args.quality == "final") and (not args.only_post) and bool(src_paths)
if stream_final:
    # Single-pass in-RAM grade + captions/FX/watermark -> raw pipe into NVENC; skips temp frames/*.png & sheets
    _t_grade = 0.0
    _t_caps = 0.0
    _t_sheet = 0.0
    _t_enc0 = time.perf_counter()
    post.stream_post_and_encode(src_paths, silent, FPS, args.grade, data)
else:
    os.makedirs(fdir, exist_ok=True)
    for f in glob.glob(os.path.join(fdir, "*.png")):
        os.remove(f)
    _t_grade0 = time.perf_counter()
    if args.grade != "none":
        import grade
        grade.grade_files(pairs, args.grade)
    else:
        for s, d in pairs:
            shutil.copyfile(s, d)
    _t_grade = time.perf_counter() - _t_grade0
    _t_caps0 = time.perf_counter()
    post.captions(fdir, data)
    _t_caps = time.perf_counter() - _t_caps0
    _t_sheet0 = time.perf_counter()
    if args.quality != "final":
        post.sheet(fdir, clip, FPS, per=FPS * 3, cols=8, w=120)
    _t_sheet = time.perf_counter() - _t_sheet0
    _t_enc0 = time.perf_counter()
    post.encode(fdir, silent, FPS)

subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", os.path.join(clip, "audio", "final_audio.wav"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
_t_enc = time.perf_counter() - _t_enc0
_t_total = time.perf_counter() - _t_start
_timings = dict(render_sec=round(_t_render, 2), grade_sec=round(_t_grade, 2), captions_sec=round(_t_caps, 2),
                audio_sec=round(_t_mix, 2), sheet_sec=round(_t_sheet, 2), encode_sec=round(_t_enc, 2),
                total_sec=round(_t_total, 2))
json.dump(_timings, open(os.path.join(clip, "render_timings.json"), "w"), indent=2)
print("timings ->", json.dumps(_timings))
print("done ->", out)
