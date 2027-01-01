# python audio_tools/mix.py [total_seconds]   run inside the clip folder   (reads audio/vo.wav, sfx.json, optional audio/music.(wav|mp3)) -> audio/final_audio.wav
# numpy only. Builds a quiet upbeat bed if no music file exists, places sound effects, ducks the bed under the voice,
# then masters to -14 LUFS with one fixed gain and a peak limiter, so the quiet-to-loud range survives.
import json, os, sys, wave, subprocess, glob
import numpy as np
SR = 48000
def load(p):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-ar', str(SR), '-ac', '1', '-acodec', 'pcm_s16le', 'audio/_t.wav'], check=True); p = 'audio/_t.wav'
    f = wave.open(p); return np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
def save(p, x):
    w = wave.open(p, 'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x * x)) + 1e-9)
t_ = lambda d: np.arange(int(d * SR)) / SR
rs = np.random.RandomState(7)
def env(d, a=0.005, r=None): t = t_(d); r = r or d; return np.minimum(1, t / a) * np.exp(-t / (r / 4))
def tone(f, d, a=0.004, harm=(1, 0.3, 0.1)): t = t_(d); return sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm)) * env(d, a)
def noise(d): return rs.randn(int(d * SR))
def smooth(x, n): return np.convolve(x, np.ones(n) / n, 'same')
SFX = {
    'whoosh': lambda: smooth(noise(0.34), 60) * np.sin(np.pi * t_(0.34) / 0.34) ** 2 * 5.0,                       # big camera moves, entrances
    'pop': lambda: np.sin(2 * np.pi * (520 * t_(0.09) + 2600 * t_(0.09) ** 2)) * env(0.09, 0.002),                # things appearing, face snaps
    'sparkle': lambda: sum(np.pad(tone(f, 0.5, 0.002, (1, 0.2)), (int(i * 0.045 * SR), int((4 - i) * 0.045 * SR))) for i, f in enumerate([1568, 1976, 2349, 3136, 3951])) * 0.5,  # the rule firing
    'ding': lambda: tone(1760, 0.7, 0.002, (1, 0.4, 0.15)) * 0.7,                                                  # idea bulb
    'boing': lambda: np.sin(2 * np.pi * np.cumsum(180 + 240 * np.abs(np.sin(2 * np.pi * 7 * t_(0.38)))) / SR) * env(0.38, 0.004),
    'thud': lambda: np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t_(0.25) * 14) + 45) / SR) * env(0.25, 0.002) * 1.4,
    'sad': lambda: np.concatenate([tone(392, 0.28, 0.01, (1, 0.5)), tone(311, 0.5, 0.01, (1, 0.5))]) * 0.6,
    'rise': lambda: np.sin(2 * np.pi * np.cumsum(300 + 900 * (t_(0.5) / 0.5) ** 2) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,   # floating up, growing
    'fall': lambda: np.sin(2 * np.pi * np.cumsum(1100 - 800 * (t_(0.5) / 0.5)) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,
    'tick': lambda: tone(2400, 0.04, 0.001, (1,)) * 0.5,
}
def bed(d):  # 112 bpm, C major I-V-vi-IV, marimba plucks + soft bass + shaker. Deliberately simple and quiet.
    out = np.zeros(int(d * SR) + SR); beat = 60 / 112; chords = [[261.6, 329.6, 392.0], [196.0, 246.9, 293.7], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6]]
    def put(x, t, g=1.0):
        i = int(t * SR)
        if i < len(out): n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * g
    b = 0
    while b * beat < d:
        ch = chords[(b // 4) % 4]; step = b % 4
        put(tone(ch[0] / 2, 0.4, 0.004, (1, 0.5, 0.2)), b * beat, 0.5)
        put(tone(ch[[0, 2, 1, 2][step]] * 2, 0.3, 0.002, (1, 0.25)), b * beat, 0.35); put(tone(ch[[1, 0, 2, 1][step]] * 2, 0.25, 0.002, (1, 0.25)), (b + 0.5) * beat, 0.28)
        for k in (0, 0.5): put(smooth(noise(0.05), 3) * env(0.05, 0.002), (b + k) * beat, 0.05)
        b += 1
    return out[:int(d * SR)]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import settings as _settings
_acfg = _settings.load().get("audio", {})
_max_user_sfx_sec = float(_acfg.get("use_user_sfx_under_sec", 2.0))
CF_MUSIC = os.path.join(ROOT, _acfg.get("songs_dir", os.path.join("sound effects and songs", "songs")))
USER_LIB = os.path.join(ROOT, _acfg.get("sfx_dir", os.path.join("sound effects and songs", "sound effect")))
CF_SFX = os.path.join(ROOT, _acfg.get("copyright_free_sfx_dir", os.path.join("sound effects and songs", "sound effect", "copyright_free")))
vo = load('audio/vo.wav'); n = int(float(sys.argv[1]) * SR) if len(sys.argv) > 1 else len(vo) + int(0.35 * SR); pad = lambda x: np.pad(x, (0, max(0, n - len(x))))[:n]; vo = pad(vo)
_default_song = _acfg.get("default_song", "bg song- aura eyes remastered.mp3")
mfile = next((f for f in sorted(glob.glob('audio/music.*'))), None)
if not mfile and os.path.exists(os.path.join(CF_MUSIC, _default_song)):
    mfile = os.path.join(CF_MUSIC, _default_song)
if not mfile and os.path.exists(os.path.join(CF_MUSIC, "shxeesh_sneaky_quirk.mp3")):
    mfile = os.path.join(CF_MUSIC, "shxeesh_sneaky_quirk.mp3")

def _load_music_eq(path):
    """Load music with gentle vocal-presence pocket (-3.5 dB @ 2.3 kHz) so strong 70%-level music keeps speech clear."""
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', '-i', path,
        '-af', 'equalizer=f=2300:t=q:w=1.2:g=-3.5',
        '-ar', str(SR), '-ac', '1', '-acodec', 'pcm_s16le', 'audio/_t.wav'
    ], check=True)
    f = wave.open('audio/_t.wav')
    arr = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    f.close()
    return arr

def _seamless_loop(raw, total_samples):
    """Beat-matched seamless loop with cosine crossfade so short 7s tracks loop cleanly with zero glitches."""
    if len(raw) <= int(1.0 * SR):
        return pad(np.tile(raw, 1 + total_samples // max(1, len(raw))))
    # Find if tail repeats an early downbeat (~0.25s..0.55s) for beat-locked seamless looping
    start_idx = 0
    end_idx = len(raw)
    if len(raw) > int(4.0 * SR):
        probe_s = int(0.32 * SR)
        probe_len = int(0.30 * SR)
        search_s = max(probe_s + probe_len, len(raw) - int(1.6 * SR))
        if len(raw) > search_s + probe_len:
            a = raw[probe_s:probe_s + probe_len]
            tail = raw[search_s:]
            c = np.correlate(tail, a, mode='valid')
            if len(c) > 0:
                b = int(np.argmax(c))
                denom = float(np.linalg.norm(a) * np.linalg.norm(tail[b:b + probe_len]) + 1e-9)
                if float(c[b]) / denom >= 0.65:
                    start_idx = probe_s
                    end_idx = search_s + b
    xf = min(int(0.035 * SR), (end_idx - start_idx) // 8)
    body = raw[start_idx:end_idx]
    step = max(1, len(body) - xf)
    out = np.zeros(total_samples + len(body) + SR, dtype=np.float32)
    pos = 0
    if start_idx > xf:
        intro = raw[:start_idx + xf].copy()
        intro[-xf:] *= np.cos(np.linspace(0, np.pi / 2, xf)) ** 2
        out[:len(intro)] += intro
        pos = start_idx
    first = True
    while pos < total_samples:
        chunk = body.copy()
        if (not first or start_idx > xf) and xf > 0:
            chunk[:xf] *= np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
        if xf > 0:
            chunk[-xf:] *= np.cos(np.linspace(0, np.pi / 2, xf)) ** 2
        out[pos:pos + len(chunk)] += chunk
        pos += step
        first = False
    return out[:total_samples]

if mfile:
    _raw_m = _load_music_eq(mfile)
    music = _seamless_loop(_raw_m, n)
else:
    music = bed(n / SR)
# ---- sound effects: safe user SFX (<= use_user_sfx_under_sec, non-game/TV/meme rips) + in-house copyright_free SFX + CC0 assets/sfx
LIB = os.path.join(ROOT, "assets", "sfx")
ALIAS = {"thud": "hit_soft", "pop": "ui_pop", "tick": "ui_toggle", "whoosh": "whoosh",
         "huss": "hype_horn", "cinematic_slam": "blast", "crack": "bone_break", "scream": "alarm_neg"}
CUSTOM = {
    "huss": os.path.join("HUSS HUSS HUSS Sound Effect", "HUSS HUSS HUSS Sound Effect.mp3"),
    "huh": os.path.join("z_Other", "_Unorganised", "huh.mp3"),
    "record_scratch": os.path.join("z_Other", "_Unorganised", "Record Scratch 2.mp3"),
    "cha_ching": os.path.join("z_Other", "_Unorganised", "cha-ching.mp3"),
    "slap": os.path.join("Action Sound", "ImpactHumanSmack_S08IM.335.mp3"),
    "body_fall": os.path.join("Action Sound", "ImpactBodyFall_S011HO.110.mp3"),
    "electric_zap": os.path.join("z_Other", "_Unorganised", "ArcElectricZap_S011SF.83.mp3"),
    "camera_whoosh": os.path.join("Whoosh", "Camera_Whoosh_01.mp3"),
    "bone_break": os.path.join("Action Sound", "BoneBreak_S08HO.14.mp3"),
    "crack": os.path.join("Action Sound", "CrackCrunchCelery_S011TX.10.mp3"),
    "vine_boom": os.path.join("z_Other", "_Unorganised", "vine-boom.mp3"),
    "gasp": os.path.join("z_Other", "_Unorganised", "Crowd Gasp_Shock.mp3"),
    "scream": os.path.join("z_Other", "_Unorganised", "Painful Scream.mp3"),
    "snap": os.path.join("z_Other", "_Unorganised", "SnapFinger_AP1.1190.mp3"),
    "rumble": os.path.join("Action Sound", "ImpactEarthRock_S08IM.291.mp3"),
    "tick_beep": os.path.join("Alarm & Chime", "AlarmBeep_BWU11.246.mp3"),
    "magic_burst": os.path.join("z_Other", "Magic", "MagicSpellBurst_SEU03.25.mp3"),
    "glass_crash": os.path.join("Action Sound", "ImpactGlassSmash_S011IM.202.mp3"),
    "box_crash": os.path.join("z_Other", "Crash", "CrashBoxDrop_BWU11.197.mp3"),
    "bell_ding": os.path.join("Bell", "BellElevatorRing_S08FO.123.mp3"),
    "crowd_oh": os.path.join("Crowd & People", "CrowdOh_AP1.1181.mp3"),
    "blade_draw": os.path.join("Action Sound", "KnifeScrapeBlade_S011WA.1003.mp3"),
    "metal_clang": os.path.join("Construction & Tools", "ImpactAnvilMetal_S08IM.231.mp3"),
    "missile_fly": os.path.join("Fire & Fireworks", "FireballWhoosh_PEU02.6.mp3"),
    "bow_snap": os.path.join("Action Sound", "BowReleaseArrow_S011WA.5.mp3"),
    "door_slam": os.path.join("z_Other", "Door", "DoorKickWood_BWU11.202.mp3"),
    "camera_flash": os.path.join("Camera", "CameraFlash_AP1.1315.mp3"),
    "cartoon_boing": os.path.join("z_Other", "Cartoonish", "CARTOON BOING #2.mp3"),
    "mud_suck": os.path.join("z_Other", "Mud", "MudSuction_AP1.1101.mp3"),
    "coin_drop": os.path.join("z_Other", "Coin", "Coin.wav"),
    "pencil_write": os.path.join("z_Other", "Writing", "PencilWrite_AP1.1268.mp3"),
    "timer_wind": os.path.join("z_Other", "Electric Timer", "ElectricTimerTurn_S011TE.128.mp3"),
}
_RISKY_TOKENS = ("games\\mario", "games\\gta", "games\\among us", "spongebob", "discord", "z_other\\roblox", "y2mate", "yt1s", "evillaugh", "joke_sound", "laughing_hard")
_CF_NAMES = set(os.path.splitext(f)[0] for f in os.listdir(CF_SFX)) if os.path.isdir(CF_SFX) else set()
_lib = {}
def _load_safe_user(rel_path):
    low = rel_path.replace("/", "\\").lower()
    if any(tok in low for tok in _RISKY_TOKENS):
        return None
    p = os.path.join(USER_LIB, rel_path)
    if not os.path.exists(p):
        return None
    arr = load(p)
    if _max_user_sfx_sec > 0 and (len(arr) / SR) > _max_user_sfx_sec + 0.05:
        return None
    return arr

def sample(name, t):
    mapped = ALIAS.get(name, name)
    if name not in _lib:
        loaded = []
        # 1. User library <= 2.0s non-risky SFX (when enabled via use_user_sfx_under_sec > 0)
        if _max_user_sfx_sec > 0:
            if name in CUSTOM:
                arr = _load_safe_user(CUSTOM[name])
                if arr is not None:
                    loaded = [arr]
            elif "/" in name or "\\" in name:
                arr = _load_safe_user(name)
                if arr is not None:
                    loaded = [arr]
        # 2. 100% copyright-free synthesized SFX (blast, sad_trombone, doom_bell, record_scratch, alarm_neg, ...)
        if not loaded:
            for cand in (name, mapped):
                cf_p = os.path.join(CF_SFX, cand + ".wav")
                if os.path.exists(cf_p):
                    loaded = [load(cf_p)]
                    break
        # 3. CC0 / royalty-free assets/sfx/ fallback
        if not loaded:
            fs = sorted(glob.glob(os.path.join(LIB, mapped + "_[0-9]*.wav"))) or sorted(glob.glob(os.path.join(LIB, mapped + ".wav")))
            loaded = [load(f) for f in fs]
        _lib[name] = loaded
    v = _lib[name]
    if not v:
        return None
    return v[int(t * 1000 + 7) % len(v)]
vr = rms(vo[np.abs(vo) > 0.01])
K_FOLEY = 10 ** ((vr + float(_acfg.get("foley_peak_db", 6.0))) / 20) / 0.9
K_SFX = 10 ** ((vr + float(_acfg.get("sfx_peak_db", 11.5))) / 20) / 0.9
_custom_rms_target = vr + float(_acfg.get("custom_sfx_rms_db", -1.0))
_FOLEY_PREFIXES = ("step_", "cloth_")
sfx = np.zeros(n)
cuts = []
for ev in (json.load(open('sfx.json')) if os.path.exists('sfx.json') else []):
    t, name, gain = ev[:3]
    if name == "cut_audio":
        dur = float(ev[3]) if len(ev) > 3 and ev[3] else 0.4
        cuts.append((max(0.0, float(t)), min(n / SR, float(t) + dur)))
        continue
    x = sample(name, t)
    if x is not None:
        x = x / (np.abs(x).max() + 1e-9) * 0.9
    elif name in SFX:
        x = SFX[name](); x = x / (np.abs(x).max() + 1e-9) * 0.9
    if x is None:
        continue
    if len(ev) > 3 and ev[3]:                     # optional length (s): trim with a 0.25 s fade
        L = int(ev[3] * SR)
        if L < len(x):
            x = x[:L].copy(); f = min(L // 2, int(0.25 * SR)); x[-f:] *= np.linspace(1, 0, f)
    is_foley = name.startswith(_FOLEY_PREFIXES)
    k_use = K_FOLEY if is_foley else K_SFX
    sig = x * gain * k_use
    resolved = ALIAS.get(name, name)
    if name in CUSTOM or name in _CF_NAMES or resolved in _CF_NAMES:
        act = sig[np.abs(sig) > 1e-3]
        if len(act) > 0:
            cur_rms = rms(act)
            if cur_rms < _custom_rms_target:
                boost = min(10 ** ((_custom_rms_target - cur_rms) / 20), 0.95 / (np.abs(sig).max() + 1e-9))
                sig = sig * boost
    i = int(max(0, t) * SR); m = min(len(sig), n - i)
    if m > 0:
        sfx[i:i + m] += sig[:m]
# ---- ambience beds: amb.json [[t0, t1, name, db_under_voice], ...], looped, 0.15 s fades at the cuts
amb = np.zeros(n)
for t0, t1, name, db in (json.load(open('amb.json')) if os.path.exists('amb.json') else []):
    x = sample(name, 0)
    if x is None:
        continue
    i0, i1 = int(t0 * SR), min(n, int(t1 * SR))
    if i1 <= i0:
        continue
    off = int((t0 * 7.3 % (len(x) / SR)) * SR)
    seg = np.tile(x, 2 + (i1 - i0) // len(x))[off:off + i1 - i0]
    seg = seg * 10 ** ((vr - db - rms(x)) / 20)
    f = min(int(0.15 * SR), len(seg) // 2)
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    amb[i0:i1] += seg
# Music curve, in dB against the voice:
#   - opening hook: full song, loud, before the narrator starts
#   - under speech: turned down with the top end softened, so words stay clear and the song is still heard playing
#   - pauses: opens back up to the full song
#   - payoffs: music.json in the clip folder, [[t0, t1, db], ...], brings the full song back up (aura moments, reveals)
#   - it never fades out: music_floor_db is the lowest it goes, including in silent beats
_intro_hook = float(_acfg.get("intro_music_hook_sec", 0.0))
_db_hook, _db_speech, _db_pause = float(_acfg.get("music_hook_db", 2.0)), float(_acfg.get("music_speech_db", -10.0)), float(_acfg.get("music_pause_db", -5.0))
_db_floor = float(_acfg.get("music_floor_db", -14.0))
def _glide(x, rise, fall):
    """Follow x (100 steps per second): quick up, slow down."""
    out = np.empty(len(x)); v = x[0]
    for i, g in enumerate(x):
        v += (g - v) * (1 - np.exp(-0.01 / (rise if g > v else fall))); out[i] = v
    return out
_step = SR // 100
_lv = np.sqrt(np.add.reduceat(vo ** 2, np.arange(0, n, _step)) / _step)
_talk = _lv > 10 ** ((vr - 22) / 20)
_idx = np.flatnonzero(_talk)
for i0, i1 in zip(_idx[:-1], _idx[1:]):                     # gaps under 0.45 s are breaths, not pauses
    if i1 - i0 < 45: _talk[i0:i1] = True
_db = np.where(_talk, _db_speech, _db_pause)
_db[:int(_intro_hook * 100)] = _db_hook
for t0, t1, d in (json.load(open('music.json')) if os.path.exists('music.json') else []):
    _db[int(t0 * 100):int(t1 * 100)] = d
for c0, c1 in cuts:
    _db[int(c0 * 100):int(c1 * 100)] = _db_floor
_db = np.maximum(_db, _db_floor)
_db = np.interp(np.arange(n), np.arange(len(_db)) * _step, _glide(_db, 0.08, 0.35))
_open = np.clip((_db - _db_speech) / max(1e-6, _db_pause - _db_speech), 0, 1)      # 0 = muffled, 1 = full song
_h = np.sinc(np.arange(-600, 601) * 2 * 2500 / SR) * np.hanning(1201); _h /= _h.sum()
_N = 1 << int(np.ceil(np.log2(n + 1201)))
_muffled = np.fft.irfft(np.fft.rfft(music, _N) * np.fft.rfft(_h, _N), _N)[600:600 + n]
_muffled *= rms(music) / (rms(_muffled) + 1e-9)                # same level as the full song, only softer on top
if _intro_hook > 0.05:
    ih = min(n, int(round(_intro_hook * SR)))
    # Place clean beat-drop sub-hit right at intro_hook boundary if not already scheduled nearby
    has_drop = any(abs(float(ev[0]) - _intro_hook) < 0.30 for ev in (json.load(open('sfx.json')) if os.path.exists('sfx.json') else []))
    if not has_drop:
        drop_sig = sample("cinematic_slam", _intro_hook)
        if drop_sig is None:
            drop_sig = SFX["thud"]()
        if drop_sig is not None:
            drop_sig = drop_sig / (np.abs(drop_sig).max() + 1e-9) * 0.55 * K_SFX
            i0 = max(0, ih - int(0.03 * SR))
            m = min(len(drop_sig), n - i0)
            if m > 0:
                sfx[i0:i0 + m] += drop_sig[:m]
_trim = float(os.environ.get("MUSIC_DB", 0.0))               # extra dB off the whole song for one clip
music = (music * _open + _muffled * (1 - _open)) * 10 ** ((vr + _db - _trim - rms(music)) / 20)
_mfi = int(float(0.04 if _intro_hook > 0.05 else _acfg.get("music_fade_in_sec", 0.8)) * SR)
_mfo = int(float(0.08 if bool(_acfg.get("seamless_audio_loop", True)) else _acfg.get("music_fade_out_sec", 0.8)) * SR)
if _mfi > 0 and len(music) > _mfi:
    music[:_mfi] *= np.linspace(0.35 if _intro_hook > 0.05 else 0.0, 1.0, _mfi)
if _mfo > 0 and len(music) > _mfo:
    music[-_mfo:] *= np.linspace(1.0, 0.35 if bool(_acfg.get("seamless_audio_loop", True)) else 0.0, _mfo)
for c0, c1 in cuts:
    i0, i1 = int(c0 * SR), int(c1 * SR)
    if i1 > i0:
        for arr in (amb, sfx):
            arr[i0:i1] = 0.0
            f = min(int(0.10 * SR) if arr is not sfx else int(0.015 * SR), i0)
            if f > 0: arr[i0 - f:i0] *= np.linspace(1, 0, f)
            if arr is not sfx:
                f2 = min(int(0.22 * SR), len(arr) - i1)
                if f2 > 0: arr[i1:i1 + f2] *= np.linspace(0, 1, f2)
mix = vo + music + sfx + amb; fade = int(0.05 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
peak = float(np.abs(mix).max())
save('audio/mix.wav', mix * (0.9 / max(1.125, peak)))
def loudness(p):
    """Integrated loudness in LUFS."""
    log = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], check=True, capture_output=True, text=True).stderr
    return float(log.rsplit('I:', 1)[1].split('LUFS')[0])
def master(gain_db):
    """One fixed gain for the whole Short plus a limiter for the peaks, so quiet moments stay quiet and hits stay big."""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/mix.wav', '-af', f'volume={gain_db:.2f}dB,aresample=192000,alimiter=limit=0.86:attack=2:release=60:level=disabled', '-ar', '48000', '-ac', '2', 'audio/final_audio.wav'], check=True)
_gain = -14.0 - loudness('audio/mix.wav')
master(_gain)
master(_gain + (-14.0 - loudness('audio/final_audio.wav')))      # second pass makes up what the limiter took off
print(json.dumps({'seconds': round(n / SR, 2), 'voice_rms_db': round(float(vr), 1), 'bed_rms_db': round(float(rms(music)), 1), 'sfx_events': int(len(json.load(open('sfx.json')))) if os.path.exists('sfx.json') else 0, 'sfx_rms_db': round(float(rms(sfx[np.abs(sfx) > 1e-4])) if np.abs(sfx).max() > 0 else -99, 1), 'amb_rms_db': round(float(rms(amb)), 1), 'music': mfile or 'synth bed'}))
if os.path.exists('audio/_t.wav'): os.remove('audio/_t.wav')
