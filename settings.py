"""Shared settings: settings.json (your choices), keys.env (your private keys), and where Blender is.

settings.json and keys.env live next to this file. Both are optional: anything missing uses the defaults below.
keys.env is never uploaded anywhere by these tools and is listed in .gitignore.
"""
import glob
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(ROOT, "settings.json")
KEYS = os.path.join(ROOT, "keys.env")

DEFAULTS = {
    "voice": {"provider": "kokoro", "speed": 1.3, "pitch_semitones": 5.0, "max_pause": 0.14,
              "dramatic_mid_slow_ok": True,
              "edge_voice": "en-US-AndrewNeural", "edge_pitch": "+0Hz",
              "kokoro_voice": "am_adam", "elevenlabs_voice": "TX3LPaxmHKxFdv7VOQHJ"},
    "audio": {"sfx_peak_db": 11.5, "foley_peak_db": 6.0, "custom_sfx_rms_db": -1.0, "music_db": 22,
              "copyright_free_songs_only": True, "use_user_sfx_under_sec": 2.0,
              "songs_dir": "sound effects and songs/songs", "sfx_dir": "sound effects and songs/sound effect",
              "copyright_free_sfx_dir": "sound effects and songs/sound effect/copyright_free"},
    "watermark": {"path": "watermark/shxeesh99.png", "opacity": 0.36, "width_frac": 0.16,
                  "y_frac": 0.90, "cycle_sec": 3.8, "show_sec": 2.0, "fade_sec": 0.35},
    "cast": {"order": ["shxeesh", "mia", "max", "zoe", "mom", "dad", "grandma", "leo", "lily", "noob"],
             "man_idle": ["shxeesh", "max", "leo", "noob"],
             "woman_idle": ["mia", "zoe", "mom", "lily"]},
    "faces": {"dir": "assets/generated/faces", "woman_idle": "woman_idle", "man_idle": "man_idle",
              "hero_originals": ["hero_shxeesh", "hero_mia", "hero_max", "hero_zoe"],
              "allow_custom_expressions": True,
              "custom_expressions": [
                  "xd_laugh", "squint_awkward", "smug_blep", "shock_blush", "stare_blush",
                  "puppy_beg", "chaotic_blep", "dizzy", "shy_uwu", "unimpressed",
                  "cat_frown", "cocky_side", "angry_pout", "furious_scowl", "worried_plead",
                  "crying_sob", "happy_blep", "excited_yell", "confused_sweat", "sad_dot",
                  "happy", "sad", "angry", "confused", "pleased", "pain", "scared", "serious",
                  "silly", "flirty", "nervous", "tired", "shocked", "irritated", "wtf", "rage",
                  "disgusted", "confident", "drunk", "concerned", "curious", "pouty", "sick",
                  "laughing", "embarrassed", "incredulous", "bored", "snooty", "cold", "calm",
                  "crying", "devious", "pensive", "excited", "triumph"
              ]},
    "branding": {"channel": "shxeesh", "sign_brand": "shreesh", "school_name": "SHREESH SCHOOL", "pizza_shop_name": "SHREESH PIZZA",
                 "preferred_sign_names": ["shreesh", "SHREESH SCHOOL", "SHREESH PIZZA", "MIA", "MAX", "ZOE", "LEO", "LILY", "GRANDMA", "NOOB"]},
    "captions": {"keyword_highlight": True, "gold_color": [250, 204, 21], "hot_color": [255, 72, 82],
                 "highlight_scale": 1.12},
    "camera": {"impact_shake": True, "impact_shake_amp": 0.022, "impact_shake_dur": 0.24},
    "story": {"target_seconds": 30, "seamless_loop": True, "loop_style": "end_loops_to_in_this_town"},
    "blender": "",
    "render_jobs": 3,
}


def load():
    cfg = json.loads(json.dumps(DEFAULTS))
    if os.path.exists(SETTINGS):
        mine = json.load(open(SETTINGS, encoding="utf8"))
        for k, v in mine.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


def key(name):
    """A key from the environment or from keys.env (lines like NAME=value). Never printed."""
    if os.environ.get(name):
        return os.environ[name].strip()
    if os.path.exists(KEYS):
        for line in open(KEYS, encoding="utf8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == name and v.strip().strip('"'):
                    return v.strip().strip('"')
    return None


def blender_exe(required=True):
    """Find Blender: settings.json "blender", the BLENDER env var, PATH, then the usual install folders."""
    cands = [load().get("blender") or "", os.environ.get("BLENDER", ""), shutil.which("blender") or ""]
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            cands += sorted(glob.glob(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe")),
                            key=_ver, reverse=True)
        cands += sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "WindowsApps",
                                               "BlenderFoundation.Blender*", "Blender", "blender.exe")), reverse=True)
        cands += sorted(glob.glob(r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"))
    elif sys.platform == "darwin":
        cands += ["/Applications/Blender.app/Contents/MacOS/Blender",
                  os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    else:
        cands += ["/usr/bin/blender", "/snap/bin/blender"]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    if required:
        sys.exit("Blender was not found. Install it free from https://www.blender.org/download/ "
                 "(or run: python setup_check.py) and try again.")
    return None


def _ver(path):
    import re
    m = re.search(r"Blender\s*([\d.]+)", path)
    return tuple(int(x) for x in m.group(1).split(".") if x) if m else (0,)
