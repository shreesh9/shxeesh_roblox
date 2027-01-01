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
ap.add_argument("--grade", default="auto", help="colour grade preset from grade.py, auto (plan/settings->cinema), or none")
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
        seg_look = story.SEGMENTS[i][4] if len(story.SEGMENTS[i]) > 4 else None
        if isinstance(seg_look, str) and seg_look:
            cmd += ["--look", seg_look]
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
    pp = os.path.join(clip, "plan.json")
    if os.path.exists(pp):
        _p_meta = json.load(open(pp, encoding="utf8"))
        _th = _p_meta.get("thumbnail")
        if _th:
            _tout = os.path.join(clip, "segs", "_thumb")
            _tcmd = [sys.executable, os.path.join(B, "run.py"), os.path.join(clip, "story.py"), "--fps", str(FPS),
                     "--res", args.res, "--samples", str(args.samples), "--frames", "1-1", "--sheet-only",
                     "--no-watermark", "--out", _tout]
            if args.quality:
                _tcmd += ["--quality", args.quality]
            if _th.get("look"):
                _tcmd += ["--look", _th["look"]]
            _tr = subprocess.run(_tcmd, env=dict(os.environ, SEG="-1"), capture_output=True, text=True)
            _tf = os.path.join(_tout, "frames", "0001.png")
            if _tr.returncode == 0 and os.path.exists(_tf):
                shutil.copy2(_tf, os.path.join(clip, "thumbnail.png"))
                print("thumbnail hero frame ok -> thumbnail.png", flush=True)
            else:
                print("thumbnail hero frame FAILED:", _tr.stderr[-1200:], flush=True)
    _t_render = time.perf_counter() - _t0

# ------------------------------------------------------------------ 2. collect segments + metadata
_t_grade0 = time.perf_counter()
fdir = os.path.join(clip, "frames")
stream_final = (args.quality == "final") and not args.only_post
if not stream_final:
    os.makedirs(fdir, exist_ok=True)
    for f in glob.glob(os.path.join(fdir, "*.png")):
        os.remove(f)
import foley  # noqa: E402
sfx, pairs, amb, post_fx = [], [], [], []
POST_EFFECT_KINDS = {"flash", "vignette", "speed_lines", "glitch", "impact_frame", "rule_banner", "chat_bubble"}
prev_set = None
for i, (name, t0, t1, set_name, fn) in enumerate(story.SEGMENTS):
    f0, f1 = story.frames_of(t0, t1)
    src = sorted(glob.glob(os.path.join(clip, "segs", str(i), "frames", "*.png")))
    if len(src) != f1 - f0:
        print("segment %d has %d frames, expected %d" % (i, len(src), f1 - f0))
    for k, s in enumerate(src[: f1 - f0]):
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
_pp_meta = os.path.join(clip, "plan.json")
_plan_meta = json.load(open(_pp_meta, encoding="utf8")) if os.path.exists(_pp_meta) else {}
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import settings as _settings
_cfg_all = _settings.load()
_grade_preset = args.grade
if _grade_preset == "auto":
    _grade_preset = _plan_meta.get("grade") or ((_cfg_all.get("camera") or {}).get("grade_preset")) or "cinema"
_cam_cfg = _cfg_all.get("camera") or {}
if _cam_cfg.get("intro_impact_frame", True):
    has_intro_imp = any(
        e.get("kind") == "impact_frame" and float(e.get("t0", e.get("t", 0.0))) <= 0.45
        for e in post_fx
    )
    if not has_intro_imp:
        _intro_dur = max(0.10, min(0.24, float(_cam_cfg.get("intro_impact_dur_sec", 0.16))))
        _intro_t0 = round(max(0.02, 1.0 / FPS - 0.002), 4)
        post_fx.insert(0, {
            "kind": "impact_frame",
            "t": _intro_t0,
            "t0": _intro_t0,
            "t1": round(_intro_t0 + _intro_dur, 4),
            "dur": _intro_dur,
            "style": str(_cam_cfg.get("intro_impact_style", "crimson")),
            "rays": 46,
        })
_first_frame_thumb = bool(((_cfg_all.get("story") or {}).get("first_frame_thumbnail", False)))
_visual_loop = bool(((_cfg_all.get("story") or {}).get("seamless_visual_loop", False)))
_allow_thumb_txt = bool(str(((_cfg_all.get("story") or {}).get("thumbnail_text") or "")).strip())
_thumb_title = (((_plan_meta.get("thumbnail") or {}).get("title")) or None) if (_first_frame_thumb or _allow_thumb_txt) else None
_thumb_doodles = ((_plan_meta.get("thumbnail") or {}).get("doodles")) or None
if _visual_loop and len(pairs) > 2 and not _first_frame_thumb:
    # Pin exact loop closure onto Frame 1 so Frame Last -> Frame 1 replays with zero jump cut
    pairs[-1] = (pairs[0][0], pairs[-1][1])
_thumb_png = os.path.join(clip, "thumbnail.png")
_thumb_custom_png = os.path.join(clip, "thumb_custom.png")
if os.path.exists(_thumb_png):
    if _first_frame_thumb and pairs:
        pairs[0] = (_thumb_png, pairs[0][1])
    else:
        # Polish & save standalone zero-text clickable thumbnail without overwriting Frame 1 or raw thumbnail.png
        post.save_thumbnail(_thumb_png, _thumb_custom_png, title_lines=_thumb_title, grade_preset=_grade_preset,
                            doodles=_thumb_doodles)
if not stream_final:
    if _grade_preset != "none":
        import grade
        grade.grade_files(pairs, _grade_preset)
    else:
        for s, d in pairs:
            shutil.copyfile(s, d)
_t_grade = time.perf_counter() - _t_grade0
sfx.sort(key=lambda e: e[0])
json.dump(sfx, open(os.path.join(clip, "sfx.json"), "w"))
json.dump(amb, open(os.path.join(clip, "amb.json"), "w"))

# ------------------------------------------------------------------ 3. word captions (one word at a time, lowercase)
_t_caps0 = time.perf_counter()
tm = json.load(open(os.path.join(clip, "timings.json")))
words, times = tm["words"], tm["times"]
cp = os.path.join(clip, "captions.json")       # a dub (tools/dub.py): staging keeps the source words, captions
if os.path.exists(cp):                         # show the spoken language
    c = json.load(open(cp, encoding="utf8"))
    words, times = c["words"], c["times"]
caps = []
_clean_first = (_cfg_all.get("captions") or {}).get("clean_first_frame", False)
for k, w in enumerate(words):
    t0 = times[k][0]
    if k == 0 and _clean_first and _first_frame_thumb:
        t0 = max(t0, 0.08)
    t1 = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
    text = w.strip('".,!?;:¿¡').lower()
    if text and t1 > t0:
        caps.append([t0, t1, text, "word"])
data = dict(fps=FPS, captions=caps, effects=post_fx,
            clean_first_frame=bool(_clean_first and _first_frame_thumb),
            thumb_title=_thumb_title if _first_frame_thumb else None)
if not stream_final:
    post.captions(fdir, data)
_t_caps = time.perf_counter() - _t_caps0

# ------------------------------------------------------------------ 4. audio + encode
_t_mix0 = time.perf_counter()
_mix_env = dict(os.environ)
if args.music_db is not None:
    _mix_env["MUSIC_DB"] = args.music_db
subprocess.run([sys.executable, os.path.join(ROOT, "audio_tools", "mix.py"), "%.3f" % tm["duration"]], cwd=clip,
               check=True, env=_mix_env)
_t_mix = time.perf_counter() - _t_mix0
_t_sheet = 0.0
if not stream_final:
    _t_sheet0 = time.perf_counter()
    post.sheet(fdir, clip, FPS, per=FPS * 3, cols=8, w=120)
    _t_sheet = time.perf_counter() - _t_sheet0
_t_enc0 = time.perf_counter()
silent = os.path.join(clip, "silent.mp4")
if stream_final:
    post.encode_stream([s for s, _ in pairs], silent, data, grade_preset=_grade_preset)
else:
    post.encode(fdir, silent, FPS)
out = os.path.join(clip, "out.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", os.path.join(clip, "audio", "final_audio.wav"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
try:
    _imp_thumb = os.path.join(clip, "thumb_impact.png")
    if post.extract_impact_thumbnail([s for s, _ in pairs], _imp_thumb, data, grade_preset=_grade_preset):
        print("thumbnail impact frame ok -> thumb_impact.png", flush=True)
except Exception as _exc:
    print("thumbnail impact frame skipped:", _exc, flush=True)
_t_enc = time.perf_counter() - _t_enc0
_t_total = time.perf_counter() - _t_start
_timings = dict(render_sec=round(_t_render, 2), grade_sec=round(_t_grade, 2), captions_sec=round(_t_caps, 2),
                audio_sec=round(_t_mix, 2), sheet_sec=round(_t_sheet, 2), encode_sec=round(_t_enc, 2),
                total_sec=round(_t_total, 2))
json.dump(_timings, open(os.path.join(clip, "render_timings.json"), "w"), indent=2)
print("timings ->", json.dumps(_timings))
print("done ->", out)
