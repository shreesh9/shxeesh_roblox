"""One command for a whole "In this world" Short (bounce engine). Run from the project folder.

    python make_video.py new <name> --script my_script.txt      start a video from YOUR script (or --text "...")
    python make_video.py new <name>                             empty folder; write script.txt yourself / with the skill
    python make_video.py voice <name> [--target 89]             makes the narration from script.txt (free voice by
                                                                default, see settings.json) -> vo.wav + word timings.
                                                                Your own recording at audio/vo_raw.mp3 always wins.
                                                                --redo makes a new voice even if one exists.
    python make_video.py check <name>                           every beat: picture matches the line, collisions
                                                                (incl. extras/creatures), hook motion, cut rate,
                                                                camera (back of head, blocked, tiny, edge, inside)
    python make_video.py preview <name>                         540x960 render + contact sheets (fast)
    python make_video.py final <name>                           1080x1920 final -> bounce/clips/<name>/out.mp4
    python make_video.py cast                                   list the characters you can use
    python make_video.py demo [--final]                         make the built-in test video (checks everything works)
    python make_video.py post <name>                            redo grade / captions / sound mix only
    python make_video.py dub <name>_es                          translated copy of a finished clip: needs
                                                                beats_es.json (one line per source beat); voice from
                                                                audio/vo_raw.* or the voice in settings.json; reuses the
                                                                source staging + music; then check + final as usual

Files in bounce/clips/<name>/: script.txt, plan.json (staging, see bounce/tools/plan_story.py), story.py (generated
stub; a hand-written story.py also works), audio/vo_raw.*, audio/music.wav (instrumental), timings.json, out.mp4.
Full rules: bounce/STORY_PIPELINE.md.
"""
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bounce")
CLIPS = os.path.join(B, "clips")
STUB = '''import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import plan_story  # noqa: E402
FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))
'''


def clip_dir(name):
    return os.path.join(CLIPS, name)


def cmd_new(a):
    d = clip_dir(a.name)
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    text = a.text or (open(a.script, encoding="utf8").read() if a.script else "")
    text = re.sub(r"\s+", " ", text).strip()
    if text:
        open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(text)
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    pp = os.path.join(d, "plan.json")
    if text and not os.path.exists(pp):
        # skeleton: one beat per sentence, to be staged (set, place, do) by the assistant
        sents = re.findall(r"[^.!?]+[.!?\"]*", text)
        beats = [dict(text=s.strip(), set="baseplate", place={}, do=[]) for s in sents if s.strip()]
        json.dump(dict(cast={}, beats=beats), open(pp, "w", encoding="utf8"), indent=2)
    print("ready:", d)
    print("next: stage plan.json (sets, places, actions), then: python make_video.py voice", a.name,
          "   (or put your own recording at audio/vo_raw.mp3 first)")


def make_voice(d):
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice as MV
    MV.make(d)
    return True


def cmd_voice(a):
    d = clip_dir(a.name)
    if not os.path.exists(os.path.join(d, "script.txt")):
        sys.exit("no script.txt in %s yet: run  python make_video.py new %s --script your_script.txt" % (d, a.name))
    have = glob.glob(os.path.join(d, "audio", "vo_raw.*"))
    if not have or a.redo:
        make_voice(d)
    subprocess.run([sys.executable, os.path.join(B, "tools", "vo_prep.py"), d, os.path.join(d, "script.txt"),
                    str(a.target)], check=True)


def cmd_dub(a):
    d = clip_dir(a.name)
    cfg = glob.glob(os.path.join(d, "beats_*.json"))
    if not cfg:
        sys.exit("write " + os.path.join(d, "beats_es.json") + " first (see bounce/tools/dub.py)")
    c = json.load(open(cfg[0], encoding="utf8"))
    open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(" ".join(c["beats"]))
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    if not glob.glob(os.path.join(d, "audio", "vo_raw.*")):
        make_voice(d)   # tip: pick a voice that speaks the language in settings.json first
    subprocess.run([sys.executable, os.path.join(B, "tools", "dub.py"), d], check=True)


def _story(d):
    import importlib.util
    spec = importlib.util.spec_from_file_location("story_" + os.path.basename(d), os.path.join(d, "story.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _prop_xyz(path, t):
    """Position of a moving prop at time t from its path [(t, x, y, yaw[, z]), ...] (clamped at the ends)."""
    keys = sorted(path, key=lambda k: k[0])
    pt = lambda k: (k[1], k[2], k[4] if len(k) > 4 else 0.0)
    if t <= keys[0][0]:
        return pt(keys[0])
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            u = (t - k0[0]) / max(1e-6, k1[0] - k0[0])
            return tuple(a + (b - a) * u for a, b in zip(pt(k0), pt(k1)))
    return pt(keys[-1])


def _hook_action(S, secs=1.0, fps=24):
    """Does something big happen in the hook's first second? Any of: a person moves 2.5+ studs (run, fall, launch,
    crowd surge; measured as the farthest point from where they started, so a fall-and-bounce counts), a moving
    prop travels 2.5+ studs (crash, thrown object, vehicle), or a body visibly changes size (girth 0.3+)."""
    fr = S.bake(fps)["frames"][:int(secs * fps)]
    people = size = 0.0
    for n in fr[0]["actors"]:
        p0 = fr[0]["actors"][n]["loc"]
        g0 = fr[0]["actors"][n].get("girth", 0.0)
        s0 = fr[0]["actors"][n].get("scale", 1.0)
        for f in fr:
            people = max(people, math.dist(p0, f["actors"][n]["loc"]))
            size = max(size, abs(f["actors"][n].get("girth", 0.0) - g0), abs(f["actors"][n].get("scale", 1.0) - s0))
    props = 0.0
    for p in S.props:
        if p.get("path") and len(p["path"]) > 1:
            q0 = _prop_xyz(p["path"], 0.0)
            props = max(props, max(math.dist(q0, _prop_xyz(p["path"], j / fps)) for j in range(len(fr))))
    ok = people >= 2.5 or props >= 2.5 or size >= 0.3
    return ok, "people move max %.1f studs, props %.1f, size change %.2f" % (people, props, size)


def cmd_check(a):
    """Build every beat without rendering. Problems: collisions, a hook with no motion in its first second,
    shots longer than 3 s, unknown sets."""
    d = clip_dir(a.name)
    sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
    import setinfo
    st = _story(d)
    bad = 0
    sys.path.insert(0, os.path.join(B, "tools"))
    pp = os.path.join(d, "plan.json")
    if os.path.exists(pp):                  # the picture shows what the line says (user rule 2026-11-19)
        sys.path.insert(0, os.path.join(B, "tools"))
        import picture_check
        for i, missing, waived, warn in picture_check.check_plan(json.load(open(pp, encoding="utf8"))):
            for word, need in missing:
                bad += 1
                print("beat %2d PICTURE: the line says %r but the beat stages none of: %s" % (i, word, need))
            for word, why in waived:
                print("beat %2d picture waiver %r: %s   <- show the user" % (i, word, why))
            for x in warn:
                print("beat %2d picture warning: %s" % (i, x))
        for sw in picture_check.check_script_style(json.load(open(pp, encoding="utf8"))):
            print("SCRIPT STYLE:", sw)
    for i, seg in enumerate(st.SEGMENTS):
        name, t0, t1, set_name = seg[:4]
        os.environ["SEG"] = str(i)
        S = st.build(i)
        msgs = []
        if set_name.replace("_night", "") not in setinfo.SETS and set_name not in setinfo.SETS:
            msgs.append("unknown set %r: build it (render/setlib) first" % set_name)
        for t, x, y, ov in S.collisions():
            msgs.append("bodies overlap: %s + %s at %.2fs (%.2f studs)" % (x, y, t, ov))
        import shot_check                     # camera + extras/creature checks (OLD_VIDEO_ISSUES.md 10-18)
        msgs += shot_check.check(S)
        cuts = sorted([c[0] for c in S.cuts] + [S.duration])
        for c0, c1 in zip(cuts, cuts[1:]):
            if c1 - c0 > 3.05:
                msgs.append("shot %.1f-%.1fs is %.1fs long (max 3 s)" % (c0, c1, c1 - c0))
        if i == 0:
            ok, what = _hook_action(S)
            if not ok:
                msgs.append("HOOK: nothing big happens in the first second (%s): stage this premise's own action "
                            "at w0 (a fall, crowd surge, crash, prop flying in, growing...)" % what)
        print("beat %2d %-14s %5.2f-%5.2f %-16s %s" % (i, name, t0, t1, set_name, "ok" if not msgs else ""))
        for m in msgs:
            print("    - " + m)
        bad += len(msgs)
    print("\n%d problem(s)" % bad)


def _verify_mp4(path):
    """Verify the copied MP4 is non-empty and contains valid video + audio streams."""
    if not os.path.exists(path) or os.path.getsize(path) < 100_000:
        return False, "output file missing or too small"
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path],
            capture_output=True, text=True, check=True,
        )
        kinds = {line.strip() for line in r.stdout.splitlines() if line.strip()}
        if "video" not in kinds or "audio" not in kinds:
            return False, f"missing streams in {path}: {sorted(kinds)}"
        return True, "ok"
    except Exception as exc:
        return False, str(exc)


def _clean_clip_dir(name):
    import shutil
    d = clip_dir(name)
    if os.path.isdir(d):
        shutil.rmtree(d)
        print("cleaned temporary clip cache ->", d)


def _slug_name(name):
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", str(name)).strip("_") or "short"


def _find_exported_mp4(dst_dir, name):
    """Return existing exported MP4 path for <name> inside per-shot folders or legacy root, else None."""
    if not os.path.isdir(dst_dir):
        return None
    slug = _slug_name(name)
    folder_pat = re.compile(rf"^(\d+)_{re.escape(slug)}$")
    for fn in sorted(os.listdir(dst_dir)):
        sub = os.path.join(dst_dir, fn)
        if os.path.isdir(sub) and folder_pat.match(fn):
            cand = os.path.join(sub, f"{fn}.mp4")
            if os.path.exists(cand):
                return cand
            for sub_f in sorted(os.listdir(sub)):
                if sub_f.lower().endswith(".mp4"):
                    return os.path.join(sub, sub_f)
    numbered = re.compile(rf"^\d+\s+{re.escape(name)}\.mp4$")
    for fn in sorted(os.listdir(dst_dir)):
        if fn == f"{name}.mp4" or numbered.match(fn):
            return os.path.join(dst_dir, fn)
    return None


def _next_short_number(dst_dir):
    """Return the next 1-based sequential Short prefix number in ALL SHORTS."""
    if not os.path.isdir(dst_dir):
        return 1
    max_num = 0
    for fn in os.listdir(dst_dir):
        m = re.match(r"^(\d+)[_\s]+.+$", fn)
        if m and fn != "REFERENCE":
            max_num = max(max_num, int(m.group(1)))
    return max_num + 1


def _roblox_export_dir():
    sys.path.insert(0, ROOT)
    import settings
    story_cfg = settings.load().get("story") or {}
    sub = str(story_cfg.get("export_subdir") or "Roblox animations").strip()
    return os.path.join(ROOT, "ALL SHORTS", sub) if sub else os.path.join(ROOT, "ALL SHORTS")


def _clean_exported_clips():
    """Remove any leftover bounce/clips/<name> folder whose verified MP4 already exists in ALL SHORTS."""
    dst_dir = _roblox_export_dir()
    if not os.path.isdir(CLIPS) or not os.path.isdir(dst_dir):
        return
    for item in sorted(os.listdir(CLIPS)):
        d = os.path.join(CLIPS, item)
        if not os.path.isdir(d):
            continue
        dst = _find_exported_mp4(dst_dir, item)
        if not dst or not os.path.exists(dst):
            continue
        ok, _ = _verify_mp4(dst)
        if not ok:
            continue
        # Guard against deleting an in-progress remake created after the older ALL SHORTS export
        src_marker = max(
            (os.path.getmtime(p) for p in (os.path.join(d, "script.txt"), os.path.join(d, "plan.json"))
             if os.path.exists(p)),
            default=0.0,
        )
        if src_marker <= os.path.getmtime(dst) + 5.0:
            _clean_clip_dir(item)


def _clean_completed_references(dst_dir, story_cfg):
    """Automatically delete R<N> reference files in ALL SHORTS/REFERENCE once shot <N> is verified in ALL SHORTS."""
    if not bool(story_cfg.get("auto_cleanup_reference", True)):
        return
    ref_dir = os.path.join(dst_dir, "REFERENCE")
    if not os.path.isdir(ref_dir):
        return
    completed_nums = set()
    for fn in os.listdir(dst_dir):
        m = re.match(r"^(\d+)[_\s]+.+$", fn)
        if not m or fn == "REFERENCE":
            continue
        sub = os.path.join(dst_dir, fn)
        cand = os.path.join(sub, f"{fn}.mp4") if os.path.isdir(sub) else sub
        if os.path.isfile(cand) and cand.lower().endswith(".mp4"):
            ok, _ = _verify_mp4(cand)
            if ok:
                completed_nums.add(int(m.group(1)))
    for fn in sorted(os.listdir(ref_dir)):
        rm = re.match(r"^R(\d+)\b", fn, re.I)
        if rm and int(rm.group(1)) in completed_nums:
            rp = os.path.join(ref_dir, fn)
            try:
                os.remove(rp)
                print("cleaned completed reference ->", rp)
            except OSError as exc:
                print("reference cleanup skipped:", rp, exc)


def _export_final(name, cleanup=True):
    import shutil
    sys.path.insert(0, ROOT)
    import settings
    story_cfg = settings.load().get("story") or {}
    auto_clean = bool(story_cfg.get("auto_cleanup_clips", True))
    do_clean = cleanup and auto_clean
    src = os.path.join(clip_dir(name), "out.mp4")
    if os.path.exists(src):
        dst_dir = _roblox_export_dir()
        os.makedirs(dst_dir, exist_ok=True)
        slug = _slug_name(name)
        existing = _find_exported_mp4(dst_dir, name)
        if existing and os.path.dirname(existing) != dst_dir:
            shot_dir = os.path.dirname(existing)
            base_id = os.path.basename(shot_dir)
            dst = existing
        else:
            num = _next_short_number(dst_dir) if story_cfg.get("numbered_exports", True) else 0
            base_id = f"{num}_{slug}" if num > 0 else slug
            shot_dir = os.path.join(dst_dir, base_id)
            os.makedirs(shot_dir, exist_ok=True)
            dst = os.path.join(shot_dir, f"{base_id}.mp4")
            if existing and os.path.exists(existing) and os.path.abspath(existing) != os.path.abspath(dst):
                try:
                    os.remove(existing)
                except OSError:
                    pass
        shutil.copy2(src, dst)
        if os.path.getsize(dst) != os.path.getsize(src):
            raise RuntimeError(f"Export size mismatch for {dst}")
        ok, msg = _verify_mp4(dst)
        if not ok:
            raise RuntimeError(f"Export verification failed ({msg}); keeping {clip_dir(name)}")
        print("saved final Short ->", dst)
        custom_src = os.path.join(clip_dir(name), "thumb_custom.png")
        if not os.path.exists(custom_src):
            custom_src = os.path.join(clip_dir(name), "thumbnail.png")
        if os.path.exists(custom_src):
            c_dst = os.path.join(shot_dir, f"{base_id}_thumb_custom.png")
            shutil.copy2(custom_src, c_dst)
            print("saved bespoke thumbnail ->", c_dst)
        imp_src = os.path.join(clip_dir(name), "thumb_impact.png")
        if os.path.exists(imp_src):
            i_dst = os.path.join(shot_dir, f"{base_id}_thumb_impact.png")
            shutil.copy2(imp_src, i_dst)
            print("saved impact thumbnail ->", i_dst)
        if do_clean:
            _clean_clip_dir(name)
            _clean_exported_clips()
            _clean_completed_references(dst_dir, story_cfg)


def _record_step_timing(name, step, elapsed_sec, extra=None):
    """Record per-Short wall-clock build timings in clip_dir (while live) and ALL SHORTS/.build_timings.json."""
    rec = {"step": step, "elapsed_sec": round(elapsed_sec, 2)}
    if extra:
        rec.update(extra)
    all_dir = _roblox_export_dir()
    os.makedirs(all_dir, exist_ok=True)
    log_path = os.path.join(all_dir, ".build_timings.json")
    try:
        db = json.load(open(log_path, encoding="utf8")) if os.path.exists(log_path) else {}
    except Exception:
        db = {}
    entry = db.setdefault(name, {})
    entry[step] = round(elapsed_sec, 2)
    if extra:
        entry[step + "_detail"] = extra
    total = round(sum(float(entry.get(k, 0.0)) for k in ("voice", "check", "preview", "final")), 2)
    entry["total_sec"] = total
    json.dump(db, open(log_path, "w", encoding="utf8"), indent=2)
    print("elapsed (%s %s): %.2fs  [recorded total: %.2fs]" % (name, step, elapsed_sec, total))


def _render(a, extra):
    d = clip_dir(a.name)
    subprocess.run([sys.executable, os.path.join(B, "tools", "story_render.py"), d] + extra, check=True)


def cmd_demo(a):
    """The test video: copies examples/demo into bounce/clips/demo, then voice, check and a quick render."""
    import shutil
    d = clip_dir("demo")
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    for f in ("script.txt", "plan.json"):
        shutil.copy(os.path.join(ROOT, "examples", "demo", f), os.path.join(d, f))
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    a.name, a.target, a.redo = "demo", 15.0, False
    print("1/3 making the voice...")
    cmd_voice(a)
    print("2/3 checking the staging...")
    cmd_check(a)
    print("3/3 drawing the video (about 1-5 minutes)...")
    if a.final:
        _render(a, ["--res", "1080x1920", "--samples", "16", "--quality", "final", "--jobs", a.jobs])
        _export_final("demo", cleanup=not a.keep_clips)
        print()
        print("YOUR TEST VIDEO IS READY: " + os.path.join(ROOT, "ALL SHORTS", "demo.mp4"))
    else:
        _render(a, ["--res", "540x960", "--samples", "4", "--jobs", "4"])
        print()
        print("YOUR TEST VIDEO IS READY: " + os.path.join(d, "out.mp4"))


def cmd_cast():
    """Every character you can put in a video (assets/avatars_classic/<name>)."""
    base = os.path.join(ROOT, "assets", "avatars_classic")
    names = sorted(n for n in os.listdir(base) if os.path.exists(os.path.join(base, n, "avatar.json")))
    roles = {}
    for n in names:
        spec = os.path.join(ROOT, "avatars_classic", n + ".json")
        if os.path.exists(spec):
            roles[n] = json.load(open(spec, encoding="utf8")).get("role", "")
    print("%d characters (picture of all of them: assets/cast_lineup.jpg; after adding characters: python tools/cast_picture.py):" % len(names))
    for n in names:
        print("  %-12s %s" % (n, roles.get(n, "")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["new", "voice", "check", "preview", "final", "post", "dub", "cast", "demo", "clean"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--script")
    ap.add_argument("--text")
    ap.add_argument("--target", type=float, default=89.0)
    ap.add_argument("--jobs", default=None)
    ap.add_argument("--redo", action="store_true", help="voice: make a new voice even if one exists")
    ap.add_argument("--final", action="store_true", help="demo: full quality 1080x1920")
    ap.add_argument("--keep-clips", action="store_true", help="final/post: keep bounce/clips/<name> after exporting to ALL SHORTS")
    a = ap.parse_args()
    if a.cmd == "cast":
        return cmd_cast()
    if a.jobs is None:
        sys.path.insert(0, ROOT)
        import settings
        a.jobs = str(settings.load().get("render_jobs", 3))
    if a.cmd == "demo":
        return cmd_demo(a)
    if a.cmd == "clean":
        if a.name:
            _clean_clip_dir(a.name)
        else:
            for item in os.listdir(CLIPS):
                if os.path.isdir(os.path.join(CLIPS, item)):
                    _clean_clip_dir(item)
        return
    if not a.name:
        ap.error("give the video's name, e.g.  python make_video.py %s my_video" % a.cmd)
    import time
    _t0 = time.perf_counter()
    if a.cmd == "new":
        cmd_new(a)
    elif a.cmd == "voice":
        cmd_voice(a)
        _record_step_timing(a.name, "voice", time.perf_counter() - _t0)
    elif a.cmd == "check":
        cmd_check(a)
        _record_step_timing(a.name, "check", time.perf_counter() - _t0)
    elif a.cmd == "preview":
        _render(a, ["--res", "540x960", "--samples", "4", "--jobs", "4"])
        subprocess.run([sys.executable, os.path.join(B, "tools", "frame_qc.py"), clip_dir(a.name)])
        rt_p = os.path.join(clip_dir(a.name), "render_timings.json")
        extra = json.load(open(rt_p, encoding="utf8")) if os.path.exists(rt_p) else None
        _record_step_timing(a.name, "preview", time.perf_counter() - _t0, extra)
    elif a.cmd == "final":
        _render(a, ["--res", "1080x1920", "--samples", "16", "--quality", "final", "--jobs", a.jobs])
        rt_p = os.path.join(clip_dir(a.name), "render_timings.json")
        extra = json.load(open(rt_p, encoding="utf8")) if os.path.exists(rt_p) else None
        _record_step_timing(a.name, "final", time.perf_counter() - _t0, extra)
        _export_final(a.name, cleanup=not a.keep_clips)
    elif a.cmd == "dub":
        cmd_dub(a)
    elif a.cmd == "post":
        _render(a, ["--only-post"])
        _record_step_timing(a.name, "post", time.perf_counter() - _t0)
        _export_final(a.name, cleanup=not a.keep_clips)


if __name__ == "__main__":
    main()
