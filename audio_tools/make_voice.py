"""Make the narration for a video: <clip>/audio/vo_raw.(mp3|wav), from the clip's script.txt.

    python audio_tools/make_voice.py <clip_dir>                 use the voice picked in settings.json
    python audio_tools/make_voice.py <clip_dir> --provider kokoro --voice am_puck
    python audio_tools/make_voice.py --list [provider]          show some voices you can pick

Three ways to make the voice (pick one in settings.json -> "voice" -> "provider"):

    edge        FREE. Microsoft's online voices (no account, no key). Needs internet.     (default)
    kokoro      FREE. Runs on your own computer, works offline. Downloads ~340 MB the first time.
    elevenlabs  The best voices. Needs an ElevenLabs key in keys.env (free plan: about 10 minutes a month).

If the picked one fails, the free ones are tried next, so you always get a voice.
"""
import argparse
import asyncio
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402

DEFAULT_VOICE = {"edge": "en-US-AndrewNeural", "kokoro": "am_puck", "elevenlabs": "TX3LPaxmHKxFdv7VOQHJ"}
SOME_VOICES = {
    "edge": ["en-US-AndrewNeural (young man, default)", "en-US-BrianNeural (relaxed man)",
             "en-US-ChristopherNeural (deep man)", "en-US-EricNeural (bright man)", "en-US-AvaNeural (young woman)",
             "en-US-JennyNeural (friendly woman)", "en-US-AnaNeural (kid girl)", "en-GB-RyanNeural (British man)",
             "...all of them: python -m edge_tts --list-voices"],
    "kokoro": ["am_puck (young man, default)", "am_michael (man)", "am_adam (deep man)", "am_echo (man)",
               "af_heart (woman)", "af_bella (woman)", "af_nicole (soft woman)", "bm_george (British man)"],
    "elevenlabs": ["TX3LPaxmHKxFdv7VOQHJ (Liam, default)", "pNInz6obpgDQGcFmaJgB (Adam)",
                   "ErXwobaYiN019PkySvjV (Antoni)", "...or paste any voice id from elevenlabs.io/app/voice-library"],
}
KOKORO_DIR = os.path.join(ROOT, ".cache", "kokoro")
KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}


def edge(text, voice, speed, out_dir, pitch="+0Hz"):
    import edge_tts
    rate = "%+d%%" % round((speed - 1.0) * 100)
    path = os.path.join(out_dir, "vo_raw.mp3")
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path))
    if os.path.getsize(path) < 2000:
        raise RuntimeError("Microsoft sent back an empty voice file")
    return path


def kokoro_ready():
    return all(os.path.exists(os.path.join(KOKORO_DIR, f)) for f in KOKORO_FILES)


def kokoro_download():
    os.makedirs(KOKORO_DIR, exist_ok=True)
    for name, url in KOKORO_FILES.items():
        dst = os.path.join(KOKORO_DIR, name)
        if not os.path.exists(dst):
            print("downloading the free Kokoro voice model (%s, one time only)..." % name)
            urllib.request.urlretrieve(url, dst + ".part")
            os.replace(dst + ".part", dst)


def _pitch_shift(path, semitones):
    """Shift pitch by `semitones` without changing speed (via ffmpeg asetrate + atempo)."""
    if not semitones:
        return path
    import subprocess
    import wave
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
    r = 2.0 ** (float(semitones) / 12.0)
    # Chain atempo if needed (each stage must be in 0.5..2.0)
    inv, tempos = 1.0 / r, []
    while inv < 0.5:
        tempos.append("atempo=0.5"); inv *= 2.0
    while inv > 2.0:
        tempos.append("atempo=2.0"); inv /= 2.0
    tempos.append("atempo=%.6f" % inv)
    af = "asetrate=%d*%.6f,aresample=%d,%s" % (sr, r, sr, ",".join(tempos))
    tmp = path + ".pitched.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", af, "-ar", str(sr), "-ac", "1", tmp], check=True)
    os.replace(tmp, path)
    return path


def _resolve_kokoro_style(tts, voice_spec):
    """Resolve a Kokoro voice ID, 'mix:va:vb:wa', or 'mix:va:wa,vb:wb,...' weighted blend."""
    s = str(voice_spec)
    if s.startswith("mix:") and "," in s:
        acc = None
        for item in s[4:].split(","):
            vn, wt = item.split(":", 1)
            emb = tts.get_voice_style(vn.strip()) * float(wt)
            acc = emb if acc is None else (acc + emb)
        return acc
    if s.startswith("mix:"):
        _, va, vb, wa = s.split(":", 3)
        w = float(wa)
        return tts.get_voice_style(va) * w + tts.get_voice_style(vb) * (1.0 - w)
    return voice_spec


def normalize_tts_text(text):
    """Normalize custom channel names & clock times so shxeesh says 'sheesh' and '11:59' speaks smoothly without pause."""
    import re
    _ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
             "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
             "eighteen", "nineteen"]
    _TENS = ["", "", "twenty", "thirty", "forty", "fifty"]

    def _clock(m):
        h, mn = int(m.group(1)), int(m.group(2))
        hs = _ONES[h] if h < 20 else f"{_TENS[h // 10]} {_ONES[h % 10]}".strip()
        if mn == 0:
            return f"{hs} o'clock"
        if mn < 10:
            return f"{hs} oh {_ONES[mn]}"
        if mn < 20:
            return f"{hs} {_ONES[mn]}"
        rem = (" " + _ONES[mn % 10]) if (mn % 10) else ""
        return f"{hs} {_TENS[mn // 10]}{rem}"

    s = re.sub(r"shxeesh(?:'s)?", lambda m: "sheesh's" if m.group(0).lower().endswith("'s") else "sheesh", str(text), flags=re.I)
    s = re.sub(r"\b(\d{1,2}):([0-5]\d)\b", _clock, s)
    return s


def _warm_close_mic_eq(path, deep_seductive=False):
    """Warm close-mic studio filter for calm/seductive female dialogue (smooth lows, tame harsh sibilance)."""
    import subprocess
    tmp = path + ".warm.wav"
    if deep_seductive:
        af = ("highpass=f=75,equalizer=f=185:t=q:w=1.1:g=3.2,"
              "equalizer=f=2900:t=q:w=1.4:g=-1.6,equalizer=f=6000:t=q:w=1.5:g=-3.0")
    else:
        af = "equalizer=f=220:t=q:w=1.2:g=2.4,equalizer=f=5800:t=q:w=1.5:g=-2.2,highpass=f=85"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", af, tmp], check=True)
    os.replace(tmp, path)
    return path


_FEMALE_SPEAKERS = {"mia", "zoe", "lily", "mom", "grandma", "female", "girl", "crush", "princess", "seductive"}
_HERO_SPEAKERS = {"shxeesh", "harish", "hero"}
_OTHER_MALE_SPEAKERS = {"max", "leo", "dad", "noob"}
_ALL_TAG_SPEAKERS = _FEMALE_SPEAKERS | _HERO_SPEAKERS | _OTHER_MALE_SPEAKERS | {"narrator"}


def _role_for_speaker(sp):
    s = str(sp or "narrator").lower().strip()
    if s in _FEMALE_SPEAKERS:
        return "female"
    if s in _HERO_SPEAKERS:
        return "hero"
    if s in _OTHER_MALE_SPEAKERS:
        return s
    return "narrator"


def _infer_beat_delivery(b, look_name="day", role="narrator"):
    """Infer atmosphere & dynamic beat-matched pitch, speed, and intensity (scream, aura_drop, urgent, tease)."""
    import re
    tone = str(b.get("tone") or b.get("mood") or "").lower().strip()
    raw_txt = str(b.get("text") or "")
    txt = raw_txt.lower()
    face = ""
    for d in (b.get("do") or []):
        if d.get("face"):
            face = str(d["face"]).lower()
    pitch_d, speed_m, edge_hz = 0.0, 1.0, 0
    has_caps = bool(re.search(r"\b[A-Z]{3,}\b", raw_txt))

    # Subtle scene atmosphere baseline (midnight/rain/horror slightly more grounded; day/sunny brisker)
    lk = str(look_name or "").lower()
    if lk in ("moonlit", "rainy_twilight", "hall_night", "midnight"):
        pitch_d -= 0.15
        speed_m *= 0.98
    elif lk in ("sakura_dusk", "golden", "dusk"):
        pitch_d -= 0.10
        speed_m *= 0.99

    # Dynamic line intensity matched to character & scene drama (clamped cleanly so locked voices never distort/slur)
    if tone in ("aura_drop", "cold", "deadpan") or (role == "hero" and any(k in face for k in ("mog_", "cold", "bored", "calm"))):
        pitch_d -= 0.55 if role != "narrator" else 0.35
        speed_m *= 0.94 if role != "narrator" else 0.96
        edge_hz = -8 if role != "narrator" else -4
    elif tone in ("scream", "rage", "yell", "angry") or (has_caps and "!" in raw_txt):
        # Energetic exclamation without stacking harsh double pitch-shift on EricNeural or Mia
        pitch_d += 0.65 if role != "narrator" else 0.40
        speed_m *= 1.07 if role != "narrator" else 1.06
        edge_hz = 10
    elif tone in ("cocky", "smug", "flex") or any(k in face for k in ("cocky", "devious", "triumph", "fang")):
        pitch_d += 0.30 if role != "narrator" else 0.15
        speed_m *= 1.03
        edge_hz = 4
    elif tone in ("scared", "panic", "worried", "urgent") or any(k in face for k in ("scared", "shocked", "wtf", "worried", "nervous")):
        pitch_d += 0.45 if role != "narrator" else 0.25
        speed_m *= 1.06 if role != "narrator" else 1.05
        edge_hz = 6
    elif tone in ("hype", "action"):
        pitch_d += 0.25
        speed_m *= 1.05
        edge_hz = 3
    elif tone in ("seductive", "tease", "whisper", "tension", "intimate") or any(k in face for k in ("flirty", "shy_uwu", "stare_blush")):
        # Female base is already locked at 0.90x / -1.0st seductive: keep speed >= 0.96x so words stay silky, never dragged
        pitch_d -= 0.25 if role == "female" else 0.30
        speed_m *= 0.97 if role == "female" else 0.94
        edge_hz = -5
    if role == "female":
        speed_m = max(0.96, min(1.06, speed_m))
        pitch_d = max(-0.35, min(0.55, pitch_d))
    return round(pitch_d, 2), round(speed_m, 3), int(edge_hz)


def _edge_synth_one(text, voice_name, base_speed, out_wav, pitch_st=0.0, chest_eq=True, edge_hz=0, aggro=False):
    """Synthesize via Microsoft Neural (`edge_tts`), apply expressive pitch/rate/EQ & tight trim."""
    import edge_tts
    import numpy as np
    import soundfile as sf
    import subprocess
    spoken = normalize_tts_text(text)
    tmp_mp3 = out_wav + ".raw.mp3"
    er = "%+d%%" % max(-15, min(28, round((float(base_speed) - 1.0) * 100)))
    ep = "%+dHz" % max(-30, min(35, int(round(edge_hz))))
    vol = "+20%" if aggro else "+0%"
    asyncio.run(edge_tts.Communicate(spoken, voice_name, rate=er, pitch=ep, volume=vol).save(tmp_mp3))
    sr = 24000
    chain = []
    if abs(float(pitch_st)) > 0.03:
        r = 2.0 ** (float(pitch_st) / 12.0)
        chain.append(f"asetrate={int(round(sr * r))},aresample={sr},atempo={1.0 / r:.5f}")
    if aggro:
        chain.append("highpass=f=85,equalizer=f=1900:t=q:w=1.2:g=2.0,equalizer=f=3800:t=q:w=1.4:g=1.2,acompressor=threshold=-21dB:ratio=3.0:attack=4:release=55")
    elif chest_eq:
        chain.append("highpass=f=75,equalizer=f=155:t=q:w=1.2:g=2.4,equalizer=f=3400:t=q:w=1.4:g=1.6,acompressor=threshold=-20dB:ratio=2.8:attack=5:release=60")
    af = ",".join(chain) if chain else "anull"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp_mp3, "-af", af, "-ar", str(sr), "-ac", "1", out_wav], check=True)
    if os.path.exists(tmp_mp3):
        os.remove(tmp_mp3)
    y, sr = sf.read(out_wav, dtype="float32")
    nz = np.where(np.abs(y) > 0.010)[0]
    if len(nz):
        y = y[max(0, nz[0] - 320):min(len(y), nz[-1] + 420)]
        sf.write(out_wav, y, sr)
    return out_wav


def _kokoro_tts_instance():
    from kokoro_onnx import Kokoro
    kokoro_download()
    return Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))


def _kokoro_synth_one(tts, text, voice_spec, speed, out_wav, pitch_st=0.0, warm_eq=False, deep_seductive=False):
    import numpy as np
    import soundfile as sf
    style = _resolve_kokoro_style(tts, voice_spec)
    spoken = normalize_tts_text(text)
    samples, sr = tts.create(spoken, voice=style, speed=float(speed), lang="en-us")
    sf.write(out_wav, np.asarray(samples, dtype=np.float32), sr)
    _pitch_shift(out_wav, pitch_st)
    if warm_eq:
        _warm_close_mic_eq(out_wav, deep_seductive=deep_seductive)
    return out_wav


def kokoro(text, voice, speed, out_dir, pitch_st=0.0, warm_eq=False):
    tts = _kokoro_tts_instance()
    path = os.path.join(out_dir, "vo_raw.wav")
    return _kokoro_synth_one(tts, text, voice, speed, path, pitch_st=pitch_st, warm_eq=warm_eq)


def elevenlabs(text, voice, speed, out_dir):
    key = settings.key("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("no ELEVENLABS_API_KEY in keys.env")
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/text-to-speech/%s" % voice,
        data=json.dumps(dict(text=text, model_id="eleven_multilingual_v2",
                             voice_settings=dict(stability=0.45, similarity_boost=0.8,
                                                 speed=max(0.7, min(1.2, speed))))).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    path = os.path.join(out_dir, "vo_raw.mp3")
    try:
        data = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        raise RuntimeError("ElevenLabs said no (HTTP %d): %s" % (e.code, e.read()[:300].decode("utf8", "replace")))
    open(path, "wb").write(data)
    return path


PROVIDERS = dict(edge=edge, kokoro=kokoro, elevenlabs=elevenlabs)


def _parse_multi_voice(clip, script_text):
    """Detect optional multi-speaker lines via plan.json beats['speaker'] or inline '[speaker: ...]' tags.
    Returns list of (speaker_role, text, pitch_delta, speed_mult, edge_hz, aggro) or None if single-narrator."""
    import re
    pp = os.path.join(clip, "plan.json")
    if os.path.exists(pp):
        pdata = json.load(open(pp, encoding="utf8"))
        beats = (pdata.get("beats") or [])
        look_name = pdata.get("look") or "day"
        if any(b.get("speaker") for b in beats):
            segs = []
            for b in beats:
                sp = str(b.get("speaker") or "narrator").lower().strip()
                tx = str(b.get("text") or "").strip()
                if tx:
                    role = _role_for_speaker(sp)
                    pd, sm, ehz = _infer_beat_delivery(b, look_name=look_name, role=role)
                    agg = (ehz >= 12) or (str(b.get("tone") or "").lower() in ("scream", "rage", "angry", "yell"))
                    if segs and segs[-1][0] == role and abs(segs[-1][2] - pd) < 0.25 and abs(segs[-1][3] - sm) < 0.04 and segs[-1][5] == agg:
                        segs[-1] = (role, segs[-1][1] + " " + tx, segs[-1][2], segs[-1][3], segs[-1][4], agg)
                    else:
                        segs.append((role, tx, pd, sm, ehz, agg))
            return segs if segs else None
    tag_pat = "|".join(sorted(_ALL_TAG_SPEAKERS))
    if re.search(rf"\[(?:{tag_pat})\s*:", script_text, re.I):
        parts = re.split(rf"(\[(?:{tag_pat})\s*:[^\]]+\])", script_text, flags=re.I)
        segs = []
        for p in parts:
            p = p.strip()
            if not p:
                continue
            m = re.match(r"^\[([a-z]+)\s*:\s*(.+)\]$", p, flags=re.I | re.S)
            if m:
                sp, tx = m.group(1).lower(), m.group(2).strip()
                role = _role_for_speaker(sp)
            else:
                role, tx = "narrator", p
            if tx:
                pd, sm, ehz = _infer_beat_delivery({"text": tx}, look_name="day", role=role)
                agg = ehz >= 12
                if segs and segs[-1][0] == role and abs(segs[-1][2] - pd) < 0.25 and segs[-1][5] == agg:
                    segs[-1] = (role, segs[-1][1] + " " + tx, segs[-1][2], segs[-1][3], segs[-1][4], agg)
                else:
                    segs.append((role, tx, pd, sm, ehz, agg))
        return segs if segs else None
    return None


def make(clip, provider=None, voice=None, speed=None):
    cfg = settings.load()["voice"]
    provider = provider or cfg.get("provider", "edge")
    speed = float(speed or cfg.get("speed", 1.1))
    text = open(os.path.join(clip, "script.txt"), encoding="utf8").read().strip()
    out_dir = os.path.join(clip, "audio")
    os.makedirs(out_dir, exist_ok=True)
    for old in ("vo_raw.mp3", "vo_raw.wav"):
        if os.path.exists(os.path.join(out_dir, old)):
            os.remove(os.path.join(out_dir, old))

    multi = _parse_multi_voice(clip, text) if provider == "kokoro" else None
    if multi:
        import numpy as np
        import soundfile as sf
        tts = _kokoro_tts_instance()
        male_v = (voice or cfg.get("kokoro_voice") or DEFAULT_VOICE["kokoro"]).split(" ")[0]
        male_st = float(cfg.get("pitch_semitones", 0.0))
        fem_v = str(cfg.get("female_voice", "af_nicole")).split(" ")[0]
        fem_sp = float(cfg.get("female_speed", 0.96))
        fem_st = float(cfg.get("female_pitch_semitones", -0.5))
        fem_eq = bool(cfg.get("female_warm_eq", True))
        fem_deep = bool(cfg.get("female_deep_seductive", True))
        hero_v = str(cfg.get("hero_voice", "edge:en-US-EricNeural")).split(" ")[0]
        hero_sp = float(cfg.get("hero_speed", 1.02))
        hero_st = float(cfg.get("hero_pitch_semitones", -0.3))
        cast_offs = cfg.get("male_cast_offsets") or {
            "max": {"pitch_semitones": -2.3, "speed": 1.02},
            "dad": {"pitch_semitones": -1.6, "speed": 0.95},
            "leo": {"pitch_semitones": 1.6, "speed": 1.03},
            "noob": {"pitch_semitones": 3.0, "speed": 1.06},
        }
        scene_act = bool(cfg.get("scene_mood_voice_acting", True))
        chunks, target_sr = [], 24000
        tmp_seg = os.path.join(out_dir, "_mv_seg.wav")
        for idx, item in enumerate(multi):
            role, seg_text = item[0], item[1]
            pd = float(item[2]) if (scene_act and len(item) > 2) else 0.0
            sm = float(item[3]) if (scene_act and len(item) > 3) else 1.0
            ehz = int(item[4]) if (scene_act and len(item) > 4) else 0
            agg = bool(item[5]) if (scene_act and len(item) > 5) else False
            if role == "female":
                _kokoro_synth_one(tts, seg_text, fem_v, fem_sp * sm, tmp_seg, pitch_st=fem_st + pd,
                                  warm_eq=fem_eq, deep_seductive=fem_deep)
            elif role == "hero" or role in _OTHER_MALE_SPEAKERS:
                off = cast_offs.get(role, {}) if role in _OTHER_MALE_SPEAKERS else {}
                target_v = str(off.get("voice") or hero_v).split(" ")[0]
                t_sp = float(off.get("speed", hero_sp)) * sm
                base_off = float(off.get("pitch_semitones", 0.0))
                t_st = (base_off if target_v != hero_v else (hero_st + base_off)) + pd
                if target_v.startswith("edge:"):
                    ev = target_v.split(":", 1)[1]
                    try:
                        _edge_synth_one(seg_text, ev, t_sp, tmp_seg, pitch_st=t_st, chest_eq=True, edge_hz=ehz, aggro=agg)
                    except Exception as e:
                        print("edge cast fallback -> kokoro:", e)
                        _kokoro_synth_one(tts, seg_text, "mix:am_adam:0.45,am_liam:0.35,am_michael:0.20",
                                          t_sp, tmp_seg, pitch_st=t_st, warm_eq=False)
                else:
                    _kokoro_synth_one(tts, seg_text, target_v, t_sp, tmp_seg, pitch_st=t_st, warm_eq=False)
            else:
                synth_tx = seg_text
                # Guard open-loop final preposition (e.g. "...close at") with a trailing comma so Kokoro never drops the last word
                loop_tail = (idx == len(multi) - 1) and bool(__import__("re").search(r"\b(?:at|on|in|for|with|before|into|until|why|when)\s*[.,!]*$", seg_text.strip(), __import__("re").I))
                if loop_tail:
                    synth_tx = __import__("re").sub(r"[.\s]+$", "", seg_text.strip()) + ","
                _kokoro_synth_one(tts, synth_tx, male_v, speed * sm, tmp_seg, pitch_st=male_st + pd, warm_eq=False)
            data, sr = sf.read(tmp_seg, dtype="float32")
            target_sr = sr
            # RMS normalize each speaker turn gently (~0.14) so female lines sit cleanly alongside main narrator
            rms = float(np.sqrt(np.mean(data ** 2) + 1e-9))
            if rms > 1e-4:
                data = np.clip(data * (0.14 / rms), -0.95, 0.95)
            chunks.append(data)
            if idx < len(multi) - 1:
                turn_gap = float(cfg.get("dramatic_pause_between_speakers_sec", 0.24))
                gap_s = turn_gap if role != multi[idx + 1][0] else 0.12
                if role != multi[idx + 1][0] and (abs(pd) >= 0.40 or sm <= 0.94):
                    gap_s += 0.06
                chunks.append(np.zeros(int(sr * gap_s), dtype=np.float32))
        if os.path.exists(tmp_seg):
            os.remove(tmp_seg)
        path = os.path.join(out_dir, "vo_raw.wav")
        sf.write(path, np.concatenate(chunks), target_sr)
        print("multi-voice made with kokoro (%s + %s, %d turns) -> %s" % (male_v, fem_v, len(multi), path))
        return path

    spoken_single = normalize_tts_text(text)
    order = [provider] + [p for p in ("edge", "kokoro") if p != provider]
    for i, p in enumerate(order):
        v = (voice or cfg.get(p + "_voice")) if i == 0 else cfg.get(p + "_voice")
        v = (v or DEFAULT_VOICE[p]).split(" ")[0]
        try:
            if p == "edge":
                path = edge(spoken_single, v, speed, out_dir, pitch=cfg.get("edge_pitch", "+0Hz"))
            elif p == "kokoro":
                path = kokoro(spoken_single, v, speed, out_dir, pitch_st=float(cfg.get("pitch_semitones", 0.0)))
            else:
                path = PROVIDERS[p](spoken_single, v, speed, out_dir)
            print("voice made with %s (%s) -> %s" % (p, v, path))
            return path
        except Exception as e:  # noqa: BLE001  (try the next free one)
            print("the %s voice did not work: %s" % (p, e))
    sys.exit("No voice could be made. Check your internet, or record yourself and save it as "
             + os.path.join(out_dir, "vo_raw.mp3"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip", nargs="?")
    ap.add_argument("--provider", choices=list(PROVIDERS))
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float)
    ap.add_argument("--list", nargs="?", const="all")
    a = ap.parse_args()
    if a.list:
        for p, vs in SOME_VOICES.items():
            if a.list in ("all", p):
                print(p + ":")
                for v in vs:
                    print("   " + v)
        return
    if not a.clip:
        ap.error("give the clip folder, e.g. bounce/clips/my_video")
    make(a.clip, a.provider, a.voice, a.speed)


if __name__ == "__main__":
    main()
